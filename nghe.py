"""Nghe DẦN trong lúc người học còn đang nói — Gemini Live, model `gemini-3.5-transcribe-live`.

Đo 05/09/2026: chữ TẠM về mỗi ~500 ms trong lúc nói, chữ CUỐI về ~320 ms sau khi hết audio.
So với gửi cả câu rồi chờ REST (1,7–2,4 s), đây là chỗ lấy lại nhiều thời gian nhất.
Một kênh sống suốt phiên và chở nhiều lượt; `audioStreamEnd` chỉ đánh dấu hết một lượt.
Nếu người học ngắt nghỉ lâu giữa câu, model tự chốt một đoạn CUỐI rồi mở đoạn mới —
nên chữ của một lượt là các đoạn cuối nối lại, cộng đoạn tạm còn dang dở.
"""
import asyncio
import base64
import json
import time

import websockets

import keys

MODEL = "gemini-3.5-transcribe-live"
# Khoá đi qua header, không nằm trong URL: URL hiện ra trong log và trong thông báo lỗi
# (kênh đóng bất thường là in cả địa chỉ), tức khoá lọt vào log production.
CU_TOI_DA = 4.0     # s: quá hạn này thì coi chữ cuối của lượt đã kết sẽ không về nữa
URL = ("wss://generativelanguage.googleapis.com/ws/google.ai.generativelanguage."
       "v1beta.GenerativeService.BidiGenerateContent")


class NgheLive:
    def __init__(self, log, on_tam=None, on_tieng=None):
        self.log = log
        self.on_tam = on_tam            # async callback(chữ tạm) → đẩy lên trình duyệt
        self.on_tieng = on_tieng        # callback() khi Live báo ACTIVITY_START: có tiếng nói THẬT
        self.ws = None
        self.doc_task = None
        # Hạn (monotonic) mà chữ cuối/tạm CỦA LƯỢT ĐÃ KẾT còn có thể về. Cố ý nằm NGOÀI `_moi_luot`:
        # chữ cuối của câu cũ về sau khi lượt mới đã mở, nếu bộ đệm là thứ duy nhất ngăn thì đã muộn.
        self.cu_den = 0.0
        self._moi_luot()

    def _moi_luot(self):
        self.cuoi = []                  # các đoạn đã chốt trong lượt này
        self.tam = ""                   # đoạn đang dang dở
        self.dang_noi = False           # đã có chữ tạm mà chưa có chữ cuối tương ứng
        self.co_tieng = False           # Live đã báo ACTIVITY_START: có tiếng nói, dù chữ chưa về
        self.t_dau = None
        self.co_cuoi = asyncio.Event()

    def _con_cu(self):
        return time.monotonic() < self.cu_den

    def _chot_luot_cu(self, cho_chu_cuoi):
        """Lượt vừa kết. `cho_chu_cuoi` = Live còn nợ chữ cuối của nó → chữ tạm/cuối tới sau
        thuộc lượt cũ, vứt (có log), không dồn sang lượt kế. Hạn 4 s phòng Live không bao giờ trả."""
        self.cu_den = time.monotonic() + CU_TOI_DA if cho_chu_cuoi else 0.0
        self.t_dau = None

    def chu(self):
        return " ".join([*self.cuoi, self.tam]).strip()

    async def mo(self):
        self.ws = await websockets.connect(URL, max_size=None,
                                           additional_headers={"x-goog-api-key": keys.load()["google"]})
        await self.ws.send(json.dumps({"setup": {"model": f"models/{MODEL}",
                                                 "generationConfig": {"responseModalities": ["TEXT"]},
                                                 "inputAudioTranscription": {}}}))
        await self.ws.recv()                                    # setupComplete
        self.cu_den = 0.0
        self.doc_task = asyncio.create_task(self._doc())
        self.log("NGHE", "mở kênh Live", MODEL)

    async def _doc(self):
        try:
            async for m in self.ws:
                e = json.loads(m)
                if e.get("voiceActivity", {}).get("type") == "ACTIVITY_START":
                    self.co_tieng = True
                    if self.on_tieng:
                        self.on_tieng()
                sc = e.get("serverContent", {})
                if "interimInputTranscription" in sc and self._con_cu():
                    self.log("NGHE", "bỏ chữ tạm của lượt đã kết", f"«{sc['interimInputTranscription']['text']}»")
                elif "inputTranscription" in sc and self._con_cu():
                    self.cu_den = 0.0           # chữ cuối của lượt cũ đã về: từ đây là chữ của lượt mới
                    self.log("NGHE", "bỏ chữ cuối của lượt đã kết", f"«{sc['inputTranscription']['text']}»")
                elif "interimInputTranscription" in sc:
                    self.tam = sc["interimInputTranscription"]["text"]
                    self.dang_noi = True
                    ms = (time.monotonic() - self.t_dau) * 1000 if self.t_dau else 0
                    self.log("STT_TAM", f"{ms:.0f} ms", f"«{self.chu()}»")
                    if self.on_tam:
                        await self.on_tam(self.chu())
                elif "inputTranscription" in sc:
                    self.cuoi.append(sc["inputTranscription"]["text"])
                    self.tam, self.dang_noi = "", False
                    self.co_cuoi.set()
        except websockets.ConnectionClosed as e:
            self.cu_den = 0.0
            self.log("NGHE", f"kênh Live đóng: {e.code}", "sẽ mở lại ở lượt sau")
        self.ws = None

    async def day(self, pcm: bytes):
        """Một khối PCM16 16 kHz từ trình duyệt, đẩy thẳng đi."""
        if self.ws is None:
            await self.mo()
        if self.t_dau is None:
            self._moi_luot()
            self.t_dau = time.monotonic()
        await self.ws.send(json.dumps({"realtimeInput": {"audio": {
            "data": base64.b64encode(pcm).decode(), "mimeType": "audio/pcm;rate=16000"}}}))

    async def ket_thuc(self, khop=None, cho_toi_da=1.5):
        """Người học thả nút. → (chữ, ms chờ sau khi thả, cách).

        `khop(chữ)` là phép khớp câu mục tiêu: chữ tạm đã khớp thì trả NGAY, không chờ chữ cuối.
        """
        t_tha = time.monotonic()
        if self.ws is None or self.t_dau is None:
            return "", 0.0, "không có audio"
        await self.ws.send(json.dumps({"realtimeInput": {"audioStreamEnd": True}}))
        if khop and self.tam and khop(self.chu()):
            chu = self.chu()
            self._chot_luot_cu(True)            # chữ cuối của câu này còn trên đường về
            return chu, 0.0, "khớp chữ tạm, không chờ chữ cuối"
        # Câu ngắn (2-3 chữ) thả nút TRƯỚC khi mẩu chữ tạm đầu về (mất 1,3-2,3 s) — lúc đó
        # `tam` rỗng nhưng `co_tieng` đã bật. Đã cắn: 3 lượt "không nghe được gì" rồi chữ về
        # muộn bị vứt. Nên cứ có tiếng là chờ chữ cuối, đừng tin "chưa có chữ" = "không nói".
        if self.dang_noi or (self.co_tieng and not self.cuoi):
            self.co_cuoi.clear()
            try:
                await asyncio.wait_for(self.co_cuoi.wait(), cho_toi_da)
                cach = "chữ cuối"
            except asyncio.TimeoutError:
                cach = f"hết {cho_toi_da:.1f} s chờ, dùng chữ tạm"
        elif self.cuoi:
            cach = "chữ cuối đã có trước khi thả nút"
        else:
            cach = "không thấy tiếng nói"
        chu = self.chu()
        self._chot_luot_cu(cach.startswith("hết"))   # hết giờ chờ mà chữ cuối chưa về → về muộn
        return chu, (time.monotonic() - t_tha) * 1000, cach

    async def huy(self):
        if self.ws is not None and self.t_dau is not None:
            await self.ws.send(json.dumps({"realtimeInput": {"audioStreamEnd": True}}))
            self._chot_luot_cu(self.dang_noi or self.co_tieng)
        self.t_dau = None

    async def dong(self):
        if self.ws is not None:
            await self.ws.close()
