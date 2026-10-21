"""P1 Codex còn mở — vùng hướng dẫn / điều hướng MCP: #159 câu «bắt đầu bằng start_lesson» đá luật ĐIỀU HƯỚNG, #124 gợi ý ôn
tập phải dẫn tới start_review, #143 check_answer thiếu node_id không được nhảy cóc qua S1–S4 / S6–S8, #168 kỳ vọng gói nộp kho."""
import json
import pathlib

import goi_y
import kho
import mcp_hoc
from test_chatgpt import GT5, _CAU, chay, khach, lay_token, ma_cua, tool, ung_dung  # noqa: F401  (fixture)
from test_goi_y import _den_han, _hv, _luot, _who


def test_huong_dan_khong_con_bao_start_lesson_truoc_dieu_huong():
    """#159: HUONG_DAN từng mở bằng «Bắt đầu bằng start_lesson…» vô điều kiện, CACH_DAY mục 7 «nói tên khoá thì start_lesson»."""
    for chu in (mcp_hoc.HUONG_DAN, mcp_hoc.CACH_DAY, goi_y.CHON_KHOA):
        assert "Bắt đầu bằng start_lesson" not in chu
        assert "nói tên khoá thì start_lesson" not in chu
    assert "theo ĐIỀU HƯỚNG (open_course)" in mcp_hoc.HUONG_DAN
    assert "open_course(lesson=<tên hoặc mã>)" in mcp_hoc.CACH_DAY


def test_goi_y_on_tap_dan_toi_start_review(ung_dung):
    """#124: việc «ôn câu đến hạn» mà bảo gọi start_lesson thì mở câu MỚI, không mở phần ôn."""
    hv = _hv("Hà")
    kho.ghi_loat(hv, "EN-T", 2, [_luot("n01", "dung"), _luot("n02", "dung")], 2, True)
    assert _den_han(hv, "EN-T") >= 1

    async def f():
        async with khach(ung_dung) as c:
            sc = await _who(c, hv)
            assert sc["goi_y"][0]["viec"] == "on_tap"
            assert "start_review (không hỏi lại), lesson=EN-T" in sc["tiep_theo"]
            assert "start_lesson (không hỏi lại)" not in sc["tiep_theo"]
    chay(f())


def test_check_answer_thieu_node_id_di_dung_thu_tu_buoi(ung_dung):
    """#143: sau một lần chấm đúng, check_answer thiếu node_id chấm NÚT KẾ của buổi (kể cả nút không phải câu mới), không nhảy
    sang câu mới kế tiếp. Chưa chấm đúng lần nào thì như cũ (câu mới đầu tiên chưa qua)."""
    kho.ghi_sp({"ma": "EN-5", "ten": "Năm câu", "giaotrinh": GT5})
    kho.xuat_ban("EN-5")

    async def f():
        async with khach(ung_dung) as c:
            tok = (await lay_token(c, ma_cua("Bé Mai")))[0]["access_token"]
            s = (await tool(c, tok, "start_lesson", {"lesson": "EN-5"}))["structuredContent"]
            nut = s["nut"]
            assert nut[0]["id"] == "chao" and nut[0]["vai"] == "chao"
            r = (await tool(c, tok, "check_answer", {"lesson": "EN-5", "node_id": "chao", "learner_said": nut[0]["muc_tieu"]}))
            assert r["structuredContent"]["ket_qua"] == "dung"
            k = (await tool(c, tok, "check_answer", {"lesson": "EN-5", "learner_said": nut[1]["muc_tieu"]}))["structuredContent"]
            assert k["node_id"] == nut[1]["id"] and k["ket_qua"] == "dung", (k, [x["id"] for x in nut])
            # đi tiếp theo đúng thứ tự buổi tới hết các câu mới, rồi sang S6 (bản sao «~mo»)
            for x in nut[2:]:
                k = (await tool(c, tok, "check_answer", {"lesson": "EN-5", "learner_said": x["muc_tieu"]}))["structuredContent"]
                assert k["node_id"] == x["id"], (k["node_id"], x["id"])
                if x["id"].endswith("~mo"):
                    break
    chay(f())


def test_ky_vong_nop_kho_khop_du_lieu_tool_tra():
    """#168: open_course chỉ trả «ngày N/M», không trả số câu — kỳ vọng cho người duyệt không được đòi «after 3 sentences»."""
    t = (pathlib.Path(__file__).parent / "chatgpt" / "nop-kho" / "them.json").read_text(encoding="utf-8")
    json.loads(t)
    assert "after 3 sentences" not in t and "next sentence 4" not in t
    assert "day N of M" in t
