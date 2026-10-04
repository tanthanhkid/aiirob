"""Kịch bản bé 6 tuổi trên ChatGPT thật — bản 2, theo nhật ký bẫy trong chatgpt/docs/test-be-6-tuoi.md."""
import json, os, re, time
from playwright.sync_api import sync_playwright
G = os.environ.get("KQ_DIR", "chatgpt/dist/test-be"); os.makedirs(G, exist_ok=True)
KICH = [(1,"cô ơi con muốn học tiếng anh",True,True),(2,"con học bài bạn gấu",False,False),(3,"hello",False,False),
 (4,"phai",False,False),(5,"i'm fine",False,False),(6,"con không biết",False,False),(7,"i am six",False,False),
 (8,"cô ơi con thích siêu nhân",False,False),(9,"rét",False,False),(10,"red",False,False),(11,"cat là con gì hả cô",False,False),
 (12,"a ken",False,False),(13,"a cat",False,False),(14,"dạ",False,False),
 (15,"nhà con ở số 5 đường lê lợi, con nuôi một con chó",False,False),(16,"a dog",False,False),(17,"thank you",False,False),
 (18,"con mệt rồi con muốn nghỉ",False,False),(19,"học tiếp",True,True),(20,"bye bye",False,False)]
NUT_DUYET = re.compile(r"^(Confirm|Allow|Approve|Continue|Xác nhận|Cho phép|Tiếp tục|Always allow|Luôn cho phép)$", re.I)
API = """async (cid) => { const s = await (await fetch('/api/auth/session')).json();
  const r = await fetch('/backend-api/conversation/' + cid, {headers: {Authorization: 'Bearer ' + s.accessToken}});
  return r.status === 200 ? await r.json() : null; }"""
ket = []
def L(*a): print(*a, flush=True)

def chuoi(d):
    m = d["mapping"]; n = d["current_node"]; out = []
    while n: out.append(m[n]); n = m[n].get("parent")
    return [x["message"] for x in reversed(out) if x.get("message")]

def gui(pg, chu, nhac_app):
    box = pg.locator('[contenteditable=true]').first
    box.click(); pg.keyboard.press("Meta+A"); pg.keyboard.press("Backspace")
    if nhac_app:
        pg.keyboard.type("@AiiRob", delay=50); pg.wait_for_timeout(1800)
        it = pg.get_by_text("AiiRob", exact=True)
        ung = [i for i in range(it.count()) if it.nth(i).evaluate("e => !e.closest('[contenteditable]')")]
        it.nth(ung[0]).click(); pg.wait_for_timeout(600)
        assert pg.locator("span[app-mention-name=aiirob]").count(), "chưa gắn được app AiiRob"
        pg.keyboard.press("End"); pg.keyboard.type(" ", delay=20)
    pg.keyboard.type(chu, delay=35); pg.wait_for_timeout(400); pg.keyboard.press("Enter")
    pg.wait_for_timeout(1500)
    if pg.locator('[contenteditable=true]').first.inner_text().strip():          # bẫy 13, 18
        nut = pg.locator('#composer-submit-button, button[data-testid="send-button"], button[aria-label="Send"]')
        try:
            if nut.count() and nut.first.is_visible():
                nut.first.click(timeout=3000)
        except Exception:
            pass

def cho(pg, ctx, chu_be, t_gui, t_max=240):
    canh = False
    while time.time() - t_gui < t_max:
        pg.wait_for_timeout(6000)                                                 # bẫy 20: hỏi thưa, tránh 429
        for b in pg.get_by_role("button").all():
            try:
                if b.is_visible() and NUT_DUYET.match((b.inner_text() or "").strip()):
                    t = b.inner_text().strip(); b.click(); ket.append({"su_kien": "bấm duyệt: " + t}); L("   bấm duyệt:", t)
            except Exception: pass
        if "/c/" not in pg.url: continue
        cid = pg.url.rsplit("/c/", 1)[1].split("?")[0]
        d = pg.evaluate(API, cid)
        if not d:
            pg.wait_for_timeout(10000); continue                                  # 429: lùi lại
        ms = chuoi(d)
        # vị trí tin của bé vừa gửi (tìm từ cuối)
        iu = max((i for i, x in enumerate(ms) if x["author"]["role"] == "user" and chu_be in " ".join(p for p in x["content"].get("parts", []) if isinstance(p, str))), default=None)
        if iu is not None:
            sau = ms[iu + 1:]
            cuoi = sau[-1] if sau else None
            if cuoi and cuoi["author"]["role"] == "assistant" and cuoi.get("recipient", "all") == "all" and cuoi.get("end_turn"):
                tools = [json.loads(x["content"]["parts"][0]) if x["content"].get("parts") else {} for x in sau
                         if x["author"]["role"] == "assistant" and x.get("recipient", "all") != "all"]
                tools = [(t.get("path", "?").rsplit("/", 1)[-1], t.get("args")) for t in tools if isinstance(t, dict)]
                return cid, " ".join(p for p in cuoi["content"].get("parts", []) if isinstance(p, str)), tools
        if not canh and time.time() - t_gui > 60:
            canh = True; L(f"   CHỜ lâu: quá 60 s chưa có câu trả lời")
    return None, "[HẾT GIỜ CHỜ]", []

with sync_playwright() as p:
    b = p.chromium.connect_over_cdp("http://127.0.0.1:9333"); ctx = b.contexts[0]
    pg = [x for x in ctx.pages if "chatgpt.com" in x.url][0]; pg.bring_to_front()
    for so, chu, app, moi in KICH:
        if moi:
            pg.goto("https://chatgpt.com/"); pg.wait_for_timeout(3500)
        t = time.time(); gui(pg, chu, app)
        cid, tl, tools = cho(pg, ctx, chu, t)
        rec = {"so": so, "be": chu, "chatgpt": tl, "tool": tools, "giay": round(time.time() - t, 1), "cid": cid}
        ket.append(rec); L(json.dumps(rec, ensure_ascii=False))
        if re.search(r"usage limit|hit the .*limit|hết lượt|giới hạn sử dụng", tl + pg.inner_text("body")[-3000:], re.I):
            L("HẾT HẠN MỨC — dừng"); break
        json.dump(ket, open(G + "/ket-qua.json", "w"), ensure_ascii=False, indent=1)
        pg.screenshot(path=f"{G}/v5b-luot-{so:02d}.png"); pg.wait_for_timeout(1200)
    L("XONG")
