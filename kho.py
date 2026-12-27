"""Kho dữ liệu POC: sản phẩm (master prompt + giáo trình đã sinh) và tiến độ học viên.

File JSON phẳng trong `du_lieu/` — soi và sửa tay được bằng mắt, không thêm dependency.
Tiến độ mỗi con ghi dưới khoá theo id con (`khoa_td`, #254) — nhiều đường cùng ghi một tệp.
"""
import contextlib
import functools
import hashlib
import json
import logging
import os
import pathlib
import re
import threading
import time

import khoi
import kien_thuc
import luu_tru

HERE = pathlib.Path(__file__).parent
DU_LIEU = HERE / "du_lieu"
SAN_PHAM = DU_LIEU / "san_pham"
TIEN_DO = DU_LIEU / "tien_do"
NHOM = DU_LIEU / "nhom"        # Master Prompt tầng L1, dùng chung cho nhiều sản phẩm
BAN = DU_LIEU / "ban"          # ảnh chụp bất biến của giáo trình mỗi lần xuất bản

NHAP, XUAT_BAN = "nhap", "xuat_ban"
_log = logging.getLogger("kho")
CHO_DUYET = "cho_duyet"        # #40: giáo viên gửi lên, admin xuất bản hoặc trả lại


def _mkdir():
    if luu_tru.che_do() != "tep":
        return                    # Redis không có thư mục
    SAN_PHAM.mkdir(parents=True, exist_ok=True)
    TIEN_DO.mkdir(parents=True, exist_ok=True)
    BAN.mkdir(parents=True, exist_ok=True)
    NHOM.mkdir(parents=True, exist_ok=True)
    (DU_LIEU / "quyen").mkdir(parents=True, exist_ok=True)
    (DU_LIEU / "ma_moi").mkdir(parents=True, exist_ok=True)
    (DU_LIEU / "hoc_vien").mkdir(parents=True, exist_ok=True)


def an_toan(s: str) -> str:
    """Chuỗi bất kỳ → tên file an toàn.

    Tên học viên là tiếng Việt có dấu, mà lọc về ASCII thì "Bé An" và "Bê Ăn" ra cùng một
    tên — hai người đè tiến độ của nhau, im lặng. Nên hễ có ký tự bị thay là gắn thêm băm
    của chuỗi GỐC.
    """
    goc = (s or "").strip()
    sach = re.sub(r"[^A-Za-z0-9_-]+", "-", goc).strip("-")[:40]
    if sach == goc:
        return sach or "khong-ten"
    bam = hashlib.sha1(goc.encode()).hexdigest()[:6]
    return f"{sach or 'x'}-{bam}"


def bay_gio() -> str:
    return time.strftime("%Y-%m-%d %H:%M:%S")


def _ghi_json(p: pathlib.Path, d: dict):
    """Ghi nguyên tử: file tạm cùng thư mục rồi `os.replace`.

    `write_text` thẳng thì tiến trình chết giữa chừng để lại JSON cụt. Với tiến độ thì mất
    một học viên, còn với sản phẩm thì `ds_san_pham` `continue` bỏ qua im lặng ⇒ **sản phẩm
    biến mất khỏi danh sách** mà không ai biết vì sao.
    """
    luu_tru.ghi(p, DU_LIEU, json.dumps(d, ensure_ascii=False, indent=1))   # nguyên tử ở cả hai chế độ


# Mọi lần đụng dữ liệu đi qua bốn hàm này, KHÔNG gọi thẳng `Path.exists/read_text/unlink/glob`:
# ở chế độ Redis, đường dẫn chỉ là tên khoá, trên đĩa không có gì cả.

def _co(p: pathlib.Path) -> bool:
    return luu_tru.co(p, DU_LIEU)


def _doc(p: pathlib.Path) -> str:
    s = luu_tru.doc(p, DU_LIEU)
    if s is None:
        raise FileNotFoundError(str(p))
    return s


def _xoa(p: pathlib.Path) -> bool:
    return luu_tru.xoa(p, DU_LIEU)


def _ds(thu_muc: pathlib.Path, mau: str = "*.json") -> list[pathlib.Path]:
    return luu_tru.ds(thu_muc, DU_LIEU, mau)


def _doc_het(thu_muc: pathlib.Path, mau: str = "*.json") -> list[tuple[pathlib.Path, str | None]]:
    """(đường, nội dung) của mọi tệp trong một thư mục. Ở chế độ Redis là MỘT lệnh MGET:
    đọc từng tệp là N vòng mạng mỗi lần admin mở bảng Tiến độ."""
    ps = _ds(thu_muc, mau)
    return list(zip(ps, luu_tru.doc_nhieu(ps, DU_LIEU)))


# ---------------------------------------------------------------- sản phẩm

# #331: ba số AiiLab nhập tay cho từng khoá ở /admin → (tên hiện ra, nhỏ nhất, lớn nhất). Tất cả tuỳ chọn.
SO_KHOA = {"tuoi_tu": ("Tuổi từ", 1, 99), "tuoi_den": ("Tuổi đến", 1, 99), "phut_buoi": ("Phút mỗi buổi", 1, 240)}


def chuan_so_khoa(sp: dict, cu: dict | None = None) -> tuple[dict, str]:
    """Ba số của `SO_KHOA` có trong `sp` → ({trường: số | None}, lỗi). Trống (None, "") = xoá số đã nhập. `cu` = bản đang lưu,
    để so tuổi từ / đến cả khi chỉ gửi một đầu."""
    ra = {}
    for k, (ten, nho, lon) in SO_KHOA.items():
        if k not in sp:
            continue
        v = sp[k]
        if v is None or v == "":
            ra[k] = None
        elif isinstance(v, bool) or not isinstance(v, int) or not nho <= v <= lon:
            return {}, f"{ten}: số nguyên từ {nho} đến {lon}, hoặc để trống"
        else:
            ra[k] = v
    if "tuoi_tu" in ra or "tuoi_den" in ra:
        tu, den = ({**(cu or {}), **ra}.get(k) for k in ("tuoi_tu", "tuoi_den"))
        if tu is not None and den is not None and tu > den:
            return {}, "Tuổi từ không được lớn hơn tuổi đến"
    return ra, ""


def ds_san_pham(chi_xuat_ban=False) -> list[dict]:
    """Danh sách sản phẩm, KHÔNG kèm giáo trình (cho nhẹ). Mới sửa xếp trước."""
    _mkdir()
    import ngay_hoc              # nạp muộn: ngay_hoc → goi_prompt → kho
    out = []
    for p, chu in _doc_het(SAN_PHAM):
        try:
            d = json.loads(chu)
        except Exception as e:
            # Bỏ qua im lặng thì sản phẩm biến mất khỏi danh sách mà không ai biết vì sao.
            out.append({"ma": p.stem, "ten": f"⚠ FILE HỎNG — {e}", "trang_thai": "hong",
                        "so_nut": 0, "sua_luc": ""})
            continue
        if chi_xuat_ban and d.get("trang_thai") != XUAT_BAN:
            continue
        gt = d.get("giaotrinh") or {}
        out.append({"ma": d.get("ma"), "ten": d.get("ten"), "trang_thai": d.get("trang_thai", NHAP),
                    "so_nut": len(gt.get("nut", [])), "so_ngay": ngay_hoc.ngay_cua(d, {})[1], "sua_luc": d.get("sua_luc", ""),
                    # bài luyện nói (kịch bản bản 1) hay kịch bản kiến thức: web giọng nói chỉ chạy được loại đầu
                    "kieu": "kien_thuc" if kien_thuc.la_kien_thuc(d) else ("goi_prompt" if d.get("kieu") == "goi_prompt" else "noi"),
                    "tu_khoa": d.get("tu_khoa") or [],      # gói giáo trình: «German», «tiếng Đức» → đúng khoá
                    # #331: Ba Mẹ chọn khoá theo môn / độ tuổi / thời lượng — chưa nhập là None, không suy từ `doi_tuong`
                    "nhom": d.get("nhom") or None, **{k: d.get(k) for k in SO_KHOA},
                    "linh_vuc": d.get("linh_vuc"), "ngon_ngu_nguon": d.get("ngon_ngu_nguon"),
                    "ngon_ngu_ho_tro": d.get("ngon_ngu_ho_tro") or [],
                    # #40: ai soạn, và lần thẩm định cuối (không kèm chi tiết cho nhẹ)
                    "tac_gia": d.get("tac_gia"), "tac_gia_ten": d.get("tac_gia_ten"),
                    "tham_dinh": {k: (d.get("tham_dinh") or [{}])[-1].get(k)
                                  for k in ("ket_luan", "phien_ban", "luc")} if d.get("tham_dinh") else None})
    return sorted(out, key=lambda d: d.get("sua_luc", ""), reverse=True)


def doc_sp(ma: str) -> dict | None:
    _mkdir()
    p = SAN_PHAM / f"{an_toan(ma)}.json"
    if not _co(p):
        return None
    try:
        return json.loads(_doc(p))
    except Exception as e:
        raise ValueError(f"File sản phẩm «{p.name}» hỏng, không đọc được: {e}") from e


def ghi_sp(d: dict) -> dict:
    _mkdir()
    d.setdefault("trang_thai", NHAP)
    d.setdefault("giaotrinh", None)
    d["sua_luc"] = bay_gio()
    _ghi_json(SAN_PHAM / f"{an_toan(d['ma'])}.json", d)
    return d


def xoa_sp(ma: str) -> tuple[bool, int]:
    """Xoá sản phẩm VÀ tiến độ của nó → (đã xoá sản phẩm?, số tiến độ đã xoá).

    Bỏ lại tiến độ thì bảng *Tiến độ* của admin hiện học viên của một sản phẩm không còn
    tồn tại, và càng dùng càng rác.
    """
    _mkdir()
    p = SAN_PHAM / f"{an_toan(ma)}.json"
    co = _co(p)
    if co:
        _xoa(p)
    n = 0
    for q in _ds(TIEN_DO, f"*__{an_toan(ma)}.json"):
        _xoa(q)
        n += 1
    for q in _ds(BAN, f"{an_toan(ma)}__*.json"):
        _xoa(q)               # ảnh chụp cũng là rác nếu sản phẩm không còn
    xoa_con_tro_sp(ma)        # #114: con trỏ phiên của khoá không còn nghĩa
    return co, n


# ---------------------------------------------------------------- nhóm sản phẩm (L1)

def ds_nhom() -> list[dict]:
    _mkdir()
    out = []
    for p, chu in _doc_het(NHOM):
        try:
            d = json.loads(chu)
        except Exception as e:
            out.append({"ma": p.stem, "ten": f"⚠ FILE HỎNG — {e}", "so_khoi": 0, "hong": True})
            continue
        out.append({"ma": d.get("ma"), "ten": d.get("ten"), "so_khoi": len(d.get("khoi") or [])})
    return sorted(out, key=lambda d: d.get("ma") or "")


def mon_theo_nhom() -> dict[str, dict]:
    """#331: {mã nhóm: {ma, ten}} — môn học hiện cho Ba Mẹ. Đọc MỘT lần cho cả danh sách khoá; nhóm hỏng / không tên thì không có."""
    return {n["ma"]: {"ma": n["ma"], "ten": n["ten"]} for n in ds_nhom()
            if n.get("ma") and n.get("ten") and not n.get("hong")}


def doc_nhom(ma: str) -> dict | None:
    _mkdir()
    p = NHOM / f"{an_toan(ma)}.json"
    if not _co(p):
        return None
    try:
        return json.loads(_doc(p))
    except Exception as e:
        raise ValueError(f"File nhóm «{p.name}» hỏng, không đọc được: {e}") from e


def ghi_nhom(d: dict) -> dict:
    _mkdir()
    d.setdefault("khoi", [])
    d["sua_luc"] = bay_gio()
    _ghi_json(NHOM / f"{an_toan(d['ma'])}.json", d)
    return d


def khoi_cho(sp: dict) -> tuple[list[dict], list[str]]:
    """Bộ khối cuối cùng của một sản phẩm → (khối, ghi chú nguồn từng khối).

    Sản phẩm chỉ có `master_prompt` chuỗi (mọi sản phẩm sinh trước 23/09) vẫn chạy: chuỗi
    đó vào khối `SCOPE`, phần còn lại kế thừa từ nhóm. Không đoán chia nó thành 10 khối —
    cắt văn xuôi bằng máy chỉ tạo ra khối sai chỗ mà trông như thật.
    """
    l2 = list(sp.get("khoi") or [])
    # Chuỗi cũ chỉ nhường chỗ khi có khối SCOPE THẬT SỰ thay nó. Trước đây chỉ cần `khoi`
    # không rỗng là chuỗi bị bỏ — mà `/admin` vẫn hiện ô Master Prompt to đùng, nên admin
    # thêm một khối TONE rồi sửa ô đó cả buổi mà bài sinh ra không đổi gì.
    # Codex P1 #30: khối SCOPE để INHERIT (nhường nhóm) không phải «SCOPE thật» — `hop_nhat` bỏ qua nó, nên chuỗi cũ phải giữ.
    if not any((k.get("loai") or "").upper() == "SCOPE" and (k.get("ke_thua") or "").upper() != "INHERIT"
               and (k.get("noi_dung") or "").strip() for k in l2 if isinstance(k, dict)):
        l2 += khoi.tu_chuoi(sp.get("master_prompt") or "")
    nh = doc_nhom(sp.get("nhom") or "") if sp.get("nhom") else None
    return khoi.hop_nhat((nh or {}).get("khoi") or [], l2)


# ---------------------------------------------------------------- bản đã xuất bản

def _p_ban(ma: str, n: int) -> pathlib.Path:
    return BAN / f"{an_toan(ma)}__{n}.json"


def doc_ban(ma: str, n: int) -> dict | None:
    """Ảnh chụp giáo trình của bản `n`, hoặc None nếu không có."""
    _mkdir()
    p = _p_ban(ma, n)
    if not _co(p):
        return None
    try:
        return json.loads(_doc(p))
    except Exception:
        return None            # ảnh chụp hỏng thì coi như không có, người gọi rơi về bản sống


def _chup_ban(sp: dict, n: int) -> dict:
    d = {"ma": sp["ma"], "ban": n, "luc": bay_gio(), "giaotrinh": sp["giaotrinh"]}
    _ghi_json(_p_ban(sp["ma"], n), d)
    return d


def bao_dam_ban(sp: dict) -> int:
    """Số bản hiện hành của một sản phẩm ĐÃ XUẤT BẢN, tự vá cho sản phẩm cũ.

    Sản phẩm sinh trước 23/09 không có trường `ban` và không có ảnh chụp nào. Nếu chỉ trả 0
    thì học viên đang học chúng vẫn không được ghim gì cả — tức lỗi này còn nguyên với đúng
    những người đang học dở. Nên gặp sản phẩm đã xuất bản mà chưa đánh số thì **chụp ngay
    nội dung hiện tại thành bản 1**, rồi mọi thứ về sau đi đúng đường.
    """
    n = sp.get("ban") or 0
    if n:
        if not _co(_p_ban(sp["ma"], n)):
            _chup_ban(sp, n)          # file ảnh chụp bị xoá tay: dựng lại từ bản sống
        return n
    if sp.get("trang_thai") != XUAT_BAN or not (sp.get("giaotrinh") or {}).get("nut"):
        return 0
    sp["ban"] = 1
    _chup_ban(sp, 1)
    ghi_sp(sp)
    return 1


def xuat_ban(ma: str) -> dict:
    """Xuất bản: tăng số bản, chụp ảnh bất biến, rồi mới bật trạng thái.

    Ảnh chụp phải nằm trên đĩa TRƯỚC khi sản phẩm mang số bản mới — ngược lại thì có một
    khoảnh khắc sản phẩm khai `ban = 3` mà không có bản 3 nào, và học viên vào đúng lúc đó
    bị ghim vào một con số trỏ đi đâu không biết.
    """
    sp = doc_sp(ma)
    if not sp:
        raise ValueError(f"Không có sản phẩm «{ma}»")
    n = (sp.get("ban") or 0) + 1
    _chup_ban(sp, n)
    sp["ban"], sp["trang_thai"] = n, XUAT_BAN
    return ghi_sp(sp)


def giao_trinh_cho(hv: str, ma: str) -> tuple[dict | None, int, bool]:
    """Giáo trình mà học viên này phải nhận → (giáo trình, số bản, có bản mới hơn không).

    Đây là chỗ thực thi luật ghim: đang học dở thì nhận đúng bản đã ghim, dù admin đã xuất
    bản bản mới. Học xong rồi mới được nhấc lên bản mới nhất.
    """
    sp = doc_sp(ma)
    if not sp or not (sp.get("giaotrinh") or {}).get("nut"):
        return None, 0, False
    moi = bao_dam_ban(sp)
    td = doc_td(hv, ma) if hv else {}
    ghim = td.get("ban") or 0
    if ghim == moi and not td.get("xong"):
        # Codex P1 #25: đang học dở ĐÚNG bản mới nhất ⇒ vẫn là ẢNH CHỤP bản đó, không phải bản sống — sửa nút / luật trên sản phẩm
        # đã xuất bản (sua_nut, luat_ghi không tăng `ban`) không được đổi bài dưới chân người đang học. Mất ảnh chụp ⇒ bản sống.
        anh = doc_ban(ma, ghim)
        return (anh or sp)["giaotrinh"], moi, False
    if not ghim or td.get("xong") or ghim > moi:     # chưa học / học xong / học thử giáo viên (số bản giả 10^7+…): bản sống
        return sp["giaotrinh"], moi, False
    anh = doc_ban(ma, ghim)
    if not anh:
        # Ảnh chụp mất (xoá tay, đĩa hỏng). Rơi về bản sống là đúng — nhưng người gọi phải
        # biết để nói ra, vì đây chính là tình huống bài đổi dưới chân người học.
        return sp["giaotrinh"], moi, True
    return anh["giaotrinh"], ghim, True


# #254: tệp tiến độ một con được nhiều đường ghi (trang học, nói chuyện, MCP/ChatGPT, gói giáo trình) — mỗi đường ĐỌC–SỬA–GHI cả tệp,
# hai đường sát nhau thì bên ghi sau đè mất phần bên kia vừa ghi. Mọi đường ghi tiến độ đi qua `khoa_td(<id con>)`: khoá loại trừ
# `luu_tru.khoa` (Redis `SET NX` trên Vercel — nhiều instance; chế độ tệp: tệp khoá tạo nguyên tử, chặn cả tiến trình khác lẫn luồng).
# Khoá theo ID CON (không theo bài): một con hiếm khi học hai bài cùng lúc, và đường xoá/gộp người học đụng mọi tệp của con đó.
# Gọi lồng được trong CÙNG luồng (khối ngoài đọc–tính rồi gọi hàm ghi): lần lồng không lấy khoá lần hai — lấy lại sẽ tự chờ chính
# mình tới hết hạn. Lồng chỉ đúng khi khối ngoài KHÔNG tự ghi bản `d` nó đã đọc trước lời gọi trong (vd. `ham` của `sua_td` không được
# gọi hàm ghi tiến độ của cùng con: `sua_td` ghi `d` sau `ham`, đè mất phần lời gọi trong vừa ghi).
_TD_GIU = threading.local()


@contextlib.contextmanager
def khoa_td(hv: str):
    """Giữ khoá tiến độ của con `hv` quanh một đoạn ĐỌC–SỬA–GHI (`doc_td` … `_ghi_td`). Đoạn được khoá phải ngắn (không gọi AI/mạng
    chậm bên trong) — quá `luu_tru.KHOA_HET_S` thì khoá tự hết hạn."""
    giu = _TD_GIU.__dict__.setdefault("ds", set())
    k = an_toan(hv or "")
    if k in giu:
        yield
        return
    cm = luu_tru.khoa(k, tien_to="khoa-td:")
    try:
        cm.__enter__()
    except RuntimeError:                  # quá KHOA_CHO_S: vẫn RuntimeError (route trả 503 «đang bận») nhưng không lộ id con
        raise RuntimeError("Tiến độ của con đang được ghi — thử lại sau vài giây") from None
    giu.add(k)
    try:
        yield
    finally:
        giu.discard(k)
        cm.__exit__(None, None, None)     # nhả khoá (so-và-xoá theo token) — lỗi trong khối vẫn lan ra như thường


def _ghi_td(hv: str, ma: str, d: dict):
    """Ghi CẢ bản ghi tiến độ (đã đọc–sửa trong `khoa_td(hv)`, hoặc ghi đè toàn bộ như đặt lại học thử) — luôn dưới khoá của con."""
    with khoa_td(hv):
        _ghi_json(_p_td(hv, ma), d)


def khoa_theo_con(f):
    """Bọc một hàm ghi tiến độ `f(hv, ma, …)` trong `khoa_td(hv)` — đọc–sửa–ghi của nó thành một khối (#254)."""
    @functools.wraps(f)
    def boc(hv, *a, **kw):
        if not hv:
            return f(hv, *a, **kw)        # thiếu id: hàm tự từ chối/ghi log, không có tệp nào để khoá
        with khoa_td(hv):
            return f(hv, *a, **kw)
    return boc


@khoa_theo_con
def ghim_ban(hv: str, ma: str, n: int):
    """Ghi số bản vào tiến độ. Chỉ ghi khi CHƯA ghim, hoặc khi học viên đã học xong bản cũ."""
    if not hv or not ma or not n:
        return
    d = doc_td(hv, ma)
    if d.get("ban") and not d.get("xong"):
        return
    _sang_ban(d, n)
    d["ban"], d["sua_luc"] = n, bay_gio()
    if d.get("xong"):                 # sang bản mới là học lại từ đầu, không giữ cờ xong cũ
        d["xong"], d["nut_i"] = False, 0
    _ghi_td(hv, ma, d)


THEO_BAN = {"nang_luc": dict, "on_tap": list, "loi_hay_mac": dict}


def _sang_ban(d: dict, ban: int):
    """Codex P1 #25: sang BẢN MỚI thì trạng thái học gắn với id nút của bản cũ (năng lực, hàng đợi Leitner, lỗi hay mắc) cất vào
    `cu[<bản cũ>]` rồi đặt rỗng — không thì `den_han_on` kích phần ôn trỏ vào nút đã đổi / không còn. Lượt (`luot`, mang `ban`) và
    điểm buổi (`diem`) là lịch sử, giữ nguyên. Cùng bản (học lại) thì không đụng."""
    cu = d.get("ban")
    if not cu or cu == ban:
        return
    d.setdefault("cu", {})[str(cu)] = {k: d.get(k) or f() for k, f in THEO_BAN.items()}
    for k, f in THEO_BAN.items():
        d[k] = f()


# ---------------------------------------------------------------- tiến độ

def _p_td(hv: str, ma: str) -> pathlib.Path:
    return TIEN_DO / f"{an_toan(hv)}__{an_toan(ma)}.json"


# Con trỏ phiên (#85): "đã chấm ĐÚNG tới nút i" của bài nói, sống ngắn. `nut_i` đã lưu chỉ nhích khi
# `save_progress` (#83 cố ý lưu thưa), nên ChatGPT bỏ `node_id` thì phải có chỗ nhớ nút kế giữa hai lần
# lưu. KHÔNG phải tiến độ: không lượt, không Leitner, không ảnh hưởng `nut_i`. Đường là HÀM của DU_LIEU.
CON_TRO_HAN_GIO = 12


def _p_con_tro(hv: str, ma: str) -> pathlib.Path:
    return DU_LIEU / "con_tro" / f"{an_toan(hv)}__{an_toan(ma)}.json"


def co_con_tro(hv: str, ma: str) -> bool:
    """Đã từng chấm đúng một câu qua ChatGPT/Claude (kể cả chưa kịp `save_progress`, kể cả con trỏ đã hết hạn dùng)."""
    return _co(_p_con_tro(hv, ma))


def doc_con_tro(hv: str, ma: str, ban: int) -> int:
    """Chỉ số nút kế sau nút xa nhất đã chấm đúng; 0 nếu không có / hết hạn / khác bản / hỏng."""
    p = _p_con_tro(hv, ma)
    try:
        if not _co(p):
            return 0
        d = json.loads(_doc(p))
        if d.get("ban") != ban:
            return 0
        if time.time() - time.mktime(time.strptime(d["luc"], "%Y-%m-%d %H:%M:%S")) > CON_TRO_HAN_GIO * 3600:
            return 0
        return max(0, int(d["i"]))
    except Exception:
        return 0


_GIU = object()


def ghi_con_tro(hv: str, ma: str, ban: int, i: int, ke=_GIU):
    """`ke` = (số buổi, id nút KẾ TIẾP trong buổi) sau lần chấm đúng gần nhất — check_answer thiếu node_id dùng nó (Codex P1 #143:
    không thì bỏ qua các nút không phải câu mới S1–S4, S6–S8). Không truyền `ke` thì giữ giá trị cũ (cùng bản); None = xoá."""
    d = {"i": int(i), "ban": ban, "luc": bay_gio()}
    if ke is _GIU:
        ke = doc_buoi_ke(hv, ma, ban)
    if ke:
        d["ke"] = [int(ke[0]), str(ke[1])]
    _ghi_json(_p_con_tro(hv, ma), d)


def doc_buoi_ke(hv: str, ma: str, ban: int) -> tuple[int, str] | None:
    """(số buổi, id nút kế tiếp) ghi bởi check_answer; None nếu không có / hết hạn / khác bản."""
    p = _p_con_tro(hv, ma)
    try:
        if not _co(p):
            return None
        d = json.loads(_doc(p))
        if d.get("ban") != ban or not d.get("ke"):
            return None
        if time.time() - time.mktime(time.strptime(d["luc"], "%Y-%m-%d %H:%M:%S")) > CON_TRO_HAN_GIO * 3600:
            return None
        return int(d["ke"][0]), str(d["ke"][1])
    except Exception:
        return None


def xoa_con_tro(hv: str, ma: str) -> bool:
    """Xoá con trỏ phiên (#114). MỌI đường đặt lại / học lại từ đầu phải gọi: con trỏ còn sống thì
    `max(nut_i, con trỏ)` đưa người học về lại câu cũ dù tiến độ đã về 0."""
    return _xoa(_p_con_tro(hv, ma))


def xoa_con_tro_sp(ma: str) -> int:
    """Xoá con trỏ của MỌI học viên trên một khoá (xoá khoá) → số con trỏ đã xoá."""
    n = 0
    for q in _ds(DU_LIEU / "con_tro", f"*__{an_toan(ma)}.json"):
        _xoa(q)
        n += 1
    return n


# ---------------------------------------------------------------- khoá đang học (#153 → #275)
#
# #275 (Nghi 21/12): một con học NHIỀU khoá cùng lúc. Bản ghi `dang_hoc/<hv>.json` = {ds:[mã…] theo thứ tự thêm, gan: mã học gần
# nhất, luc}. «Khoá đang chọn» cũ (`khoa_chon/<hv>.json`, một mã) = khoá học gần nhất: `doc_khoa_chon` / `ghi_khoa_chon` giữ tên
# và nghĩa cho MCP `select_course`, web `/chon-khoa`, `/phu-huynh` và app bản cũ — chọn khoá giờ là THÊM khoá + đặt làm gần nhất,
# không bỏ khoá khác. Di trú lười: con chưa có `dang_hoc` mà có `khoa_chon` ⇒ `ds = [khoa_chon]` (đọc không ghi).
# Tệp `khoa_chon` vẫn ghi theo khoá gần nhất để bản máy chủ cũ (quay lui) đọc đúng.
# Không phải quyền: mỗi lần dùng vẫn kiểm `co_quyen` + đã xuất bản; khoá bị gỡ thì rơi về khoá học gần nhất.

def _p_khoa_chon(hv: str) -> pathlib.Path:
    return DU_LIEU / "khoa_chon" / f"{an_toan(hv)}.json"


def _p_dang_hoc(hv: str) -> pathlib.Path:
    return DU_LIEU / "dang_hoc" / f"{an_toan(hv)}.json"


class TepHong(luu_tru.LoiLuu):
    """Tệp có trong kho mà nội dung không phải một đối tượng JSON."""


DOC_LAI_CHO = (0.03, 0.06)     # giây chờ trước mỗi lần đọc lại
DOC_LAI_HAN = 2.0              # một lần đọc đã treo lâu hơn mức này (Redis hết giờ) thì không đọc lại nữa


def _doc_chac(p: pathlib.Path, hv: str) -> dict | None:
    """#289 đọc tệp JSON của con `hv`, phân biệt «chưa có» với «có mà đọc lỗi». None = tệp KHÔNG tồn tại. Đọc lỗi thì đọc lại vài chục ms
    sau; vẫn lỗi ⇒ LoiLuu (API: 503 `kho_loi`), JSON hỏng ⇒ TepHong. Lời lỗi không mang id con (id chỉ nằm trong log)."""
    t0, loi = time.monotonic(), None
    for cho in (0.0, *DOC_LAI_CHO):
        if cho:
            if time.monotonic() - t0 > DOC_LAI_HAN:
                break
            time.sleep(cho)
        try:
            if not _co(p):
                return None
            chu = _doc(p)
        except KhongThay:                           # cửa cách ly gia đình: không phải lỗi kho
            raise
        except Exception as e:                      # đĩa / Redis / mạng (httpx) lỗi
            loi = e
            continue
        try:
            d = json.loads(chu)
        except ValueError:
            d = None
        if isinstance(d, dict):
            return d
        loi = TepHong("nội dung không phải đối tượng JSON")
    hong = isinstance(loi, TepHong)
    _log.warning("%s %s của con %s: %s", "tệp hỏng" if hong else "đọc lỗi", p.parent.name, an_toan(hv), loi if hong else type(loi).__name__)
    raise (TepHong if hong else luu_tru.LoiLuu)("Kho dữ liệu tạm lỗi — thử lại sau ít phút") from loi


def _doc_khoa_chon_cu(hv: str, chac: bool = False) -> str | None:
    """`khoa_chon` cũ. `chac` = đọc lỗi thì ném LoiLuu (không coi là «chưa chọn»); tệp hỏng hẳn thì vẫn là chưa chọn."""
    if not hv:
        return None
    try:
        return (_doc_chac(_p_khoa_chon(hv), hv) or {}).get("ma")
    except (TepHong, KhongThay):
        return None
    except luu_tru.LoiLuu:
        if chac:
            raise
        return None


def _doc_dh(hv: str) -> dict:
    """{ds, gan} đã chuẩn hoá. CHỈ khi con chưa có tệp `dang_hoc` mới suy từ `khoa_chon` (di trú lười). Tệp có mà đọc lỗi ⇒ LoiLuu, không
    trả danh sách đoán: `them_khoa` / `ngung_khoa` ghi đè theo danh sách này nên đoán sai là con mất khoá (#289)."""
    if not hv:
        return {"ds": [], "gan": None}
    try:
        d = _doc_chac(_p_dang_hoc(hv), hv)
    except KhongThay:                               # con nhà khác: không thấy gì (đường ghi tự ném lỗi ở cửa)
        return {"ds": [], "gan": None}
    if d is None:
        cu = _doc_khoa_chon_cu(hv, chac=True)
        return {"ds": [cu] if cu else [], "gan": cu}
    ds = []
    for m in d.get("ds") or []:
        if isinstance(m, str) and m and m not in ds:
            ds.append(m)
    gan = d.get("gan") if d.get("gan") in ds else (ds[-1] if ds else None)
    return {"ds": ds, "gan": gan}


def _ghi_dh(hv: str, ds: list[str], gan: str | None):
    _ghi_json(_p_dang_hoc(hv), {"ds": ds, "gan": gan, "luc": bay_gio()})
    if gan:                                         # bản máy chủ cũ (quay lui) vẫn đọc đúng khoá gần nhất
        if _doc_khoa_chon_cu(hv) != gan:
            _ghi_json(_p_khoa_chon(hv), {"ma": gan, "luc": bay_gio()})
    else:
        _xoa(_p_khoa_chon(hv))


@contextlib.contextmanager
def _khoa_dh(hv: str):
    """Khoá đoạn ĐỌC–SỬA–GHI danh sách khoá đang học của con `hv` (hai máy thêm / ngừng / đổi khoá cùng lúc không đè nhau).
    Chờ bằng `time.sleep` ⇒ gọi từ luồng, không từ event loop. Bận quá lâu ⇒ RuntimeError không lộ id con."""
    cm = luu_tru.khoa(an_toan(hv or ""), tien_to="dang-hoc:")
    try:
        cm.__enter__()
    except RuntimeError:
        raise RuntimeError("Danh sách khoá của con đang được ghi — thử lại sau vài giây") from None
    try:
        yield
    finally:
        cm.__exit__(None, None, None)


def doc_dang_hoc(hv: str) -> list[str]:
    """Mã các khoá con đang học, theo thứ tự thêm."""
    return _doc_dh(hv)["ds"]


def co_dang_hoc(hv: str) -> bool:
    """Con đã có bản ghi khoá đang học (kể cả danh sách rỗng sau khi ngừng hết) hoặc bản `khoa_chon` cũ — tức là đã từng chọn khoá.
    Chưa từng ⇒ đường học được rơi về khoá học gần nhất theo tiến độ (con học qua ChatGPT từ trước)."""
    return bool(hv) and (_co(_p_dang_hoc(hv)) or _doc_khoa_chon_cu(hv, chac=True) is not None)


def doc_khoa_chon(hv: str) -> str | None:
    """Khoá học gần nhất trong danh sách đang học (None khi chưa có khoá nào)."""
    return _doc_dh(hv)["gan"]


def them_khoa(hv: str, ma: str, gan: bool = True) -> bool:
    """Thêm `ma` vào danh sách đang học (đã có thì giữ chỗ cũ); `gan` = đặt làm khoá học gần nhất. → True nếu có đổi."""
    if not hv or not ma:
        return False
    with _khoa_dh(hv):
        d = _doc_dh(hv)
        ds, g = list(d["ds"]), d["gan"]
        if ma not in ds:
            ds.append(ma)
        if gan or not g:
            g = ma
        if ds == d["ds"] and g == d["gan"] and _co(_p_dang_hoc(hv)):
            return False
        _ghi_dh(hv, ds, g)
        return True


def ngung_khoa(hv: str, ma: str) -> bool:
    """Bỏ `ma` khỏi danh sách đang học → True nếu vừa bỏ. Tiến độ GIỮ NGUYÊN (thêm lại là học tiếp)."""
    if not hv or ma not in _doc_dh(hv)["ds"]:
        return False
    with _khoa_dh(hv):
        d = _doc_dh(hv)
        if ma not in d["ds"]:
            return False
        ds = [m for m in d["ds"] if m != ma]
        _ghi_dh(hv, ds, d["gan"] if d["gan"] != ma else (ds[-1] if ds else None))
        return True


def dat_khoa_gan(hv: str, ma: str) -> bool:
    """Con vừa học `ma` (phải đang trong danh sách) ⇒ đặt làm khoá học gần nhất. Không đổi thì không ghi (và không lấy khoá)."""
    d = _doc_dh(hv)
    if not hv or ma not in d["ds"] or d["gan"] == ma:
        return False
    with _khoa_dh(hv):
        d = _doc_dh(hv)
        if ma not in d["ds"] or d["gan"] == ma:
            return False
        _ghi_dh(hv, d["ds"], ma)
        return True


def ghi_khoa_chon(hv: str, ma: str) -> bool:
    """Chọn khoá (MCP `select_course`, web, app bản cũ) = THÊM vào danh sách đang học + đặt làm khoá gần nhất (#275).
    → True nếu vừa đổi. Chọn lại đúng khoá gần nhất thì không ghi (ghi trùng an toàn)."""
    if not hv or not ma:
        return False
    if doc_khoa_chon(hv) == ma:
        return False
    return them_khoa(hv, ma, gan=True)


# ---------------------------------------------------------------- bài xếp loại đang làm (#153)
#
# Placement Test chạy qua MCP (`placement_start` / `placement_answer`): serverless không giữ RAM
# giữa hai lần gọi, nên trạng thái `xep_loai.PhienXepLoai` nằm ở kho, mỗi học viên một bản.

def _p_xep_loai(hv: str) -> pathlib.Path:
    return DU_LIEU / "xep_loai" / f"{an_toan(hv)}.json"


def doc_xep_loai(hv: str) -> dict | None:
    p = _p_xep_loai(hv)
    try:
        return json.loads(_doc(p)) if hv and _co(p) else None
    except Exception:
        return None


def ghi_xep_loai(hv: str, d: dict):
    if hv:
        _ghi_json(_p_xep_loai(hv), {**d, "sua_luc": bay_gio()})


def _td_rong() -> dict:
    """Bản ghi tiến độ rỗng. Phải là HÀM, không phải hằng số: list và dict trong một hằng
    số là đối tượng dùng chung, `append` vào đó sửa luôn hằng số cho mọi lần gọi sau —
    bộ test bắt được đúng cái này (số lượt cộng dồn giữa các test)."""
    return {"nut_i": 0, "xong": False, "ban": 0, "luot": [],
            # Student State (tầng L4 của mô hình prompt 6 tầng trong FRD mục 2.3)
            "nang_luc": {},      # mã nút → dang_luyen|da_dat|can_on
            "loi_hay_mac": {},   # mô tả lỗi → số lần mắc
            "on_tap": [],        # hàng đợi Leitner: [{nut, hop, den_ngay}]
            "diem": []}          # lịch sử chấm cuối bài


def da_hoc(td: dict) -> bool:
    """#292: con đã trả lời ít nhất một câu của khoá, theo tiến độ `td` — đúng hay sai, trong app hay qua ChatGPT/Claude. Không chỉ nhìn `luot`:
    câu của nút tổng hợp (chào, từ mới…) trong app và câu nói chưa đạt với Rob không thành lượt, chỉ nằm ở buổi đang dở."""
    if td.get("luot") or td.get("xong") or td.get("nut_i") or td.get("noi_chuyen_xong"):
        return True
    b, nc = td.get("buoi_dang"), td.get("noi_chuyen")
    if isinstance(b, dict) and (b.get("i") or b.get("sai")):
        return True
    return isinstance(nc, dict) and bool(nc.get("xong") or nc.get("sai") or any(t.get("vai") == "con" for t in nc.get("tin") or []))


def doc_td(hv: str, ma: str) -> dict:
    _mkdir()
    p = _p_td(hv, ma)
    if _co(p):
        try:
            return {**_td_rong(), **json.loads(_doc(p))}
        except Exception:
            pass
    return {**_td_rong(), "hoc_vien": hv, "san_pham": ma}


# Nguyên lý Leitner: trả lời đúng thì nâng hộp và giãn ngày ôn ra, sai thì về hộp 1.
# Khoảng cách theo FRD mục 3.4.3 (FR-ADM-033).
LEITNER = [1, 3, 7, 16, 35]


def _ap_hoc(d: dict, nut_id: str, nhan: str, loi_mac=None) -> dict | None:
    """Áp một lượt vào Student State `d` (sửa tại chỗ) → mục Leitner của nút, nếu có."""
    nl = d["nang_luc"]
    if nhan == "dung":
        nl[nut_id] = "da_dat"
    elif nhan == "sai":
        nl[nut_id] = "dang_luyen"
        if loi_mac:
            d["loi_hay_mac"][loi_mac] = d["loi_hay_mac"].get(loi_mac, 0) + 1

    # hàng đợi ôn tập
    muc = next((x for x in d["on_tap"] if x["nut"] == nut_id), None)
    if nhan in ("dung", "sai"):
        if muc is None:
            muc = {"nut": nut_id, "hop": 0, "den_ngay": ""}
            d["on_tap"].append(muc)
        muc["hop"] = min(muc["hop"] + 1, len(LEITNER) - 1) if nhan == "dung" else 0
        muc["den_ngay"] = time.strftime(
            "%Y-%m-%d", time.localtime(time.time() + LEITNER[muc["hop"]] * 86400))
    return muc


@khoa_theo_con
def cap_nhat_hoc(hv: str, ma: str, nut_id: str, nhan: str, loi_mac=None, log=None):
    """Cập nhật Student State sau một lượt: năng lực, lỗi hay mắc, hàng đợi ôn tập."""
    if not hv or not ma:
        return
    d = doc_td(hv, ma)
    muc = _ap_hoc(d, nut_id, nhan, loi_mac)
    _ghi_td(hv, ma, d)
    if log:
        log("HOC", nut_id, f"năng lực={d['nang_luc'].get(nut_id)}",
            f"hộp Leitner={muc['hop'] if muc else '-'}", f"ôn lại {muc['den_ngay'] if muc else '-'}")


@khoa_theo_con
def ghi_loat(hv: str, ma: str, ban: int, luot_ds: list[dict], nut_i: int, xong: bool,
             khoa: str | None = None) -> tuple[dict, bool]:
    """Ghi cả loạt lượt (kênh ChatGPT) trong MỘT lần đọc-ghi → (tiến độ, trùng?).

    Cùng hiệu ứng với `ghim_ban` + `ghi_td` + `cap_nhat_hoc` từng lượt của bản web, nhưng
    gọi từng hàm là 2 vòng mạng mỗi lượt khi kho ở Redis. `khoa` là idempotency key: gửi lại
    cùng khoá (ChatGPT thử lại) thì không ghi lượt lần hai.
    """
    d = doc_td(hv, ma)
    if khoa and khoa in d.get("khoa_da_ghi", []):
        return d, True
    if not d.get("ban") or d.get("xong") or d.get("ban") == ban:
        if d.get("ban") != ban or d.get("xong"):
            d["xong"], d["nut_i"] = False, 0          # sang bản mới / học lại: như `ghim_ban`
        _sang_ban(d, ban)
        d["ban"] = ban
    for l in luot_ds:
        d["luot"].append(l)
        _ap_hoc(d, l["nut"], l["nhan"])
    d["nut_i"], d["xong"], d["sua_luc"] = nut_i, xong, bay_gio()
    if khoa:
        d["khoa_da_ghi"] = (d.get("khoa_da_ghi", []) + [khoa])[-50:]
    _ghi_td(hv, ma, d)
    return d, False


@khoa_theo_con
def sua_td(hv: str, ma: str, ban: int, ham, khoa: str | None = None):
    """Đọc–sửa–ghi tiến độ trong MỘT lượt → (kết quả của `ham(d)`, trùng?).

    Cùng luật ghim bản với `ghi_loat`: sang bản mới hay học lại sau khi xong thì về đầu.
    `khoa` là idempotency key: widget hay ChatGPT gửi lại cùng khoá thì trả đúng kết quả
    lần đầu, không nộp lần hai — nộp hai lần là cộng hai lần sai liên tiếp, đủ để luật đổi
    phương pháp kích oan.
    """
    d = doc_td(hv, ma)
    da_co = d.get("ket_qua_khoa") or {}
    if khoa and khoa in da_co:
        return da_co[khoa], True
    if not d.get("ban") or d.get("xong") or d.get("ban") == ban:
        if d.get("ban") != ban:
            d["xong"], d["nut_i"], d["kt"] = False, 0, {}
        _sang_ban(d, ban)
        d["ban"] = ban
    kq = ham(d)
    if khoa:
        da_co[khoa] = kq
        d["ket_qua_khoa"] = dict(list(da_co.items())[-30:])
    d["sua_luc"] = bay_gio()
    _ghi_td(hv, ma, d)
    return kq, False


@khoa_theo_con
def hoc_lai_tu_dau(hv: str, ma: str) -> dict:
    """«Học lại từ đầu» (góp ý Khang 10/10) cho bài nói / khoá kiến thức: về câu đầu, bỏ buổi đang dở và con trỏ phiên.
    GIỮ lượt đã học, Leitner và điểm (lịch sử thật của học viên); kết quả từng nút khoá kiến thức cất sang `kt_cu`."""
    d = doc_td(hv, ma)
    import bao_cao
    if (luyen := bao_cao.buoi_luyen(ma, d)):             # #307: buổi luyện đã xong suy từ vị trí học — chốt lại trước khi vị trí về đầu
        d["luyen_xong"] = ((d.get("luyen_xong") or []) + luyen)[-60:]
    d["nut_i"], d["xong"], d["sua_luc"] = 0, False, bay_gio()
    d["luot_tu"] = len(d["luot"])                        # #324: lượt trước mốc này thuộc lần học khoá trước
    d["lan_hoc"] = int(d.get("lan_hoc") or 0) + 1      # #249: mốc lượt học khoá (tổng kết «Xong cả khoá» chỉ cộng lượt này)
    d.pop("buoi_dang", None)
    if d.get("kt"):
        d["kt_cu"], d["kt"] = d["kt"], {}
    _ghi_td(hv, ma, d)
    xoa_con_tro(hv, ma)
    return d


def den_han_on(hv: str, ma: str) -> list[str]:
    """Các nút đã đến hạn ôn lại — đầu vào cho giai đoạn ôn tập giãn cách."""
    if not hv or not ma:
        return []
    hom_nay = time.strftime("%Y-%m-%d")
    return [x["nut"] for x in doc_td(hv, ma)["on_tap"]
            if x.get("den_ngay") and x["den_ngay"] <= hom_nay]


@khoa_theo_con
def ghi_diem(hv: str, ma: str, diem: dict, khoa: str | None = None) -> bool:
    """Nối một lần chấm cuối buổi → False nếu `khoa` đã ghi rồi (gửi lại = không ghi đôi)."""
    if not hv or not ma:
        return False
    d = doc_td(hv, ma)
    if khoa and any(x.get("khoa") == khoa for x in d["diem"]):
        return False
    d["diem"].append({**diem, "luc": bay_gio(), **({"khoa": khoa} if khoa else {})})
    d["diem"] = d["diem"][-50:]
    _ghi_td(hv, ma, d)
    return True


@khoa_theo_con
def ghi_on(hv: str, ma: str, luot_ds: list[dict], khoa: str | None = None) -> tuple[dict, bool]:
    """Lưu lượt ÔN (`start_review`) → (tiến độ, trùng?). Chỉ nối lượt + cập nhật Leitner/năng lực:
    KHÔNG đụng `nut_i`, `xong`, `ban` — ôn khoá đã xong không được kéo khoá về đầu như `ghi_loat`."""
    d = doc_td(hv, ma)
    if khoa and khoa in d.get("khoa_da_ghi", []):
        return d, True
    for l in luot_ds:
        d["luot"].append({**l, "on_tap": True})
        _ap_hoc(d, l["nut"], l["nhan"])
    d["sua_luc"] = bay_gio()
    if khoa:
        d["khoa_da_ghi"] = (d.get("khoa_da_ghi", []) + [khoa])[-50:]
    _ghi_td(hv, ma, d)
    return d, False


@khoa_theo_con
def ghi_td(hv: str, ma: str, nut_i: int, xong: bool, luot: dict | None = None, log=None,
           buoi: dict | None = None, het_buoi: bool = False):
    """Cập nhật vị trí đang học; `luot` có thì nối thêm vào lịch sử.

    Khuôn buổi: `buoi` = {"i", "da_qua", "nut_i"} cập nhật chỗ đang dở của `buoi_dang` NGAY TRONG lần ghi này
    (không thêm vòng đọc-ghi trên đường lượt); `het_buoi` thì bỏ `buoi_dang`.

    Thiếu tên học viên hay mã sản phẩm thì KHÔNG ghi được — nhưng phải nói ra. Trước đây
    `return` lặng lẽ, nên học viên bỏ trống ô tên là học xong cả bài rồi mất sạch tiến độ
    mà không đâu có một dòng nào.
    """
    if not hv or not ma:
        if log:
            log("TIEN_DO", "KHÔNG ghi được",
                f"thiếu {'tên học viên' if not hv else ''}{' và ' if not hv and not ma else ''}"
                f"{'mã sản phẩm' if not ma else ''}")
        return
    d = doc_td(hv, ma)
    d["nut_i"], d["xong"], d["sua_luc"] = nut_i, xong, bay_gio()
    if luot:
        d["luot"].append(luot)
    if het_buoi:
        d.pop("buoi_dang", None)
    elif buoi and isinstance(d.get("buoi_dang"), dict):
        d["buoi_dang"].update({k: buoi[k] for k in ("i", "da_qua", "nut_i") if k in buoi})
    _ghi_td(hv, ma, d)


@khoa_theo_con
def ghi_buoi(hv: str, ma: str, d: dict | None):
    """Lưu / xoá BUỔI đang dở (khuôn buổi): `d` = {"gt": gt_buoi, "i", "ban", "da_qua": [_goc…], "nut_i"}
    (`nut_i` = tiến độ lần cuối WEB ghi; khác tiến độ hiện tại ⇒ chat đã ghi đè ⇒ buổi lưu đã cũ).
    `tiep`/`noi_lai` (Vercel cắt WebSocket mỗi 300 s) đọc lại để tiếp ĐÚNG nút, không dựng lại từ S1."""
    if not hv or not ma:
        return
    td = doc_td(hv, ma)
    if d is None:
        if "buoi_dang" not in td:
            return
        td.pop("buoi_dang")
    else:
        td["buoi_dang"] = d
    _ghi_td(hv, ma, td)


def doc_buoi(hv: str, ma: str, ban: int | None = None) -> dict | None:
    """Buổi đang dở, hoặc None (không có / hỏng / khác `ban` khi truyền `ban`)."""
    if not hv or not ma:
        return None
    d = doc_td(hv, ma).get("buoi_dang")
    if not isinstance(d, dict) or not isinstance(d.get("gt"), dict) or not (d["gt"].get("nut")):
        return None
    if ban is not None and (d.get("ban") or 0) != (ban or 0):
        return None
    return d


@khoa_theo_con
def mo_buoi(hv: str, ma: str):
    """Đánh dấu một BUỔI học mới (#103): `bat_dau` không `tiep`, không phải buổi ôn.

    `buoi_tu` = số lượt đã lưu lúc mở buổi (chỉ số, không phải thời điểm: `luc` chỉ chính xác tới
    giây, hai buổi sát nhau sẽ lẫn). `lich_su_buoi` đọc lại các lượt từ đó trở đi khi `tiep`/`noi_lai`.
    """
    if not hv or not ma:
        return
    d = doc_td(hv, ma)
    d["buoi_tu"], d["buoi_luc"] = len(d.get("luot") or []), bay_gio()
    _ghi_td(hv, ma, d)


def lich_su_buoi(hv: str, ma: str, ban: int) -> list[dict]:
    """Các lượt của buổi đang dở, đúng thứ tự, cùng dạng với `Phien.lich_su`.

    Tiến độ cũ chưa có mốc `buoi_tu` → [] (không đoán buổi từ đâu). Lượt buổi ôn (`on_tap`) và
    lượt của bản khác bị bỏ: `Phien.lich_su` của buổi chính vốn không có chúng.
    """
    if not hv or not ma:
        return []
    d = doc_td(hv, ma)
    tu = d.get("buoi_tu")
    if not isinstance(tu, int):
        return []
    return [dict(l) for l in (d.get("luot") or [])[tu:]
            if l.get("ban", 0) == (ban or 0) and not l.get("on_tap")]


@khoa_theo_con
def them_luot(hv: str, ma: str, luot: dict):
    """Nối một lượt vào lịch sử mà KHÔNG đụng vị trí đang học — cho buổi ôn."""
    if not hv or not ma:
        return
    d = doc_td(hv, ma)
    d["luot"].append(luot)
    d["sua_luc"] = bay_gio()
    _ghi_td(hv, ma, d)


def ds_td(ma: str | None = None) -> list[dict]:
    """Tiến độ mọi học viên (của một sản phẩm, hoặc tất cả). Kèm lượt gần nhất.

    Bỏ qua bản ghi trỏ tới sản phẩm không còn — lưới an toàn cho tiến độ mồ côi do file bị
    xoá tay, vì `xoa_sp` đã dọn kèm rồi.
    """
    _mkdir()
    con = {p.stem for p in _ds(SAN_PHAM, "*.json")}
    ban_moi = {}                 # mã sản phẩm → số bản hiện hành, để chỉ ra ai đang ở bản cũ
    sp_theo_ma = {}              # để đếm tiến độ theo NGÀY (ngay_hoc), không theo «nút»
    import ngay_hoc              # nạp muộn: ngay_hoc → goi_prompt → kho
    for q, chu in _doc_het(SAN_PHAM):
        try:
            sp = json.loads(chu)
            ban_moi[sp.get("ma")] = sp.get("ban") or 0
            sp_theo_ma[sp.get("ma")] = sp
        except Exception:
            continue
    out = []
    ten = bang_ten()
    for p, chu in _doc_het(TIEN_DO):
        try:
            d = json.loads(chu)
        except Exception:
            continue
        if ma and d.get("san_pham") != ma:
            continue
        if an_toan(d.get("san_pham") or "") not in con:
            continue
        luot = d.get("luot", [])
        diem = d.get("diem") or []
        on = [x for x in (d.get("on_tap") or []) if x.get("den_ngay")]
        # tiến độ ghi trước #35 mang TÊN trong `hoc_vien`; an_toan(tên) chính là ID của người đó
        hv = an_toan(d.get("hoc_vien") or "")
        out.append({"hoc_vien": hv, "ten": ten.get(hv, d.get("hoc_vien")), "san_pham": d.get("san_pham"),
                    "nut_i": d.get("nut_i", 0), "xong": d.get("xong", False),
                    "so_luot": len(luot), "cuoi": luot[-1] if luot else None,
                    "diem": diem[-1] if diem else None, "so_lan_cham": len(diem),
                    "da_dat": sum(1 for v in (d.get("nang_luc") or {}).values() if v == "da_dat"),
                    "loi_hay_mac": d.get("loi_hay_mac") or {},
                    "on_tap": len(on), "sua_luc": d.get("sua_luc", ""),
                    "ban": d.get("ban", 0),
                    "ban_moi": ban_moi.get(d.get("san_pham"), 0)})
        out[-1]["ngay"], out[-1]["so_ngay"] = ngay_hoc.ngay_cua(sp_theo_ma.get(d.get("san_pham")), d)
    return sorted(out, key=lambda d: d.get("sua_luc", ""), reverse=True)


# ---------------------------------------------------------------- quyền sử dụng

QUYEN = None            # gán trong _mkdir, giữ cùng kiểu với SAN_PHAM/TIEN_DO
CAU_HINH_MAC_DINH = {"siet_quyen": False}


def _p_quyen(hv: str) -> pathlib.Path:
    return DU_LIEU / "quyen" / f"{an_toan(hv)}.json"


def doc_cau_hinh() -> dict:
    p = DU_LIEU / "cau_hinh.json"
    if _co(p):
        try:
            return {**CAU_HINH_MAC_DINH, **json.loads(_doc(p))}
        except Exception:
            pass
    return dict(CAU_HINH_MAC_DINH)


def ghi_cau_hinh(d: dict) -> dict:
    _mkdir()
    c = {**doc_cau_hinh(), **d}
    _ghi_json(DU_LIEU / "cau_hinh.json", c)
    return c


def doc_quyen(hv: str) -> dict:
    _mkdir()
    p = _p_quyen(hv)
    if _co(p):
        try:
            return json.loads(_doc(p))
        except Exception:
            pass
    return {"hoc_vien": hv, "quyen": []}


def ghi_quyen(hv: str, quyen: list[dict]) -> dict:
    _mkdir()
    d = {"hoc_vien": hv, "quyen": quyen, "sua_luc": bay_gio()}
    _ghi_json(_p_quyen(hv), d)
    return d


def ds_quyen() -> list[dict]:
    _mkdir()
    out = []
    for p, chu in _doc_het((DU_LIEU / "quyen")):
        try:
            out.append(json.loads(chu))
        except Exception:
            continue
    return sorted(out, key=lambda d: d.get("hoc_vien", ""))


def bang_hv() -> list[dict]:
    """Bảng Học viên của /admin: mỗi người kèm quyền và tiến độ từng bài."""
    quyen = {an_toan(d.get("hoc_vien") or ""): d.get("quyen", []) for d in ds_quyen()}
    td: dict[str, list] = {}
    for d in ds_td():
        td.setdefault(d["hoc_vien"], []).append(
            {k: d[k] for k in ("san_pham", "nut_i", "ngay", "so_ngay", "xong", "so_luot", "sua_luc")})
    ds = ds_hv()
    ten = {d["id"]: d.get("ten") or d["id"] for d in ds}
    return [{**d, "quyen": quyen.get(d["id"], []), "tien_do": td.get(d["id"], []), "phu_huynh": la_phu_huynh(d),
             **({"chu_ten": ten.get(d["chu"], d["chu"])} if d.get("chu") else {})} for d in ds]


def co_quyen(hv: str, ma: str) -> tuple[bool, str]:
    """(được học không?, lý do). Cưỡng chế ở ĐÂY, không chỉ ẩn ở giao diện (BR-02).

    `siet_quyen` tắt (mặc định) thì ai cũng học được — POC cần demo chạy ngay, nhưng cơ chế
    phải có sẵn và bật được, chứ không phải viết sau.
    """
    if not doc_cau_hinh().get("siet_quyen"):
        return True, "chưa siết quyền"
    if not hv:
        return False, "chưa có tên học viên"
    hom_nay = time.strftime("%Y-%m-%d")
    ban_ghi = doc_hv(hv) or {}
    chu = ban_ghi.get("chu")                         # hồ sơ con: dùng chung quyền của chủ tài khoản
    rieng = doc_quyen(hv).get("quyen", [])
    if chu:
        # Codex P1 #158: quyền của con = quyền của CHỦ + quyền lớp con đã vào (`nguon` «lop:…», con_vao_lop). Quyền cấp thẳng cho con
        # từ trước (admin cũ cho phép) KHÔNG còn hiệu lực — không thì thu hồi khoá ở tài khoản phụ huynh vẫn để con học tiếp.
        # Quyền lớp chỉ còn hiệu lực khi con VẪN thuộc lớp đó (quản trị gỡ con khỏi lớp bằng gan_lop ⇒ mất quyền lớp ngay).
        lop_dang = {chuan_ma(m) for m in ban_ghi.get("lop") or []}
        rieng = [q for q in rieng if str(q.get("nguon") or "").startswith("lop:")
                 and chuan_ma(str(q["nguon"])[4:]) in lop_dang] + doc_quyen(chu).get("quyen", [])
    for q in rieng:
        if q.get("trang_thai") not in (None, "hoat_dong"):
            continue
        if q.get("den_ngay") and q["den_ngay"] < hom_nay:
            continue
        if q.get("pham_vi") == "tat_ca" or q.get("ma") == ma:
            return True, "có quyền"
    return False, f"«{ten_hv(hv)}» chưa được cấp quyền dùng sản phẩm này"


# ---------------------------------------------------------------- học viên (danh tính)
#
# Học viên là MỘT bản ghi có ID: `hoc_vien/<id>.json` = {id, ten, ma, trang_thai, ghi_chu}.
# Quyền (`quyen/<id>`) và tiến độ (`tien_do/<id>__<bài>`) khoá theo ID, KHÔNG theo tên. Trước
# 28/09 (#35) khoá là cái tên admin gõ tay ở ba chỗ riêng (tạo mã, cấp quyền, tên file tiến
# độ): gõ "Be An" thay "Bé An" ở một chỗ là thành người khác, mã vẫn vào được mà tiến độ cũ
# và quyền không đi theo — không một dòng lỗi. Nay tên chỉ để hiển thị, sửa thoải mái.
#
# Mã là một TRƯỜNG của học viên (một người đúng một mã), `ma_moi/<MÃ>.json` chỉ là chỉ mục
# mã → ID để tra bằng một lệnh GET. Đổi mã thì mã cũ chết, tiến độ ở nguyên vì nó theo ID.
# Mã chỉ trả lời "đây là ai"; được học bài nào vẫn do `co_quyen`.

CHU_MA = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"      # bỏ 0/O, 1/I: đọc qua điện thoại hay nhầm


def chuan_ma(ma: str) -> str:
    return re.sub(r"[^A-Z0-9]", "", (ma or "").upper())


def _p_mm(ma: str) -> pathlib.Path:
    return DU_LIEU / "ma_moi" / f"{chuan_ma(ma)}.json"


def _p_hv(hv: str) -> pathlib.Path:
    return DU_LIEU / "hoc_vien" / f"{an_toan(hv)}.json"


def hien_ma(ma: str) -> str:
    c = chuan_ma(ma)
    return f"{c[:4]}-{c[4:]}" if len(c) == 8 else c


def khong_dau(s: str) -> str:
    """So tên gần trùng: bỏ dấu, bỏ hoa thường, gộp khoảng trắng — "Be  an" ≈ "Bé An"."""
    import unicodedata
    s = unicodedata.normalize("NFD", s or "").replace("đ", "d").replace("Đ", "D")
    return " ".join("".join(c for c in s if unicodedata.category(c) != "Mn").lower().split())


def _gon(s: str) -> str:
    return " ".join((s or "").split())


XUNG_HO_CON = {"be", "em", "ban", "cu", "cau", "co"}


def chuan_ten_con(s: str) -> str:
    """So tên các con TRONG MỘT NHÀ (#306): như `khong_dau`, bỏ thêm một từ xưng hô ở đầu nếu phía sau còn tên — «bé Nà» ≈ «Na», «Bé» giữ nguyên."""
    tu = khong_dau(s).split()
    return " ".join(tu[1:] if len(tu) > 1 and tu[0] in XUNG_HO_CON else tu)


def _con_trung_ten(ds: list[dict], ten: str, so=chuan_ten_con) -> dict | None:
    k = so(ten)
    return next((h for h in ds if so(h.get("ten", "")) == k), None)


def doc_hv(hv: str) -> dict | None:
    if not hv:
        return None
    p = _p_hv(hv)
    try:
        return json.loads(_doc(p)) if _co(p) else None
    except Exception:
        return None


def ds_hv() -> list[dict]:
    out = []
    for _p, chu in _doc_het(DU_LIEU / "hoc_vien"):
        try:
            out.append(json.loads(chu))
        except Exception:
            continue
    return sorted(out, key=lambda d: khong_dau(d.get("ten", "")))


def bang_ten() -> dict[str, str]:
    """ID → tên, một lần MGET — cho các bảng admin, đừng gọi `ten_hv` từng dòng."""
    return {d["id"]: d.get("ten") or d["id"] for d in ds_hv()}


def ten_hv(hv: str) -> str:
    return (doc_hv(hv) or {}).get("ten") or hv or ""


def tim_trung(ten: str) -> list[dict]:
    k = khong_dau(ten)
    return [d for d in ds_hv() if khong_dau(d.get("ten", "")) == k] if k else []


def _ma_trong() -> str:
    import secrets
    for _ in range(20):
        ma = "".join(secrets.choice(CHU_MA) for _ in range(8))
        if not _co(_p_mm(ma)):
            return ma
    raise RuntimeError("không sinh được mã chưa dùng")


def _cap_ma(d: dict) -> dict:
    """Gắn một mã mới cho học viên. Ghi bản ghi TRƯỚC, chỉ mục SAU: hỏng giữa chừng thì chỉ
    có một mã chưa vào được, không có mã nào trỏ nhầm người (`hv_tu_ma` còn đối chiếu lại)."""
    ma = _ma_trong()
    cu = d.get("ma")
    d["ma"], d["sua_luc"] = hien_ma(ma), bay_gio()
    _ghi_json(_p_hv(d["id"]), d)
    _ghi_json(_p_mm(ma), {"hv": d["id"]})
    if cu:
        _xoa(_p_mm(cu))
    return d


def tao_hv(ten: str, ghi_chu: str = "", hv_id: str | None = None) -> dict:
    """Học viên mới + mã của họ. `hv_id` chỉ dùng khi chuyển người cũ (ID = tên file đang có)."""
    import secrets
    ten = _gon(ten)[:60]
    if not ten:
        raise ValueError("Thiếu tên học viên")
    _mkdir()
    if hv_id is None:
        while True:
            hv_id = "hv-" + "".join(secrets.choice("abcdefghjkmnpqrstuvwxyz23456789") for _ in range(6))
            if not _co(_p_hv(hv_id)):
                break
    elif doc_hv(hv_id):
        raise ValueError(f"Đã có học viên {hv_id}")
    d = {"id": hv_id, "ten": ten, "ghi_chu": _gon(ghi_chu)[:200], "trang_thai": "hoat_dong",
         "tao_luc": bay_gio()}
    return _cap_ma(d)


def _nho_ten_cu(d: dict, moi: str):
    """Giữ các tên cũ (tối đa 10) để che khỏi bản chữ đã lưu trước khi gửi AI (`loi_day.ten_che`). Không trả ra app."""
    if d.get("ten") and d["ten"] != moi:
        d["ten_cu"] = [t for t in dict.fromkeys([d["ten"], *(d.get("ten_cu") or [])]) if t != moi][:10]


def sua_hv(hv: str, ten: str | None = None, ghi_chu: str | None = None) -> dict | None:
    d = doc_hv(hv)
    if not d:
        return None
    if ten is not None:
        if not _gon(ten):
            raise ValueError("Tên không được để trống")
        _nho_ten_cu(d, _gon(ten)[:60])
        d["ten"] = _gon(ten)[:60]
    if ghi_chu is not None:
        d["ghi_chu"] = _gon(ghi_chu)[:200]
    d["sua_luc"] = bay_gio()
    _ghi_json(_p_hv(hv), d)
    return d


def doi_ma(hv: str) -> dict | None:
    """Mã mới, mã cũ chết ngay (kể cả kết nối ChatGPT dùng mã cũ). Tiến độ giữ nguyên."""
    d = doc_hv(hv)
    return _cap_ma(d) if d else None


def dat_trang_thai_hv(hv: str, trang_thai: str) -> dict | None:
    """`thu_hoi` chặn mã (web lẫn ChatGPT), `hoat_dong` mở lại. Tiến độ không mất."""
    d = doc_hv(hv)
    if not d or trang_thai not in ("thu_hoi", "hoat_dong"):
        return None
    d["trang_thai"], d["sua_luc"] = trang_thai, bay_gio()
    _ghi_json(_p_hv(hv), d)
    return d


# ---------------------------------------------------------------- nhiều hồ sơ trong một tài khoản (#156 mục 5)
#
# Phụ huynh mua cho hai con: MỘT đăng nhập, mỗi con một HỒ SƠ có tiến độ riêng. Hồ sơ là một học viên
# đầy đủ (`hoc_vien/<id>`, có `chu` = ID chủ tài khoản), nên mọi thứ khoá theo ID — tiến độ, khoá đã
# chọn, xếp loại, con trỏ — tự tách mà không sửa chỗ nào. Bản ghi chủ giữ `ho_so` (ID các hồ sơ thêm) và
# `ho_so_dang` (hồ sơ đang học). Token/cookie vẫn mang ID chủ (dấu băm kiểm theo chủ); đổi sang hồ sơ
# đang học xảy ra SAU khi kiểm danh tính (`mcp_hoc._nguoi`, `trang_chon_khoa._nguoi_hv`).
# Giới hạn: hồ sơ đang học là MỘT cho cả tài khoản — hai con học cùng lúc trên hai cuộc trò chuyện thì
# đổi hồ sơ ở bên này là đổi luôn bên kia.

HO_SO_TOI_DA = 50                # Thanh 20/10: nhà nhiều con trả phụ thu từ con thứ 6 (thu_tien.phu_thu)


def la_phu_huynh(chu) -> bool:
    """Tài khoản PHỤ HUYNH. Từ 18/10 tối (Thanh: «không có vai trò học viên ở trong đây nữa») MỌI bản ghi chủ tài khoản là
    phụ huynh; người học chỉ là hồ sơ con (`chu` = phụ huynh), không đăng nhập. Ngoại lệ duy nhất: học viên THỬ của giáo
    viên (`thu-<gv>`, máy chủ tự tạo cho chế độ học thử) — nó học trực tiếp. `chu` = ID hoặc bản ghi."""
    d = chu if isinstance(chu, dict) else doc_hv(chu)
    if not d or d.get("chu"):
        return False
    return not str(d.get("id", "")).startswith("thu-")


def _sua_vai_tk(hv: str, vai: str) -> int:
    """Đổi `vai` của mọi tài khoản đăng nhập trỏ vào `hv` (chỉ dùng khi chuyển dữ liệu học viên cũ → phụ huynh). Không đổi
    ID, mật khẩu hay dấu băm, nên token/cookie ChatGPT đang dùng KHÔNG bị đá ra (`dau_tk` = tên đăng nhập + băm mật khẩu)."""
    n = 0
    for p, chu in _doc_het(DU_LIEU / "tai_khoan"):
        try:
            t = json.loads(chu)
        except Exception:
            continue
        if t.get("hv") == hv and t.get("vai") in ("hoc_vien", "phu_huynh") and t.get("vai") != vai:
            t["vai"], t["sua_luc"] = vai, bay_gio()
            _ghi_json(p, t)
            n += 1
    return n


def dat_phu_huynh(chu: str, bat: bool = True) -> dict | None:
    """Ghi cờ phụ huynh lên bản ghi chủ + đồng bộ `vai` tài khoản. Chỉ còn chiều BẬT (không còn vai học viên)."""
    d = doc_hv(chu)
    if not d or d.get("chu"):
        return None
    if d.get("phu_huynh") is not True:
        d["phu_huynh"], d["sua_luc"] = True, bay_gio()
        _ghi_json(_p_hv(chu), d)
    _sua_vai_tk(chu, "phu_huynh")
    return d


def ds_ho_so(chu: str) -> list[dict]:
    """Những NGƯỜI HỌC của tài khoản: học viên → [chủ]; phụ huynh → [các con] (phụ huynh không tự học — Thanh 18/10
    câu 3; có thể rỗng khi chưa thêm con). Chỉ hồ sơ còn bản ghi và còn hoạt động."""
    d = doc_hv(chu)
    if not d:
        return []
    out = [] if la_phu_huynh(d) else [d]
    for i in d.get("ho_so") or []:
        h = doc_hv(i)
        if h and h.get("chu") == chu and h.get("trang_thai") == "hoat_dong":
            out.append(h)
    return out


def them_ho_so(chu: str, ten: str) -> dict:
    """Hồ sơ mới trong tài khoản `chu` (không cấp mã đăng nhập riêng: vào bằng tài khoản của chủ)."""
    d = doc_hv(chu)
    if not d:
        raise ValueError("Không có học viên chủ tài khoản")
    if d.get("chu"):
        raise ValueError("Hồ sơ con không tự thêm hồ sơ được")
    ten = _gon(ten)[:60]
    if not ten:
        raise ValueError("Thiếu tên hồ sơ")
    ds = ds_ho_so(chu)
    if trung := _con_trung_ten(ds, ten):
        raise ValueError(f"Đã có hồ sơ «{trung['ten']}»")
    if len(ds) >= HO_SO_TOI_DA:
        raise ValueError(f"Mỗi tài khoản tối đa {HO_SO_TOI_DA} hồ sơ")
    import secrets
    while True:
        hv_id = "hv-" + "".join(secrets.choice("abcdefghjkmnpqrstuvwxyz23456789") for _ in range(6))
        if not _co(_p_hv(hv_id)):
            break
    h = {"id": hv_id, "ten": ten, "chu": chu, "ghi_chu": "", "trang_thai": "hoat_dong", "tao_luc": bay_gio()}
    _ghi_json(_p_hv(hv_id), h)
    d = doc_hv(chu) or d
    d["ho_so"] = [*(d.get("ho_so") or []), hv_id]
    d["sua_luc"] = bay_gio()
    moi_ph = not d.get("phu_huynh")
    d["phu_huynh"] = True                       # có con trong tài khoản ⇒ tài khoản phụ huynh (cùng luật chuyển dữ liệu cũ)
    _ghi_json(_p_hv(chu), d)
    if moi_ph:
        _sua_vai_tk(chu, "phu_huynh")
    return h


AVATAR_CON = ("👧", "🐱", "🐰", "⭐")      # #284: hình đại diện của con — chỉ các hình này, không nhận chuỗi tự do


def sua_ho_so(hv_id: str, ten: str | None = None, avatar: str | None = None) -> dict:
    """#284 Ba Mẹ đổi tên / hình đại diện của một con (`None` = giữ nguyên, avatar "" = về chữ cái đầu). Mọi thứ khác của hồ sơ khoá theo ID nên
    tiến độ, điểm, liên kết không đổi. Quyền: gọi `con_cua(hv_id, ghi=True)` trước. Tên trùng con khác cùng nhà (`chuan_ten_con`) ⇒ ValueError."""
    d = doc_hv(hv_id)
    if not d or not d.get("chu"):
        raise ValueError("Không có hồ sơ con này")
    if ten is not None:
        ten = _gon(ten)[:60]
        if not ten:
            raise ValueError("Cần nhập tên")
        # Nhà có sẵn cặp «Na» + «bé Nà» từ trước #306: lưu lại tên cũ (vd chỉ đổi hình) thì cho, đổi thành trùng hẳn thì vẫn chặn.
        so = khong_dau if chuan_ten_con(ten) == chuan_ten_con(d.get("ten", "")) else chuan_ten_con
        if trung := _con_trung_ten([h for h in ds_ho_so(d["chu"]) if h["id"] != hv_id], ten, so):
            raise ValueError(f"Đã có hồ sơ «{trung['ten']}»")
        _nho_ten_cu(d, ten)
        d["ten"] = ten
    if avatar is not None:
        if avatar and avatar not in AVATAR_CON:
            raise ValueError("Hình đại diện này không dùng được")
        d["avatar"] = avatar
    d["sua_luc"] = bay_gio()
    _ghi_json(_p_hv(hv_id), d)
    return d


def tim_ho_so(chu: str, ten_hoac_id: str) -> list[dict]:
    """Hồ sơ khớp ID, tên đúng (bỏ dấu), rồi tên chứa chuỗi — để AI gọi theo lời người học («bé Na»)."""
    ds = ds_ho_so(chu)
    q = khong_dau(ten_hoac_id)
    for kt in (lambda h: h["id"] == ten_hoac_id, lambda h: khong_dau(h.get("ten", "")) == q,
               lambda h: q and (q in khong_dau(h.get("ten", "")) or khong_dau(h.get("ten", "")).split()[-1:] == q.split()[-1:])):
        khop = [h for h in ds if kt(h)]
        if khop:
            return khop
    return []


def chon_ho_so(chu: str, hv_id: str) -> dict:
    """Đặt hồ sơ con đang học của tài khoản `chu`. Quyền: cửa chung `con_cua` (cách ly gia đình) — con nhà khác hay ID bịa
    đều ra cùng `KhongThay`."""
    d = doc_hv(chu)
    if d and hv_id == chu:
        raise ValueError("Phụ huynh không có hồ sơ học riêng — chọn một bé")
    con = con_cua(hv_id, ghi=True)
    if not d or con.get("chu") != chu:          # toàn vẹn dữ liệu (lời gọi nội bộ chạy quyền hệ thống)
        raise KhongThay()
    d["ho_so_dang"] = con["id"]
    _ghi_json(_p_hv(chu), d)
    return doc_hv(hv_id)


def ho_so_dang(chu: str) -> str:
    """ID hồ sơ đang học của tài khoản `chu`. Chưa chọn / hồ sơ đã bị gỡ: học viên → chính `chu`; phụ huynh → bé đầu
    tiên (phụ huynh không học). Phụ huynh chưa có bé nào → `chu` — nơi gọi phải chặn học (`mcp_hoc._nguoi`)."""
    d = doc_hv(chu) or {}
    i = d.get("ho_so_dang")
    if i and i in (d.get("ho_so") or []):
        h = doc_hv(i)
        if h and h.get("chu") == chu and h.get("trang_thai") == "hoat_dong":
            return i
    if la_phu_huynh(d):
        con = ds_ho_so(chu)
        if con:
            return con[0]["id"]
    return chu


# ---------------------------------------------------------------- CÁCH LY GIA ĐÌNH (Thanh 18/10 tối duyệt «ok»)
#
# MỘT chỗ quyết «người đang đăng nhập có được đụng dữ liệu của người học này không», thay vì mỗi route tự so `chu`.
# Hai tầng, cùng một luật (`_cho_phep`):
#   1. CỬA — `con_cua(hv)` / `kiem_tk(chu)`: mọi entry point nhận ID người học / mã đơn từ bên ngoài (form web, tool MCP,
#      widget) gọi trước khi làm gì. Không khớp ⇒ `KhongThay` với ĐÚNG MỘT câu, giống hệt ID không tồn tại (không lộ con
#      của nhà khác có hay không).
#   2. LƯỚI — `_cong` móc vào `luu_tru` (`luu_tru.CONG`): MỌI lần đọc/ghi tệp khoá theo ID người học (tiến độ, con trỏ
#      phiên, buổi học — nằm trong tiến độ, khoá đang chọn, xếp loại, quyền/khoá được học, gói tháng) và mọi lần GHI hồ sơ
#      người học đều đối chiếu danh tính. Route nào quên bước 1 thì vẫn bị chặn ở đây (lỗi, không lộ dữ liệu).
# Danh tính nằm trong contextvar `_AI`, đặt ở biên: middleware `server.CachLy` (mọi request bắt đầu VÔ DANH), rồi
# `oauth.nguoi_nho` (cookie phụ huynh/giáo viên), `server._gv_tu_cookie`, `server.admin_mo` (quản trị), `server.McpApp`
# (token MCP), webhook SePay (hệ thống). Ngoài request (seed, script, test gọi thẳng) `_AI` = None = hệ thống.
# Luật:
#   - phụ huynh `chu`: đọc/ghi bản ghi của chính mình + mọi hồ sơ có `chu` = mình. Hồ sơ vừa TẠO trong request này cũng là của mình.
#   - giáo viên: đọc/ghi học thử của mình (`thu-<gv id>`); CHỈ ĐỌC hồ sơ con thuộc lớp mình phụ trách; không gì khác.
#   - quản trị / hệ thống: tất cả. Vô danh: chỉ những gì vừa tạo (đăng ký).
# `KIEM_CHU = False` tắt cả hai tầng — chỉ để test ngược chứng minh bộ test có răng (test_cach_ly_gia_dinh.py).

import contextlib
import contextvars

LOI_KHONG_THAY = "Không tìm thấy hồ sơ này."
KIEM_CHU = True
_AI: contextvars.ContextVar = contextvars.ContextVar("kho_ai", default=None)

# Thư mục mà tên tệp bắt đầu bằng ID người học (`<hv>.json` hoặc `<hv>__<khoá>.json`).
THU_MUC_NGUOI_HOC = ("tien_do", "con_tro", "khoa_chon", "dang_hoc", "xep_loai", "quyen", "tt_goi", "hoi_thoai")


class KhongThay(ValueError):
    """Không có, hoặc không phải của bạn — cố ý cùng một lỗi, cùng một câu."""

    def __init__(self, *_a):
        super().__init__(LOI_KHONG_THAY)


def phu_huynh(chu: str) -> dict:
    return {"loai": "phu_huynh", "chu": chu}


def giao_vien(gv_id: str) -> dict:
    return {"loai": "giao_vien", "gv": gv_id}


def quan_tri() -> dict:
    return {"loai": "quan_tri"}


def he_thong() -> dict:
    return {"loai": "he_thong"}


def an_danh() -> dict:
    return {"loai": "an_danh"}


def dat_ai(ai: dict | None):
    """Đặt danh tính cho phần còn lại của request (contextvar: không lọt sang request khác)."""
    return _AI.set(ai)


def ai_dang() -> dict | None:
    return _AI.get()


@contextlib.contextmanager
def voi_ai(ai: dict | None):
    """Chạy một khối dưới danh tính khác — vd số liệu TỔNG HỢP (không tên, không ID) cho giáo viên chạy như hệ thống."""
    tok = _AI.set(ai)
    try:
        yield
    finally:
        _AI.reset(tok)


def _lop_gv(ai: dict) -> set:
    if "_lop" not in ai:
        gv = doc_gv_id(ai.get("gv") or "")
        ai["_lop"] = {l["ma"] for l in lop_cua_gv(gv["ma"])} if gv else set()
    return ai["_lop"]


def _cho_phep(hv: str, d: dict | None, ghi: bool, chi_con: bool) -> bool:
    """LUẬT DUY NHẤT. `d` = bản ghi người học (None nếu không có). `chi_con` = cửa vào cần một HỒ SƠ CON (không nhận bản
    ghi chủ tài khoản)."""
    if not KIEM_CHU:
        return True
    ai = _AI.get()
    if ai is None or ai.get("loai") in ("he_thong", "quan_tri"):
        return True
    if hv in ai.get("_tao", ()):
        return True
    loai = ai.get("loai")
    if loai == "phu_huynh":
        if hv == ai.get("chu"):
            return not chi_con
        return bool(d) and d.get("chu") == ai.get("chu")
    if loai == "giao_vien":
        if hv == "thu-" + str(ai.get("gv")):
            return True
        if ghi or not d or not d.get("chu") or d.get("trang_thai", "hoat_dong") != "hoat_dong":
            return False
        return bool(set(d.get("lop") or []) & _lop_gv(ai))
    return False                                       # vô danh / lạ


def duoc(hv: str, ghi: bool = False) -> bool:
    """Danh tính hiện tại có được đọc (`ghi=False`) / ghi dữ liệu của người học `hv` không. Nhớ trong request."""
    ai = _AI.get()
    if not KIEM_CHU or ai is None or ai.get("loai") in ("he_thong", "quan_tri"):
        return True
    nho = ai.setdefault("_nho", {})
    k = (hv, ghi)
    if k not in nho:
        nho[k] = _cho_phep(hv, doc_hv(hv) if hv else None, ghi, False)
    return nho[k]


def con_cua(hv: str, ghi: bool = False) -> dict:
    """CỬA cho mọi entry point nhận ID một người con từ bên ngoài → bản ghi hồ sơ con (đang hoạt động) mà danh tính hiện
    tại được đụng. Không có / không phải của bạn / giáo viên đòi ghi ⇒ `KhongThay` (một câu cho mọi trường hợp)."""
    d = doc_hv(hv) if hv and isinstance(hv, str) else None
    if not d or not d.get("chu") or d.get("trang_thai", "hoat_dong") != "hoat_dong":
        raise KhongThay()
    if not _cho_phep(d["id"], d, ghi, True):
        raise KhongThay()
    return d


def kiem_tk(chu: str | None):
    """CỬA cho dữ liệu khoá theo TÀI KHOẢN (đơn thanh toán): chỉ chính phụ huynh `chu`, quản trị, hệ thống."""
    if not KIEM_CHU:
        return
    ai = _AI.get()
    if ai is None or ai.get("loai") in ("he_thong", "quan_tri"):
        return
    if ai.get("loai") == "phu_huynh" and chu and chu == ai.get("chu"):
        return
    raise KhongThay()


def _cong(rel: str, ghi: bool):
    """LƯỚI ở tầng lưu (`luu_tru.CONG`): `rel` = đường tương đối dưới `du_lieu/`. Tệp của người học mà danh tính hiện tại
    không được đụng ⇒ `KhongThay`. Hồ sơ người học: đọc tự do (tên, chủ, lớp — để liệt kê), GHI phải qua luật; ghi bản
    ghi CHƯA có = tạo mới (đăng ký, thêm con, học thử) ⇒ được, và từ đó là của người tạo trong request này."""
    ai = _AI.get()
    if not KIEM_CHU or ai is None or ai.get("loai") in ("he_thong", "quan_tri"):
        return
    thu_muc, _, ten = rel.partition("/")
    if not ten.endswith(".json") or "/" in ten:
        return
    if thu_muc in THU_MUC_NGUOI_HOC:
        hv = ten[:-5].split("__", 1)[0]
    elif thu_muc == "hoc_vien" and ghi:
        hv = ten[:-5]
        if not luu_tru.co(_p_hv(hv), DU_LIEU):
            ai.setdefault("_tao", set()).add(hv)
            ai.pop("_nho", None)
            return
    else:
        return
    if not duoc(hv, ghi):
        raise KhongThay()


def hv_tu_ma(ma: str) -> tuple[str | None, str]:
    """Mã → (ID học viên, lý do). Hai lệnh GET: chỉ mục rồi bản ghi. Thông điệp lỗi cố ý chung
    chung: nói "mã đã bị thu hồi" là xác nhận cho người dò rằng mã đó từng có thật."""
    sai = None, "Mã học viên không đúng hoặc không còn dùng được"
    c = chuan_ma(ma)
    if len(c) != 8:
        return sai
    p = _p_mm(c)
    try:
        chi_muc = json.loads(_doc(p)) if _co(p) else {}
    except Exception:
        return sai
    d = doc_hv(chi_muc.get("hv"))
    # đối chiếu ngược: chỉ mục cũ sót lại sau `doi_ma` không được trỏ vào ai
    if not d or d.get("trang_thai") != "hoat_dong" or chuan_ma(d.get("ma")) != c:
        return sai
    return d["id"], "ok"


def chuyen_hv() -> list[dict]:
    """Người đã có tiến độ hoặc quyền từ trước #35 → bản ghi học viên, ID = tên file đang có
    (`an_toan(tên)`), nên KHÔNG đổi tên file nào. Chạy lại vô hại: ai có bản ghi rồi thì bỏ."""
    co = {d["id"] for d in ds_hv()}
    them: dict[str, str] = {}
    for thu_muc in (TIEN_DO, DU_LIEU / "quyen"):
        for _p, chu in _doc_het(thu_muc):
            try:
                ten = (json.loads(chu).get("hoc_vien") or "").strip()
            except Exception:
                continue
            if ten and an_toan(ten) not in co:
                them.setdefault(an_toan(ten), ten)
    return [tao_hv(ten, hv_id=hv) for hv, ten in sorted(them.items())]


# ---------------------------------------------------------------- bỏ vai Học viên (Thanh 18/10 tối)
#
# «chỉ nên là tài khoản của phụ huynh … phụ huynh đăng ký những đứa con của họ tên gì thôi, không có cần tài khoản riêng».
# Dữ liệu của MỘT người học nằm rải ở các thư mục khoá theo ID — chuyển người học cũ sang hồ sơ con là chuyển đúng các
# thư mục này, xoá người học test cũng xoá đúng các thư mục này.

# Học trong app (20/10): điểm thưởng (hoc_app) và lịch sử hỏi gia sư Rob (gia_su) cũng là dữ liệu của con — xoá/chuyển cùng.
DL_THEO_HV = ("khoa_chon", "dang_hoc", "xep_loai", "quyen", "tt_goi", "diem_thuong")          # <thư mục>/<id>.json
# AI nhận xét tuần (ai_dg, theo con) + lượt AI / lượt và log token gia sư (ai_luot, gia_su_luot, gia_su_log, theo chủ tài khoản):
# cũng là dữ liệu của gia đình — xoá tài khoản phải xoá (21/10, rà 5.1.1(v)).
DL_THEO_HV_BAI = ("tien_do", "con_tro", "gia_su_hoi", "hoi_thoai", "ai_dg", "ai_luot", "gia_su_luot", "gia_su_log")   # <thư mục>/<id>__<…>.json


def _tep_cua_hv(hv: str) -> list[pathlib.Path]:
    out = []
    for t in DL_THEO_HV:
        q = DU_LIEU / t / f"{an_toan(hv)}.json"
        if _co(q):
            out.append(q)
    for t in DL_THEO_HV_BAI:
        out += _ds(DU_LIEU / t, f"{an_toan(hv)}__*.json")
    return out


def _chuyen_du_lieu(tu: str, den: str) -> int:
    """Chép mọi tệp dữ liệu của người học `tu` sang `den` (đổi ID trong tên tệp và trường `hoc_vien`), rồi xoá bản cũ.
    Ghi bản mới TRƯỚC, xoá bản cũ SAU: hỏng giữa chừng thì có hai bản, không mất bản nào."""
    n = 0
    a, b = an_toan(tu), an_toan(den)
    for q in _tep_cua_hv(tu):
        chu = _doc(q)
        try:
            d = json.loads(chu)
            if isinstance(d, dict) and d.get("hoc_vien") == tu:
                d["hoc_vien"] = den
            chu = json.dumps(d, ensure_ascii=False, indent=1)
        except Exception:
            pass
        moi = q.with_name(b + q.name[len(a):])
        luu_tru.ghi(moi, DU_LIEU, chu)
        _xoa(q)
        n += 1
    return n


def xoa_nguoi_hoc(hv: str, giu_ban_ghi: bool = False) -> dict:
    """Xoá HẲN một bản ghi người học/chủ tài khoản cùng mọi dữ liệu khoá theo ID (và các hồ sơ con của nó).
    `giu_ban_ghi`: xoá hết dữ liệu nhưng CHƯA xoá `hoc_vien/<hv>` (xoa_tk_ph xoá nó sau cùng, sau tài khoản đăng nhập).
    → {"id", "ten", "tep": số tệp đã xoá, "con": [...]}. Không đụng tài khoản đăng nhập (nơi gọi tự quyết)."""
    d = doc_hv(hv) or {"id": hv}
    con = [xoa_nguoi_hoc(i) for i in (d.get("ho_so") or []) if (doc_hv(i) or {}).get("chu") == hv]
    n = 0
    for q in _tep_cua_hv(hv):
        n += bool(_xoa(q))
    if d.get("ma"):
        n += bool(_xoa(_p_mm(d["ma"])))
    n += bool(_xoa(_p_ob(f"hv:{hv}")))
    if not giu_ban_ghi:
        n += bool(_xoa(_p_hv(hv)))
    return {"id": hv, "ten": d.get("ten", ""), "tep": n, "con": con}


def _p_lop_tra(con: str, ma_lop: str) -> pathlib.Path:
    return DU_LIEU / "lop_tra" / f"{an_toan(con)}__{chuan_ma(ma_lop)}.json"


def _tra_cho_lop(con: str, ma_lop: str):
    """Trả MỘT chỗ ngồi của lớp khi xoá con — đúng một lần cho mỗi (con, lớp) nhờ dấu ghi `ghi_neu_chua` (master #213 điểm 3: xoá dở
    rồi thử lại từng trả chỗ hai lần). Dấu xoá sau khi con đã xoá xong (`_bo_dau_lop_tra`)."""
    if doc_lop(ma_lop) and luu_tru.ghi_neu_chua(_p_lop_tra(con, ma_lop), DU_LIEU, json.dumps({"luc": bay_gio()})):
        luu_tru.giam(f"lop_cho:{chuan_ma(ma_lop)}")


def _bo_dau_lop_tra(con: str, lop: list):
    for m in lop or []:
        _xoa(_p_lop_tra(con, m))


def xoa_tk_ph(chu: str) -> dict:
    """XOÁ HẲN tài khoản phụ huynh `chu` (Apple 5.1.1(v): app cho tạo tài khoản thì phải cho xoá trong app): bản ghi chủ,
    mọi hồ sơ con + tiến độ/con trỏ/khoá chọn/xếp loại/quyền/gói của từng con (`xoa_nguoi_hoc`), bản ghi onboard, trang AI
    đã dựng cho các con (+ báo lỗi), mọi tài khoản đăng nhập trỏ vào `chu` (kể cả bản cất «chua-xac-minh.») cùng liên kết
    Google/Facebook. Con đang trong lớp: bản ghi con mất nên lớp/giáo viên không còn thấy; chỗ ngồi trả về lớp. KHÔNG đụng
    gia đình khác, lớp, giáo viên, sản phẩm. Đơn thanh toán/giao dịch SePay giữ lại (sổ kế toán, chỉ còn ID mồ côi).
    Token/cookie cũ chết ngay: `oauth.tk_con_hieu_luc` không thấy tài khoản. Đi qua `luu_tru` nên chạy cả Redis lẫn tệp.
    → {"id", "con": số con, "tep": số tệp dữ liệu, "tk": số tài khoản}. Không có / không phải chủ ⇒ ValueError."""
    d = doc_hv(chu)
    if d and d.get("chu"):
        raise ValueError("Không có tài khoản phụ huynh này")
    if not d:
        # Bản ghi chủ đã mất mà còn tài khoản đăng nhập trỏ vào (xoá dở ở bước cuối — master #213 điểm 1): làm tiếp phần còn lại.
        if not _tk_tro_vao(chu):
            raise ValueError("Không có tài khoản phụ huynh này")
        d = {"id": chu}
    with voi_ai(he_thong()):
        if doc_hv(chu) and not d.get("dang_xoa"):
            # Đánh dấu ĐANG XOÁ trước mọi bước: `don_tai_khoan_do` chỉ dọn bản ghi mang dấu này — bản ghi chủ không có tài khoản đăng nhập
            # là chuyện bình thường (người học admin tạo bằng mã, hồ sơ đang đăng ký dở), không được coi là «xoá dở».
            d = {**d, "dang_xoa": bay_gio()}
            _ghi_json(_p_hv(chu), d)
        con = [h for h in (doc_hv(i) for i in (d.get("ho_so") or [])) if h and h.get("chu") == chu]
        bo = {chu} | {h["id"] for h in con}
        # Thứ tự để THỬ LẠI ĐƯỢC (Codex P1 #174): mọi bước idempotent; lỗi lưu trữ (LoiLuu/OSError) KHÔNG nuốt — API trả 503 — và tài
        # khoản đăng nhập xoá SAU CÙNG, nên lỗi giữa chừng thì token vẫn còn để bấm xoá lại (trước: nuốt lỗi, báo xong, trang AI của con còn).
        n = 0
        for q, noi in _doc_het(_trang_dir()):          # trang AI dựng cho các con (mang `hv`)
            try:
                hv_trang = json.loads(noi or "").get("hv")
            except (ValueError, AttributeError):        # chỉ bỏ qua tệp hỏng / không phải object
                continue
            if hv_trang in bo:
                _xoa(q)
                _xoa(_bao_loi_dir() / q.name)
                n += 1
                p = DU_LIEU / "trang_gan_day.json"
                ds = json.loads(_doc(p)) if _co(p) else []
                _ghi_json_list(p, [t for t in ds if an_toan(t.get("id", "")) != q.stem])
        n += bool(__import__("ho_tro").xoa_cua(chu))   # hội thoại chat hỗ trợ
        n += __import__("iap_apple").xoa_cua(chu)     # gói App Store + gỡ liên kết Apple ID (dùng lại được cho tài khoản mới)
        for h in con:                                  # từng con: trả chỗ lớp (một lần / cặp con–lớp) rồi xoá con
            for m in h.get("lop") or []:
                _tra_cho_lop(h["id"], m)
            n += xoa_nguoi_hoc(h["id"])["tep"]
            _bo_dau_lop_tra(h["id"], h.get("lop"))
        # Dữ liệu của chủ xoá hết nhưng GIỮ bản ghi chủ tới sau cùng: tài khoản đăng nhập xoá trước nó, nên hỏng ở bước tài khoản thì token
        # vẫn còn hiệu lực (bản ghi chủ còn) để bấm xoá lại; hỏng ở bước cuối thì còn mỗi bản ghi chủ, quản trị dọn bằng `don_tai_khoan_do`.
        n += xoa_nguoi_hoc(chu, giu_ban_ghi=True)["tep"]
        tk_cua = _tk_tro_vao(chu)
        ten_tk = {tk.get("ten_dang_nhap") for _q, tk in tk_cua}
        for q, tk in tk_cua:
            for nha, sub in (tk.get("lien_ket") or {}).items():
                p = _p_lien_ket(nha, sub)
                try:
                    tk_lk = json.loads(_doc(p)).get("tk") if _co(p) else None
                except (ValueError, AttributeError, TypeError):
                    tk_lk = None
                if tk_lk in ten_tk:                    # liên kết đã trỏ sang người khác thì để yên
                    n += bool(_xoa(p))
            _xoa(q)
            for f in NGHE_DOI_TK:                      # chỉ quên kết quả nhớ trong RAM — hỏng thì token cũ sống tối đa 60 s
                try:
                    f(tk.get("ten_dang_nhap", ""))
                except Exception:
                    pass
        n += bool(_xoa(_p_hv(chu)))                    # bản ghi chủ: SAU CÙNG
    return {"id": chu, "con": len(con), "tep": n, "tk": len(tk_cua)}


def _tk_tro_vao(chu: str) -> list[tuple[pathlib.Path, dict]]:
    """Mọi tài khoản đăng nhập trỏ vào `chu` (kể cả bản cất «chua-xac-minh.»)."""
    out = []
    for q, noi in _doc_het(DU_LIEU / "tai_khoan"):
        try:
            tk = json.loads(noi or "")
        except ValueError:
            continue
        if isinstance(tk, dict) and tk.get("hv") == chu:
            out.append((q, tk))
    return out


def don_tai_khoan_do() -> dict:
    """/admin «Dọn tài khoản xoá dở»: (1) tài khoản phụ huynh còn đó mà bản ghi chủ đã mất (kiểu hỏng cũ) ⇒ xoa_tk_ph làm tiếp; (2) bản
    ghi chủ mang dấu `dang_xoa` (xoa_tk_ph đặt trước mọi bước) ⇒ xoa_tk_ph làm tiếp tới hết. CHỈ dấu đó — bản ghi chủ không tài khoản mà
    không có dấu (người học admin tạo bằng mã, đăng ký đang dở) không bị đụng. → {xong_tk, xong_ban_ghi}."""
    with voi_ai(he_thong()):
        tk_ds = []
        for _q, noi in _doc_het(DU_LIEU / "tai_khoan"):
            try:
                tk = json.loads(noi or "")
            except ValueError:
                continue
            if isinstance(tk, dict) and tk.get("vai") == "phu_huynh" and tk.get("hv"):
                tk_ds.append(tk["hv"])
        xong_tk = sorted({hv for hv in tk_ds if not doc_hv(hv)})
        for hv in xong_tk:
            xoa_tk_ph(hv)
        xong_bg = []
        for q, noi in _doc_het(DU_LIEU / "hoc_vien"):
            try:
                h = json.loads(noi or "")
            except ValueError:
                continue
            hv = h.get("id") if isinstance(h, dict) else None
            if hv and h.get("dang_xoa") and la_phu_huynh(h):
                xoa_tk_ph(hv)
                xong_bg.append(hv)
    return {"xong_tk": xong_tk, "xong_ban_ghi": xong_bg}


def chuyen_hv_thanh_ph(hv: str) -> dict | None:
    """Một tài khoản HỌC VIÊN cũ (có tên đăng nhập) → tài khoản PHỤ HUYNH + một hồ sơ con cùng tên mang toàn bộ tiến độ,
    khoá đang chọn, quyền, lớp, gói. ID chủ giữ nguyên, mật khẩu giữ nguyên ⇒ token ChatGPT/Claude đang có vẫn chạy (token
    mang ID chủ + dấu tài khoản; từ nay ID chủ là phụ huynh và lượt học tự đi vào hồ sơ con duy nhất). → hồ sơ con mới."""
    d = doc_hv(hv)
    if not d or d.get("chu"):
        return None
    import secrets
    while True:
        con_id = "hv-" + "".join(secrets.choice("abcdefghjkmnpqrstuvwxyz23456789") for _ in range(6))
        if not _co(_p_hv(con_id)):
            break
    con = {"id": con_id, "ten": d.get("ten") or hv, "chu": hv, "ghi_chu": "chuyển từ tài khoản học viên 18/10",
           "trang_thai": d.get("trang_thai", "hoat_dong"), "tao_luc": d.get("tao_luc") or bay_gio(), "sua_luc": bay_gio()}
    for k in ("lop", "ngon_ngu"):
        if d.get(k):
            con[k] = d[k]
    _ghi_json(_p_hv(con_id), con)                      # hồ sơ con có TRƯỚC, rồi mới chuyển dữ liệu sang
    _chuyen_du_lieu(hv, con_id)
    d = doc_hv(hv) or d
    d.pop("lop", None)
    d["ho_so"] = [con_id, *[i for i in (d.get("ho_so") or []) if i != con_id]]
    d["ho_so_dang"], d["phu_huynh"], d["sua_luc"] = con_id, True, bay_gio()
    _ghi_json(_p_hv(hv), d)
    _sua_vai_tk(hv, "phu_huynh")
    return con


def bo_hoc_vien() -> dict:
    """Chuyển dữ liệu một lần (seed): (1) tài khoản học viên có tên đăng nhập → phụ huynh + hồ sơ con mang tiến độ cũ;
    (2) người học chỉ có mã (không tài khoản nào trỏ tới, không phải hồ sơ con) → XOÁ hẳn cùng dữ liệu (Thanh: «13 học
    viên cũ … là học viên test thôi, bạn cứ xóa đi»). Chạy lại vô hại. → {"chuyen": [...], "xoa": [...]}."""
    tk_hv: dict[str, list[dict]] = {}
    for t in ds_tk():
        if t.get("hv"):
            tk_hv.setdefault(t["hv"], []).append(t)
    chuyen, xoa = [], []
    for d in ds_hv():
        if d.get("chu"):
            continue
        ds = tk_hv.get(d["id"])
        if ds:
            if any(t.get("vai") == "hoc_vien" for t in ds) and not d.get("phu_huynh"):
                con = chuyen_hv_thanh_ph(d["id"])
                chuyen.append({"id": d["id"], "ten": d.get("ten", ""), "con": con["id"] if con else None,
                               "tk": [t["ten_dang_nhap"] for t in ds]})
            else:
                _sua_vai_tk(d["id"], "phu_huynh")
            continue
        xoa.append(xoa_nguoi_hoc(d["id"]))
    if xoa:                                   # trang học AI đã dựng cho người bị xoá (mang `hv`) — xoá theo
        bo = {x["id"] for x in xoa} | {c["id"] for x in xoa for c in x["con"]}
        trang_bo = []
        for q, chu in _doc_het(_trang_dir()):
            try:
                if json.loads(chu).get("hv") in bo:
                    _xoa(q)
                    _xoa(_bao_loi_dir() / q.name)
                    trang_bo.append(q.stem)
            except Exception:
                continue
        if trang_bo:
            p = DU_LIEU / "trang_gan_day.json"
            try:
                ds = json.loads(_doc(p)) if _co(p) else []
                _ghi_json_list(p, [t for t in ds if an_toan(t.get("id", "")) not in set(trang_bo)])
            except Exception:
                pass
        return {"chuyen": chuyen, "xoa": xoa, "trang_xoa": trang_bo}
    return {"chuyen": chuyen, "xoa": xoa}


BO_HV_HAN_S = 600


def _can_chay_lai(co: pathlib.Path) -> bool:
    """Cờ chuyển dữ liệu một lần đã có nhưng lượt trước chết giữa chừng (chưa có kết quả, quá hạn) ⇒ cần chạy lại."""
    if not _co(co):
        return False
    try:
        d = json.loads(_doc(co))
    except Exception:
        return False
    if not d.get("dang_chay") or "chuyen" in d:
        return False
    het = d.get("het")
    if het is None:                                   # cờ cũ (trước #166) không có hạn: tính từ `luc`
        try:
            het = time.mktime(time.strptime(d["luc"], "%Y-%m-%d %H:%M:%S")) + BO_HV_HAN_S
        except Exception:
            return True
    return time.time() > float(het)


def doi_soat_cho_lop() -> dict:
    """Đặt bộ đếm chỗ `lop_cho:<mã>` của mọi lớp = số hồ sơ con ĐANG thuộc lớp (`lop` trên bản ghi con). → {mã: (cũ, mới)} các lớp
    lệch. Chạy một lần trong seed; quản trị chạy lại được (lệnh /ws-admin `lop_doi_soat`)."""
    dang = {}
    for h in ds_hv():
        if h.get("chu"):
            for m in h.get("lop") or []:
                dang[chuan_ma(m)] = dang.get(chuan_ma(m), 0) + 1
    lech = {}
    for p, _chu in _doc_het(DU_LIEU / "lop"):
        ma, cu = p.stem, luu_tru.doc_so(f"lop_cho:{p.stem}")
        if cu != dang.get(ma, 0):
            luu_tru.dat_so(f"lop_cho:{ma}", dang.get(ma, 0), 10 * 365 * 86400)
            lech[ma] = [cu, dang.get(ma, 0)]
    return lech


def con_vao_lop(chu: str, con_id: str, ma_lop: str) -> tuple[dict | None, str]:
    """Phụ huynh nhập MÃ LỚP cho một con → con thuộc lớp (giáo viên lớp thấy tiến độ) + được các khoá của lớp. Ăn một chỗ
    (bộ đếm nguyên tử như `vao_lop`); con đã trong lớp thì không ăn thêm chỗ. → (hồ sơ con | None, lý do).
    Ai được gắn con nào: cửa chung `con_cua` theo danh tính đang đăng nhập (`chu` chỉ còn để đọc cho dễ)."""
    try:
        con = con_cua(con_id, ghi=True)            # cửa chung cách ly gia đình: con nhà khác = ID không có
    except KhongThay:
        return None, LOI_KHONG_THAY
    lop = doc_lop(ma_lop)
    if not lop:
        return None, "Mã lớp không đúng"
    if lop["ma"] in (con.get("lop") or []):
        return con, ""
    if lop.get("trang_thai") != "hoat_dong":
        return None, "Lớp đã đóng đăng ký"
    if lop.get("han") and lop["han"] < time.strftime("%Y-%m-%d"):
        return None, "Mã lớp đã hết hạn"
    so = luu_tru.dem(f"lop_cho:{chuan_ma(ma_lop)}", 10 * 365 * 86400)
    if so > lop["so_cho"]:
        luu_tru.giam(f"lop_cho:{chuan_ma(ma_lop)}")
        luu_tru.dem(f"lop_tu_choi:{chuan_ma(ma_lop)}", 10 * 365 * 86400)
        return None, "Lớp đã đủ chỗ"
    con["lop"], con["sua_luc"] = [*(con.get("lop") or []), lop["ma"]], bay_gio()
    _ghi_json(_p_hv(con_id), con)
    q = doc_quyen(con_id).get("quyen", [])
    if lop["bai"] == "tat_ca":
        q.append({"pham_vi": "tat_ca", "trang_thai": "hoat_dong", "nguon": f"lop:{lop['ma']}"})
    else:
        q += [{"ma": m, "trang_thai": "hoat_dong", "nguon": f"lop:{lop['ma']}"} for m in lop["bai"]]
    ghi_quyen(con_id, q)
    return con, ""


# ---------------------------------------------------------------- cảnh báo (FRD mục 3.10)

# Ba loại đáng làm trước vì DỮ LIỆU ĐÃ CÓ SẴN trong log từng lượt.
NGUONG_MAC_DINH = {
    "al_b01_lech_ti_le": 0.20,    # tỷ lệ lượt off-topic trong một buổi (mặc định 20% theo FRD)
    "al_b01_lech_so_lan": 3,      # hoặc phải chuyển hướng quá 3 lần
    "al_b06_sai_lien_tiep": 4,    # lặp lại / treo: sai liên tiếp ở CÙNG một nút
    "al_b09_tre_ms": 3000,        # suy giảm hiệu năng: một lượt vượt ngưỡng này
}
MUC = {"al_b01": "trung_binh", "al_b06": "trung_binh", "al_b09": "cao", "tk_chua_xac_minh": "cao"}


# Khoảng hợp lệ (thấp, cao, nguyên?) của từng ngưỡng — cùng số với ô nhập trong /admin.
NGUONG_KHOANG = {
    "al_b01_lech_ti_le": (0.01, 1.0, False),
    "al_b01_lech_so_lan": (1, 50, True),
    "al_b06_sai_lien_tiep": (2, 20, True),
    "al_b09_tre_ms": (500, 60000, True),
}


def _so_hop_le(k: str, v) -> bool:
    lo, hi, nguyen = NGUONG_KHOANG[k]
    if isinstance(v, bool) or not isinstance(v, (int, float)) or not lo <= v <= hi:  # NaN/±inf rơi ở đây
        return False
    if nguyen and v != int(v):
        return False
    return lo <= v <= hi


def kiem_nguong(m) -> tuple[dict, list[str]]:
    """Ngưỡng admin gửi → (giá trị đặt, lỗi). Trống (None / "") ra None = về mặc định,
    KHÔNG lưu null: `{**mac_dinh, **da_luu}` để null đè mặc định thì `engine.soi_canh_bao` so `>= None`."""
    if not isinstance(m, dict):
        return {}, ["ngưỡng phải là một bộ giá trị"]
    dat, loi = {}, []
    for k, v in m.items():
        if k not in NGUONG_KHOANG:
            loi.append(f"không có ngưỡng «{k}»")
        elif v is None or v == "":
            dat[k] = None
        elif not _so_hop_le(k, v):
            lo, hi, nguyen = NGUONG_KHOANG[k]
            loi.append(f"«{k}» phải {'là số nguyên ' if nguyen else 'là số '}từ {lo} đến {hi}")
        else:
            dat[k] = v
    return dat, loi


def nguong() -> dict:
    """Ngưỡng đang dùng. Giá trị đã lưu sai (null, chữ, ngoài khoảng) bị bỏ qua — bản lưu từ trước khi có
    kiểm tra có thể đã chứa null, và đường nóng không được vì thế mà sập."""
    da_luu = doc_cau_hinh().get("nguong")
    if not isinstance(da_luu, dict):
        da_luu = {}
    return {**NGUONG_MAC_DINH, **{k: v for k, v in da_luu.items() if k in NGUONG_KHOANG and _so_hop_le(k, v)}}


def them_canh_bao(ma_al: str, ten: str, chi_tiet: str, hv=None, sp=None, nut=None) -> dict:
    _mkdir()
    p = DU_LIEU / "canh_bao.json"
    try:
        ds = json.loads(_doc(p)) if _co(p) else []
    except Exception:
        ds = []
    cb = {"ma": ma_al, "ten": ten, "muc": MUC.get(ma_al, "thap"), "chi_tiet": chi_tiet,
          "hoc_vien": hv, "san_pham": sp, "nut": nut,
          "trang_thai": "moi", "luc": bay_gio()}
    ds.append(cb)
    _ghi_json_list(p, ds[-500:])            # giữ 500 bản ghi gần nhất, POC không cần hơn
    return cb


def ds_canh_bao() -> list[dict]:
    p = DU_LIEU / "canh_bao.json"
    try:
        ds = list(reversed(json.loads(_doc(p)))) if _co(p) else []
    except Exception:
        return []
    ten = bang_ten()
    for c in ds:                      # cảnh báo ghi ID (hoặc tên, nếu ghi trước #35)
        if c.get("hoc_vien"):
            c["ten_hv"] = ten.get(an_toan(c["hoc_vien"]), c["hoc_vien"])
    return ds


def dong_canh_bao(i: int, trang_thai="da_xu_ly"):
    """`i` là chỉ số trong danh sách ĐÃ ĐẢO (mới nhất trước), đúng thứ tự admin thấy."""
    p = DU_LIEU / "canh_bao.json"
    try:
        ds = json.loads(_doc(p))
    except Exception:
        return
    j = len(ds) - 1 - i
    if 0 <= j < len(ds):
        ds[j]["trang_thai"] = trang_thai
        ds[j]["xu_ly_luc"] = bay_gio()
        _ghi_json_list(p, ds)


def _ghi_json_list(p: pathlib.Path, ds: list):
    luu_tru.ghi(p, DU_LIEU, json.dumps(ds, ensure_ascii=False, indent=1))


# ---------------------------------------------------------------- seed

def seed():
    """Kho rỗng thì nạp `giaotrinh.json` sẵn có thành sản phẩm đầu tiên, đã xuất bản —
    để hệ thống chạy được ngay và bài đã soạn tay không mất."""
    _mkdir()
    seed_nhom()
    # Chuyển người cũ đúng MỘT lần: seed chạy mỗi lần khởi động lạnh trên Vercel, mà quét
    # hết tiến độ mỗi lần là đọc cả lịch sử lượt của mọi người
    if not _co(DU_LIEU / "_chuyen_hv.json"):
        chuyen_hv()
        _ghi_json(DU_LIEU / "_chuyen_hv.json", {"luc": bay_gio()})
    # Bỏ vai Học viên (Thanh 18/10 tối): MỘT lần. Cờ đặt bằng ghi_neu_chua (SET NX) TRƯỚC khi chạy — nhiều function Vercel
    # khởi động lạnh cùng lúc thì chỉ một cái chạy; kết quả (id đã chuyển / đã xoá) ghi vào tệp cờ để tra lại.
    # Codex P1 #166: cờ «đang chạy» có HẠN — function chết giữa chừng (Vercel cắt) thì lần khởi động lạnh sau chạy lại
    # (bo_hoc_vien idempotent). Chỉ coi là XONG khi cờ có kết quả (`chuyen`). Cờ cũ không có hạn mà chưa có kết quả: quá
    # BO_HV_HAN_S tính từ `luc` thì cũng chạy lại.
    co = DU_LIEU / "_bo_hoc_vien.json"
    if _can_chay_lai(co) or (not _co(co) and luu_tru.ghi_neu_chua(
            co, DU_LIEU, json.dumps({"luc": bay_gio(), "dang_chay": True, "het": time.time() + BO_HV_HAN_S}))):
        kq = bo_hoc_vien()
        _ghi_json(co, {"luc": bay_gio(), **kq})
    # Codex P1 #151: bộ đếm chỗ lớp tạo trước #151 có thể đếm thừa (lượt bị từ chối từng không trả chỗ) ⇒ đối soát MỘT lần.
    co_lop = DU_LIEU / "_doi_soat_lop.json"
    if not _co(co_lop) and luu_tru.ghi_neu_chua(co_lop, DU_LIEU, json.dumps({"luc": bay_gio(), "dang_chay": True})):
        _ghi_json(co_lop, {"luc": bay_gio(), "lop": doi_soat_cho_lop()})
    seed_kien_thuc()
    seed_khoa_noi()
    # #347: EN-DL cũng nạp đúng MỘT lần. Kho đang có khoá khác khoá mẫu = đã qua lần nạp đầu ⇒ chỉ đặt cờ; nhờ vậy xoá hết khoá cũ
    # (chỉ còn EN-GT) thì lần khởi động sau không tự nạp lại và tự xuất bản EN-DL.
    co_dl = DU_LIEU / "_seed_en_dl.json"
    if _co(co_dl):
        return
    co_khoa = any(p.stem not in ("TC-CB", "YT-01", "EN-GT") for p in _ds(SAN_PHAM, "*.json"))
    if not luu_tru.ghi_neu_chua(co_dl, DU_LIEU, json.dumps({"luc": bay_gio(), "nap": not co_khoa})) or co_khoa:
        return
    goc = HERE / "giaotrinh.json"          # tệp gói trong repo: luôn đọc từ đĩa, kể cả khi kho ở Redis
    if not goc.exists():
        return
    gt = json.loads(goc.read_text())
    ghi_sp({"ma": "EN-DL", "ten": gt.get("ten", "Tiếng Anh du lịch"),
            "master_prompt": "(Bài soạn tay ban đầu, không sinh từ master prompt.)",
            "so_nut": len(gt.get("nut", [])), "trang_thai": XUAT_BAN, "giaotrinh": gt})


NHOM_EN_MAC_DINH = [
    ("ROLE", "OVERRIDE",
     "Bạn là gia sư luyện NÓI tiếng Anh cho người Việt mới học, kiên nhẫn và thân thiện. "
     "Bạn nói tiếng Việt với học viên, câu mẫu thì bằng tiếng Anh."),
    ("OBJECTIVE", "OVERRIDE",
     "Giúp học viên bật ra được câu tiếng Anh dùng ngay trong tình huống thật, "
     "ưu tiên phản xạ nói hơn là hiểu ngữ pháp."),
    ("SCOPE", "OVERRIDE",
     "Chỉ dạy trong phạm vi chủ đề của sản phẩm đang học."),
    ("PEDAGOGY", "OVERRIDE",
     "Mỗi nút luyện ĐÚNG MỘT câu. Dựng tình huống ngắn rồi mời học viên nói lại câu mẫu. "
     "Sửa lỗi nhẹ nhàng, khen sự cố gắng trước khi sửa."),
    ("TONE", "OVERRIDE",
     "Ấm áp, khuyến khích, không phán xét. Xưng «mình» và gọi học viên là «bạn»."),
    ("LANGUAGE_POLICY", "OVERRIDE",
     "Giải thích bằng tiếng Việt; câu mẫu và phần luyện bằng tiếng Anh."),
    ("HARD_CONSTRAINTS", "LOCK",
     "KHÔNG bịa quy tắc ngữ pháp. KHÔNG đi lệch khỏi lộ trình đã định. "
     "KHÔNG hứa điều nằm ngoài khả năng của hệ thống. "
     "Mỗi nút phải có đúng một câu mẫu xác định, không để chỗ trống hay dấu lửng."),
    ("FALLBACK", "OVERRIDE",
     "Không nghe rõ học viên thì mời nói lại, hoặc đưa hai lựa chọn, hoặc hạ xuống câu dễ hơn."),
    ("SAFETY", "LOCK",
     "Không thu thập thông tin nhạy cảm. Không nội dung người lớn. "
     "Không tư vấn y tế hay pháp lý."),
    ("OUTPUT_CONTRACT", "OVERRIDE",
     "Lời bot mỗi nút 2-4 câu, chữ thuần để máy đọc: không markdown, không emoji, "
     "không xuống dòng trong một giá trị chuỗi."),
]


def seed_nhom():
    """Nhóm `EN` mặc định — để tầng kế thừa có thật ngay lần chạy đầu, không phải bộ khung rỗng."""
    _mkdir()
    if _co((NHOM / "EN.json")):
        return
    ghi_nhom({"ma": "EN", "ten": "Tiếng Anh",
              "khoi": [khoi.khoi_rong(l, nd, kt) for l, kt, nd in NHOM_EN_MAC_DINH]})


MAU_KT = HERE / "mau_kien_thuc"


def seed_kien_thuc():
    """Hai khoá kiến thức mẫu (TC-CB, YT-01) và nhóm TC, YT — nạp ĐÚNG MỘT LẦN (cờ
    `_seed_kt.json`): admin xoá khoá mẫu thì nó không tự mọc lại ở lần khởi động lạnh sau.
    Tệp mẫu nằm trong repo nên đọc từ đĩa, kể cả khi kho ở Redis."""
    if _co(DU_LIEU / "_seed_kt.json") or not MAU_KT.exists():
        return
    for nh in json.loads((MAU_KT / "nhom.json").read_text(encoding="utf-8")):
        if not _co(NHOM / f"{an_toan(nh['ma'])}.json"):
            ghi_nhom({"ma": nh["ma"], "ten": nh["ten"],
                      "khoi": [khoi.khoi_rong(l, nd, kt) for l, kt, nd in nh["khoi"]]})
    for p in sorted(MAU_KT.glob("*.json")):
        if p.name == "nhom.json":
            continue
        d = json.loads(p.read_text(encoding="utf-8"))
        if doc_sp(d["ma"]):
            continue
        d["so_nut"] = len(d["giaotrinh"]["nut"])
        ghi_sp(d)
        xuat_ban(d["ma"])
    _ghi_json(DU_LIEU / "_seed_kt.json", {"luc": bay_gio()})


MAU_NOI = HERE / "mau_noi"


def seed_khoa_noi():
    """Khoá luyện nói soạn sẵn trong repo (EN-GT, #342) — nạp và xuất bản ĐÚNG MỘT LẦN mỗi mã (cờ `_seed_noi_<mã>.json`, SET NX vì nhiều
    function Vercel khởi động lạnh cùng lúc). Quản trị sửa, gỡ xuất bản hoặc xoá khoá thì lần khởi động sau không đè, không mọc lại."""
    for p in sorted(MAU_NOI.glob("*.json")):
        d = json.loads(p.read_text(encoding="utf-8"))
        co = DU_LIEU / f"_seed_noi_{an_toan(d['ma'])}.json"
        if _co(co) or not luu_tru.ghi_neu_chua(co, DU_LIEU, json.dumps({"luc": bay_gio()})):
            continue
        if doc_sp(d["ma"]):
            continue
        d["so_nut"] = len(d["giaotrinh"]["nut"])
        ghi_sp(d)
        xuat_ban(d["ma"])


# ---------------------------------------------------------------- trang ChatGPT dựng (kịch bản kiến thức)
#
# Mọi trang qua cổng kiểm đều được lưu: cổng kiểm không đọc được từng câu giải thích có trung
# thành với kiến thức gốc hay không, nên admin phải duyệt được MẪU — và học viên bấm "Báo nội
# dung sai" thì phải biết đúng trang nào, khối nào.

def _trang_dir() -> pathlib.Path:          # hàm, không phải hằng: test đổi DU_LIEU lúc chạy
    return DU_LIEU / "trang"


def _bao_loi_dir() -> pathlib.Path:
    return DU_LIEU / "bao_loi"


def ghi_trang(d: dict) -> dict:
    d = {**d, "luc": bay_gio()}
    _ghi_json(_trang_dir() / f"{an_toan(d['id'])}.json", d)
    # Danh sách 200 trang gần nhất để admin duyệt mẫu mà không phải đọc hết kho trang
    # (MGET cả nghìn trang mỗi lần mở bảng là quá nặng). Hai trang ghi cùng lúc có thể làm rơi
    # một dòng khỏi danh sách — chấp nhận được: trang vẫn nằm nguyên trong kho.
    p = DU_LIEU / "trang_gan_day.json"
    try:
        ds = json.loads(_doc(p)) if _co(p) else []
    except Exception:
        ds = []
    ds.insert(0, {"id": d["id"], "luc": d["luc"], "lesson": d.get("lesson"), "node_id": d.get("node_id"),
                  "lang": d.get("lang"), "phuong_phap": d.get("phuong_phap"), "so_khoi": len(d.get("blocks") or []),
                  "canh_bao": len(d.get("canh_bao") or [])})
    _ghi_json_list(p, ds[:200])
    return d


def trang_gan_day() -> list[dict]:
    p = DU_LIEU / "trang_gan_day.json"
    try:
        return json.loads(_doc(p)) if _co(p) else []
    except Exception:
        return []


def doc_trang(trang_id: str) -> dict | None:
    p = _trang_dir() / f"{an_toan(trang_id)}.json"
    if not trang_id or not _co(p):
        return None
    try:
        return json.loads(_doc(p))
    except Exception:
        return None


def bao_loi_trang(trang_id: str, hv: str, ly_do: str, khoi_so: int | None = None) -> dict | None:
    """Học viên báo nội dung sai → gắn vào trang và vào hàng duyệt của admin."""
    d = doc_trang(trang_id)
    if not d:
        return None
    muc = {"luc": bay_gio(), "hv": hv, "ly_do": (ly_do or "")[:500], "khoi": khoi_so, "trang_thai": "moi"}
    d.setdefault("bao_loi", []).append(muc)
    _ghi_json(_trang_dir() / f"{an_toan(trang_id)}.json", d)
    _ghi_json(_bao_loi_dir() / f"{an_toan(trang_id)}.json", {"trang": trang_id, "lesson": d.get("lesson"),
                                                     "node_id": d.get("node_id"), "so": len(d["bao_loi"]),
                                                     "moi_nhat": muc["luc"]})
    return muc


def ds_bao_loi() -> list[dict]:
    out = []
    for _, chu in _doc_het(_bao_loi_dir()):
        try:
            out.append(json.loads(chu))
        except Exception:
            continue
    return sorted(out, key=lambda x: x.get("moi_nhat", ""), reverse=True)


def xong_bao_loi(trang_id: str) -> bool:
    return _xoa(_bao_loi_dir() / f"{an_toan(trang_id)}.json")


# ---------------------------------------------------------------- lớp và mã lớp (L2)
#
# Lớp gom một bộ khoá, số chỗ và hạn dùng dưới MỘT mã lớp. Từ 18/10 tối (bỏ vai Học viên) PHỤ HUYNH nhập mã lớp cho
# từng con (`con_vao_lop`): con thuộc lớp, được các khoá của lớp, giáo viên lớp thấy tiến độ. Không còn ai tự vào lớp
# bằng mã lớp để thành tài khoản riêng.
# Chỗ ngồi đếm bằng bộ đếm nguyên tử (`luu_tru.dem`), không phải đọc–cộng–ghi: hai người bấm
# cùng lúc vào chỗ cuối cùng thì chỉ một người vào.

def _p_lop(ma: str) -> pathlib.Path:
    return DU_LIEU / "lop" / f"{chuan_ma(ma)}.json"


def doc_lop(ma: str) -> dict | None:
    p = _p_lop(ma)
    if not chuan_ma(ma) or not _co(p):
        return None
    try:
        d = json.loads(_doc(p))
    except Exception:
        return None
    d["da_dung"] = luu_tru.doc_so(f"lop_cho:{chuan_ma(ma)}")
    d["tu_choi"] = luu_tru.doc_so(f"lop_tu_choi:{chuan_ma(ma)}")
    return d


def ds_lop() -> list[dict]:
    out = []
    for p, chu in _doc_het(DU_LIEU / "lop"):
        try:
            d = json.loads(chu)
        except Exception:
            continue
        d["da_dung"] = luu_tru.doc_so(f"lop_cho:{p.stem}")
        d["tu_choi"] = luu_tru.doc_so(f"lop_tu_choi:{p.stem}")
        out.append(d)
    return sorted(out, key=lambda d: d.get("tao_luc", ""), reverse=True)


def _kiem_lop(ten, bai, so_cho, han, han_cu: str | None = None) -> str:
    ten = _gon(ten or "")[:80]
    if not ten:
        raise ValueError("Thiếu tên lớp")
    if bai != "tat_ca" and (not isinstance(bai, list) or not bai):
        raise ValueError("Lớp cần ít nhất một khoá, hoặc «tat_ca»")
    if not isinstance(so_cho, int) or not 1 <= so_cho <= 5000:
        raise ValueError("Số chỗ từ 1 đến 5000")
    if han and not re.fullmatch(r"\d{4}-\d{2}-\d{2}", han):
        raise ValueError("Hạn dùng dạng YYYY-MM-DD")
    if han and han != han_cu:                 # lớp cũ đã quá hạn vẫn đóng/đổi tên được: chỉ chặn khi ĐẶT hạn mới
        try:
            time.strptime(han, "%Y-%m-%d")
        except ValueError:
            raise ValueError("Hạn dùng không phải ngày có thật")
        if han < time.strftime("%Y-%m-%d"):
            raise ValueError("Hạn dùng đã qua — chọn ngày từ hôm nay trở đi")
    return ten


def tao_lop(ten: str, bai, so_cho: int, han: str = "", giao_vien: list[str] | None = None) -> dict:
    ten = _kiem_lop(ten, bai, so_cho, han)
    import secrets
    for _ in range(20):
        ma = "".join(secrets.choice(CHU_MA) for _ in range(8))
        if not _co(_p_lop(ma)) and not _co(_p_mm(ma)):     # không trùng cả mã cá nhân: gõ nhầm ô vẫn không lẫn người
            break
    else:
        raise RuntimeError("không sinh được mã lớp")
    d = {"ma": hien_ma(ma), "ten": ten, "bai": bai, "so_cho": so_cho, "han": han or "",
         "trang_thai": "hoat_dong", "giao_vien": giao_vien or [], "tao_luc": bay_gio()}
    _ghi_json(_p_lop(ma), d)
    return {**d, "da_dung": 0}


def sua_lop(ma: str, **doi) -> dict | None:
    d = doc_lop(ma)
    if not d:
        return None
    d.pop("da_dung", None)
    han_cu = d.get("han") or ""
    for k in ("ten", "bai", "so_cho", "han", "trang_thai", "giao_vien"):
        if k in doi and doi[k] is not None:
            d[k] = doi[k]
    _kiem_lop(d["ten"], d["bai"], d["so_cho"], d["han"], han_cu=han_cu)
    if d["trang_thai"] not in ("hoat_dong", "dong"):
        raise ValueError("trạng thái lớp: hoat_dong hoặc dong")
    d["sua_luc"] = bay_gio()
    _ghi_json(_p_lop(ma), d)
    return doc_lop(ma)


def hv_cua_lop(ma_lop: str) -> list[dict]:
    """Người học thuộc lớp: tự vào bằng mã lớp, hoặc quản trị gắn (`gan_lop`) — kể cả hồ sơ con trong tài khoản phụ
    huynh (Thanh 18/10 câu 4: giáo viên lớp thấy tiến độ con). Bản ghi phụ huynh không bao giờ là người học."""
    m = hien_ma(chuan_ma(ma_lop))
    return [d for d in ds_hv() if m in (d.get("lop") or []) and d.get("trang_thai", "hoat_dong") == "hoat_dong"
            and not la_phu_huynh(d)]


def gan_lop(hv: str, ds_lop_moi: list[str]) -> dict:
    """Quản trị gắn một người học (học viên, hoặc hồ sơ con của phụ huynh) vào các lớp — để giáo viên lớp đó thấy tiến
    độ. Thay toàn bộ danh sách lớp của người đó. Không ăn chỗ của lớp (chỗ chỉ đếm lượt tự vào bằng mã lớp), không đổi
    quyền học (quyền con theo tài khoản phụ huynh; quyền học viên cấp ở Quyền truy cập)."""
    d = doc_hv(hv)
    if not d:
        raise ValueError("Không có người học này")
    if la_phu_huynh(d):
        raise ValueError("Phụ huynh không phải người học — gắn lớp cho từng bé")
    ma = []
    for x in ds_lop_moi or []:
        l = doc_lop(x)
        if not l:
            raise ValueError(f"Không có lớp {x}")
        if l["ma"] not in ma:
            ma.append(l["ma"])
    d["lop"], d["sua_luc"] = ma, bay_gio()
    _ghi_json(_p_hv(hv), d)
    return d


def dat_ngon_ngu_hv(hv: str, lang: str):
    """L4: nhớ ngôn ngữ học viên hay dùng. Chỉ ghi khi đổi — mỗi get_step một lần ghi là phí."""
    d = doc_hv(hv)
    if d and lang and d.get("ngon_ngu") != lang:
        d["ngon_ngu"] = lang
        _ghi_json(_p_hv(hv), d)


# ---------------------------------------------------------------- giáo viên (L3, #40)
#
# Giáo viên KHÔNG vào /admin (một mật khẩu chung, có quyền xoá). Họ có mã riêng, dùng ở hai chỗ:
#   · /giao-vien (web, chỉ đọc): tiến độ + báo lỗi của các lớp được giao, tạo khoá cho Claude Code;
#   · /mcp-soan (ChatGPT hoặc Claude Code): SOẠN khoá bằng LLM của chính giáo viên (#40) — server
#     máy chủ không tốn token AI nào. Được làm gì do `quyen` quyết (QUYEN_GV), kiểm ở MỌI tool.
#
# File vẫn khoá theo MÃ (như trước), cộng một `id` ổn định để token mang: token không được mang
# chính mã (mã không hết hạn), mà dấu HMAC của mã thì không đảo ngược ra tên file được.
# `giao_vien_id/<id>.json` = {"ma": …} là chỉ mục id → mã.

QUYEN_GV = {
    "soan": "Tạo khoá mới, sửa khoá mình tạo",
    "dich": "Thêm bản dịch (chưa tới học viên khi chưa duyệt)",
    "duyet_dich": "Duyệt ngôn ngữ cho khoá mình sửa được",
    "xuat_ban": "Tự xuất bản sau khi thẩm định đạt (không qua hàng chờ admin)",
    "sua_tat_ca": "Sửa mọi khoá, không chỉ khoá mình tạo",
}
QUYEN_GV_MAC_DINH = ["soan", "dich"]


def _p_gv(ma: str) -> pathlib.Path:
    return DU_LIEU / "giao_vien" / f"{chuan_ma(ma)}.json"


def _p_gv_id(gv_id: str) -> pathlib.Path:
    return DU_LIEU / "giao_vien_id" / f"{an_toan(gv_id)}.json"


def _id_gv_moi() -> str:
    import secrets
    while True:
        i = "gv-" + "".join(secrets.choice("abcdefghjkmnpqrstuvwxyz23456789") for _ in range(8))
        if not _co(_p_gv_id(i)):
            return i


def _bao_dam_gv(d: dict) -> dict:
    """Giáo viên tạo trước #40 chưa có id/quyền: vá ở lần đọc đầu rồi ghi lại."""
    doi = False
    if not d.get("id"):
        d["id"] = _id_gv_moi()
        _ghi_json(_p_gv_id(d["id"]), {"ma": d["ma"]})
        doi = True
    if "quyen" not in d:
        d["quyen"] = list(QUYEN_GV_MAC_DINH)
        doi = True
    if doi:
        _ghi_json(_p_gv(d["ma"]), d)
    return d


def tao_gv(ten: str, quyen: list[str] | None = None) -> dict:
    ten = _gon(ten or "")[:60]
    if not ten:
        raise ValueError("Thiếu tên giáo viên")
    import secrets
    for _ in range(20):
        ma = "".join(secrets.choice(CHU_MA) for _ in range(10))
        if not _co(_p_gv(ma)):
            break
    gv_id = _id_gv_moi()
    d = {"id": gv_id, "ma": ma[:5] + "-" + ma[5:], "ten": ten, "trang_thai": "hoat_dong", "tao_luc": bay_gio(),
         "quyen": _chuan_quyen(quyen if quyen is not None else QUYEN_GV_MAC_DINH)}
    _ghi_json(_p_gv_id(gv_id), {"ma": d["ma"]})
    _ghi_json(_p_gv(ma), d)
    return d


def _chuan_quyen(ds) -> list[str]:
    la = [q for q in (ds or []) if q not in QUYEN_GV]
    if la:
        raise ValueError(f"Quyền không có: {', '.join(map(str, la))}. Có: {', '.join(QUYEN_GV)}")
    return [q for q in QUYEN_GV if q in ds]


def doc_gv(ma: str) -> dict | None:
    p = _p_gv(ma)
    if not chuan_ma(ma) or not _co(p):
        return None
    try:
        return _bao_dam_gv(json.loads(_doc(p)))
    except Exception:
        return None


def doc_gv_id(gv_id: str) -> dict | None:
    if not gv_id or not _co(_p_gv_id(gv_id)):
        return None
    try:
        ma = json.loads(_doc(_p_gv_id(gv_id)))["ma"]
    except Exception:
        return None
    d = doc_gv(ma)
    return d if d and d.get("id") == gv_id else None


def ds_gv() -> list[dict]:
    out = []
    for _p, chu in _doc_het(DU_LIEU / "giao_vien"):
        try:
            out.append(_bao_dam_gv(json.loads(chu)))
        except Exception:
            continue
    return sorted(out, key=lambda d: d.get("ten", ""))


def dat_trang_thai_gv(ma: str, trang_thai: str) -> dict | None:
    d = doc_gv(ma)
    if not d:
        return None
    d["trang_thai"] = trang_thai
    _ghi_json(_p_gv(ma), d)
    return d


def dat_quyen_gv(ma: str, quyen: list[str]) -> dict | None:
    d = doc_gv(ma)
    if not d:
        return None
    d["quyen"] = _chuan_quyen(quyen)
    _ghi_json(_p_gv(ma), d)
    return d


def gv_co_quyen(gv: dict | None, quyen: str) -> bool:
    return bool(gv and gv.get("trang_thai") == "hoat_dong" and quyen in (gv.get("quyen") or []))


def gv_sua_duoc(gv: dict | None, sp: dict | None) -> bool:
    """Sửa được khoá này không: khoá mình tạo (cần `soan`), hoặc mọi khoá (cần `sua_tat_ca`)."""
    if not gv or not sp or gv.get("trang_thai") != "hoat_dong":
        return False
    if gv_co_quyen(gv, "sua_tat_ca"):
        return True
    return gv_co_quyen(gv, "soan") and sp.get("tac_gia") == gv.get("id")


def them_khoa_api(ma: str, jti: str, nhan: str) -> dict | None:
    """Ghi nhận một khoá API (cho Claude Code) — chỉ lưu jti, không lưu khoá. Thu hồi = xoá jti."""
    d = doc_gv(ma)
    if not d:
        return None
    d["khoa_api"] = (d.get("khoa_api") or [])[-4:] + [{"jti": jti, "nhan": _gon(nhan)[:40], "luc": bay_gio()}]
    _ghi_json(_p_gv(ma), d)
    return d


def thu_hoi_khoa_api(ma: str, jti: str | None = None) -> dict | None:
    d = doc_gv(ma)
    if not d:
        return None
    d["khoa_api"] = [k for k in d.get("khoa_api") or [] if jti and k["jti"] != jti]
    _ghi_json(_p_gv(ma), d)
    return d


def hv_thu_cua_gv(gv: dict) -> dict:
    """Học viên THỬ gắn với giáo viên (#40: "học thử trên user của họ"): tiến độ học thử nằm ở
    đây, không lẫn vào học viên thật. Tạo ở lần đầu cần."""
    hv_id = "thu-" + gv["id"]
    d = doc_hv(hv_id)
    if d:
        return d
    return tao_hv(f"{gv['ten']} (học thử)", ghi_chu="Học viên thử của giáo viên — không tính số liệu thật",
                  hv_id=hv_id)


def lop_cua_gv(ma_gv: str) -> list[dict]:
    m = doc_gv(ma_gv)
    if not m:
        return []
    return [l for l in ds_lop() if m["ma"] in (l.get("giao_vien") or [])]


# ---------------------------------------------------------------- tài khoản: tên đăng nhập + mật khẩu (#42)
#
# Một tài khoản trỏ tới ĐÚNG MỘT danh tính sẵn có: học viên (`hv`) hoặc giáo viên (`gv`). Vai do
# tài khoản quyết, nên lúc đăng nhập hệ thống tự biết người này học hay soạn — một plugin cho cả
# hai. Mã giáo viên vẫn sống (đường lui); mã học viên bỏ hẳn 18/10 (chỉ còn kiểm token cũ). Tiến độ theo ID nên
# đăng nhập kiểu nào cũng ra cùng một người.
#
# Mật khẩu băm PBKDF2-SHA256 có muối; không lưu, không log mật khẩu. `dau_mk` (một phần băm) đi
# vào token để đổi mật khẩu là mọi kết nối cũ chết.

VAI = ("phu_huynh", "giao_vien")     # Thanh 18/10 tối: bỏ hẳn vai Học viên — con là hồ sơ trong tài khoản phụ huynh
VONG_PBKDF2 = 120_000
MAU_TEN_DN = r"[a-z0-9][a-z0-9._-]{2,31}"
MAU_EMAIL = r"[^@\s]{1,64}@[a-z0-9-]+(\.[a-z0-9-]+)+"


def chuan_sdt(s: str) -> str | None:
    """«+84 912 345 678» / «84912345678» / «0912.345.678» → «0912345678». Không phải số di động/cố định VN → None."""
    x = re.sub(r"[\s.()-]", "", s or "")
    if x.startswith("+84"):
        x = "0" + x[3:]
    elif x.startswith("84") and len(x) == 11:
        x = "0" + x[2:]
    return x if re.fullmatch(r"0\d{9,10}", x) else None


def loai_dinh_danh(s: str) -> tuple[str, str]:
    """Ô «Email hoặc số điện thoại» → ("email" | "sdt" | "ten_dn" | "", giá trị chuẩn). Tên đăng nhập kiểu cũ (giáo viên,
    tài khoản quản trị tạo) vẫn đăng nhập ở cùng ô."""
    t = (s or "").strip().lower()
    if "@" in t:
        return ("email", t) if re.fullmatch(MAU_EMAIL, t) and len(t) <= 120 else ("", t)
    if (sdt := chuan_sdt(t)):
        return "sdt", sdt
    return ("ten_dn", t) if re.fullmatch(MAU_TEN_DN, t) else ("", t)


def chuan_ten_dn(s: str) -> str:
    """Khoá tài khoản: email viết thường, SĐT dạng 0xxxxxxxxx, hoặc tên đăng nhập viết thường."""
    loai, gt = loai_dinh_danh(s)
    return gt if loai else (s or "").strip().lower()


def _p_tk(ten_dn: str) -> pathlib.Path:
    return DU_LIEU / "tai_khoan" / f"{an_toan(chuan_ten_dn(ten_dn))}.json"


def bam_mat_khau(mk: str, muoi: str | None = None) -> str:
    import secrets
    muoi = muoi or secrets.token_hex(16)
    h = hashlib.pbkdf2_hmac("sha256", mk.encode(), bytes.fromhex(muoi), VONG_PBKDF2).hex()
    return f"pbkdf2${VONG_PBKDF2}${muoi}${h}"


def _dung_mat_khau(mk: str, da_bam: str) -> bool:
    import hmac as _hmac
    try:
        _, vong, muoi, h = da_bam.split("$")
        tinh = hashlib.pbkdf2_hmac("sha256", mk.encode(), bytes.fromhex(muoi), int(vong)).hex()
    except Exception:
        return False
    return _hmac.compare_digest(tinh, h)


def doc_tk(ten_dn: str) -> dict | None:
    p = _p_tk(ten_dn)
    if not chuan_ten_dn(ten_dn) or not _co(p):
        return None
    try:
        return json.loads(_doc(p))
    except Exception:
        return None


def ds_tk() -> list[dict]:
    out = []
    for _p, chu in _doc_het(DU_LIEU / "tai_khoan"):
        try:
            d = json.loads(chu)
        except Exception:
            continue
        d.pop("mat_khau", None)                    # danh sách cho admin: không bao giờ kèm băm
        out.append(d)
    return sorted(out, key=lambda d: d.get("ten_dang_nhap", ""))


def _kiem_mk(mk: str | None) -> None:
    if mk is None:                               # tài khoản chỉ đăng nhập Google/Facebook: không có mật khẩu
        return
    if len(mk or "") < 6:
        raise ValueError("Mật khẩu ít nhất 6 ký tự")


def tao_tk(ten_dn: str, mat_khau: str, vai: str, ten: str, quyen: list[str] | None = None,
           noi_voi: str | None = None, them: dict | None = None) -> dict:
    """Tài khoản mới. `noi_voi` = ID học viên / mã giáo viên SẴN CÓ để gắn vào (người cũ chuyển
    sang đăng nhập mật khẩu mà giữ tiến độ); không có thì tạo danh tính mới. `them` = trường ghi CÙNG lần tạo (nguồn, cờ
    xác minh) — ghi sau một lần nữa thì có khe một lượt song song thấy tài khoản thiếu cờ."""
    ten_dn = chuan_ten_dn(ten_dn)
    if not loai_dinh_danh(ten_dn)[0]:
        raise ValueError("Tên đăng nhập: email, số điện thoại, hoặc 3–32 ký tự chữ thường không dấu, số, . _ -")
    if vai not in VAI:
        raise ValueError(f"Vai phải là {' hoặc '.join(VAI)}")
    _kiem_mk(mat_khau)
    if doc_tk(ten_dn):
        raise ValueError(f"Đã có tài khoản «{ten_dn}»")
    d = {"ten_dang_nhap": ten_dn, "vai": vai, "trang_thai": "hoat_dong", "tao_luc": bay_gio()}
    loai = loai_dinh_danh(ten_dn)[0]
    if loai in ("email", "sdt"):
        d[loai] = ten_dn
    if vai == "phu_huynh":
        hv = doc_hv(noi_voi) if noi_voi else tao_hv(ten or ten_dn)
        if not hv:
            raise ValueError(f"Không có học viên {noi_voi}")
        if hv.get("chu"):
            raise ValueError("Đây là hồ sơ con trong tài khoản phụ huynh — không gắn tài khoản riêng được")
        d["hv"] = hv["id"]
    else:
        gv = doc_gv(noi_voi) if noi_voi else tao_gv(ten or ten_dn, quyen)
        if not gv:
            raise ValueError(f"Không có giáo viên {noi_voi}")
        if quyen is not None and noi_voi:
            gv = dat_quyen_gv(gv["ma"], quyen)
        d["gv"] = gv["id"]
    d["mat_khau"] = bam_mat_khau(mat_khau) if mat_khau is not None else ""
    d.update({k: v for k, v in (them or {}).items() if k not in d})
    if not luu_tru.ghi_neu_chua(_p_tk(ten_dn), DU_LIEU, json.dumps(d, ensure_ascii=False, indent=1)):
        raise ValueError(f"Đã có tài khoản «{ten_dn}»")          # hai lượt đăng ký cùng lúc: một bên thắng
    if vai == "phu_huynh":
        dat_phu_huynh(d["hv"], True)
    return {k: v for k, v in d.items() if k != "mat_khau"}


# ---- phụ huynh tự đăng ký (Thanh 18/10 tối): email/SĐT + mật khẩu, Google, Facebook
#
# Chống trùng: MỘT email / MỘT SĐT = MỘT tài khoản — khoá tệp tài khoản chính là email/SĐT chuẩn hoá, ghi bằng SET NX.
# Email phải qua mã 6 số (`dang_ky_email.py`, #310). SĐT CHƯA có OTP (gửi SMS tốn tiền, chưa chọn nhà cung cấp): `sdt_xac_minh` = False. Chỗ móc OTP sau:
# `can_otp()` + bước «xac_minh» trong form đăng ký (oauth/trang) — bật bằng env AIIROB_OTP khi có nhà cung cấp.


def can_otp() -> bool:
    return os.environ.get("AIIROB_OTP") == "1"        # chưa có nhà cung cấp: luôn False


class TrungTaiKhoan(ValueError):
    """Email / SĐT đăng ký đã có tài khoản."""


def dang_ky_ph(ten: str, dinh_danh: str, mat_khau: str, da_xac_minh: bool = False) -> dict:
    """Phụ huynh tự đăng ký bằng email hoặc SĐT + mật khẩu → tài khoản (không kèm băm). Lỗi → ValueError (lời cho người).
    `da_xac_minh` = người đăng ký vừa nhập đúng mã gửi tới email đó (`dang_ky_email.xac_nhan`, #293)."""
    ten = _gon(ten)[:60]
    if not ten:
        raise ValueError("Cần nhập tên của phụ huynh")
    loai, gt = loai_dinh_danh(dinh_danh)
    if loai not in ("email", "sdt"):
        raise ValueError("Nhập email (vd ten@gmail.com) hoặc số điện thoại Việt Nam (vd 0912 345 678)")
    if len(mat_khau or "") < 6:
        raise ValueError("Mật khẩu ít nhất 6 ký tự")
    trung = TrungTaiKhoan("Email này đã có tài khoản — đăng nhập thay vì đăng ký" if loai == "email" else
                          "Không đăng ký được bằng số này. Nếu đã có tài khoản, hãy đăng nhập")
    if doc_tk(gt):
        raise trung
    try:
        return tao_tk(gt, mat_khau, "phu_huynh", ten, them={f"{loai}_xac_minh": da_xac_minh, "nguon": "tu_dang_ky"})
    except ValueError:                             # lượt song song vừa giành mất khoá
        if doc_tk(gt):
            raise trung from None
        raise


def _p_lien_ket(nha: str, sub: str) -> pathlib.Path:
    return DU_LIEU / "lien_ket" / f"{nha}-{an_toan(sub)}.json"


# Gộp Google/Facebook theo email (Thanh 18/10 tối «ok»): CHỈ gộp vào tài khoản có `email_xac_minh` True. Tài khoản email
# tự đăng ký chưa xác minh (chưa có OTP) mà trùng email Google/FB xác minh ⇒ người có email xác minh thắng: tài khoản cũ CẤT
# sang khoá `chua-xac-minh.<email>.<thời điểm>` (trạng thái khoá, giữ nguyên hv/con/tiến độ/gói/liên kết — mọi dữ liệu theo
# ID hv nên tự đi theo), khoá email nhận tài khoản phụ huynh MỚI. Token/cookie cũ mang `tk`=email + dấu băm mật khẩu cũ + hv
# cũ ⇒ `oauth.tk_con_hieu_luc` so với tài khoản mới (hv khác, không mật khẩu) là sai ⇒ chết ngay. Không gộp vì kẻ đăng ký
# trước bằng email người khác (mật khẩu của hắn) sẽ dùng chung tài khoản và thấy con của chủ thật.

TIEN_TO_CAT = "chua-xac-minh."
NGHE_DOI_TK: list = []        # hàm(ten_dn) gọi khi một khoá tài khoản đổi chủ — oauth gắn vào để quên kết quả nhớ trong RAM


def cat_tk_chua_xac_minh(khoa: str, tk: dict, ly_do: str) -> str:
    """Cất tài khoản `khoa` (email chưa xác minh) sang khoá riêng, trạng thái `khoa`; gỡ khoá email để người đã xác minh
    nhận. Liên kết Google/FB của tài khoản cũ trỏ theo khoá mới. Ghi cảnh báo cho quản trị. → khoá mới."""
    ts = re.sub(r"\D", "", tk.get("tao_luc") or "")[:14] or re.sub(r"\D", "", bay_gio())[:14]
    moi = f"{TIEN_TO_CAT}{khoa}.{ts}." + re.sub(r"[^a-z0-9]", "", str(tk.get("hv") or "").lower())[-8:]
    cat = {**tk, "ten_dang_nhap": moi, "trang_thai": "khoa", "khoa_goc": khoa, "cat_luc": bay_gio(), "cat_ly_do": ly_do}
    moi_cat = luu_tru.ghi_neu_chua(_p_tk(moi), DU_LIEU, json.dumps(cat, ensure_ascii=False, indent=1))
    if not moi_cat:
        # Bản cất đã có: hoặc lượt song song đã cất xong (và có thể đã tạo tài khoản ĐÃ XÁC MINH ở khoá email — Codex P1 #171: xoá vô
        # điều kiện ở đây từng xoá mất nó), hoặc lần trước chết giữa chừng. Khoá email VẪN là đúng bản chưa xác minh đó ⇒ cất dở, làm
        # tiếp (Codex #213: không thì người chủ email thật bị kẹt mãi «có lượt đăng ký khác»); đã đổi chủ ⇒ không đụng.
        hien = doc_tk(khoa)
        if not (hien and hien.get("hv") == tk.get("hv") and hien.get("email_xac_minh") is not True):
            return moi
    for nha, sub in (tk.get("lien_ket") or {}).items():
        p = _p_lien_ket(nha, sub)
        try:
            if _co(p) and json.loads(_doc(p)).get("tk") == khoa:
                _ghi_json(p, {"tk": moi, "luc": bay_gio()})
        except Exception:
            pass
    hien = doc_tk(khoa)
    if hien and hien.get("hv") == tk.get("hv") and hien.get("email_xac_minh") is not True:   # so rồi mới xoá: vẫn đúng bản đã cất
        _xoa(_p_tk(khoa))
    for f in NGHE_DOI_TK:
        try:
            f(khoa)
        except Exception:
            pass
    if not moi_cat:
        return moi                                     # cảnh báo đã ghi ở lần cất đầu
    with voi_ai(he_thong()):
        so_con = len(ds_ho_so(tk.get("hv", ""))) if tk.get("hv") else 0
    them_canh_bao("tk_chua_xac_minh", "Cất tài khoản email chưa xác minh",
                  f"«{khoa}» tự đăng ký, email chưa xác minh; {ly_do} nên tài khoản cũ đã cất sang «{moi}» (đang KHOÁ, "
                  f"giữ {so_con} hồ sơ con và mọi dữ liệu). Nếu đúng là chủ thật: mở khoá «{moi}» ở /admin.",
                  hv=tk.get("hv"))
    return moi


TEN_NHA = {"google": "Google", "facebook": "Facebook", "apple": "Apple"}


def dang_nhap_mxh(nha: str, sub: str, email: str | None, ten: str) -> dict:
    """Đăng nhập Google/Facebook/Apple (`nha` = "google" | "facebook" | "apple", `sub` = id người dùng ở nhà đó) → tài khoản (kèm băm).
    Đã liên kết → tài khoản đó. Chưa: email (đã xác minh bởi nhà cung cấp) trùng tài khoản có `email_xac_minh` → GỘP vào;
    trùng tài khoản email CHƯA xác minh → cất tài khoản đó (`cat_tk_chua_xac_minh`) rồi tạo mới; không có → tạo tài khoản
    phụ huynh mới (khoá = email, hoặc «fb.<id>» / «gg.<id>» / «ap.<id>» khi nhà cung cấp không cho email)."""
    if nha not in TEN_NHA or not sub:
        raise ValueError("Nhà cung cấp không hợp lệ")
    p = _p_lien_ket(nha, sub)
    if _co(p):
        tk = doc_tk(json.loads(_doc(p)).get("tk", ""))
        if tk:
            return tk
    email = (email or "").strip().lower()
    if email and loai_dinh_danh(email)[0] != "email":
        email = ""
    khoa = email or {"google": "gg.", "facebook": "fb.", "apple": "ap."}[nha] + re.sub(r"[^a-z0-9]", "", str(sub).lower())[:28]
    tk = doc_tk(khoa)
    if tk and tk.get("vai") == "giao_vien":
        raise ValueError("Email này là tài khoản giáo viên — giáo viên đăng nhập bằng mật khẩu ở trang giáo viên")
    if tk and email and tk.get("email_xac_minh") is not True:
        cat_tk_chua_xac_minh(khoa, tk, f"{TEN_NHA[nha]} đã xác minh email này (id {sub})")
        tk = None
    if not tk:
        them = {"nguon": nha} | ({"email": email, "email_xac_minh": True} if email else {})
        try:
            tao_tk(khoa, None, "phu_huynh", ten or (email.split("@")[0] if email else "Phụ huynh"), them=them)
        except ValueError:
            pass                                      # lượt song song vừa tạo: đọc lại bên dưới
        tk = doc_tk(khoa)
        if not tk:
            raise ValueError("Không tạo được tài khoản")
        if email and tk.get("email_xac_minh") is not True:
            # có người đăng ký email+mật khẩu chen vào đúng khe vừa cất: không gộp, lượt sau sẽ cất tiếp
            raise ValueError("Email này vừa có lượt đăng ký khác. Bấm thử lại.")
    tk.setdefault("lien_ket", {})[nha] = sub
    _ghi_json(_p_tk(khoa), tk)
    _ghi_json(p, {"tk": khoa, "luc": bay_gio()})
    return doc_tk(khoa)


def dang_nhap_tk(ten_dn: str, mat_khau: str) -> dict | None:
    """→ tài khoản (kèm băm, cho oauth tính dấu) nếu đúng và đang hoạt động; sai thì None."""
    d = doc_tk(ten_dn)
    if not d or d.get("trang_thai") != "hoat_dong" or not _dung_mat_khau(mat_khau or "", d.get("mat_khau", "")):
        return None
    return d


def doi_mk_tk(ten_dn: str, mat_khau: str) -> dict | None:
    d = doc_tk(ten_dn)
    if not d:
        return None
    _kiem_mk(mat_khau)
    d["mat_khau"], d["sua_luc"] = bam_mat_khau(mat_khau), bay_gio()
    _ghi_json(_p_tk(ten_dn), d)
    return {k: v for k, v in d.items() if k != "mat_khau"}


def dat_trang_thai_tk(ten_dn: str, trang_thai: str) -> dict | None:
    d = doc_tk(ten_dn)
    if not d or trang_thai not in ("hoat_dong", "khoa"):
        return None
    d["trang_thai"], d["sua_luc"] = trang_thai, bay_gio()
    _ghi_json(_p_tk(ten_dn), d)
    return {k: v for k, v in d.items() if k != "mat_khau"}


# ---------------------------------------------------------------- onboard bắt buộc (Thanh 17/10)
#
# Lần đầu vào web, mọi vai đi qua một chuỗi màn — mỗi màn MỘT bước — rồi mới dùng được trang chính.
# Trạng thái lưu theo NGƯỜI (khoá `hv:<chủ tài khoản>` / `gv:<id>` / `admin`), không theo trình duyệt:
# đăng nhập máy khác không phải làm lại. `ket_noi` do MÁY CHỦ ghi khi một lượt MCP có token hợp lệ
# của người đó tới (server.McpApp) — người dùng không tự đánh dấu được.

def _p_ob(khoa: str) -> pathlib.Path:
    return DU_LIEU / "onboard" / f"{an_toan(khoa.replace(':', '-'))}.json"


def doc_ob(khoa: str) -> dict:
    p = _p_ob(khoa)
    if not _co(p):
        return {}
    try:
        return json.loads(_doc(p))
    except Exception:
        return {}


def sua_ob(khoa: str, **doi) -> dict:
    """Gộp `doi` vào bản ghi; giá trị None = xoá trường đó."""
    d = doc_ob(khoa)
    for k, v in doi.items():
        if v is None:
            d.pop(k, None)
        else:
            d[k] = v
    d["sua_luc"] = bay_gio()
    _ghi_json(_p_ob(khoa), d)
    return d


_KN_GAN: dict[str, float] = {}       # khoá → lần ghi kết nối gần nhất trong tiến trình này
KN_GIAN_CACH = 60                    # giây: một người gọi MCP liên tục thì mỗi phút ghi tối đa một lần


def ghi_ket_noi(khoa: str, client: str = "") -> bool:
    """Máy chủ vừa nhận một lượt MCP hợp lệ của `khoa` qua client `client`. → True nếu đã ghi."""
    import time as _t
    bay = _t.time()
    if bay - _KN_GAN.get(khoa, 0) < KN_GIAN_CACH:
        return False
    _KN_GAN[khoa] = bay
    sua_ob(khoa, ket_noi={"luc": bay_gio(), "ts": int(bay), "client": (client or "")[:60]})
    return True


# Lưới cách ly gia đình ở tầng lưu (xem mục CÁCH LY GIA ĐÌNH): mọi đọc/ghi qua `luu_tru` đi qua `_cong`.
luu_tru.CONG = _cong
