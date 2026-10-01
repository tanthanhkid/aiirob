"""Ba hàm gọi API REST (LLM phân loại, LLM sinh nhánh, TTS). STT nghe dần nằm ở `nghe.py`.
Đổi model ở đây — chỉ ở đây.

Model bắt đầu bằng `gemini` thì gọi thẳng Google, còn lại gọi OpenAI.
Số đo từng model nằm ở `bench/KET-QUA.md`.
"""
import httpx
import keys

K = keys.load()

PHAN_LOAI_MODEL = "typesafe/jev-1.13"         # đường nóng, model QUYẾT ĐỊNH: 538 ms, 18/18 ca
CLASSIFY_MODEL = "gemini-3.1-flash-lite"      # dự phòng khi Jev lỗi: 876 ms, 15/18 ca
GEN_MODEL = "gemini-3.8-flash"                # chạy ngầm, sinh 3 nhánh: lời thoại tốt nhất, ~2,1 s
DU_PHONG_MODEL = "gemini-3.5-flash-lite"      # đường nóng khi câu hỏi ngoài dự đoán: ~1,0 s cả câu trả lời
SOAN_MODEL = "google/gemini-3.8-flash"        # NGOÀI đường nóng: admin bấm nút sinh bài, qua OpenRouter (~3,2 s)
TTS_MODEL, TTS_VOICE = "gpt-4o-mini-tts", "coral"
TTS_INSTRUCTIONS = "Giáo viên tiếng Anh thân thiện. Nói tiếng Việt tự nhiên, đọc cụm tiếng Anh rõ và chậm."

client = httpx.AsyncClient(timeout=30)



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
            headers={"x-goog-api-key": K["google"]},   # KHÔNG để khoá trong URL: URL lọt vào log và vào repr() của exception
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


async def jev_chon(state: dict, tieu_chi: dict, huong_dan: str, timeout=8.0):
    """Một quyết định `choice` của Jev → (nhãn, độ tin cậy). Hỏng thì raise, để gọi rơi về LLM.

    Jev KHÔNG sinh text (`modality: text->decisions`): gọi `/v1/chat/completions` là 400,
    phải là `POST /api/alpha/decisions` với `{model, state, questions}`. Kết quả nằm ở khoá
    **`answers`** — không phải `decisions`; đọc nhầm khoá thì mọi câu trả về None mà HTTP
    vẫn 200, trông y hệt model trả lời sai hết.

    Giá chỉ tính theo input (~$0,0000165 một lượt) nên `state` càng gọn càng rẻ.
    """
    r = await client.post(
        "https://openrouter.ai/api/alpha/decisions",
        headers={"Authorization": f"Bearer {K['openrouter']}"},
        json={"model": PHAN_LOAI_MODEL, "state": state,
              "questions": {"nhan": {"type": "choice", "criteria": tieu_chi,
                                     "instructions": huong_dan}}},
        timeout=timeout)
    r.raise_for_status()
    q = r.json().get("answers", {}).get("nhan", {})
    chon = q.get("choice")
    if not chon:
        raise RuntimeError(f"Jev không trả choice: {str(r.json())[:200]}")
    return chon, q.get("confidence")


async def llm_soan(prompt: str, max_tokens=8192) -> str:
    """Soạn giáo trình từ master prompt — qua OpenRouter, KHÔNG nằm trên đường nóng.

    Đo 21/09: `google/gemini-3.8-flash` qua OpenRouter 3,2 s cho một lệnh JSON ngắn, chậm
    hơn gọi thẳng Google ~2× — chấp nhận được vì admin bấm nút và ngồi chờ, khác hẳn lượt
    hội thoại. Hai cạm bẫy đã ghi trong CLAUDE.md, đừng đụng vào:
      · KHÔNG gửi `"reasoning"` — OpenRouter từ chối cờ đó với cả hai model Gemini 3.x.
      · `max_tokens` cấp rộng: token NGHĨ ăn chung ngân sách, cấp thiếu thì nội dung về
        RỖNG với finishReason MAX_TOKENS, trông y hệt "model hỏng".
    """
    r = await client.post(
        "https://openrouter.ai/api/v1/chat/completions",
        headers={"Authorization": f"Bearer {K['openrouter']}"},
        json={"model": SOAN_MODEL, "messages": [{"role": "user", "content": prompt}],
              "response_format": {"type": "json_object"}, "max_tokens": max_tokens},
        timeout=180)
    r.raise_for_status()
    d = r.json()
    if "choices" not in d:                       # OpenRouter trả lỗi trong body với HTTP 200
        raise RuntimeError(f"OpenRouter không trả choices: {str(d)[:300]}")
    return (d["choices"][0]["message"].get("content") or "").strip()


async def tts(text: str) -> bytes:
    """Chữ → MP3 cả câu (không stream: audio này được sinh TRƯỚC, không ai chờ nó)."""
    r = await client.post(
        "https://api.openai.com/v1/audio/speech",
        headers={"Authorization": f"Bearer {K['openai']}"},
        json={"model": TTS_MODEL, "voice": TTS_VOICE, "input": text,
              "instructions": TTS_INSTRUCTIONS, "response_format": "mp3"})
    r.raise_for_status()
    return r.content
