import json, os, sys
from playwright.sync_api import sync_playwright
G = os.environ.get("KQ_DIR", "chatgpt/dist/test-be"); os.makedirs(G, exist_ok=True)
JS = """async (cid) => {
  const s = await (await fetch('/api/auth/session')).json();
  const r = await fetch('/backend-api/conversation/' + cid, {headers: {Authorization: 'Bearer ' + s.accessToken}});
  return {status: r.status, body: await r.text()};
}"""
with sync_playwright() as p:
    b=p.chromium.connect_over_cdp("http://127.0.0.1:9333"); pg=[x for x in b.contexts[0].pages if "chatgpt" in x.url][0]
    cid = sys.argv[1] if len(sys.argv) > 1 else pg.url.rsplit("/c/", 1)[1].split("?")[0]
    r = pg.evaluate(JS, cid); print("HTTP", r["status"], "cid", cid)
    open(f"{G}/hoi-thoai-{cid[:8]}.json", "w").write(r["body"])
