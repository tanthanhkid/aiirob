"""Đo model cho 4 chặng của voice bot dạy tiếng Anh du lịch.

    .venv/bin/python bench/bench.py [stt|cls|gen|tts|all]

Kết quả thô ra bench/kq-<chang>.json. KHÔNG in khoá ra đâu cả.
"""
import base64, json, os, re, statistics, sys, time, pathlib

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
import httpx, keys

K = keys.load()
OA = {"Authorization": "Bearer " + (K["openai"] or "")}
OR = {"Authorization": "Bearer " + (K["openrouter"] or ""), "Content-Type": "application/json"}
GKEY = K["google"] or ""
GBASE = "https://generativelanguage.googleapis.com/v1beta/models"
HERE = pathlib.Path(__file__).resolve().parent
AUD = HERE / "audio"
T = 30.0
REP = int(os.environ.get("REP", "3"))


def med(xs):
    return round(statistics.median(xs)) if xs else None


def gcfg(model, **extra):
    """generationConfig: 3.x dùng thinkingLevel, 2.5 dùng thinkingBudget."""
    c = dict(extra)
    if model.startswith("gemini-3"):
        c["thinkingConfig"] = {"thinkingLevel": "minimal"}
    else:
        c["thinkingConfig"] = {"thinkingBudget": 0}
    return c


MUC_NGHI = {}  # model -> mức thinking dùng được (minimal / low)


def gem_text(model, parts, **cfg):
    """Gọi Gemini generateContent, trả (ms, text) hoặc (ms, LỖI).
    Dòng 3.x: minimal, model nào không nhận (3.8) thì lùi về low."""
    body = {"contents": [{"parts": parts}], "generationConfig": gcfg(model, **cfg)}
    tc = body["generationConfig"].get("thinkingConfig", {})
    if model in MUC_NGHI and "thinkingLevel" in tc:
        tc["thinkingLevel"] = MUC_NGHI[model]
    t0 = time.perf_counter()
    r = httpx.post(f"{GBASE}/{model}:generateContent?key={GKEY}", json=body, timeout=T)
    ms = (time.perf_counter() - t0) * 1000
    if r.status_code == 400 and "MINIMAL is not supported" in r.text:
        MUC_NGHI[model] = tc["thinkingLevel"] = "low"
        t0 = time.perf_counter()
        r = httpx.post(f"{GBASE}/{model}:generateContent?key={GKEY}", json=body, timeout=T)
        ms = (time.perf_counter() - t0) * 1000
    if r.status_code != 200:
        return ms, "ERR:" + r.text[:160].replace("\n", " ")
    j = r.json()
    try:
        cand = j["candidates"][0]
        txt = "".join(p.get("text", "") for p in cand["content"]["parts"])
        return ms, txt.strip() or "ERR:rỗng (" + str(cand.get("finishReason")) + ")"
    except Exception as e:
        return ms, f"ERR:{type(e).__name__} {str(j)[:120]}"


def oa_chat(model, msgs, max_tok, json_mode=False):
    """Chat completions OpenAI. Họ gpt-5 thử reasoning_effort none→minimal→low."""
    base = {"model": model, "messages": msgs}
    if json_mode:
        base["response_format"] = {"type": "json_object"}
    g5 = model.startswith("gpt-5") or model.startswith("o")
    efforts = ["none", "minimal", "low"] if g5 else [None]
    last = ""
    for eff in efforts:
        b = dict(base)
        if g5:
            b["max_completion_tokens"] = max(max_tok, 512)
            b["reasoning_effort"] = eff
        else:
            b["max_tokens"] = max_tok
        t0 = time.perf_counter()
        r = httpx.post("https://api.openai.com/v1/chat/completions", headers=OA, json=b, timeout=T)
        ms = (time.perf_counter() - t0) * 1000
        if r.status_code == 200:
            c = r.json()["choices"][0]
            txt = (c["message"].get("content") or "").strip()
            return ms, txt or "ERR:rỗng (" + str(c.get("finish_reason")) + ")", eff
        last = r.text[:160].replace("\n", " ")
        if "reasoning_effort" not in last:
            break
    return 0.0, "ERR:" + last, None


def orouter(model, msgs, max_tok, json_mode=False):
    b = {"model": model, "messages": msgs, "max_tokens": max_tok,
         "reasoning": {"enabled": False}, "provider": {"sort": "latency"}}
    if json_mode:
        b["response_format"] = {"type": "json_object"}
    t0 = time.perf_counter()
    r = httpx.post("https://openrouter.ai/api/v1/chat/completions", headers=OR, json=b, timeout=T)
    ms = (time.perf_counter() - t0) * 1000
    if r.status_code == 400 and "Reasoning is mandatory" in r.text:
        b.pop("reasoning"); b["max_tokens"] = max(max_tok, 512)
        t0 = time.perf_counter()
        r = httpx.post("https://openrouter.ai/api/v1/chat/completions", headers=OR, json=b, timeout=T)
        ms = (time.perf_counter() - t0) * 1000
    if r.status_code != 200:
        return ms, "ERR:" + r.text[:160].replace("\n", " ")
    j = r.json()
    if "choices" not in j:
        return ms, "ERR:" + str(j)[:160]
    return ms, (j["choices"][0]["message"].get("content") or "").strip()


# ───────────────────────── 1. STT ─────────────────────────

CAU = {
    "s1-sam": "I'd like a window seat, please.", "s1-linh": "I'd like a window seat, please.",
    "s2-sam": "A table for two, please.", "s2-linh": "A table for two, please.",
    "s3-sam": "How much is this?", "s3-linh": "How much is this?",
    "s4-sam": "Where is the train station?", "s4-linh": "Where is the train station?",
    "s5-vi": "Tôi không hiểu, nói lại đi",
}
GOI_Y = "Hội thoại học tiếng Anh du lịch. Người học là người Việt, có thể nói tiếng Việt xen tiếng Anh."


def chuan(s):
    s = s.lower().replace("’", "'")
    s = re.sub(r"[^\w\s']", " ", s, flags=re.UNICODE)
    return re.sub(r"\s+", " ", s).strip()


def wer(ref, hyp):
    r, h = chuan(ref).split(), chuan(hyp).split()
    d = [[0] * (len(h) + 1) for _ in range(len(r) + 1)]
    for i in range(len(r) + 1):
        d[i][0] = i
    for j in range(len(h) + 1):
        d[0][j] = j
    for i in range(1, len(r) + 1):
        for j in range(1, len(h) + 1):
            d[i][j] = min(d[i-1][j] + 1, d[i][j-1] + 1, d[i-1][j-1] + (r[i-1] != h[j-1]))
    return d[-1][-1] / max(1, len(r))


def stt_oa(model, wav, lang, prompt):
    data = {"model": model, "response_format": "json"}
    if lang:
        data["language"] = lang
    if prompt:
        data["prompt"] = prompt
    t0 = time.perf_counter()
    r = httpx.post("https://api.openai.com/v1/audio/transcriptions", headers=OA,
                   files={"file": (wav.name, wav.read_bytes(), "audio/wav")}, data=data, timeout=T)
    ms = (time.perf_counter() - t0) * 1000
    if r.status_code != 200:
        return ms, "ERR:" + r.text[:160].replace("\n", " ")
    return ms, r.json().get("text", "").strip()


def stt_gem(model, wav):
    b64 = base64.b64encode(wav.read_bytes()).decode()
    return gem_text(model, [
        {"text": "Transcribe exactly what is said. Output only the transcript."},
        {"inlineData": {"mimeType": "audio/wav", "data": b64}}])


def chay_stt():
    cfgs = []
    for m in ["whisper-1", "gpt-4o-mini-transcribe", "gpt-4o-transcribe", "gpt-transcribe"]:
        cfgs.append((f"{m}", lambda w, m=m: stt_oa(m, w, None, None)))
        cfgs.append((f"{m} +lang=en", lambda w, m=m: stt_oa(m, w, "en", None)))
    cfgs.append(("gpt-4o-mini-transcribe +prompt",
                 lambda w: stt_oa("gpt-4o-mini-transcribe", w, None, GOI_Y)))
    for m in ["gemini-3.5-flash-lite", "gemini-3.1-flash-lite", "gemini-3.5-flash",
              "gemini-3.8-flash", "gemini-2.5-flash-lite"]:
        cfgs.append((m, lambda w, m=m: stt_gem(m, w)))

    out = {}
    for ten, fn in cfgs:
        rec = {"ms": [], "file": {}, "loi": None}
        for fid, ref in CAU.items():
            wav = AUD / f"{fid}.wav"
            mss, txt = [], ""
            for _ in range(REP):
                ms, txt = fn(wav)
                if txt.startswith("ERR:"):
                    rec["loi"] = txt
                    break
                mss.append(ms)
            if rec["loi"]:
                break
            rec["ms"] += mss
            rec["file"][fid] = {"ms": med(mss), "txt": txt, "wer": round(wer(ref, txt), 3)}
        if rec["loi"]:
            print(f"  {ten:38s} {rec['loi'][:110]}")
        else:
            en = [v["wer"] for f, v in rec["file"].items() if f != "s5-vi"]
            rec["ms_med"] = med(rec["ms"])
            rec["wer_en"] = round(sum(en) / len(en), 3)
            rec["wer_vi"] = rec["file"]["s5-vi"]["wer"]
            print(f"  {ten:38s} {rec['ms_med']:5d} ms  WER_en={rec['wer_en']:.2f}  WER_vi={rec['wer_vi']:.2f}")
        out[ten] = rec
    return out


# ───────────────────────── 2. Phân loại ─────────────────────────

CLS_SYS = """Bạn phân loại phản hồi của người học tiếng Anh du lịch.
Bot vừa yêu cầu học viên nói một câu tiếng Anh. Dưới đây là câu mục tiêu và chữ nhận
được từ nhận dạng giọng nói. Trả về ĐÚNG MỘT từ, không giải thích:
dung   = nói được câu mục tiêu hoặc một cách nói tương đương
sai    = đang cố nói câu đó nhưng sai hoặc thiếu
lac_de = nói tiếng Việt hoặc chuyện khác, nhưng vẫn trong bối cảnh buổi học
khac   = hỏi hoặc nói điều ngoài mọi dự đoán, cần một câu trả lời riêng"""

CA = [
    ("I'd like a window seat, please.", "I'd like a window seat please", "dung"),
    ("A table for two, please.", "Can I have a table for two", "dung"),
    ("How much is this?", "How much does this cost", "dung"),
    ("I'd like a window seat, please.", "I like window sit", "sai"),
    ("Where is the train station?", "Where is train", "sai"),
    ("A table for two, please.", "I want table", "sai"),
    ("I'd like a window seat, please.", "Câu này nói lại giùm tôi", "lac_de"),
    ("How much is this?", "Tôi không hiểu", "lac_de"),
    ("Where is the train station?", "Khó quá, cho tôi thử lại", "lac_de"),
    ("I'd like a window seat, please.", "Why do we say I'd like instead of I want", "khac"),
    ("How much is this?", "What time is it in Vietnam right now", "khac"),
    ("A table for two, please.", "Bạn là người thật hay là máy vậy", "khac"),
]
NHAN = ("dung", "sai", "lac_de", "khac")


import unicodedata


def doc_nhan(t):
    """Trả (nhãn, đúng-định-dạng). Bỏ dấu để 'đúng' vẫn tính là 'dung',
    nhưng ghi nhận model đó KHÔNG trả đúng một từ như prompt yêu cầu."""
    raw = t.lower().strip().strip('."\' \n`')
    kd = "".join(c for c in unicodedata.normalize("NFD", raw) if not unicodedata.combining(c))
    kd = kd.replace("đ", "d").replace("Đ", "d")
    for n in ("lac_de", "dung", "sai", "khac"):
        if n in kd:
            return n, raw == n
    return kd[:20], False


def chay_cls():
    def msgs(mt, hv):
        return [{"role": "system", "content": CLS_SYS},
                {"role": "user", "content": f"Câu mục tiêu: {mt}\nHọc viên nói: {hv}"}]

    oa_models = ["gpt-4.1-nano", "gpt-4.1-mini", "gpt-4o-mini",
                 "gpt-5.4-nano", "gpt-5.4-mini", "gpt-5-nano"]
    gm_models = ["gemini-3.1-flash-lite", "gemini-3.5-flash-lite", "gemini-3.5-flash",
                 "gemini-3.8-flash", "gemini-2.5-flash-lite"]
    or_models = ["google/gemini-3.5-flash-lite", "google/gemini-3.8-flash"]

    jobs = []
    for m in oa_models:
        jobs.append((m, "openai", lambda mt, hv, m=m: oa_chat(m, msgs(mt, hv), 8)[:2]))
    for m in gm_models:
        jobs.append((m, "google", lambda mt, hv, m=m: gem_text(
            m, [{"text": CLS_SYS + f"\n\nCâu mục tiêu: {mt}\nHọc viên nói: {hv}"}],
            maxOutputTokens=8)))
    for m in or_models:
        jobs.append((m + " (OpenRouter)", "openrouter",
                     lambda mt, hv, m=m: orouter(m, msgs(mt, hv), 8)))

    out = {}
    for ten, nha, fn in jobs:
        rec = {"nha": nha, "ms": [], "ca": [], "loi": None}
        for mt, hv, nhan in CA:
            mss, txt = [], ""
            for _ in range(REP):
                ms, txt = fn(mt, hv)
                if txt.startswith("ERR:"):
                    rec["loi"] = txt
                    break
                mss.append(ms)
            if rec["loi"]:
                break
            rec["ms"] += mss
            nh, dd = doc_nhan(txt)
            rec["ca"].append({"hv": hv, "that": nhan, "doan": nh, "dinh_dang": dd, "raw": txt[:40]})
        if rec["loi"]:
            print(f"  {ten:40s} {rec['loi'][:110]}")
        else:
            rec["ms_med"] = med(rec["ms"])
            rec["dung"] = sum(1 for c in rec["ca"] if c["doan"] == c["that"])
            rec["dinh_dang"] = sum(1 for c in rec["ca"] if c["dinh_dang"])
            sai = [f"{c['hv'][:22]}→{c['doan']}(≠{c['that']})" for c in rec["ca"] if c["doan"] != c["that"]]
            print(f"  {ten:40s} {rec['ms_med']:5d} ms  {rec['dung']}/12  dd={rec['dinh_dang']}/12  {'; '.join(sai)[:70]}")
        out[ten] = rec
    return out


# ───────────────────────── 3. Sinh 3 nhánh ─────────────────────────

GEN_PROMPT = """Bạn là giáo viên tiếng Anh du lịch cho người Việt, nói chuyện bằng giọng nói.
Nút bài học hiện tại:
- Bot vừa nói: "Bạn đang ở sân bay làm thủ tục. Hãy nói: I'd like a window seat, please."
- Câu mục tiêu: I'd like a window seat, please.
- Lỗi thường gặp: quên "please"; đọc "window sit" thay vì "window seat"

Soạn TRƯỚC ba câu bot sẽ NÓI, ứng với ba phản ứng có thể của người học.
Mỗi câu: tiếng Việt, 1–2 câu, ngắn gọn tự nhiên như nói miệng, kèm câu mẫu tiếng Anh khi cần.
- dung: người học nói đúng → khen rồi dẫn sang tình huống kế
- sai: người học nói sai/thiếu → sửa đúng chỗ lỗi rồi mời nói lại
- lac_de: người học nói tiếng Việt hoặc lạc đề nhưng vẫn trong buổi học → trấn an rồi kéo về câu mục tiêu

Trả DUY NHẤT một JSON: {"dung": "...", "sai": "...", "lac_de": "..."}"""


def chay_gen():
    jobs = []
    for m in ["gpt-4.1", "gpt-4.1-mini", "gpt-5.4-nano", "gpt-5.4-mini"]:
        jobs.append((m, lambda m=m: oa_chat(m, [{"role": "user", "content": GEN_PROMPT}], 700, True)[:2]))
    for m in ["gemini-3.5-flash-lite", "gemini-3.5-flash", "gemini-3.8-flash"]:
        jobs.append((m, lambda m=m: gem_text(m, [{"text": GEN_PROMPT}],
                                             responseMimeType="application/json", maxOutputTokens=1200)))
    out = {}
    for ten, fn in jobs:
        mss, txt = [], ""
        loi = None
        for _ in range(REP):
            ms, txt = fn()
            if txt.startswith("ERR:"):
                loi = txt
                break
            mss.append(ms)
        if loi:
            print(f"  {ten:26s} {loi[:110]}")
            out[ten] = {"loi": loi}
            continue
        try:
            js = json.loads(re.sub(r"^```(json)?|```$", "", txt.strip(), flags=re.M).strip())
            hop_le = all(k in js and isinstance(js[k], str) and js[k] for k in ("dung", "sai", "lac_de"))
        except Exception:
            js, hop_le = {"raw": txt[:300]}, False
        out[ten] = {"ms_med": med(mss), "ms": mss, "json": js, "hop_le": hop_le}
        print(f"  {ten:26s} {med(mss):5d} ms  json_ok={hop_le}")
    return out


# ───────────────────────── 4. TTS ─────────────────────────

CAU_TTS = ("Đúng rồi! Bây giờ ở khách sạn, bạn hãy nói: "
           "I have a reservation under the name Minh.")
CHI_DAN = "Speak Vietnamese naturally, English phrases clearly and slowly"


def tts_oa(model, voice, instr, ten):
    b = {"model": model, "voice": voice, "input": CAU_TTS, "response_format": "mp3"}
    if instr:
        b["instructions"] = CHI_DAN
    t0 = time.perf_counter()
    ttfb, buf = None, bytearray()
    with httpx.stream("POST", "https://api.openai.com/v1/audio/speech", headers=OA,
                      json=b, timeout=T) as r:
        if r.status_code != 200:
            r.read()
            return None, None, "ERR:" + r.text[:160].replace("\n", " ")
        for chunk in r.iter_bytes():
            if chunk and ttfb is None:
                ttfb = (time.perf_counter() - t0) * 1000
            buf += chunk
    tong = (time.perf_counter() - t0) * 1000
    (AUD / f"tts-{ten}.mp3").write_bytes(bytes(buf))
    return ttfb, tong, None


def wav24(pcm):
    import struct
    n = len(pcm)
    return (b"RIFF" + struct.pack("<I", 36 + n) + b"WAVEfmt " + struct.pack("<IHHIIHH", 16, 1, 1, 24000, 48000, 2, 16)
            + b"data" + struct.pack("<I", n) + pcm)


def tts_gem(model, ten):
    body = {"contents": [{"parts": [{"text": CAU_TTS}]}],
            "generationConfig": {"responseModalities": ["AUDIO"],
                                 "speechConfig": {"voiceConfig": {"prebuiltVoiceConfig": {"voiceName": "Kore"}}}}}
    t0 = time.perf_counter()
    r = httpx.post(f"{GBASE}/{model}:generateContent?key={GKEY}", json=body, timeout=T)
    tong = (time.perf_counter() - t0) * 1000
    if r.status_code != 200:
        return None, None, "ERR:" + r.text[:160].replace("\n", " ")
    try:
        d = r.json()["candidates"][0]["content"]["parts"][0]["inlineData"]["data"]
    except Exception:
        return None, None, "ERR:" + str(r.json())[:160]
    (AUD / f"tts-{ten}.wav").write_bytes(wav24(base64.b64decode(d)))
    return tong, tong, None


def chay_tts():
    jobs = [
        ("gpt-4o-mini-tts voice=alloy +instructions", lambda: tts_oa("gpt-4o-mini-tts", "alloy", True, "4omini-alloy")),
        ("gpt-4o-mini-tts voice=coral +instructions", lambda: tts_oa("gpt-4o-mini-tts", "coral", True, "4omini-coral")),
        ("gpt-4o-mini-tts voice=coral (không instructions)", lambda: tts_oa("gpt-4o-mini-tts", "coral", False, "4omini-coral-noinstr")),
        ("tts-1 voice=alloy", lambda: tts_oa("tts-1", "alloy", False, "tts1-alloy")),
        ("gemini-2.5-flash-preview-tts voice=Kore", lambda: tts_gem("gemini-2.5-flash-preview-tts", "gem25-kore")),
        ("gemini-3.1-flash-tts-preview voice=Kore", lambda: tts_gem("gemini-3.1-flash-tts-preview", "gem31-kore")),
    ]
    out = {}
    for ten, fn in jobs:
        ttfbs, tongs, loi = [], [], None
        for _ in range(REP):
            a, b, e = fn()
            if e:
                loi = e
                break
            ttfbs.append(a)
            tongs.append(b)
        if loi:
            print(f"  {ten:50s} {loi[:100]}")
            out[ten] = {"loi": loi}
            continue
        out[ten] = {"ttfb": med(ttfbs), "tong": med(tongs)}
        print(f"  {ten:50s} TTFB {med(ttfbs):5d} ms   tổng {med(tongs):5d} ms")
    return out


# ───────────────────────── chạy ─────────────────────────

if __name__ == "__main__":
    which = sys.argv[1] if len(sys.argv) > 1 else "all"
    plan = {"stt": chay_stt, "cls": chay_cls, "gen": chay_gen, "tts": chay_tts}
    for name in (plan if which == "all" else [which]):
        print(f"\n══ {name} (REP={REP}) ══")
        t0 = time.time()
        res = plan[name]()
        (HERE / f"kq-{name}.json").write_text(json.dumps(res, ensure_ascii=False, indent=1))
        print(f"── {name} xong sau {time.time()-t0:.0f}s → bench/kq-{name}.json")
