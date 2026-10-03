"""Bản ghi hội thoại ChatGPT (mapping) → dòng thời gian: bé / tool gọi / tool trả / ChatGPT."""
import json, sys
d = json.load(open(sys.argv[1])); m = d["mapping"]
node = d["current_node"]; chain = []
while node: chain.append(m[node]); node = m[node].get("parent")
for n in reversed(chain):
    msg = n.get("message")
    if not msg: continue
    role = msg["author"]["role"]; ten = msg["author"].get("name") or ""
    c = msg.get("content", {}); parts = c.get("parts") or []
    chu = " ".join(p if isinstance(p, str) else json.dumps(p, ensure_ascii=False)[:300] for p in parts).strip()
    if not chu and c.get("text"): chu = c["text"]
    meta = msg.get("metadata", {})
    if role == "user": print(f"\n👧 BÉ: {chu}")
    elif role == "assistant" and msg.get("recipient", "all") != "all":
        print(f"   🔧 gọi {msg['recipient']}: {chu[:200]}")
    elif role == "tool": print(f"   ↩ {ten}: {chu[:220]}")
    elif role == "assistant" and chu: print(f"🤖 GPT: {chu}")
