"""Gợi ý việc nên làm cho `who_am_i` (#123): người dùng chỉ chào thì AiiRob đề xuất NGAY một việc cụ thể.

Tính từ dữ liệu thật (tiến độ, ôn đến hạn, khoá nháp), không có LLM, không ghi gì. Trả về danh sách
đã xếp ưu tiên (số 1 là việc nên làm trước) kèm `loi_mo` — câu chào + đề xuất số 1 dạng có/không,
đúng xưng hô của sản phẩm liên quan nhất (bé: cô/con)."""
from pydantic import BaseModel, ConfigDict, Field

import ca_tinh
import kho
import mcp_hoc
import tham_dinh

TOI_DA = 3
CHON_KHOA = (" Học viên hỏi có khoá/bài nào, hoặc muốn chọn/đổi khoá: gọi list_lessons rồi đọc ĐỦ tên mọi khoá "
             "(không bịa, không bớt); họ nói tên khoá thì open_course(lesson=<tên hoặc mã>) rồi đưa lựa chọn.")


class GoiY(BaseModel):
    model_config = ConfigDict(extra="forbid")
    viec: str = Field(description="Machine field: hoc_tiep | on_tap | bat_dau | hoc_lai | xem_tien_do (learner); "
                                  "soan_khoa | tham_dinh | xuat_ban | hoc_thu (teacher).")
    lesson: str | None = Field(default=None, description="Course code to pass as `lesson` / `course`, when the action is about one course.")
    nhan: str = Field(description="Short Vietnamese label for the action.")


class WhoAmI(BaseModel):
    vai: str = Field(description="phu_huynh = parent account (only the children learn, each child is a profile; ten = child now learning), giao_vien = teacher.")
    ten: str
    quyen: list[str] | None = Field(default=None, description="Teacher permissions (teachers only).")
    tiep_theo: str = Field(description="Instruction for the assistant on what to do next.")
    goi_y: list[GoiY] = Field(description="1-3 concrete next actions, best first. Kids get exactly one; empty only when there is nothing to do yet.")
    loi_mo: str = Field(description="Ready-to-say greeting that proposes goi_y[0] as a yes/no question, in the right form of address.")


def _cau_hoi(xh: dict, noi: str) -> str:
    """«<Cô với con | Bạn> <việc> nhé?» — xưng hô riêng của sản phẩm thì cả hai cùng làm."""
    if xh != ca_tinh.XUNG_HO_MAC_DINH:
        return f"{ca_tinh.hoa(xh['bot'])} với {xh['hoc_vien']} {noi} nhé?"
    return f"{ca_tinh.hoa(xh['hoc_vien'])} {noi} nhé?"


def cho_hoc_vien(hv: str, ten: str, gv: dict | None = None) -> tuple[list[dict], str, str]:
    """→ (goi_y, loi_mo, tiep_theo) cho học viên `hv` (`gv`: giáo viên đang học thử)."""
    ds = mcp_hoc.ds_bai(hv, gv)
    if not ds:
        return [], (f"Chào {ten}! Mình chưa thấy bài nào được giao. Nhờ thầy cô giao bài rồi mình học nhé!"), \
            "Chưa được cấp bài nào: báo học viên nhờ thầy cô/quản trị cấp quyền; đừng gọi start_lesson."
    dang = [d for d in ds if d["da_hoc"] and not d["xong"]]
    chua = [d for d in ds if not d["da_hoc"]]
    xong = [d for d in ds if d["xong"]]
    den_han = [(d, len(kho.den_han_on(hv, d["ma"]))) for d in ds if d["da_hoc"]]
    den_han = [(d, n) for d, n in den_han if n]
    ung: list[tuple[dict, dict, str]] = []            # (gợi ý, bài, câu hỏi — điền xưng hô sau)
    if dang:
        d = dang[0]
        ung.append(({"viec": "hoc_tiep", "lesson": d["ma"],
                     "nhan": f"Học tiếp {d['ten']} — phần {min(d['nut_i'] + 1, d['so_nut'])}/{d['so_nut']}"}, d,
                    f"học tiếp «{d['ten']}» (phần {min(d['nut_i'] + 1, d['so_nut'])}/{d['so_nut']})"))
    if den_han:
        d, n = den_han[0]
        ung.append(({"viec": "on_tap", "lesson": d["ma"], "nhan": f"Ôn {n} câu đến hạn ở {d['ten']}"}, d,
                    f"ôn {n} câu đã đến hạn ôn ở «{d['ten']}»"))
    for d in chua[:2]:
        ung.append(({"viec": "bat_dau", "lesson": d["ma"], "nhan": f"Bắt đầu {d['ten']}"}, d,
                    f"bắt đầu học «{d['ten']}»"))
    if not dang and not chua and xong:
        d = xong[0]
        ung.append(({"viec": "hoc_lai", "lesson": d["ma"], "nhan": f"Học lại {d['ten']}"}, d,
                    f"học lại «{d['ten']}»"))
    if any(d["da_hoc"] for d in ds):
        ung.append(({"viec": "xem_tien_do", "lesson": None, "nhan": "Xem tiến độ học"}, ds[0], "xem tiến độ học"))
    # Bài liên quan nhất = bài của đề xuất số 1: xưng hô và độ tuổi theo đó
    sp = kho.doc_sp(ung[0][1]["ma"])
    ca = ca_tinh.ca_tinh_tu_sp(sp)
    if ca["tre_em"]:
        ung = ung[:1]                                   # bé: MỘT việc, vào thẳng, không bắt chọn
    ung = ung[:TOI_DA]
    loi_mo = f"Chào {ten}! " + _cau_hoi(ca["xung_ho"], ung[0][2])
    # Codex P1 #124: mỗi việc một tool ĐÚNG — «ôn câu đến hạn» là start_review (start_lesson không mode mở câu mới, không mở phần ôn).
    tool = TOOL_VIEC.get(ung[0][0]["viec"], "start_lesson")
    tiep = ("Chào ngắn rồi hỏi NGAY loi_mo (có/không); người dùng đồng ý thì làm luôn: "
            + (f"{tool} (không hỏi lại)" if tool != "show_progress" else "show_progress")
            + (f", lesson={ung[0][0]['lesson']}" if ung[0][0]["lesson"] else "") + ".")
    if ca["tre_em"]:
        tiep = ("Chào ngắn rồi vào thẳng bài (" + ("start_review — ôn câu đến hạn, không phải start_lesson" if tool == "start_review"
                                                   else "start_lesson") + "), không bắt người học chọn trong danh sách.")
    tiep += CHON_KHOA
    return [g for g, _, _ in ung], loi_mo, tiep


TOOL_VIEC = {"on_tap": "start_review", "xem_tien_do": "show_progress"}     # còn lại (hoc_tiep, bat_dau, hoc_lai): start_lesson


def cho_giao_vien(gv: dict) -> tuple[list[dict], str, str]:
    """→ (goi_y, loi_mo, tiep_theo) cho giáo viên: khoá nháp đang dở > thẩm định > xuất bản > học thử > soạn mới."""
    sua = []
    for d in kho.ds_san_pham():
        sp = kho.doc_sp(d["ma"]) if d.get("trang_thai") != "hong" else None
        if sp and kho.gv_sua_duoc(gv, sp):
            sua.append(sp)
    sua.sort(key=lambda s: (s.get("sua_boi") or {}).get("luc", ""), reverse=True)
    sua_da = [s for s in sua if s.get("trang_thai", kho.NHAP) == kho.NHAP]
    ung: list[tuple[dict, str]] = []

    def them(viec, ma, nhan, cau):
        ung.append(({"viec": viec, "lesson": ma, "nhan": nhan}, cau))

    trong = [s for s in sua_da if not (s.get("giaotrinh") or {}).get("nut")]
    co_nut = [s for s in sua_da if (s.get("giaotrinh") or {}).get("nut")]
    td = {s["ma"]: tham_dinh.trang_thai(s) for s in co_nut}
    sua_lai = [s for s in co_nut if "cần sửa" in td[s["ma"]]["ly_do"] or "kiểm tự động" in td[s["ma"]]["ly_do"]]
    cho_td = [s for s in co_nut if s not in sua_lai and not td[s["ma"]]["dat"]]
    san_xb = [s for s in co_nut if td[s["ma"]]["dat"]]
    dau = (sua_lai + trong)[:1]
    for s in dau:
        ten = s.get("ten") or s["ma"]
        if s in trong:
            them("soan_khoa", s["ma"], f"Soạn kịch bản cho khoá «{ten}»", f"soạn kịch bản cho khoá nháp «{ten}»")
        else:
            them("soan_khoa", s["ma"], f"Sửa khoá «{ten}» ({td[s['ma']]['ly_do']})", f"sửa tiếp khoá nháp «{ten}»")
    if cho_td:
        ten = cho_td[0].get("ten") or cho_td[0]["ma"]
        them("tham_dinh", cho_td[0]["ma"], f"Thẩm định khoá «{ten}» (chưa thẩm định)", f"thẩm định khoá «{ten}»")
    if san_xb:
        ten = san_xb[0].get("ten") or san_xb[0]["ma"]
        them("xuat_ban", san_xb[0]["ma"], f"Xuất bản khoá «{ten}» (đã thẩm định đạt)", f"xuất bản khoá «{ten}»")
    if sua_da and any((s.get("giaotrinh") or {}).get("nut") for s in sua_da) and len(ung) < TOI_DA:
        s = next(s for s in sua_da if (s.get("giaotrinh") or {}).get("nut"))
        ten = s.get("ten") or s["ma"]
        them("hoc_thu", s["ma"], f"Học thử khoá «{ten}»", f"học thử khoá «{ten}»")
    if kho.gv_co_quyen(gv, "soan") and len(ung) < TOI_DA:
        them("soan_khoa", None, "Soạn một khoá mới", "soạn một khoá mới")
    if not ung:                                        # không có quyền soạn / sửa: chỉ còn học thử khoá đã xuất bản
        d = next((d for d in kho.ds_san_pham(chi_xuat_ban=True) if d.get("so_nut")), None)
        if d:
            ten = d.get("ten") or d["ma"]
            them("hoc_thu", d["ma"], f"Học thử khoá «{ten}»", f"học thử khoá «{ten}»")
    ung = ung[:TOI_DA]
    ten = gv["ten"]
    if not ung:
        return [], f"Chào {ten}! Tài khoản chưa có quyền soạn và chưa có khoá nào để học thử. Nhờ quản trị cấp quyền nhé.", \
            "Giáo viên chưa có quyền soạn: nói rõ, đừng gọi tool soạn."
    return [g for g, _ in ung], f"Chào {ten}! Mình {ung[0][1]} nhé?", \
        "Chào ngắn rồi hỏi NGAY loi_mo (có/không), kèm tối đa 2 lựa chọn khác trong goi_y; đồng ý thì làm luôn. " \
        "Hỏi có khoá nào của mình: list_courses; hỏi khoá để học thử: list_lessons rồi đọc ĐỦ tên (không bịa, không bớt), " \
        "nói tên khoá thì open_course(lesson=<tên hoặc mã>) rồi theo lua_chon."
