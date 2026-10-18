"""Cổng MCP SOẠN BÀI cho giáo viên (#40) — `/mcp-soan`, dùng từ ChatGPT hoặc Claude Code.

Vì sao có: soạn khoá bằng LLM trên máy chủ tốn token của AiiLab cho mỗi lần admin bấm
nút (đã gỡ hẳn, #153). Giáo viên đã trả tiền ChatGPT (hoặc Claude) rồi; để LLM CỦA HỌ soạn, server chỉ làm ba việc
không LLM nào tự làm đáng tin được:

  · CỔNG: mọi lần ghi đi qua cùng cổng với /admin (`kien_thuc.kiem`, `soan.kiem`). LLM soạn sai thì
    nhận về danh sách lỗi để tự sửa — không bao giờ lưu được kịch bản hỏng.
  · QUYỀN: giáo viên chỉ sửa được khoá mình tạo (`kho.gv_sua_duoc`), các quyền khác theo
    `kho.QUYEN_GV`. Danh tính lấy từ token, không bao giờ từ tham số.
  · THẨM ĐỊNH + XUẤT BẢN: không xuất bản được khi chưa có lần thẩm định "đạt" đúng phiên bản
    nội dung hiện tại (`tham_dinh.py`). Không có quyền `xuat_ban` thì chỉ gửi vào hàng chờ admin.

Cộng thêm toàn bộ tool học viên của `mcp_hoc` (chế độ HỌC THỬ): giáo viên học khoá nháp của mình
trên học viên thử của chính họ, cùng widget, cùng cổng kiểm trang với học viên thật.

/admin web từ đây chỉ để XEM và CHỈNH TAY; nút sinh/dịch bằng LLM tắt (bật lại: `ADMIN_DUNG_LLM=1`).
"""
import contextvars
import copy
import re
from typing import Annotated, Any, Literal

from mcp.server.mcpserver import MCPServer
from mcp_types import CallToolResult, TextContent, ToolAnnotations
from pydantic import Field

import ca_tinh
import goi_y
import kho
import kien_thuc
import mcp_hoc
import oauth
import phuong_phap
import tham_dinh

GV: contextvars.ContextVar[dict] = contextvars.ContextVar("gv")

OAUTH = [{"type": "oauth2", "scopes": [oauth.PHAM_VI_SOAN]}]
DOC = ToolAnnotations(read_only_hint=True, destructive_hint=False, open_world_hint=False)
GHI = ToolAnnotations(read_only_hint=False, destructive_hint=False, idempotent_hint=False, open_world_hint=False)
# Ghi ĐÈ nội dung đang có (sửa thông tin/kịch bản/nút/bản dịch, rút duyệt ngôn ngữ, học thử reset, xuất bản thay bản học viên
# đang nhận) ⇒ destructiveHint=true theo luật kho ChatGPT («overwriting … being reversible alone doesn't justify false»).
GHI_DE = ToolAnnotations(read_only_hint=False, destructive_hint=True, idempotent_hint=False, open_world_hint=False)
META = {"securitySchemes": OAUTH}

HUONG_DAN = """AiiRob — MỘT app cho cả phụ huynh (các con học) và giáo viên; vai do tài khoản đăng nhập quyết. Đầu buổi dùng AiiRob gọi choose_learner (thẻ cho con bấm tên; giáo viên thì nó báo gọi who_am_i), rồi who_am_i. Tin nhắn đầu chỉ là lời chào hoặc mơ hồ («chào», «hi», «cô ơi», «alo»): gọi who_am_i, chào ngắn rồi HỎI NGAY loi_mo (goi_y[0], câu có/không; được nêu thêm tối đa 2 việc khác trong goi_y; goi_y chỉ có MỘT việc thì vào thẳng bài). Người dùng đồng ý («ừ», «ok», «dạ», «học đi») thì làm luôn, đừng hỏi lại.
· PHỤ HUYNH / CON HỌC: """ + mcp_hoc.HUONG_DAN + """ Tool soạn bài (get_authoring_guide, create_course, save_course…) không dành cho người học — đừng gọi.
· GIÁO VIÊN: soạn khoá theo quy trình dưới đây; các tool học (start_lesson, get_step, render_page…) chạy ở chế độ HỌC THỬ trên học viên thử của giáo viên. Giáo viên hỏi có khoá nào của mình: list_courses; muốn học thử / chọn khoá để học thử: list_lessons rồi đọc ĐỦ tên mọi khoá (không tự bịa, không bỏ bớt), họ nói tên khoá thì start_lesson(lesson=<tên hoặc mã>). Bài luyện nói chia BUỔI (S1..S8): học thử cũng đi đúng thứ tự các nút của buổi, hết S8 là hết buổi.

Cổng soạn bài AiiRob cho giáo viên. Bạn (ChatGPT hoặc agent) soạn khoá học bằng chính mô hình của bạn; server kiểm, lưu, phân quyền và xuất bản.
Quy trình:
1. get_authoring_guide — đọc schema, phương pháp, bộ tiêu chí thẩm định và quyền của giáo viên. Đọc MỘT lần mỗi cuộc trò chuyện.
2. list_courses / get_course để xem khoá có sẵn; create_course để tạo khoá mới (nháp) từ master prompt + tài liệu nguồn giáo viên đưa.
3. Soạn kịch bản theo schema rồi save_course (cả kịch bản) hoặc save_node (một nút). Server trả lỗi thì sửa đúng các lỗi đó rồi lưu lại. Mọi số liệu lấy từ tài liệu nguồn.
4. Dịch: get_translation_todo → save_translation. Ngôn ngữ chỉ tới học viên khi được duyệt (approve_language, cần quyền duyet_dich).
5. Học thử: start_preview, rồi dạy chính giáo viên như học viên bằng start_lesson / get_step / render_page.
6. Thẩm định: review_course (tốt nhất trong cuộc trò chuyện MỚI), chấm theo từng tiêu chí, nộp bằng submit_review.
7. publish_course: cần thẩm định đạt đúng phiên bản hiện tại. Không có quyền xuat_ban thì khoá vào hàng chờ admin duyệt.
Không bao giờ in mã giáo viên hay khoá API ra cuộc trò chuyện."""


def _chu(s: str) -> list[TextContent]:
    return [TextContent(type="text", text=s)]


def _loi(s: str, dang_nhap_lai=False) -> CallToolResult:
    r = CallToolResult(content=_chu(s), is_error=True)
    if dang_nhap_lai:
        r.meta = {"mcp/www_authenticate": [oauth.thach_thuc("insufficient_scope", "Sign in again", soan=True)]}
    return r


def _ok(chu: str, du_lieu: dict | None = None) -> CallToolResult:
    return CallToolResult(content=_chu(chu), structured_content=du_lieu)


def _gv():
    """→ (giáo viên, None) hoặc (None, lỗi). Đọc lại bản ghi mỗi lần: quyền đổi ở /admin có tác dụng ngay."""
    t = GV.get(None)
    if not t:
        if (mcp_hoc.NGUOI.get(None) or {}).get("hv"):
            # #42: một plugin cho cả hai vai — học viên thấy tool soạn bài nhưng không dùng được.
            # KHÔNG đòi đăng nhập lại: học viên đăng nhập lại vẫn là học viên.
            return None, _loi("Đây là tool của giáo viên; tài khoản này là học viên. Tiếp tục học bằng start_lesson.")
        return None, _loi("Chưa đăng nhập.", dang_nhap_lai=True)
    gv = kho.doc_gv_id(t["gv"])
    if not gv or gv.get("trang_thai") != "hoat_dong" or not oauth.con_hieu_luc(t):
        return None, _loi("Tài khoản giáo viên không còn dùng được. Đăng nhập lại.", dang_nhap_lai=True)
    return gv, None


def _sp_sua(gv: dict, ma: str, cho_goi: bool = True):
    """→ (sản phẩm, None) nếu giáo viên sửa được khoá này, hoặc (None, lỗi). `cho_goi=False`: tool soạn kịch bản
    (save_course, save_node, review_course, submit_review) không chạy trên gói giáo trình nguyên văn."""
    sp = kho.doc_sp(ma or "")
    if not sp:
        return None, _loi(f"Không có khoá «{ma}». Gọi list_courses.")
    if not kho.gv_sua_duoc(gv, sp):
        return None, _loi(f"Bạn không sửa được khoá «{ma}» (chỉ sửa khoá mình tạo, trừ khi có quyền sua_tat_ca).")
    if not cho_goi and sp.get("kieu") == "goi_prompt":
        return None, _loi(f"«{ma}» là GÓI GIÁO TRÌNH soạn sẵn (giữ nguyên văn file của tác giả): không sửa/thẩm định kịch bản "
                          "bằng tool. Muốn đổi nội dung thì sửa file rồi nạp lại ở trang /giao-vien (mục «Nạp gói giáo trình»).")
    return sp, None


def _nguoi(gv: dict) -> dict:
    t = GV.get(None) or {}
    return {"loai": "giao_vien", "id": gv["id"], "ten": gv["ten"], "kenh": t.get("kenh", "oauth")}


def _rev(sp: dict) -> int:
    return int(sp.get("rev") or 0)


def _tom_sp(sp: dict, gv: dict) -> dict:
    if sp.get("kieu") == "goi_prompt":
        td = {"dat": True, "ly_do": "gói giáo trình nguyên văn — không thẩm định kịch bản"}
    else:
        td = tham_dinh.trang_thai(sp) if (sp.get("giaotrinh") or {}).get("nut") else {"dat": False, "ly_do": "chưa có kịch bản"}
    gt = sp.get("giaotrinh") or {}
    nguon = kien_thuc.nguon_cua(sp)
    return {"ma": sp["ma"], "ten": sp.get("ten"), "kieu": "kien_thuc" if kien_thuc.la_kien_thuc(sp) else "luyen_noi",
            "linh_vuc": sp.get("linh_vuc"), "trang_thai": sp.get("trang_thai", kho.NHAP), "ban": sp.get("ban") or 0,
            "rev": _rev(sp), "so_nut": len(gt.get("nut", [])), "tac_gia": sp.get("tac_gia_ten"),
            "sua_duoc": kho.gv_sua_duoc(gv, sp), "ngon_ngu_nguon": nguon,
            "ngon_ngu_da_duyet": kien_thuc.ho_tro_cua(sp),
            "ban_dich": {l: (v or {}).get("trang_thai") for l, v in (sp.get("ban_dich") or {}).items()},
            "tham_dinh": {"dat": td["dat"], "ly_do": td["ly_do"]}}


# ---------------------------------------------------------------- giữ bản dịch khi lưu lại

def _la_da_ngu(x, nguon) -> bool:
    return tham_dinh._la_chu_da_ngu(x, nguon)


def giu_ban_dich(moi, cu, nguon: str):
    """LLM lưu lại kịch bản thường chỉ gửi chữ ngôn ngữ nguồn — tức xoá sạch bản dịch đã có. Chỗ
    nào chữ nguồn KHÔNG ĐỔI thì giữ lại bản dịch cũ; chỗ nào đổi thì bản dịch cũ không còn đúng,
    bỏ. Danh sách đối tượng có `id` (nút, K, C, lựa chọn) ghép theo id, thuật ngữ ghép theo `goc`."""
    if isinstance(moi, str) and _la_da_ngu(cu, nguon):
        return copy.deepcopy(cu) if cu.get(nguon) == moi else moi
    if isinstance(moi, list) and isinstance(cu, list):
        if all(isinstance(x, dict) and "id" in x for x in moi):
            theo_id = {x.get("id"): x for x in cu if isinstance(x, dict)}
            return [giu_ban_dich(x, theo_id.get(x["id"]), nguon) for x in moi]
        if all(isinstance(x, dict) and "goc" in x for x in moi):
            theo_goc = {x.get("goc"): x for x in cu if isinstance(x, dict)}
            out = []
            for x in moi:
                c = theo_goc.get(x["goc"]) or {}
                out.append({**x, "dich": {**(c.get("dich") or {}), **(x.get("dich") or {})}})
            return out
        if all(isinstance(x, str) for x in moi):
            return moi
        return [giu_ban_dich(x, cu[i] if i < len(cu) else None, nguon) for i, x in enumerate(moi)]
    if isinstance(moi, dict) and not _la_da_ngu(moi, nguon) and isinstance(cu, dict):
        return {k: giu_ban_dich(v, cu.get(k), nguon) for k, v in moi.items()}
    return moi


def _ra_soat_ngon_ngu(sp: dict) -> list[str]:
    """Sau khi sửa: ngôn ngữ đã duyệt mà nay thiếu bản dịch thì rút khỏi danh sách duyệt. Trả về
    các ngôn ngữ bị rút để báo người soạn."""
    gt = sp.get("giaotrinh") or {}
    nguon = kien_thuc.nguon_cua(sp)
    rut = []
    for l in list(sp.get("ngon_ngu_ho_tro") or []):
        if l != nguon and kien_thuc.thieu_ban_dich(sp, gt, l):
            rut.append(l)
            (sp.setdefault("ban_dich", {}).setdefault(l, {}))["trang_thai"] = "thieu"
    sp["ngon_ngu_ho_tro"] = [l for l in (sp.get("ngon_ngu_ho_tro") or []) if l not in rut]
    return rut


KHOA_HOP_LE = {
    "kich_ban": {"ten", "ket", "nut", "luat"},
    "nut": {"id", "ten", "muc_tieu_hoc", "kien_thuc", "thuat_ngu", "gioi_han", "phuong_phap", "mo_phong", "diem_kiem"},
    "kien_thuc": {"id", "noi_dung", "nguon"},
    "diem_kiem": {"id", "loai", "de", "lua_chon", "dap_an", "dap_an_khac", "giai_thich", "sai_so", "sai_so_phan_tram",
                  "don_vi", "muc", "trai", "phai"},
    "mo_phong": {"id", "tieu_de", "bien", "ket_qua"},
}


def khoa_la(gt) -> list[str]:
    """Khoá không có trong schema. `kien_thuc.kiem` cho qua (kịch bản sửa tay có thể mang thêm
    trường), nhưng LLM gõ `giải_thich` thay `giai_thich` thì học viên làm đúng mà không được nghe
    vì sao — và không ai thấy. Gặp thật 01/10 ở lần Claude Code soạn thử đầu tiên."""
    import difflib
    loi = []

    def soi(d, loai, cho):
        if not isinstance(d, dict):
            return
        for k in d:
            if k not in KHOA_HOP_LE[loai]:
                goi_y = difflib.get_close_matches(k, KHOA_HOP_LE[loai], 1, 0.6)
                loi.append(f"{cho}: khoá lạ «{k}»" + (f" (ý là «{goi_y[0]}»?)" if goi_y else ""))

    soi(gt, "kich_ban", "kịch bản")
    for n in (gt.get("nut") or []) if isinstance(gt, dict) else []:
        nid = n.get("id", "?") if isinstance(n, dict) else "?"
        soi(n, "nut", nid)
        for loai in ("kien_thuc", "diem_kiem", "mo_phong"):
            for x in (n.get(loai) or []) if isinstance(n, dict) else []:
                soi(x, loai, f"{nid}.{x.get('id', '?') if isinstance(x, dict) else '?'}")
    return loi


def _kiem_kich_ban(sp: dict, gt) -> list[str]:
    if kien_thuc.la_kien_thuc(sp):
        import soan_kt
        return (kien_thuc.kiem(gt, kien_thuc.nguon_cua(sp), phuong_phap.ma_co()) + soan_kt._kiem_them(gt)
                + khoa_la(gt))
    import soan
    return soan.kiem(gt)


def _luu_kich_ban(gv: dict, sp: dict, gt: dict, expected_rev: int | None, viec: str) -> CallToolResult:
    if expected_rev is not None and expected_rev != _rev(sp):
        return _loi(f"Khoá đã được sửa ở chỗ khác (rev {_rev(sp)}, bạn đang sửa trên rev {expected_rev}). "
                    "Gọi get_course lấy bản mới rồi sửa lại.")
    gt = giu_ban_dich(gt, sp.get("giaotrinh") or {}, kien_thuc.nguon_cua(sp))
    loi = _kiem_kich_ban(sp, gt)
    if loi:
        return _loi(f"Kịch bản chưa qua cổng ({len(loi)} lỗi). Sửa đúng các lỗi sau rồi lưu lại:\n- " + "\n- ".join(loi[:40]))
    cu_tt = sp.get("trang_thai")
    if not kien_thuc.la_kien_thuc(sp):
        cu_luat = (sp.get("giaotrinh") or {}).get("luat")
        if cu_luat is not None and "luat" not in gt:
            gt["luat"] = cu_luat          # bộ luật rẽ nhánh là thứ admin chỉnh tay, đừng nuốt
    sp["giaotrinh"], sp["so_nut"] = gt, len(gt["nut"])
    sp["trang_thai"], sp["rev"] = kho.NHAP, _rev(sp) + 1
    sp["sua_boi"] = {"id": gv["id"], "ten": gv["ten"], "luc": kho.bay_gio()}
    rut = _ra_soat_ngon_ngu(sp) if kien_thuc.la_kien_thuc(sp) else []
    kho.ghi_sp(sp)
    chu = (f"Đã lưu {viec} khoá «{sp['ma']}» (rev {sp['rev']}, phiên bản {tham_dinh.phien_ban(sp)}). "
           + ("Khoá đang xuất bản nên đã về NHÁP: học viên mới không mở được tới khi xuất bản lại; "
              "học viên đang học dở vẫn học bản đã ghim. " if cu_tt == kho.XUAT_BAN else "")
           + (f"Ngôn ngữ {', '.join(rut)} thiếu bản dịch cho phần mới nên đã rút duyệt. " if rut else "")
           + "Thẩm định cũ (nếu có) không còn hiệu lực với nội dung mới.")
    return _ok(chu, _tom_sp(sp, gv))


# ---------------------------------------------------------------- tools

mcp = MCPServer(
    name="aiirob", instructions=HUONG_DAN, version="0.6.0", extensions=[mcp_hoc.apps],
    tools=[t for t in mcp_hoc.mcp._tool_manager.list_tools()
           if t.name not in {"render_page", "submit_checkpoint", "report_content", "show_progress", "choose_learner"}])


@mcp.tool(title="Tôi là ai",
          description=("Who is signed in: role (phu_huynh = parent account whose children learn, giao_vien = teacher), display name, teacher "
                       "permissions, goi_y (1-3 prioritized concrete next actions from real data) and "
                       "loi_mo (a ready greeting that proposes the first as a yes/no question). Call at the start of "
                       "an AiiRob session (after choose_learner), also when the user only greets AiiRob (\"chào AiiRob\", \"cô ơi\"). When the user asks "
                       "which courses exist or wants to pick/switch one: call list_lessons (learner / teacher trial) or "
                       "list_courses (teacher's own courses) and read out EVERY name, never invent or omit one; when they "
                       "name a course call start_lesson with lesson = that name or code."),
          annotations=DOC, meta=META)
def who_am_i() -> Annotated[CallToolResult, goi_y.WhoAmI]:
    t = GV.get(None)
    if t:
        gv, loi = _gv()
        if loi:
            return loi
        gy, loi_mo, tiep = goi_y.cho_giao_vien(gv)
        du = {"vai": "giao_vien", "ten": gv["ten"], "quyen": gv.get("quyen") or [], "tiep_theo": tiep,
              "goi_y": gy, "loi_mo": loi_mo}
        chu = f"Giáo viên {gv['ten']}, quyền: {', '.join(du['quyen']) or 'chưa có'}."
    else:
        n, loi = mcp_hoc._nguoi(cho_phu_huynh=True)
        if loi:
            return loi
        if n.get("phu_huynh") and n["hv"] == n["chu"]:      # phụ huynh chưa có con: việc duy nhất là thêm các con
            ten_ph = kho.ten_hv(n["chu"])
            du = {"vai": "phu_huynh", "ten": ten_ph, "tiep_theo": mcp_hoc.LOI_PHU_HUYNH, "goi_y": [],
                  "loi_mo": f"Chào {ten_ph}! Nhà mình có những con nào sẽ học cùng AiiRob?"}
            du = goi_y.WhoAmI(**du).model_dump(mode="json", exclude_unset=True)
            return _ok(f"Phụ huynh {ten_ph}. {mcp_hoc.LOI_PHU_HUYNH}", du)
        ten = kho.ten_hv(n["hv"])
        gy, loi_mo, tiep = goi_y.cho_hoc_vien(n["hv"], ten, mcp_hoc._gv_thu(n))
        du = {"vai": "phu_huynh" if n.get("phu_huynh") else "hoc_vien", "ten": ten, "tiep_theo": tiep, "goi_y": gy,
              "loi_mo": loi_mo}
        chu = mcp_hoc._nhac_ho_so(n) + (f"Tài khoản phụ huynh {kho.ten_hv(n['chu'])} — con đang học: {ten}."
                                        if n.get("phu_huynh") else f"Học viên {ten}.")
    du = goi_y.WhoAmI(**du).model_dump(mode="json", exclude_unset=True)
    return _ok(f"{chu} Gợi ý: {du['loi_mo']}", du)


@mcp.tool(title="Hướng dẫn soạn bài",
          description=("Authoring guide: course script schema (knowledge courses or spoken-practice lessons), the "
                       "teaching-method library, the review rubric, and this teacher's permissions. Read once per "
                       "conversation before writing or reviewing a course."),
          annotations=DOC, meta=META)
def get_authoring_guide(
    kind: Annotated[Literal["kien_thuc", "luyen_noi"], Field(description="kien_thuc = knowledge course (finance, health…); luyen_noi = spoken sentence practice.")] = "kien_thuc",
    source_language: Annotated[str, Field(max_length=5, description="Course source language code.")] = "vi",
    field: Annotated[Literal["tai_chinh", "y_te", "khac"], Field(description="Subject area.")] = "khac",
) -> CallToolResult:
    gv, loi = _gv()
    if loi:
        return loi
    if kind == "kien_thuc":
        import soan_kt
        schema = soan_kt.huong_dan_soan("<master prompt của khoá — xem get_course>", "<tài liệu nguồn của khoá — xem get_course>",
                                     "N (theo master prompt, thường 3–6)", source_language, field)
    else:
        import soan
        schema = soan.huong_dan_soan("<master prompt của khoá — xem get_course>", "N (thường 6–10)")
    pp = [{"ma": d["ma"], "ten": phuong_phap.ten(d, "vi"), "mo_ta": d.get("mo_ta"), "hop_voi": d.get("hop_voi"),
           "can_mo_phong": bool(d.get("can_mo_phong")), "khoi": phuong_phap.khoi_duoc_dung(d)}
          for d in phuong_phap.ds() if not d.get("chi_kich_ban_1")]
    du = {"giao_vien": gv["ten"], "quyen": gv.get("quyen") or [], "mo_ta_quyen": kho.QUYEN_GV,
          "schema": schema, "phuong_phap": pp, "tieu_chi_tham_dinh": tham_dinh.TIEU_CHI if kind == "kien_thuc" else tham_dinh.TIEU_CHI_NOI,
          "luu_y": ["save_course nhận nguyên kịch bản JSON (khoá 'ten', 'ket', 'nut'); save_node nhận một nút.",
                    "Chữ chỉ ghi ngôn ngữ nguồn; bản dịch thêm bằng save_translation. Lưu lại kịch bản thì server tự "
                    "giữ bản dịch của những chữ không đổi.",
                    "Truyền expected_rev (lấy từ get_course) để không đè lên sửa đổi của người khác.",
                    "Mỗi lần sửa nội dung là phải thẩm định lại trước khi xuất bản.",
                    "Khoá muốn xưng cô/con: đặt audience (vd. «Học sinh lớp 8») VÀ address {bot: «cô», learner: «con»} ở create_course / "
                    "update_course_info. Không đặt thì bot mở buổi «Chào bạn! Mình là AiiRob…» như với người lớn."]}
    return _ok(f"Hướng dẫn soạn khoá {kind}. Quyền của {gv['ten']}: {', '.join(gv.get('quyen') or []) or 'không có'}. "
               "Schema và luật nằm trong structured content.", du)


@mcp.tool(title="Danh sách khoá",
          description="List courses this teacher can edit (and published courses, read-only), with status, review state and languages.",
          annotations=DOC, meta=META)
def list_courses() -> CallToolResult:
    gv, loi = _gv()
    if loi:
        return loi
    ds = []
    for d in kho.ds_san_pham():
        sp = kho.doc_sp(d["ma"]) if d.get("trang_thai") != "hong" else None
        if not sp:
            continue
        if kho.gv_sua_duoc(gv, sp) or sp.get("trang_thai") == kho.XUAT_BAN:
            ds.append(_tom_sp(sp, gv))
    ds.sort(key=lambda x: not x["sua_duoc"])
    tom = "; ".join(f"{x['ten']} ({x['ma']}, {x['trang_thai']}{'' if x['sua_duoc'] else ', chỉ xem'})" for x in ds)
    return _ok(tom or "Chưa có khoá nào. Dùng create_course để tạo.", {"khoa": ds})


@mcp.tool(title="Xem khoá",
          description=("Full course for authoring: info, master prompt, source material, the whole script WITH answers, "
                       "rev (pass back as expected_rev), content version, review state, translation coverage, and the "
                       "teacher's own preview progress."),
          annotations=DOC, meta=META)
def get_course(course: Annotated[str, Field(max_length=40, description="Course code.")]) -> CallToolResult:
    gv, loi = _gv()
    if loi:
        return loi
    sp = kho.doc_sp(course)
    if not sp or not (kho.gv_sua_duoc(gv, sp) or sp.get("trang_thai") == kho.XUAT_BAN):
        return _loi(f"Không có khoá «{course}» hoặc bạn không được xem. Gọi list_courses.")
    import khoi
    gt = sp.get("giaotrinh") or {}
    nguon = kien_thuc.nguon_cua(sp)
    dich = {}
    if kien_thuc.la_kien_thuc(sp) and gt.get("nut"):
        for l in sorted(set(sp.get("ban_dich") or {}) | set(sp.get("ngon_ngu_ho_tro") or [])):
            if l != nguon:
                dich[l] = {"trang_thai": ((sp.get("ban_dich") or {}).get(l) or {}).get("trang_thai"),
                           "da_duyet": kien_thuc.da_duyet(sp, l),
                           "con_thieu": len(kien_thuc.thieu_ban_dich(sp, gt, l))}
    hv_thu = "thu-" + gv["id"]
    td = kho.doc_td(hv_thu, sp["ma"])
    thu = None
    if td.get("ban") and gt.get("nut") and td.get("ban") == mcp_hoc.ban_thu(sp):
        thu = {"nut_i": td.get("nut_i", 0), "xong": bool(td.get("xong")), "so_luot": len(td.get("luot") or [])}
    du = {**_tom_sp(sp, gv), "phien_ban": tham_dinh.phien_ban(sp) if gt.get("nut") else None,
          "master_prompt": khoi.thanh_van(kho.khoi_cho(sp)[0]), "master_prompt_rieng": sp.get("master_prompt") or "",
          "doi_tuong": sp.get("doi_tuong"), "xung_ho": ca_tinh.chuan_xung_ho(sp.get("xung_ho"))[0],
          "tai_lieu": sp.get("tai_lieu") or "", "an_toan": sp.get("an_toan"),
          "diem_kiem_chua_dich": sp.get("diem_kiem_chua_dich"), "kich_ban": gt or None, "dich": dich,
          "tham_dinh_cuoi": (sp.get("tham_dinh") or [None])[-1], "hoc_thu": thu,
          "gui_duyet": sp.get("gui_duyet"), "tra_lai": sp.get("tra_lai")}
    return _ok(f"Khoá «{sp.get('ten')}» ({sp['ma']}), {len(gt.get('nut', []))} nút, rev {_rev(sp)}, "
               f"{sp.get('trang_thai')}. Thẩm định: {du['tham_dinh']['ly_do']}.", du)


def _xung_ho_tu_address(address) -> tuple[dict | None, str | None]:
    """`address` {bot, learner} (nhận thêm `hoc_vien`) → (xung_ho, lỗi). CÙNG luật với `luu` ở /admin: ca_tinh.chuan_xung_ho."""
    if not isinstance(address, dict):
        return None, "address phải là {bot, learner}, ví dụ {\"bot\": \"cô\", \"learner\": \"con\"}"
    la = [k for k in address if k not in ("bot", "learner", "hoc_vien")]
    if la:
        return None, f"address chỉ nhận bot và learner, không có: {', '.join(map(str, la))}"
    xh, loi = ca_tinh.chuan_xung_ho({"bot": address.get("bot"), "hoc_vien": address.get("learner", address.get("hoc_vien"))})
    return (None, "\n".join(loi)) if loi else (xh, None)


def _ma_tu_ten(ten: str) -> str:
    goc, tu_ds = "", re.sub(r"[^A-Za-z0-9]+", " ", kho.khong_dau(ten or "")).upper().split()
    for tu in tu_ds:
        if len(goc) + len(tu) + bool(goc) > 16:          # cắt theo TỪ: "LAI-KEP-CHO-NGUO" khó đọc lại qua điện thoại
            break
        goc = f"{goc}-{tu}" if goc else tu
    goc = goc or (tu_ds[0][:16] if tu_ds else "KHOA")
    ma, i = goc, 2
    while kho.doc_sp(ma):
        ma, i = f"{goc[:14]}-{i}", i + 1
    return ma


@mcp.tool(title="Tạo khoá",
          description=("Create a new DRAFT course owned by this teacher, from the teacher's brief. Then write the script "
                       "and save it with save_course."),
          annotations=GHI, meta=META)
def create_course(
    title: Annotated[str, Field(min_length=2, max_length=80)],
    master_prompt: Annotated[str, Field(min_length=10, max_length=6000, description="Scope, audience, tone, what the course must and must not teach.")],
    kind: Annotated[Literal["kien_thuc", "luyen_noi"], Field(description="kien_thuc = knowledge course; luyen_noi = spoken sentence practice.")] = "kien_thuc",
    field: Annotated[Literal["tai_chinh", "y_te", "khac"], Field(description="Subject area (knowledge courses).")] = "khac",
    source_language: Annotated[str, Field(max_length=5, description="Language the script is written in.")] = "vi",
    source_material: Annotated[str, Field(max_length=60000, description="Source documents: the ONLY source of truth for figures, thresholds and rules.")] = "",
    audience: Annotated[str, Field(max_length=300)] = "",
    nodes: Annotated[int, Field(ge=1, le=20, description="Planned number of nodes.")] = 4,
    code: Annotated[str | None, Field(default=None, max_length=20, description="Optional course code (A-Z, 0-9, - _). Generated from the title if omitted.")] = None,
    address: Annotated[dict[str, str] | None, Field(default=None, description="How the bot addresses itself and the learner: {\"bot\": \"cô\", \"learner\": \"con\"}. 1-3 words each, no digits or punctuation. Children's courses: set audience AND address (cô/con); omitted = mình/bạn.")] = None,
) -> CallToolResult:
    gv, loi = _gv()
    if loi:
        return loi
    if not kho.gv_co_quyen(gv, "soan"):
        return _loi("Bạn chưa có quyền soan (tạo khoá).")
    if code:
        if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]{1,19}", code):
            return _loi("Mã khoá: 2–20 ký tự, chữ không dấu, số, - và _.")
        if kho.doc_sp(code):
            return _loi(f"Đã có khoá mã «{code}». Chọn mã khác.")
    xh = None
    if address is not None:
        xh, e = _xung_ho_tu_address(address)
        if e:
            return _loi(e)
    ma = code or _ma_tu_ten(title)
    lang = kien_thuc.chuan_lang(source_language, {})
    sp = {"ma": ma, "ten": title.strip(), "master_prompt": master_prompt.strip(), "so_nut": nodes,
          "tai_lieu": source_material, "doi_tuong": audience, "tac_gia": gv["id"], "tac_gia_ten": gv["ten"],
          "tao_luc": kho.bay_gio(), "rev": 0, "trang_thai": kho.NHAP, "giaotrinh": None}
    if xh:
        sp["xung_ho"] = xh
    if kind == "kien_thuc":
        nhom = {"tai_chinh": "TC", "y_te": "YT"}.get(field)
        sp.update({"kieu": "kien_thuc", "linh_vuc": field, "ngon_ngu_nguon": lang, "ngon_ngu_ho_tro": [lang],
                   "diem_kiem_chua_dich": "chan" if field == "y_te" else "hien_nguon"})
        if nhom and kho.doc_nhom(nhom):
            sp["nhom"] = nhom
    kho.ghi_sp(sp)
    return _ok(f"Đã tạo khoá nháp «{title}» mã {ma}. Giờ soạn kịch bản theo get_authoring_guide rồi gọi save_course.",
               _tom_sp(sp, gv))


@mcp.tool(title="Sửa thông tin khoá",
          description="Update course info (title, master prompt, source material, audience, safety note, untranslated-checkpoint policy, bot/learner address). Omitted fields stay unchanged.",
          annotations=GHI_DE, meta=META)
def update_course_info(
    course: Annotated[str, Field(max_length=40)],
    title: Annotated[str | None, Field(default=None, max_length=80)] = None,
    master_prompt: Annotated[str | None, Field(default=None, max_length=6000)] = None,
    source_material: Annotated[str | None, Field(default=None, max_length=60000)] = None,
    audience: Annotated[str | None, Field(default=None, max_length=300)] = None,
    safety_note: Annotated[str | None, Field(default=None, max_length=1000, description="Safety block shown on every page (knowledge courses).")] = None,
    untranslated_policy: Annotated[Literal["chan", "hien_nguon"] | None, Field(default=None, description="Checkpoints without an approved translation: chan = hide, hien_nguon = show in source language.")] = None,
    address: Annotated[dict[str, str] | None, Field(default=None, description="How the bot addresses itself and the learner: {\"bot\": \"cô\", \"learner\": \"con\"}. 1-3 words each, no digits or punctuation. Children's courses: set audience AND address (cô/con); omitted = mình/bạn.")] = None,
) -> CallToolResult:
    gv, loi = _gv()
    if loi:
        return loi
    sp, loi = _sp_sua(gv, course)
    if loi:
        return loi
    doi = {"ten": title, "master_prompt": master_prompt, "tai_lieu": source_material, "doi_tuong": audience,
           "an_toan": safety_note, "diem_kiem_chua_dich": untranslated_policy}
    doi = {k: v for k, v in doi.items() if v is not None}
    if address is not None:
        doi["xung_ho"], e = _xung_ho_tu_address(address)
        if e:
            return _loi(e)
    if not doi:
        return _loi("Không có trường nào để sửa.")
    sp.update(doi)
    if "an_toan" in doi:
        sp["trang_thai"] = kho.NHAP      # khối an toàn nằm trong phiên bản thẩm định
    sp["rev"] = _rev(sp) + 1
    kho.ghi_sp(sp)
    return _ok(f"Đã sửa {', '.join(doi)} của «{sp['ma']}» (rev {sp['rev']}).", _tom_sp(sp, gv))


@mcp.tool(title="Lưu kịch bản",
          description=("Save the WHOLE course script (JSON object with ten, ket, nut[]). Goes through the same gate as the "
                       "admin console: on errors nothing is saved and the error list comes back — fix exactly those and "
                       "save again. Course returns to draft; translations of unchanged strings are kept."),
          annotations=GHI_DE, meta=META)
def save_course(
    course: Annotated[str, Field(max_length=40)],
    script: Annotated[dict[str, Any], Field(description="Full script per get_authoring_guide schema.")],
    expected_rev: Annotated[int | None, Field(default=None, description="rev from get_course; rejects the save if someone changed the course since.")] = None,
) -> CallToolResult:
    gv, loi = _gv()
    if loi:
        return loi
    sp, loi = _sp_sua(gv, course, cho_goi=False)
    if loi:
        return loi
    return _luu_kich_ban(gv, sp, copy.deepcopy(script), expected_rev, "kịch bản")


@mcp.tool(title="Lưu một nút",
          description="Insert or replace ONE node (matched by id) in the script, through the same gate. Use for small edits instead of resending the whole script.",
          annotations=GHI_DE, meta=META)
def save_node(
    course: Annotated[str, Field(max_length=40)],
    node: Annotated[dict[str, Any], Field(description="One node object with its id (n01, n02…).")],
    expected_rev: Annotated[int | None, Field(default=None)] = None,
    position: Annotated[int | None, Field(default=None, ge=0, description="Index for a NEW node; default appends.")] = None,
) -> CallToolResult:
    gv, loi = _gv()
    if loi:
        return loi
    sp, loi = _sp_sua(gv, course, cho_goi=False)
    if loi:
        return loi
    gt = copy.deepcopy(sp.get("giaotrinh") or {"ten": sp.get("ten"), "ket": "", "nut": []})
    gt.setdefault("nut", [])
    i = next((j for j, x in enumerate(gt["nut"]) if x.get("id") == node.get("id")), None)
    if i is None:
        gt["nut"].insert(position if position is not None else len(gt["nut"]), copy.deepcopy(node))
        viec = f"nút mới {node.get('id')} của"
    else:
        gt["nut"][i] = copy.deepcopy(node)
        viec = f"nút {node.get('id')} của"
    return _luu_kich_ban(gv, sp, gt, expected_rev, viec)


@mcp.tool(title="Việc dịch còn thiếu",
          description=("Strings that must be translated into `lang` before it can be approved (node titles, checkpoints, "
                       "glossary, safety block, simulation labels), as {path: source text}. Translate them yourself and "
                       "save with save_translation. Source knowledge is not pre-translated (taught live)."),
          annotations=DOC, meta=META)
def get_translation_todo(
    course: Annotated[str, Field(max_length=40)],
    lang: Annotated[str, Field(max_length=5, description="Target language code, e.g. en, ja.")],
) -> CallToolResult:
    gv, loi = _gv()
    if loi:
        return loi
    sp, loi = _sp_sua(gv, course)
    if loi:
        return loi
    if not kien_thuc.la_kien_thuc(sp) or not (sp.get("giaotrinh") or {}).get("nut"):
        return _loi("Chỉ khoá kiến thức đã có kịch bản mới dịch được.")
    import soan_kt
    lang = kien_thuc.chuan_lang(lang, sp)
    if lang == kien_thuc.nguon_cua(sp):
        return _loi("Đó là ngôn ngữ nguồn của khoá.")
    bang = soan_kt.can_dich(sp, sp["giaotrinh"], lang)
    luat = soan_kt.luat_dich({}, kien_thuc.nguon_cua(sp), lang, sp.get("linh_vuc") or "khac").split("{}")[0].strip()
    return _ok(f"Còn {len(bang)} chuỗi phải dịch sang «{lang}».", {"lang": lang, "chuoi": bang, "luat_dich": luat})


@mcp.tool(title="Lưu bản dịch",
          description="Save translations for `lang` as {path: translated text} using the paths from get_translation_todo. The language stays pending until approved.",
          annotations=GHI_DE, meta=META)
def save_translation(
    course: Annotated[str, Field(max_length=40)],
    lang: Annotated[str, Field(max_length=5)],
    strings: Annotated[dict[str, str], Field(description="{path: translated text}")],
) -> CallToolResult:
    gv, loi = _gv()
    if loi:
        return loi
    if not kho.gv_co_quyen(gv, "dich") and not kho.gv_co_quyen(gv, "sua_tat_ca"):
        return _loi("Bạn chưa có quyền dich.")
    sp, loi = _sp_sua(gv, course)
    if loi:
        return loi
    import soan_kt
    lang = kien_thuc.chuan_lang(lang, sp)
    nguon = kien_thuc.nguon_cua(sp)
    if lang == nguon or not kien_thuc.la_kien_thuc(sp):
        return _loi("Không dịch được: ngôn ngữ nguồn, hoặc không phải khoá kiến thức.")
    bang = soan_kt.can_dich(sp, sp.get("giaotrinh") or {}, lang)
    goc = {"an_toan": sp.get("an_toan"), **copy.deepcopy(sp["giaotrinh"])}
    la, ghi = [], 0
    for duong, chu in strings.items():
        if duong not in bang:
            la.append(duong)
            continue
        if isinstance(chu, str) and chu.strip():
            soan_kt._dat(goc, duong, lang, nguon, chu.strip())
            ghi += 1
    sp["an_toan"] = goc.pop("an_toan")
    sp["giaotrinh"] = goc
    loi_kiem = kien_thuc.kiem(sp["giaotrinh"], nguon, phuong_phap.ma_co())
    if loi_kiem:
        return _loi("Bản dịch làm kịch bản không hợp lệ (thường do dien_cho_trong):\n- " + "\n- ".join(loi_kiem[:20]))
    thieu = kien_thuc.thieu_ban_dich(sp, sp["giaotrinh"], lang)
    sp.setdefault("ban_dich", {})[lang] = {"trang_thai": "cho_duyet", "luc": kho.bay_gio(), "nguoi": gv["ten"],
                                           "so_chuoi": ghi, "thieu": len(thieu)}
    sp["ngon_ngu_ho_tro"] = [l for l in (sp.get("ngon_ngu_ho_tro") or []) if l != lang]
    sp["trang_thai"] = kho.NHAP if sp.get("trang_thai") == kho.XUAT_BAN else sp.get("trang_thai")
    sp["rev"] = _rev(sp) + 1
    kho.ghi_sp(sp)
    return _ok(f"Đã lưu {ghi} chuỗi «{lang}». "
               + (f"Còn thiếu {len(thieu)} chỗ. " if thieu else "Đã đủ, chờ duyệt (approve_language). ")
               + (f"Bỏ qua {len(la)} đường dẫn lạ: {', '.join(la[:5])}." if la else ""),
               {"lang": lang, "da_luu": ghi, "con_thieu": len(thieu), "duong_dan_la": la})


@mcp.tool(title="Duyệt ngôn ngữ",
          description="Approve (or withdraw) a translated language so learners get it after the next publish. Needs the duyet_dich permission; read the translation before approving.",
          annotations=GHI_DE, meta=META)
def approve_language(
    course: Annotated[str, Field(max_length=40)],
    lang: Annotated[str, Field(max_length=5)],
    approve: bool = True,
) -> CallToolResult:
    gv, loi = _gv()
    if loi:
        return loi
    if not kho.gv_co_quyen(gv, "duyet_dich"):
        return _loi("Bạn chưa có quyền duyet_dich. Bản dịch vẫn nằm đó; quản trị viên duyệt ở /admin.")
    sp, loi = _sp_sua(gv, course)
    if loi:
        return loi
    lang = kien_thuc.chuan_lang(lang, sp)
    ds = [l for l in (sp.get("ngon_ngu_ho_tro") or []) if l != lang]
    if approve:
        thieu = kien_thuc.thieu_ban_dich(sp, sp.get("giaotrinh") or {}, lang)
        if thieu:
            return _loi(f"Còn {len(thieu)} chỗ chưa dịch sang «{lang}»: " + "; ".join(thieu[:10]))
        ds.append(lang)
    sp["ngon_ngu_ho_tro"] = ds
    sp.setdefault("ban_dich", {}).setdefault(lang, {}).update(
        {"trang_thai": "da_duyet" if approve else "cho_duyet", "duyet_boi": gv["ten"], "duyet_luc": kho.bay_gio()})
    kho.ghi_sp(sp)
    return _ok((f"Đã duyệt «{lang}». Xuất bản lại để học viên nhận." if approve else f"Đã bỏ duyệt «{lang}»."),
               _tom_sp(sp, gv))


@mcp.tool(title="Học thử",
          description=("Start a preview: the teacher studies this course (even a draft) as their own test learner. Then "
                       "teach them with start_lesson / get_step / render_page exactly like a learner. Progress is kept "
                       "apart from real learners; reset=true starts over."),
          annotations=GHI_DE, meta=META)
def start_preview(
    course: Annotated[str, Field(max_length=40)],
    reset: bool = True,
) -> CallToolResult:
    gv, loi = _gv()
    if loi:
        return loi
    sp, loi = _sp_sua(gv, course)
    if loi:
        return loi
    if not (sp.get("giaotrinh") or {}).get("nut"):
        return _loi("Khoá chưa có kịch bản để học thử.")
    hv = kho.hv_thu_cua_gv(gv)
    if reset:
        kho._ghi_json(kho._p_td(hv["id"], sp["ma"]), {**kho._td_rong(), "hoc_vien": hv["id"], "san_pham": sp["ma"]})
        kho.xoa_con_tro(hv["id"], sp["ma"])      # #114: đặt lại thì con trỏ phiên (#85) cũng về đầu
    kieu = "kien_thuc" if kien_thuc.la_kien_thuc(sp) else "luyen_noi"
    buoc = ("start_lesson(lesson) rồi get_step(lesson, lang) và render_page" if kieu == "kien_thuc"
            else "start_lesson(lesson) rồi check_answer từng câu")
    return _ok(f"Sẵn sàng học thử «{sp.get('ten')}» ({sp['ma']}) trên học viên thử của {gv['ten']}. "
               f"Gọi {buoc} — dạy giáo viên như một học viên thật. Ngôn ngữ thử được: "
               f"{', '.join(mcp_hoc.sp_thu(sp).get('ngon_ngu_ho_tro') or [kien_thuc.nguon_cua(sp)])}.",
               {"lesson": sp["ma"], "kieu": kieu, "hoc_vien_thu": hv["ten"]})


@mcp.tool(title="Gói thẩm định",
          description=("Everything needed to review a course critically: the script with answers in the source language, "
                       "source material, master prompt, automatic check results, the fixed rubric, and the content "
                       "version to cite in submit_review. Best done in a NEW conversation, as an independent reviewer."),
          annotations=DOC, meta=META)
def review_course(course: Annotated[str, Field(max_length=40)]) -> CallToolResult:
    gv, loi = _gv()
    if loi:
        return loi
    sp, loi = _sp_sua(gv, course, cho_goi=False)
    if loi:
        return loi
    if not (sp.get("giaotrinh") or {}).get("nut"):
        return _loi("Khoá chưa có kịch bản.")
    g = tham_dinh.goi_tham_dinh(sp)
    return _ok(f"Thẩm định «{sp.get('ten')}», phiên bản {g['phien_ban']}. Kiểm tự động: {len(g['kiem_tu_dong']['loi'])} lỗi, "
               f"{len(g['kiem_tu_dong']['canh_bao'])} cảnh báo. Làm theo cach_tham_dinh rồi gọi submit_review.", g)


@mcp.tool(title="Nộp thẩm định",
          description=("Submit the review: verdict, EVERY rubric criterion with pass/fail and concrete evidence, and the "
                       "issues found. Must cite the content version from review_course. A passing review of the current "
                       "version is required to publish."),
          annotations=GHI, meta=META)
def submit_review(
    course: Annotated[str, Field(max_length=40)],
    version: Annotated[str, Field(max_length=20, description="phien_ban from review_course.")],
    verdict: Annotated[Literal["dat", "can_sua"], Field(description="dat = pass, can_sua = needs changes.")],
    criteria: Annotated[list[dict[str, Any]], Field(description="[{id, dat: bool, bang_chung: what you checked, where}] for every rubric id.")],
    summary: Annotated[str, Field(max_length=2000)] = "",
    issues: Annotated[list[dict[str, Any]] | None, Field(default=None, description="[{nut, diem_kiem?, mo_ta, muc_do: nghiem_trong|vua|nhe}]")] = None,
) -> CallToolResult:
    gv, loi = _gv()
    if loi:
        return loi
    sp, loi = _sp_sua(gv, course, cho_goi=False)
    if loi:
        return loi
    issues = issues or []
    bc = {"phien_ban": version, "ket_luan": verdict, "tieu_chi": criteria, "van_de": issues, "tom_tat": summary}
    loi_bc = tham_dinh.kiem_bao_cao(sp, bc)
    if loi_bc:
        return _loi("Báo cáo thẩm định chưa hợp lệ:\n- " + "\n- ".join(loi_bc))
    tham_dinh.ghi_bao_cao(sp, bc, _nguoi(gv))
    kho.ghi_sp(sp)
    tt = tham_dinh.trang_thai(sp)
    return _ok(f"Đã ghi thẩm định «{verdict}» cho «{sp['ma']}» (phiên bản {version}). "
               + ("Có thể xuất bản bằng publish_course." if tt["dat"] else f"Chưa xuất bản được: {tt['ly_do']}."),
               {"tham_dinh": {"dat": tt["dat"], "ly_do": tt["ly_do"]}, "so_van_de": len(issues)})


@mcp.tool(title="Xuất bản khoá",
          description=("Publish the course (needs a passing review of the current version). Teachers without the "
                       "xuat_ban permission put it in the admin review queue instead."),
          annotations=GHI_DE, meta=META)
def publish_course(
    course: Annotated[str, Field(max_length=40)],
    note: Annotated[str, Field(max_length=500, description="Note for the admin reviewing it.")] = "",
) -> CallToolResult:
    gv, loi = _gv()
    if loi:
        return loi
    sp, loi = _sp_sua(gv, course)
    if loi:
        return loi
    if not (sp.get("giaotrinh") or {}).get("nut"):
        return _loi("Khoá chưa có kịch bản.")
    la_goi = sp.get("kieu") == "goi_prompt"          # gói nguyên văn: không có kịch bản để thẩm định
    tt = {"dat": True} if la_goi else tham_dinh.trang_thai(sp)
    if not tt["dat"]:
        return _loi(f"Chưa xuất bản được: {tt['ly_do']}. Gọi review_course rồi submit_review cho phiên bản hiện tại.")
    sp["gui_duyet"] = {"id": gv["id"], "ten": gv["ten"], "luc": kho.bay_gio(), "ghi_chu": note,
                       "phien_ban": "goi" if la_goi else tham_dinh.phien_ban(sp)}
    sp.pop("tra_lai", None)
    if kho.gv_co_quyen(gv, "xuat_ban"):
        kho.ghi_sp(sp)
        sp = kho.xuat_ban(sp["ma"])
        return _ok(f"Đã xuất bản «{sp['ma']}» bản {sp['ban']}. Học viên mở khoá từ bây giờ nhận bản này.", _tom_sp(sp, gv))
    sp["trang_thai"] = kho.CHO_DUYET
    kho.ghi_sp(sp)
    return _ok(f"Đã gửi «{sp['ma']}» vào hàng chờ duyệt của quản trị viên (bạn chưa có quyền tự xuất bản).",
               _tom_sp(sp, gv))


@mcp.tool(title="Phản hồi từ học viên",
          description="How real learners did on a course: first-try pass rate per node and checkpoint, per method and language, plus content reports. Use to improve the script.",
          annotations=DOC, meta=META)
def get_course_feedback(course: Annotated[str, Field(max_length=40)]) -> CallToolResult:
    gv, loi = _gv()
    if loi:
        return loi
    sp, loi = _sp_sua(gv, course)
    if loi:
        return loi
    import so_lieu_kt
    try:
        # Số liệu TỔNG HỢP của mọi người học (tỉ lệ đạt theo nút/ngôn ngữ — không tên, không ID) ⇒ đọc với quyền hệ thống;
        # giáo viên vẫn không đọc được tiến độ từng con ngoài lớp mình (cách ly gia đình, kho.con_cua).
        with kho.voi_ai(kho.he_thong()):
            so = so_lieu_kt.tong_hop(sp["ma"]) if kien_thuc.la_kien_thuc(sp) else {}
    except ValueError as e:
        so = {"loi": str(e)}
    bao = []
    for b in kho.ds_bao_loi():
        t = kho.doc_trang(b["trang"]) or {}
        if t.get("lesson") == sp["ma"]:
            bao += [{"nut": t.get("node_id"), "lang": t.get("lang"), "ly_do": x.get("ly_do"), "luc": x.get("luc")}
                    for x in t.get("bao_loi", [])]
    return _ok(f"Số liệu «{sp['ma']}»: {len(bao)} báo lỗi nội dung.", {"so_lieu": so, "bao_loi": bao[:50]})
