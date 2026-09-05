"""Bốn hàm gọi API. Đổi model ở đây — chỉ ở đây.

Model bắt đầu bằng `gemini` thì gọi thẳng Google, còn lại gọi OpenAI.
Số đo từng model nằm ở `bench/KET-QUA.md`.
"""
import httpx
import keys

K = keys.load()

STT_MODEL = "gpt-4o-mini-transcribe"          # đường nóng
CLASSIFY_MODEL = "gemini-3.1-flash-lite"      # đường nóng, trả 1 từ: 969 ms, 12/12 ca
GEN_MODEL = "gemini-3.8-flash"                # chạy ngầm, sinh 3 nhánh: lời thoại tốt nhất, ~2,1 s
TTS_MODEL, TTS_VOICE = "gpt-4o-mini-tts", "coral"
TTS_INSTRUCTIONS = "Giáo viên tiếng Anh thân thiện. Nói tiếng Việt tự nhiên, đọc cụm tiếng Anh rõ và chậm."

client = httpx.AsyncClient(timeout=30)
STT_PROMPT = "Vietnamese learner practicing English travel phrases. May answer in Vietnamese."


async def stt(wav: bytes) -> str:
    r = await client.post(
        "https://api.openai.com/v1/audio/transcriptions",
        headers={"Authorization": f"Bearer {K['openai']}"},
        files={"file": ("a.wav", wav, "audio/wav")},
        data={"model": STT_MODEL, "response_format": "json", "prompt": STT_PROMPT})
    r.raise_for_status()
    return r.json().get("text", "").strip()


async def llm(model: str, prompt: str, json_out=False, max_tokens=400) -> str:
    if model.startswith("gemini"):
        # `thinkingBudget: 0` bị 400 trên dòng 3.x; phải dùng `thinkingLevel`. 3.8-flash không
        # nhận `minimal`, thấp nhất là `low` — và token nghĩ ĂN CHUNG `maxOutputTokens`, cấp
        # thiếu thì nội dung về RỖNG (finishReason MAX_TOKENS), trông như model hỏng.
        muc = "low" if model.startswith("gemini-3.8") else "minimal"
        cfg = {"thinkingConfig": {"thinkingLevel": muc}, "maxOutputTokens": max_tokens}
        if json_out:
            cfg["responseMimeType"] = "application/json"
        r = await client.post(
            f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent",
            params={"key": K["google"]},
            json={"contents": [{"parts": [{"text": prompt}]}], "generationConfig": cfg})
        r.raise_for_status()
        parts = r.json()["candidates"][0]["content"]["parts"]
        return "".join(p.get("text", "") for p in parts).strip()
    body = {"model": model, "messages": [{"role": "user", "content": prompt}],
            "max_completion_tokens": max_tokens}
    if json_out:
        body["response_format"] = {"type": "json_object"}
    if model.startswith("gpt-5"):
        body["reasoning_effort"] = "minimal"
    r = await client.post("https://api.openai.com/v1/chat/completions",
                          headers={"Authorization": f"Bearer {K['openai']}"}, json=body)
    r.raise_for_status()
    return r.json()["choices"][0]["message"]["content"].strip()


async def tts(text: str) -> bytes:
    """Chữ → MP3 cả câu (không stream: audio này được sinh TRƯỚC, không ai chờ nó)."""
    r = await client.post(
        "https://api.openai.com/v1/audio/speech",
        headers={"Authorization": f"Bearer {K['openai']}"},
        json={"model": TTS_MODEL, "voice": TTS_VOICE, "input": text,
              "instructions": TTS_INSTRUCTIONS, "response_format": "mp3"})
    r.raise_for_status()
    return r.content
