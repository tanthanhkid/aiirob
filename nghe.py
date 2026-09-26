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
URL = ("wss://generativelanguage.googleapis.com/ws/google.ai.generativelanguage."
       "v1beta.GenerativeService.BidiGenerateContent")


class NgheLive:
    def __init__(self, log, on_tam=None, on_tieng=None):
        self.log = log
        self.on_tam = on_tam            # async callback(chữ tạm) → đẩy lên trình duyệt
        self.on_tieng = on_tieng        # callback() khi Live báo ACTIVITY_START: có tiếng nói THẬT
        self.ws = None
        self.doc_task = None
        self._moi_luot()

    def _moi_luot(self):
        self.cuoi = []                  # các đoạn đã chốt trong lượt này
        self.tam = ""                   # đoạn đang dang dở
        self.dang_noi = False           # đã có chữ tạm mà chưa có chữ cuối tương ứng
        self.co_tieng = False           # Live đã báo ACTIVITY_START: có tiếng nói, dù chữ chưa về
        self.t_dau = None
        self.co_cuoi = asyncio.Event()

    def chu(self):
        return " ".join([*self.cuoi, self.tam]).strip()

    async def mo(self):
        self.ws = await websockets.connect(URL, max_size=None,
                                           additional_headers={"x-goog-api-key": keys.load()["google"]})
        await self.ws.send(json.dumps({"setup": {"model": f"models/{MODEL}",
                                                 "generationConfig": {"responseModalities": ["TEXT"]},
                                                 "inputAudioTranscription": {}}}))
        await self.ws.recv()                                    # setupComplete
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
                if "interimInputTranscription" in sc:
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
            self.t_dau = None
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
        self.t_dau = None
        return chu, (time.monotonic() - t_tha) * 1000, cach

    async def huy(self):
        if self.ws is not None and self.t_dau is not None:
            await self.ws.send(json.dumps({"realtimeInput": {"audioStreamEnd": True}}))
        self.t_dau = None

    async def dong(self):
        if self.ws is not None:
            await self.ws.close()
