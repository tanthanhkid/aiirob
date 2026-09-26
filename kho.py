"""Kho dữ liệu POC: sản phẩm (master prompt + giáo trình đã sinh) và tiến độ học viên.

File JSON phẳng trong `du_lieu/` — soi và sửa tay được bằng mắt, không thêm dependency.
Quy mô POC nên không cần khoá ghi: một máy, vài sản phẩm, vài học viên.
"""
import hashlib
import json
import os
import pathlib
import re
import time

import khoi
import luu_tru

HERE = pathlib.Path(__file__).parent
DU_LIEU = HERE / "du_lieu"
SAN_PHAM = DU_LIEU / "san_pham"
TIEN_DO = DU_LIEU / "tien_do"
NHOM = DU_LIEU / "nhom"        # Master Prompt tầng L1, dùng chung cho nhiều sản phẩm
BAN = DU_LIEU / "ban"          # ảnh chụp bất biến của giáo trình mỗi lần xuất bản

NHAP, XUAT_BAN = "nhap", "xuat_ban"


def _mkdir():
    if luu_tru.che_do() != "tep":
        return                    # Redis không có thư mục
    SAN_PHAM.mkdir(parents=True, exist_ok=True)
    TIEN_DO.mkdir(parents=True, exist_ok=True)
    BAN.mkdir(parents=True, exist_ok=True)
    NHOM.mkdir(parents=True, exist_ok=True)
    (DU_LIEU / "quyen").mkdir(parents=True, exist_ok=True)
    (DU_LIEU / "ma_moi").mkdir(parents=True, exist_ok=True)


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

def ds_san_pham(chi_xuat_ban=False) -> list[dict]:
    """Danh sách sản phẩm, KHÔNG kèm giáo trình (cho nhẹ). Mới sửa xếp trước."""
    _mkdir()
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
                    "so_nut": len(gt.get("nut", [])), "sua_luc": d.get("sua_luc", "")})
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
    return co, n


# ---------------------------------------------------------------- nhóm sản phẩm (L1)

def ds_nhom() -> list[dict]:
    _mkdir()
    out = []
    for p, chu in _doc_het(NHOM):
        try:
            d = json.loads(chu)
        except Exception as e:
            out.append({"ma": p.stem, "ten": f"⚠ FILE HỎNG — {e}", "so_khoi": 0})
            continue
        out.append({"ma": d.get("ma"), "ten": d.get("ten"), "so_khoi": len(d.get("khoi") or [])})
    return sorted(out, key=lambda d: d.get("ma") or "")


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
    if not any((k.get("loai") or "").upper() == "SCOPE"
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
    if not ghim or td.get("xong") or ghim >= moi:
        return sp["giaotrinh"], moi, False
    anh = doc_ban(ma, ghim)
    if not anh:
        # Ảnh chụp mất (xoá tay, đĩa hỏng). Rơi về bản sống là đúng — nhưng người gọi phải
        # biết để nói ra, vì đây chính là tình huống bài đổi dưới chân người học.
        return sp["giaotrinh"], moi, True
    return anh["giaotrinh"], ghim, True


def ghim_ban(hv: str, ma: str, n: int):
    """Ghi số bản vào tiến độ. Chỉ ghi khi CHƯA ghim, hoặc khi học viên đã học xong bản cũ."""
    if not hv or not ma or not n:
        return
    d = doc_td(hv, ma)
    if d.get("ban") and not d.get("xong"):
        return
    d["ban"], d["sua_luc"] = n, bay_gio()
    if d.get("xong"):                 # sang bản mới là học lại từ đầu, không giữ cờ xong cũ
        d["xong"], d["nut_i"] = False, 0
    _ghi_json(_p_td(hv, ma), d)


# ---------------------------------------------------------------- tiến độ

def _p_td(hv: str, ma: str) -> pathlib.Path:
    return TIEN_DO / f"{an_toan(hv)}__{an_toan(ma)}.json"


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


def cap_nhat_hoc(hv: str, ma: str, nut_id: str, nhan: str, loi_mac=None, log=None):
    """Cập nhật Student State sau một lượt: năng lực, lỗi hay mắc, hàng đợi ôn tập."""
    if not hv or not ma:
        return
    d = doc_td(hv, ma)
    muc = _ap_hoc(d, nut_id, nhan, loi_mac)
    _ghi_json(_p_td(hv, ma), d)
    if log:
        log("HOC", nut_id, f"năng lực={d['nang_luc'].get(nut_id)}",
            f"hộp Leitner={muc['hop'] if muc else '-'}", f"ôn lại {muc['den_ngay'] if muc else '-'}")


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
        d["ban"] = ban
    for l in luot_ds:
        d["luot"].append(l)
        _ap_hoc(d, l["nut"], l["nhan"])
    d["nut_i"], d["xong"], d["sua_luc"] = nut_i, xong, bay_gio()
    if khoa:
        d["khoa_da_ghi"] = (d.get("khoa_da_ghi", []) + [khoa])[-50:]
    _ghi_json(_p_td(hv, ma), d)
    return d, False


def den_han_on(hv: str, ma: str) -> list[str]:
    """Các nút đã đến hạn ôn lại — đầu vào cho giai đoạn ôn tập giãn cách."""
    if not hv or not ma:
        return []
    hom_nay = time.strftime("%Y-%m-%d")
    return [x["nut"] for x in doc_td(hv, ma)["on_tap"]
            if x.get("den_ngay") and x["den_ngay"] <= hom_nay]


def ghi_diem(hv: str, ma: str, diem: dict):
    if not hv or not ma:
        return
    d = doc_td(hv, ma)
    d["diem"].append({**diem, "luc": bay_gio()})
    _ghi_json(_p_td(hv, ma), d)


def ghi_td(hv: str, ma: str, nut_i: int, xong: bool, luot: dict | None = None, log=None):
    """Cập nhật vị trí đang học; `luot` có thì nối thêm vào lịch sử.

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
    _ghi_json(_p_td(hv, ma), d)


def them_luot(hv: str, ma: str, luot: dict):
    """Nối một lượt vào lịch sử mà KHÔNG đụng vị trí đang học — cho buổi ôn."""
    if not hv or not ma:
        return
    d = doc_td(hv, ma)
    d["luot"].append(luot)
    d["sua_luc"] = bay_gio()
    _ghi_json(_p_td(hv, ma), d)


def ds_td(ma: str | None = None) -> list[dict]:
    """Tiến độ mọi học viên (của một sản phẩm, hoặc tất cả). Kèm lượt gần nhất.

    Bỏ qua bản ghi trỏ tới sản phẩm không còn — lưới an toàn cho tiến độ mồ côi do file bị
    xoá tay, vì `xoa_sp` đã dọn kèm rồi.
    """
    _mkdir()
    con = {p.stem for p in _ds(SAN_PHAM, "*.json")}
    ban_moi = {}                 # mã sản phẩm → số bản hiện hành, để chỉ ra ai đang ở bản cũ
    for q, chu in _doc_het(SAN_PHAM):
        try:
            sp = json.loads(chu)
            ban_moi[sp.get("ma")] = sp.get("ban") or 0
        except Exception:
            continue
    out = []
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
        out.append({"hoc_vien": d.get("hoc_vien"), "san_pham": d.get("san_pham"),
                    "nut_i": d.get("nut_i", 0), "xong": d.get("xong", False),
                    "so_luot": len(luot), "cuoi": luot[-1] if luot else None,
                    "diem": diem[-1] if diem else None, "so_lan_cham": len(diem),
                    "da_dat": sum(1 for v in (d.get("nang_luc") or {}).values() if v == "da_dat"),
                    "loi_hay_mac": d.get("loi_hay_mac") or {},
                    "on_tap": len(on), "sua_luc": d.get("sua_luc", ""),
                    "ban": d.get("ban", 0),
                    "ban_moi": ban_moi.get(d.get("san_pham"), 0)})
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
    for q in doc_quyen(hv).get("quyen", []):
        if q.get("trang_thai") not in (None, "hoat_dong"):
            continue
        if q.get("den_ngay") and q["den_ngay"] < hom_nay:
            continue
        if q.get("pham_vi") == "tat_ca" or q.get("ma") == ma:
            return True, "có quyền"
    return False, f"«{hv}» chưa được cấp quyền dùng sản phẩm này"


# ---------------------------------------------------------------- mã mời (danh tính học viên)
#
# Một mã = một học viên, không hết hạn, admin thu hồi được. Mã là DANH TÍNH: có mã thì biết là
# ai, khỏi gõ tên (gõ tên thì ai cũng xem được tiến độ của người khác). Quyền học sản phẩm nào
# vẫn do `co_quyen` quyết — mã chỉ trả lời "đây là ai", để không có hai hệ phân quyền song song.

CHU_MA = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"      # bỏ 0/O, 1/I: đọc qua điện thoại hay nhầm


def chuan_ma(ma: str) -> str:
    return re.sub(r"[^A-Z0-9]", "", (ma or "").upper())


def _p_mm(ma: str) -> pathlib.Path:
    return DU_LIEU / "ma_moi" / f"{chuan_ma(ma)}.json"


def hien_ma(ma: str) -> str:
    c = chuan_ma(ma)
    return f"{c[:4]}-{c[4:]}" if len(c) == 8 else c


def tao_ma_moi(hoc_vien: str, ghi_chu: str = "") -> dict:
    import secrets
    hv = " ".join((hoc_vien or "").split())
    if not hv:
        raise ValueError("Thiếu tên học viên")
    _mkdir()
    for _ in range(20):
        ma = "".join(secrets.choice(CHU_MA) for _ in range(8))
        if not _co(_p_mm(ma)):
            break
    d = {"ma": hien_ma(ma), "hoc_vien": hv, "trang_thai": "hoat_dong",
         "ghi_chu": (ghi_chu or "").strip()[:200], "tao_luc": bay_gio()}
    _ghi_json(_p_mm(ma), d)
    return d


def doc_ma_moi(ma: str) -> dict | None:
    c = chuan_ma(ma)
    if len(c) != 8:
        return None
    p = _p_mm(c)
    try:
        return json.loads(_doc(p)) if _co(p) else None
    except Exception:
        return None


def ds_ma_moi() -> list[dict]:
    out = []
    for _p, chu in _doc_het(DU_LIEU / "ma_moi"):
        try:
            out.append(json.loads(chu))
        except Exception:
            continue
    return sorted(out, key=lambda d: d.get("tao_luc", ""), reverse=True)


def dat_trang_thai_ma(ma: str, trang_thai: str) -> dict | None:
    """`thu_hoi` hoặc `hoat_dong` (mở lại). Tiến độ không mất: nó theo tên học viên, không theo mã."""
    d = doc_ma_moi(ma)
    if not d or trang_thai not in ("thu_hoi", "hoat_dong"):
        return None
    d["trang_thai"], d["sua_luc"] = trang_thai, bay_gio()
    _ghi_json(_p_mm(ma), d)
    return d


def hv_tu_ma(ma: str) -> tuple[str | None, str]:
    """Mã → (tên học viên, lý do). Thông điệp lỗi cố ý chung chung: nói "mã đã bị thu hồi"
    là xác nhận cho người dò rằng mã đó từng có thật."""
    d = doc_ma_moi(ma)
    if not d or d.get("trang_thai") != "hoat_dong":
        return None, "Mã học viên không đúng hoặc không còn dùng được"
    return d["hoc_vien"], "ok"


# ---------------------------------------------------------------- cảnh báo (FRD mục 3.10)

# Ba loại đáng làm trước vì DỮ LIỆU ĐÃ CÓ SẴN trong log từng lượt.
NGUONG_MAC_DINH = {
    "al_b01_lech_ti_le": 0.20,    # tỷ lệ lượt off-topic trong một buổi (mặc định 20% theo FRD)
    "al_b01_lech_so_lan": 3,      # hoặc phải chuyển hướng quá 3 lần
    "al_b06_sai_lien_tiep": 4,    # lặp lại / treo: sai liên tiếp ở CÙNG một nút
    "al_b09_tre_ms": 3000,        # suy giảm hiệu năng: một lượt vượt ngưỡng này
}
MUC = {"al_b01": "trung_binh", "al_b06": "trung_binh", "al_b09": "cao"}


def nguong() -> dict:
    return {**NGUONG_MAC_DINH, **(doc_cau_hinh().get("nguong") or {})}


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
        return list(reversed(json.loads(_doc(p)))) if _co(p) else []
    except Exception:
        return []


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
    if any(_ds(SAN_PHAM, "*.json")):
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
