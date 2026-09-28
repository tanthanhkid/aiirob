"""Tool MCP cho plugin ChatGPT — đọc và ghi THẲNG `kho`, cùng dữ liệu với trang học viên.

Danh tính (ID học viên) lấy từ token, KHÔNG BAO GIỜ từ tham số model điền: tham số model điền
được thì học viên này đọc được tiến độ học viên kia. BÀI học thì ngược lại: là tham số
`lesson`, chọn ngay trong cuộc trò chuyện (#35) — trước đây bài bị chốt trong token lúc đăng
nhập, đổi bài là phải ngắt kết nối plugin. Model điền bài gì cũng vậy, mỗi lần gọi server
kiểm lại `co_quyen` + đã xuất bản, nên tham số này không mở thêm cửa nào.

Tách chấm và lưu làm hai tool, vì chúng khác nhau ở chỗ quan trọng nhất với giọng nói:
`check_answer` không đổi gì nên là tool ĐỌC — ChatGPT gọi mỗi lượt mà không bắt bấm duyệt.
`save_progress` ghi nên là tool GHI, và tool ghi thì ChatGPT có thể đòi bấm duyệt trên màn
hình (Voice không duyệt bằng giọng được). Ghi ngay trong mỗi lần chấm là bắt học viên chạm
màn hình sau từng câu. Đổi lại: bỏ ngang mà chưa kịp `save_progress` thì mất lượt của buổi.

Tiến độ ghi đúng kiểu bản web (`nut_i`, `luot`, năng lực, Leitner) với `cach: "chatgpt"`, nên
/admin thấy học viên ChatGPT trong Tiến độ, Hành trình, sức khoẻ nút, chấm oan như mọi người.
"""
import contextvars
import difflib
import hashlib
from typing import Annotated

from mcp.server.mcpserver import MCPServer
from mcp_types import CallToolResult, TextContent, ToolAnnotations
from pydantic import BaseModel, ConfigDict, Field

import engine
import kho
import oauth

NGUOI: contextvars.ContextVar[dict] = contextvars.ContextVar("nguoi")

NGUONG = 0.93          # trùng `engine.Phien.khop_chuoi`: từ đây trở lên là đúng
GAN_DUNG = 0.80        # trùng `so_lieu`: 0,80–0,93 là vùng "chấm oan" — động viên, cho nói lại

CACH_DAY = """Bạn là giáo viên luyện nói, dạy theo kịch bản của sản phẩm này. Thứ tự ưu tiên: yêu cầu trực tiếp của học viên, rồi master_prompt, rồi các quy tắc dưới đây.
1. Dạy lần lượt từ nut[vi_tri]. Mỗi câu: nói lời `bot` của nút (được rút gọn, nhưng phải giữ NGUYÊN VĂN `muc_tieu`), rồi dừng lại chờ học viên nói.
2. Học viên nói xong thì gọi check_answer, truyền đúng nguyên văn họ vừa nói. Không sửa lỗi hộ trước khi truyền, và không tự chấm thay tool.
3. ket_qua = dung: khen ngắn và cụ thể, rồi chuyển sang nut_ke. ket_qua = sai: sửa MỘT lỗi dựa vào loi_thuong_gap, đọc lại muc_tieu, mời nói lại. gan_dung = true thì nói là gần đúng rồi. Sai 3 lần cùng một câu thì đọc chậm từng cụm, và hỏi học viên muốn thử lại hay qua câu kế.
4. Câu hỏi ngoài lề: trả lời ngắn trong phạm vi master_prompt rồi quay lại câu đang học. Không bịa thông tin thực tế (giờ mở cửa, giá, địa chỉ...). Không biết thì nói là không biết.
5. Khi nói chuyện bằng giọng: mỗi lượt 1–3 câu. Không đọc id, điểm số hay tên trường dữ liệu.
6. Gọi save_progress MỘT lần khi hết bài (sau khi đọc câu `ket`) hoặc khi học viên muốn dừng. Truyền mọi lượt đã chấm trong buổi. Nếu ChatGPT hỏi duyệt thì nhắc học viên bấm duyệt trên màn hình.
7. Học viên muốn đổi bài, hoặc hỏi có những bài nào: gọi list_lessons, rồi start_lesson với mã bài họ chọn. Mọi lần gọi check_answer và save_progress truyền đúng mã bài đang dạy (san_pham.ma)."""

HUONG_DAN = ("Luyện nói theo các bài học viên được học. Bắt đầu bằng start_lesson (không truyền lesson là học "
             "tiếp bài gần nhất), làm theo trường cach_day trong kết quả, chấm từng câu bằng check_answer, cuối "
             "buổi gọi save_progress. list_lessons để xem hoặc đổi bài.")

mcp = MCPServer(name="luyen-noi-dulich", instructions=HUONG_DAN, version="0.3.0")

OAUTH = [{"type": "oauth2", "scopes": [oauth.PHAM_VI]}]
DOC = ToolAnnotations(read_only_hint=True, destructive_hint=False, open_world_hint=False)
GHI = ToolAnnotations(read_only_hint=False, destructive_hint=False, idempotent_hint=True, open_world_hint=False)
TRUONG_NUT = ("id", "tinh_huong", "bot", "muc_tieu", "chap_nhan", "loi_thuong_gap", "ngu_lieu")


# ---------------------------------------------------------------- tiện ích

def cham(noi: str, nut: dict) -> dict:
    """Luật chấm của `engine.Phien.khop_chuoi`, cộng điểm gần đúng. NGHIÊM: cùng nghĩa mà khác
    từ khoá là sai; muốn nới một câu thì thêm vào `chap_nhan` của nút."""
    c = engine.chuan(noi or "")
    diem = 0.0
    for mau in [nut.get("muc_tieu", ""), *(nut.get("chap_nhan") or [])]:
        m = engine.chuan(mau)
        if not m:
            continue
        ti_le = difflib.SequenceMatcher(None, c, m).ratio()
        if m in c or ti_le >= NGUONG:
            return {"ket_qua": "dung", "diem": round(ti_le, 2), "gan_dung": False}
        diem = max(diem, ti_le)
    return {"ket_qua": "sai", "diem": round(diem, 2), "gan_dung": diem >= GAN_DUNG}


def _chu(s: str) -> list[TextContent]:
    return [TextContent(type="text", text=s)]


def _loi(s: str, dang_nhap_lai=False) -> CallToolResult:
    r = CallToolResult(content=_chu(s), is_error=True)
    if dang_nhap_lai:
        # Hai nửa phải có cùng lúc thì ChatGPT mới mở lại trang đăng nhập: `securitySchemes`
        # trên tool VÀ thách thức này trong kết quả lỗi.
        r.meta = {"mcp/www_authenticate": [oauth.thach_thuc("insufficient_scope", "Sign in again with your learner code")]}
    return r


def _nguoi():
    """→ (người, None) hoặc (None, lỗi đòi đăng nhập lại)."""
    n = NGUOI.get(None)
    if not n:
        return None, _loi("Chưa đăng nhập.", dang_nhap_lai=True)
    if not oauth.ma_con_hieu_luc(n["mm"], n["hv"]):
        return None, _loi("Mã học viên không còn dùng được. Kết nối lại bằng mã mới.", dang_nhap_lai=True)
    return n, None


def ds_bai(hv: str) -> list[dict]:
    """Bài đã xuất bản mà học viên này được học — cùng luật với màn chọn bài trên web —
    kèm chỗ đang học. Bài học gần nhất đứng đầu."""
    out = []
    for d in kho.ds_san_pham(chi_xuat_ban=True):
        if not kho.co_quyen(hv, d["ma"])[0]:
            continue
        td = kho.doc_td(hv, d["ma"])
        out.append({"ma": d["ma"], "ten": d.get("ten") or d["ma"], "so_nut": d.get("so_nut", 0),
                    "nut_i": td.get("nut_i", 0), "xong": bool(td.get("xong")),
                    "da_hoc": bool(td.get("luot")), "sua_luc": td.get("sua_luc", "")})
    out.sort(key=lambda x: x["sua_luc"], reverse=True)
    out.sort(key=lambda x: not x["da_hoc"])          # sort ổn định: đã học (mới nhất trước) rồi mới tới chưa học
    return out


def _ngu_canh(lesson: str | None):
    """→ ((người, sản phẩm, giáo trình, bản), None) hoặc (None, CallToolResult lỗi)."""
    n, loi = _nguoi()
    if loi:
        return None, loi
    if not lesson:
        ds = ds_bai(n["hv"])
        if not ds:
            return None, _loi("Bạn chưa được cấp bài nào. Hỏi người phụ trách lớp học.")
        lesson = ds[0]["ma"]
    sp = kho.doc_sp(lesson)
    duoc, _ = kho.co_quyen(n["hv"], lesson)
    if not sp or sp.get("trang_thai") != kho.XUAT_BAN or not duoc:
        return None, _loi(f"Không mở được bài «{lesson}». Gọi list_lessons để xem các bài học viên được học.")
    gt, ban, _ = kho.giao_trinh_cho(n["hv"], lesson)
    if not gt:
        return None, _loi("Bài học chưa có nội dung.")
    return (n, sp, gt, ban), None


def _nut(gt: dict, nut_id: str) -> tuple[int, dict | None]:
    for i, x in enumerate(gt["nut"]):
        if x["id"] == nut_id:
            return i, x
    return -1, None


def _vi_tri(td: dict, ban: int, so_nut: int) -> tuple[int, bool]:
    """Vị trí học tiếp theo con trỏ `nut_i` của bản web. Khác bản, hoặc bản này đã xong →
    học lại từ đầu (luật `kho.ghim_ban`)."""
    if td.get("ban") != ban:
        return 0, False
    if td.get("xong"):
        return 0, True
    return max(0, min(td.get("nut_i", 0), so_nut - 1)), False


# ---------------------------------------------------------------- kiểu dữ liệu

class HoSo(BaseModel):
    model_config = ConfigDict(extra="forbid")
    id: str = Field(min_length=1, pattern=r"\S", description="Opaque profile id, stable per learner.")
    name: str = Field(description="Learner display name.")
    nickname: str = Field(description="Learner display name.")


class Nut(BaseModel):
    id: str
    tinh_huong: str = ""
    bot: str = Field(description="What the teacher says to set up this item; contains muc_tieu verbatim.")
    muc_tieu: str = Field(description="The exact sentence the learner must say.")
    chap_nhan: list[str] = Field(default_factory=list, description="Other accepted phrasings.")
    loi_thuong_gap: list[str] = Field(default_factory=list, description="Common mistakes, for corrections.")
    ngu_lieu: list[str] = Field(default_factory=list)


def _n(x: dict) -> Nut:
    return Nut(**{k: x[k] for k in TRUONG_NUT if x.get(k)})


class SanPham(BaseModel):
    ma: str
    ten: str


class Bai(BaseModel):
    ma: str = Field(description="Lesson code; pass as `lesson` to the other tools.")
    ten: str
    so_nut: int = Field(description="Number of practice items.")
    nut_i: int = Field(description="Index of the item the learner will resume at.")
    xong: bool = Field(description="Learner finished the current version.")
    da_hoc: bool = Field(description="Learner has practised this lesson before.")


class DsBai(BaseModel):
    hoc_vien: str
    bai: list[Bai] = Field(description="Most recently practised first.")


class BaiHoc(BaseModel):
    san_pham: SanPham
    ban: int = Field(description="Course version the learner is pinned to.")
    ten_bai: str
    master_prompt: str = Field(description="Course-specific teaching persona and scope written by the admin.")
    cach_day: str = Field(description="How to run the lesson. Follow it.")
    nut: list[Nut]
    vi_tri: int = Field(description="Index in nut to start from.")
    da_xong_truoc_do: bool = Field(description="True if the learner already finished this version; restart from 0.")
    ket: str = Field(description="Closing line to say after the last item.")


class KetQua(BaseModel):
    node_id: str
    ket_qua: str = Field(description="dung or sai")
    diem: float = Field(description="Similarity to the closest accepted sentence, 0..1.")
    gan_dung: bool = Field(description="Close but not accepted (0.80-0.93): encourage and retry.")
    muc_tieu: str
    chap_nhan: list[str]
    loi_thuong_gap: list[str]
    nut_ke: Nut | None = Field(description="Next item when ket_qua is dung; null at the end of the lesson.")
    het_bai: bool


class LuotNoi(BaseModel):
    node_id: Annotated[str, Field(max_length=40, description="Item id the learner was answering.")]
    learner_said: Annotated[str, Field(max_length=300, description="Exactly what the learner said.")]


class DaLuu(BaseModel):
    da_luu: bool
    trung_lap: bool = Field(description="True if this idempotency_key was already saved; nothing re-recorded.")
    so_luot_moi: int
    tong_nut: int
    vi_tri_tiep: int
    xong: bool


# ---------------------------------------------------------------- tools

@mcp.tool(
    title="Hồ sơ học viên",
    description=("Return the profile represented by this request's authenticated credentials. The opaque id "
                 "is unique within this app and stays the same across token refresh and reconnection."),
    annotations=DOC,
    meta={"openai/profile": True, "securitySchemes": OAUTH},
)
def get_profile() -> Annotated[CallToolResult, HoSo]:
    n, loi = _nguoi()
    if loi:
        return loi
    ten = kho.ten_hv(n["hv"])
    # id theo ID học viên: một người học nhiều bài vẫn là MỘT hồ sơ; sửa tên ở /admin không đổi id
    ho_so = {"id": "hv_" + hashlib.sha256(n["hv"].encode()).hexdigest()[:20], "name": ten, "nickname": ten}
    return CallToolResult(content=_chu(HoSo(**ho_so).model_dump_json()), structured_content=ho_so)


@mcp.tool(
    title="Danh sách bài học",
    description=("List the speaking lessons this learner may practise, most recently practised first, with where "
                 "they will resume. Use when the learner asks what lessons exist or wants to switch lessons."),
    annotations=DOC,
    meta={"securitySchemes": OAUTH},
)
def list_lessons() -> Annotated[CallToolResult, DsBai]:
    n, loi = _nguoi()
    if loi:
        return loi
    ds = ds_bai(n["hv"])
    kq = DsBai(hoc_vien=kho.ten_hv(n["hv"]), bai=[Bai(**{k: d[k] for k in Bai.model_fields}) for d in ds])
    tom = ("; ".join(f"{d['ten']} ({d['ma']})" + (" — đã xong" if d["xong"] else
                                                   f" — đang ở câu {d['nut_i'] + 1}/{d['so_nut']}" if d["da_hoc"] else "")
                     for d in ds) or "Chưa được cấp bài nào.")
    return CallToolResult(content=_chu(tom), structured_content=kq.model_dump(mode="json"))


@mcp.tool(
    title="Bắt đầu bài học",
    description=("Load a speaking lesson: course prompt, teaching rules and every practice item, plus where to "
                 "resume. Use at the start of every practice session, before saying anything about the lesson, "
                 "and when switching lessons. Omit lesson to continue the most recently practised one."),
    annotations=DOC,
    meta={"securitySchemes": OAUTH, "openai/toolInvocation/invoking": "Đang mở bài học…",
          "openai/toolInvocation/invoked": "Đã mở bài học"},
)
def start_lesson(
    lesson: Annotated[str | None, Field(max_length=40, description="Lesson code from list_lessons. Omit to continue the most recent lesson.")] = None,
) -> Annotated[CallToolResult, BaiHoc]:
    nc, loi = _ngu_canh(lesson)
    if loi:
        return loi
    n, sp, gt, ban = nc
    vi_tri, xong_truoc = _vi_tri(kho.doc_td(n["hv"], sp["ma"]), ban, len(gt["nut"]))
    kq = BaiHoc(san_pham=SanPham(ma=sp["ma"], ten=sp.get("ten") or sp["ma"]), ban=ban,
                ten_bai=gt.get("ten", ""), master_prompt=khoi_van(sp), cach_day=CACH_DAY,
                nut=[_n(x) for x in gt["nut"]], vi_tri=vi_tri, da_xong_truoc_do=xong_truoc,
                ket=gt.get("ket", ""))
    tom = (f"Bài «{gt.get('ten', '')}», {len(gt['nut'])} câu. "
           + (f"Học tiếp từ câu {vi_tri + 1}." if vi_tri else "Bắt đầu từ câu 1.")
           + " Dạy theo trường cach_day.")
    return CallToolResult(content=_chu(tom), structured_content=kq.model_dump(mode="json"))


def khoi_van(sp: dict) -> str:
    import khoi
    return khoi.thanh_van(kho.khoi_cho(sp)[0])


@mcp.tool(
    title="Chấm câu nói",
    description=("Grade what the learner just said against the current practice item. Strict: same meaning with "
                 "different key words is wrong. Use after every learner attempt; never grade by yourself. "
                 "Does not save anything."),
    annotations=DOC,
    meta={"securitySchemes": OAUTH},
)
def check_answer(
    lesson: Annotated[str, Field(max_length=40, description="Lesson code being taught (san_pham.ma from start_lesson).")],
    node_id: Annotated[str, Field(max_length=40, description="Id of the item the learner is answering, from start_lesson.")],
    learner_said: Annotated[str, Field(max_length=300, description="Exactly what the learner said, uncorrected.")],
) -> Annotated[CallToolResult, KetQua]:
    nc, loi = _ngu_canh(lesson)
    if loi:
        return loi
    _n_, _sp, gt, _ban = nc
    i, nut = _nut(gt, node_id)
    if not nut:
        return _loi(f"Không có câu «{node_id}» trong bài này. Gọi lại start_lesson để lấy danh sách câu.")
    c = cham(learner_said, nut)
    ke = gt["nut"][i + 1] if c["ket_qua"] == "dung" and i + 1 < len(gt["nut"]) else None
    kq = KetQua(node_id=node_id, **c, muc_tieu=nut["muc_tieu"], chap_nhan=nut.get("chap_nhan", []),
                loi_thuong_gap=nut.get("loi_thuong_gap", []) if c["ket_qua"] == "sai" else [],
                nut_ke=_n(ke) if ke else None, het_bai=c["ket_qua"] == "dung" and ke is None)
    tom = ("Đúng." if c["ket_qua"] == "dung" else "Gần đúng." if c["gan_dung"] else "Chưa đúng.") \
        + (" Hết bài." if kq.het_bai else "")
    return CallToolResult(content=_chu(tom), structured_content=kq.model_dump(mode="json"))


@mcp.tool(
    title="Lưu tiến độ",
    description=("Save this session's graded attempts so the learner resumes where they left off next time. "
                 "Use once at the end of the lesson or when the learner wants to stop. The server re-grades every "
                 "attempt itself; pass them all."),
    annotations=GHI,
    meta={"securitySchemes": OAUTH, "openai/toolInvocation/invoking": "Đang lưu tiến độ…",
          "openai/toolInvocation/invoked": "Đã lưu tiến độ"},
)
def save_progress(
    lesson: Annotated[str, Field(max_length=40, description="Lesson code being taught (san_pham.ma from start_lesson).")],
    idempotency_key: Annotated[str, Field(min_length=8, max_length=80, description="Random id for this save; reuse it when retrying the same save.")],
    attempts: Annotated[list[LuotNoi], Field(max_length=80, description="Every graded attempt this session, in order.")],
) -> Annotated[CallToolResult, DaLuu]:
    nc, loi = _ngu_canh(lesson)
    if loi:
        return loi
    n, sp, gt, ban = nc
    td = kho.doc_td(n["hv"], sp["ma"])
    vi_tri, _ = _vi_tri(td, ban, len(gt["nut"]))
    luot, xa_nhat = [], -1
    for a in attempts:
        i, nut = _nut(gt, a.node_id)
        if not nut:
            continue
        c = cham(a.learner_said, nut)          # chấm lại, không tin nhãn model tự ghi
        luot.append({"luc": kho.bay_gio(), "nut": a.node_id, "nguoi": a.learner_said, "nhan": c["ket_qua"],
                     "ban": ban, "cach": "chatgpt", "giong": c["diem"]})
        if c["ket_qua"] == "dung":
            xa_nhat = max(xa_nhat, i)
    # Con trỏ chỉ tiến, không lùi: model gửi lượt lộn thứ tự hay ôn lại câu cũ thì học viên
    # vẫn giữ chỗ xa nhất đã tới — cùng nghĩa với `nut_i` của bản web
    nut_i = max(vi_tri, xa_nhat + 1)
    xong = nut_i >= len(gt["nut"])
    td, trung = kho.ghi_loat(n["hv"], sp["ma"], ban, luot, nut_i, xong, khoa=idempotency_key)
    tiep, xong = _vi_tri(td, ban, len(gt["nut"]))
    kq = DaLuu(da_luu=True, trung_lap=trung, so_luot_moi=0 if trung else len(luot),
               tong_nut=len(gt["nut"]), vi_tri_tiep=tiep, xong=xong)
    tom = "Đã lưu." + (" Xong cả bài." if xong else f" Lần sau học tiếp từ câu {tiep + 1}.")
    return CallToolResult(content=_chu(tom), structured_content=kq.model_dump(mode="json"))
