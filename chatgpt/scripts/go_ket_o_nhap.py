"""Bẫy 13 (chay_be_6_tuoi.py): chữ có dấu cuối câu nằm im trong ô nhập — đứng yên ≈8 s thì bấm nút gửi."""
import subprocess, time
from playwright.sync_api import sync_playwright
with sync_playwright() as p:
    b=p.chromium.connect_over_cdp("http://127.0.0.1:9333"); pg=[x for x in b.contexts[0].pages if "chatgpt" in x.url][0]
    cu, lan = "", 0
    while subprocess.run(["pgrep", "-f", "chay_be_6_tuoi.py"], capture_output=True).returncode == 0:
        time.sleep(4)
        try: t = pg.locator('[contenteditable=true]').first.inner_text().strip()
        except Exception: continue
        lan = lan + 1 if t and t == cu else 0; cu = t
        if lan >= 2:
            pg.locator('#composer-submit-button, button[data-testid="send-button"]').first.click()
            print(time.strftime("%H:%M:%S"), "gỡ kẹt: bấm gửi «%s»" % t, flush=True); lan = 0; cu = ""
