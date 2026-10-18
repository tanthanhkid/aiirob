"""Nộp kho ứng dụng ChatGPT (18/10/2026) — kiểm các điểm của app-submission-guidelines mà mã quyết được.

- Mọi tool khai readOnlyHint / destructiveHint / openWorldHint là true/false rõ ràng; tool có lưu gì thì KHÔNG khai chỉ đọc;
  tool ghi đè nội dung khai destructiveHint=true.
- Mô tả tool không lái model gọi AiiRob ở mọi cuộc trò chuyện.
- Thương mại: trong ChatGPT không link trang thanh toán, không giá; hết hạn chỉ trỏ trang THÔNG TIN /goi.
- Widget khai CSP + miền riêng; quyền riêng tư đủ các mục; metadata plugin không nhắc giá/dùng thử/khuyến mãi.
KHÔNG gọi mạng."""
import json
import pathlib
import re

import mcp_hoc
from test_chatgpt import chay, goi, khach, lay_token, ma_cua, ung_dung  # noqa: F401  (fixture ung_dung)

GOC = pathlib.Path(__file__).parent

# Tool có ghi trạng thái phụ (khoá đang chọn, ngôn ngữ, trang học, con trỏ phiên) — từng khai nhầm là chỉ đọc.
GHI_PHU = {"start_lesson", "get_step", "render_page", "check_answer"}
# Ghi đè / bỏ dữ liệu đang có.
PHA = {"placement_start", "update_course_info", "save_course", "save_node", "save_translation", "approve_language",
       "start_preview", "publish_course"}


def _ds_tool(ung_dung):
    out = {}

    async def f():
        ma = ma_cua("An")
        async with khach(ung_dung) as c:
            tok = (await lay_token(c, ma))[0]["access_token"]
            out.update({t["name"]: t for t in (await goi(c, tok, "tools/list")).json()["result"]["tools"]})
            out["_res"] = [(await goi(c, tok, "resources/read", {"uri": u})).json()["result"]["contents"][0]
                           for u in (mcp_hoc.WIDGET_URI, mcp_hoc.TIEN_DO_URI, mcp_hoc.CHON_URI)]
    chay(f())
    return out


def test_chu_thich_ro_rang_va_dung_nghia(ung_dung):
    ds = _ds_tool(ung_dung)
    res = ds.pop("_res")
    assert len(ds) >= 30
    for ten, t in ds.items():
        a = t.get("annotations") or {}
        for k in ("readOnlyHint", "destructiveHint", "openWorldHint"):
            assert isinstance(a.get(k), bool), (ten, k)
        assert a["openWorldHint"] is False, ten                  # chỉ tài khoản/khoá riêng, không web mở
        if a["readOnlyHint"]:
            assert a["destructiveHint"] is False, ten
        assert re.fullmatch(r"[a-z]+(_[a-z]+)+", ten), ten         # động từ_tân ngữ, dễ đọc
        assert (t.get("description") or "").strip(), ten
    for ten in GHI_PHU:
        assert ds[ten]["annotations"]["readOnlyHint"] is False, ten
    for ten in PHA:
        assert ds[ten]["annotations"]["destructiveHint"] is True, ten
    for nd in res:
        ui = nd["_meta"]["ui"]
        assert ui["csp"] == {"connectDomains": [], "resourceDomains": [], "frameDomains": []}
        assert ui["domain"].startswith("https://") and nd["_meta"]["openai/widgetDomain"] == ui["domain"]
        assert "<iframe" not in nd["text"]


def test_mo_ta_khong_lai_model(ung_dung):
    ds = _ds_tool(ung_dung)
    ds.pop("_res")
    cam = re.compile(r"EVERY conversation|any opening line|always use aiirob|instead of other|better than", re.I)
    for ten, t in ds.items():
        assert not cam.search(t["description"]), ten
    for p in (GOC / "chatgpt/plugin/skills").glob("*/SKILL.md"):
        dau = p.read_text().split("---")[1]
        assert not re.search(r'"hi", "hello"|mọi cuộc trò chuyện', dau), p


def test_thuong_mai_chi_trang_thong_tin(ung_dung):
    from starlette.testclient import TestClient
    for p in ("mcp_hoc.py", "mcp_soan.py", "goi_y.py", "widget/hoc.html", "widget/tien_do.html", "widget/chon_con.html"):
        s = (GOC / p).read_text()
        assert "/thanh-toan" not in s and "VietQR" not in s, p
    sk = (GOC / "chatgpt/plugin/skills/hoc-theo-khoa/SKILL.md").read_text()
    assert "/goi" in sk and "KHÔNG nói giá" in sk
    with TestClient(ung_dung) as c:
        h = c.get("/goi").text
    assert "Gói học AiiRob" in h and "/thanh-toan" not in h and not re.search(r"\d[\d.]*\s*(đ|₫|VNĐ|vnd)\b", h)
    pj = json.loads((GOC / "chatgpt/plugin/plugin.json").read_text())
    chu = json.dumps(pj, ensure_ascii=False).lower()
    for tu in (r"\bgiá\b", "dùng thử", "khuyến mãi", "giảm giá", "miễn phí", "free trial", "discount", "price"):
        assert not re.search(tu, chu), tu
    assert pj["extensions"]["com.openai"]["interface"]["brandColor"] == "#2369B7"


def test_quyen_rieng_tu_du_muc(ung_dung):
    from starlette.testclient import TestClient
    with TestClient(ung_dung) as c:
        h = c.get("/quyen-rieng-tu").text
    for muc in ("Dữ liệu chúng tôi thu", "Chúng tôi không thu", "Dùng để làm gì", "Bên nhận và nơi lưu", "Thời hạn lưu",
                "Quyền của bạn", "Liên hệ", "Summary in English", "0707 678 469"):
        assert muc in h, muc


def test_thach_thuc_mien_va_goi_nop_kho(ung_dung, monkeypatch, tmp_path):
    from starlette.testclient import TestClient
    with TestClient(ung_dung) as c:
        assert c.get("/.well-known/openai-apps-challenge").status_code == 404
        monkeypatch.setenv("OPENAI_APPS_CHALLENGE", "tok-123")
        r = c.get("/.well-known/openai-apps-challenge")
        assert r.status_code == 200 and r.text == "tok-123" and r.headers["content-type"].startswith("text/plain")
    import subprocess, sys, zipfile
    subprocess.run([sys.executable, str(GOC / "chatgpt/scripts/dong_goi_nop_kho.py"), "--video", "https://example.com/v"],
                   check=True, capture_output=True)
    pj = json.loads((GOC / "chatgpt/plugin/plugin.json").read_text())
    z = zipfile.ZipFile(GOC / f"chatgpt/dist/aiirob-nop-kho-{pj['version']}.zip")
    ten = set(z.namelist())
    assert ".app.json" not in ten and "mcp.json" in ten and "plugin.json" in ten
    d = json.loads(z.read("plugin.json"))
    assert d["name"] == "aiirob" and "apps" not in d["extensions"]["com.openai"]
    assert d["extensions"]["com.openai"]["review"]["demo_recording_url"] == "https://example.com/v"
    m = json.loads(z.read("mcp.json"))
    assert m["mcpServers"]["aiirob"]["url"] == "https://aiirob.aiilab.vn/mcp"
    assert "mat_khau" not in z.read("plugin.json").decode() and "demo.openai" not in z.read("plugin.json").decode()
