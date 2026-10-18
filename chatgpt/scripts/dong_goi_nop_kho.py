"""Đóng gói ZIP NỘP KHO ChatGPT (khác gói dev `dong_goi_plugin.sh`).

Kho không nhận gói có tham chiếu app (`apps` / `.app.json`) — MCP khai trong `mcp.json`, nối + quét ở dashboard.
Lấy `chatgpt/plugin/` (skill, icon, interface) + `chatgpt/nop-kho/them.json` (tên gói `aiirob`, mcp.json, review
test cases, publication) → `chatgpt/dist/aiirob-nop-kho-<bản>.zip`.

Cách dùng: .venv/bin/python chatgpt/scripts/dong_goi_nop_kho.py [--video https://…]
--video = review.demo_recording_url (BẮT BUỘC khi duyệt MCP; chưa có thì gói vẫn ra, nhập ở dashboard/ upload lại).
Không đưa mật khẩu demo vào gói — nhập ở Review details trên dashboard.
"""
import argparse, json, pathlib, shutil, tempfile, zipfile

DAY = pathlib.Path(__file__).resolve().parent.parent


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--video", default="")
    a = ap.parse_args()
    them = json.loads((DAY / "nop-kho" / "them.json").read_text(encoding="utf-8"))
    pj = json.loads((DAY / "plugin" / "plugin.json").read_text(encoding="utf-8"))
    pj["name"] = them["name"]
    oa = pj["extensions"]["com.openai"]
    oa.pop("apps", None)
    oa["review"] = dict(them["review"])
    if a.video:
        oa["review"]["demo_recording_url"] = a.video
    oa["publication"] = them["publication"]
    it = oa["interface"]
    for k in ("websiteURL", "supportURL", "privacyPolicyURL", "termsOfServiceURL"):
        assert it.get(k, "").startswith("https://"), k
    assert len(it["shortDescription"]) <= 30 and len(it["displayName"]) <= 30
    assert len(oa["review"]["test_cases"]["positive"]) >= 5 and len(oa["review"]["test_cases"]["negative"]) >= 3
    with tempfile.TemporaryDirectory() as t:
        t = pathlib.Path(t)
        shutil.copytree(DAY / "plugin", t, dirs_exist_ok=True)
        (t / ".app.json").unlink(missing_ok=True)
        (t / "plugin.json").write_text(json.dumps(pj, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        (t / "mcp.json").write_text(json.dumps(them["mcp"], ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        ra = DAY / "dist" / f"aiirob-nop-kho-{pj['version']}.zip"
        ra.parent.mkdir(exist_ok=True)
        ra.unlink(missing_ok=True)
        with zipfile.ZipFile(ra, "w", zipfile.ZIP_DEFLATED) as z:
            for p in sorted(t.rglob("*")):
                if p.is_file() and p.name != ".DS_Store":
                    z.write(p, p.relative_to(t).as_posix())
        print("\n".join(zipfile.ZipFile(ra).namelist()))
        print(("" if a.video else "CHƯA có --video (demo_recording_url) — bắt buộc khi duyệt MCP.\n") + f"→ {ra}")


if __name__ == "__main__":
    main()
