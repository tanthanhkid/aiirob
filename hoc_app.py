"""Học NGAY TRONG APP phụ huynh AiiRob (Thanh 20/10/2026 21:1x) — con học trên máy phụ huynh / máy tính bảng, không cần ChatGPT.

Thanh: *"Đường học qua ChatGPT plugin/MCP khó bán → xây trang học ngay trong app phụ huynh"*. Đường MCP VẪN GIỮ (tuỳ chọn phụ
"Học cùng ChatGPT/Claude"), hai đường ghi CÙNG một bản tiến độ (`kho.doc_td`) nên học bên nào cũng nối tiếp được bên kia.

Ở đây chỉ có luật học — chấm KHÔNG gọi AI, tái dùng đúng các hàm của MCP:
  · bài luyện nói (`noi`): khuôn buổi `khuon_buoi.dung_buoi` (S1…S8), chấm khớp chuỗi `mcp_hoc.cham`, gợi ý/khen tất định
    `loi_day.goi_y_sai` / `loi_day.khen`. Buổi đang dở lưu ở `td["buoi_dang"]` (cờ `app`), mỗi câu ghi ngay một lượt.
  · khoá kiến thức (`kien_thuc`): `dao_dien.buoc` + `mcp_hoc._nop` (cùng đường `submit_checkpoint` của widget ChatGPT);
    điểm kiểm gửi app qua `mcp_hoc._nut_cho_chatgpt` → `kien_thuc.dk_cho_hoc_vien` — ĐÁP ÁN KHÔNG BAO GIỜ RỜI MÁY CHỦ.
  · gói giáo trình (`goi`): học bằng trò chuyện với gia sư (`gia_su.py`), bấm "Xong buổi" ghi `goi_prompt.ghi_ket_qua`.

Điểm thưởng (mới, 20/10): +10 câu/điểm kiểm đúng ngay lần đầu, +5 đúng sau khi đã sai, +50 xong buổi (kiến thức: xong một phần).
Lưu `diem_thuong/<con>.json` {tong, gan_day:[…]} qua `kho` (tệp JSON hoặc Redis).
"""
import contextlib
import contextvars
import threading

import kho
import khuon_buoi
import kien_thuc
import loi_day
import ca_tinh

DIEM_DUNG_LAN_DAU = 10
DIEM_DUNG_SAU = 5
DIEM_XONG_BUOI = 50
GAN_DAY = 30

KHEN_KT = ("Chính xác! Giỏi quá!", "Đúng rồi, con hiểu bài lắm!", "Tuyệt vời — làm chuẩn luôn!", "Đúng! Rob thích cách con nghĩ!",
           "Hay quá, đúng rồi nè!", "Xuất sắc!")
GOI_Y_KT = {
    "trac_nghiem": "Chưa đúng rồi. Đọc lại phần kiến thức ở trên rồi chọn lại nhé.",
    "tinh_so": "Số này chưa đúng. Làm lại phép tính từng bước, nhớ xem đơn vị nhé.",
    "sap_xep": "Có mục chưa đúng chỗ. Nghĩ xem việc nào phải làm trước nhé.",
    "ghep_cap": "Có cặp ghép chưa đúng. Đọc lại từng mục rồi ghép lại nhé.",
    "dien_cho_trong": "Chưa khớp rồi. Xem lại phần kiến thức, kiểm tra chính tả nhé.",
}


class LoiHoc(Exception):
    def __init__(self, ma: str, thong_diep: str, http: int = 400):
        super().__init__(thong_diep)
        self.ma, self.thong_diep, self.http = ma, thong_diep, http


# ---------------------------------------------------------------- điểm thưởng

def _p_diem(hv: str):
    return kho.DU_LIEU / "diem_thuong" / f"{kho.an_toan(hv)}.json"


def _doc_json(p) -> dict:
    import json
    try:
        return json.loads(kho._doc(p)) if kho._co(p) else {}
    except Exception:
        return {}


def diem_thuong(hv: str) -> int:
    return int(_doc_json(_p_diem(hv)).get("tong") or 0)


def _theo_khoa(d: dict) -> dict[str, int]:
    """Điểm từng khoá từ bản ghi điểm `d`. Điểm có từ trước #275 chưa chia khoá (tổng > cộng các khoá) thì chia lại theo `gan_day` (mỗi mục có
    «<mã khoá>:…»); phần cũ hơn `gan_day` giữ được thì tính cho khoá của mục cũ nhất còn thấy. Không đổi `tong` (#291: chỉ là số hiển thị)."""
    tk = {k: int(v or 0) for k, v in d["theo_khoa"].items() if isinstance(k, str)} if isinstance(d.get("theo_khoa"), dict) else {}
    thieu = int(d.get("tong") or 0) - sum(tk.values())
    if thieu <= 0:
        return tk
    thay: dict[str, int] = {}                        # điểm từng khoá thấy trong `gan_day`, theo thứ tự cũ → mới
    for g in d.get("gan_day") or []:
        ma, co, _ = str(g.get("ly_do") or "").partition(":")
        if ma and co:
            thay[ma] = thay.get(ma, 0) + int(g.get("so") or 0)
    cu_nhat = next(iter(thay), None)
    for ma, so in thay.items():
        them = min(thieu, max(0, so - tk.get(ma, 0)))
        if them:
            tk[ma] = tk.get(ma, 0) + them
            thieu -= them
    if thieu and cu_nhat:
        tk[cu_nhat] = tk.get(cu_nhat, 0) + thieu
    return tk


def diem_khoa(hv: str) -> dict[str, int]:
    """#275: điểm thưởng con đã nhận theo từng khoá. Tổng và trần lượt vẫn theo CON."""
    return _theo_khoa(_doc_json(_p_diem(hv)))


def _diem_tra(hv: str, ma: str, cong: int, tong: int) -> dict:
    """`diemThuong` trong kết quả trả lời: vừa cộng, tổng của con, điểm của khoá đang học (#291)."""
    return {"cong": cong, "tong": tong, "khoa": diem_khoa(hv).get(ma, 0)}


def cong_diem(hv: str, so: int, ly_do: str) -> int:
    """Cộng điểm thưởng → tổng mới. `so` ≤ 0 thì chỉ đọc. `ly_do` = «<mã khoá>:…» ⇒ cộng cả vào điểm của khoá đó (#275)."""
    d = _doc_json(_p_diem(hv))
    tong = int(d.get("tong") or 0)
    if so <= 0:
        return tong
    tk = _theo_khoa(d)                               # chốt phần điểm cũ chưa chia khoá TRƯỚC khi `gan_day` trôi mất
    tong += so
    gan = (d.get("gan_day") or []) + [{"luc": kho.bay_gio(), "so": so, "ly_do": ly_do}]
    ma = ly_do.split(":", 1)[0] if ":" in ly_do else ""
    if ma:
        tk[ma] = int(tk.get(ma) or 0) + so
    kho._ghi_json(_p_diem(hv), {"tong": tong, "gan_day": gan[-GAN_DAY:], "theo_khoa": tk})
    return tong


# ---------------------------------------------------------------- khoá đang học

def loai_cua(sp: dict) -> str:
    import goi_prompt
    if goi_prompt.la_goi(sp):
        return "goi"
    return "kien_thuc" if kien_thuc.la_kien_thuc(sp) else "noi"


# #275: khoá app hỏi trong request này (`?khoa=<mã>`), đặt bởi `api_m` sau khi kiểm mã nằm trong danh sách đang học.
# Mọi đường học (`khoa_cua`) dùng nó thay vì khoá gần nhất — noi_chuyen / hoi_thoai / gia_su / giong_noi không phải đổi chữ ký.
_KHOA_YC: contextvars.ContextVar = contextvars.ContextVar("khoa_yc", default=None)


@contextlib.contextmanager
def voi_khoa(ma: str | None):
    """Trong khối này `khoa_cua` mở đúng khoá `ma` (None = khoá học gần nhất như cũ)."""
    tok = _KHOA_YC.set(ma or None)
    try:
        yield
    finally:
        _KHOA_YC.reset(tok)


def khoa_cua(hv: str):
    """→ (sp, gt, ban) của khoá con đang học, hoặc None khi chưa chọn khoá nào (app mời chọn khoá).
    Khoá app hỏi (`voi_khoa`) đi trước; không hỏi thì khoá học gần nhất trong danh sách đang học (#275); chưa từng chọn khoá nào mà
    đã từng học (qua ChatGPT) thì khoá học gần nhất theo tiến độ."""
    import mcp_hoc
    ds = mcp_hoc.ds_bai(hv)
    if not ds:
        return None
    yc = _KHOA_YC.get()
    if yc:
        if not any(d["ma"] == yc for d in ds):
            return None
        ma = yc
    else:
        duoc = {d["ma"] for d in ds}
        dang = kho.doc_dang_hoc(hv)
        # khoá gần nhất trước, rồi các khoá đang học khác (mới thêm trước) — khoá gần nhất bị gỡ quyền thì không rơi ra ngoài danh sách
        chon = next((m for m in [kho.doc_khoa_chon(hv), *reversed(dang)] if m in duoc), None)
        if chon:
            ma = chon
        elif not dang and kho.co_dang_hoc(hv):    # đã chọn khoá rồi ngừng hết ⇒ chưa có khoá (app mời chọn), không mở lại khoá đã ngừng
            return None
        elif any(d["da_hoc"] for d in ds):
            ma = mcp_hoc.bai_mac_dinh(ds)["ma"]
        else:
            return None
    sp = kho.doc_sp(ma)
    gt, ban, _ = kho.giao_trinh_cho(hv, ma)
    if not sp or not gt or not gt.get("nut"):
        return None
    return sp, gt, ban


def _xh(sp: dict) -> tuple[dict, bool]:
    ca = ca_tinh.ca_tinh_tu_sp(sp)
    return ca["xung_ho"], ca["tre_em"]


# ---------------------------------------------------------------- bài luyện nói: buổi trong app

def _buoi_noi(con: dict, sp: dict, gt: dict, ban: int, td: dict) -> dict:
    """Buổi đang dở trong app (dựng mới khi chưa có, khi tiến độ đã đổi bên ChatGPT, hoặc khác bản)."""
    import mcp_hoc
    xh, tre = _xh(sp)
    ten = loi_day.ten_goi(con.get("ten") or "")
    if b := khuon_buoi.buoi_dang_do(td, ban):
        khuon_buoi.chao_lai(b["gt"], xh, tre, ten)      # lời chào đã ghim tên lúc dựng buổi: Ba Mẹ vừa đổi tên thì chào (và che khi đọc) theo tên mới
        return b
    i0, _ = mcp_hoc._vi_tri(td, ban, len(gt["nut"]))
    han = kho.den_han_on(con["id"], sp["ma"])
    gb = khuon_buoi.dung_buoi(gt, i0, han, xh, tre, ten)
    i_on = khuon_buoi.chon_on(gt, khuon_buoi.buoi_cua(gt, max(0, i0)), han)       # #245: mục tiêu ôn của buổi, chọn MỘT lần
    b = {"app": True, "gt": gb, "i": 0, "ban": ban, "da_qua": [], "nut_i": td.get("nut_i", 0), "sai": {}, "luc": kho.bay_gio(), "diem": 0,
         "on_noi": gt["nut"][i_on]["id"] if i_on is not None else None}
    kho.ghi_buoi(con["id"], sp["ma"], b)
    return b


def _dien(s, ten: str = "") -> str:
    import o_bien
    return o_bien.dien(s if isinstance(s, str) else "", ten) if o_bien.co_bien(s or "") else (s or "")


def _mot(v) -> str:
    """#247: trường soạn sẵn là chuỗi HOẶC danh sách chuỗi (`gan_dung`, `khen`) ⇒ chọn ngẫu nhiên một câu. Rỗng ⇒ ""."""
    import random
    ds = [v] if isinstance(v, str) else [s for s in v if isinstance(s, str)] if isinstance(v, list) else []
    ds = [s for s in ds if s.strip()]
    return random.choice(ds) if ds else ""


def truong_noi_chuyen(x: dict, ten: str = "") -> dict:
    """#245: trường giáo trình cho chế độ nói chuyện với Rob, đã thay ô biến `{ten}` bằng tên gọi của con (`{so}` chưa có tuổi
    trong hồ sơ ⇒ «___»). Trường không khai ⇒ chuỗi rỗng / danh sách rỗng — app tự dùng lời mặc định."""
    import o_bien

    def d(s):
        return o_bien.dien(s if isinstance(s, str) else "", ten)
    return {"robMo": d(x.get("rob_mo")), "robMoVi": d(x.get("rob_mo_vi")), "goiYTrong": d(x.get("goi_y_trong")),
            "khenMau": [d(k) for k in (x.get("khen") or []) if isinstance(k, str) and k.strip()],
            "ganDungMau": d(_mot(x.get("gan_dung"))), "baMeThu": d(x.get("ba_me_thu")),
            "mauCauHien": d(x.get("muc_tieu")), "coBien": o_bien.co_bien(x.get("muc_tieu") or "")}


def muc_tieu_cho_app(con: dict, k=None) -> dict | None:
    """#245: mục tiêu của buổi hiện tại (bài nói) — câu ôn đầu buổi (buổi ≥ 2) + câu mới, đủ trường mới. None khi không phải bài nói
    / chưa chọn khoá / xong khoá. Câu ôn lấy từ `buoi_dang.on_noi` (ghim khi dựng buổi, như `dung_buoi`)."""
    import mcp_hoc
    k = k if k is not None else khoa_cua(con["id"])
    if not k:
        return None
    sp, gt, ban = k
    if loai_cua(sp) != "noi":
        return None
    td = kho.doc_td(con["id"], sp["ma"])
    if td.get("xong") and (td.get("ban") or 0) == (ban or 0):
        return None
    b = _buoi_noi(con, sp, gt, ban, td)          # câu ôn GHIM theo buổi đang dở: Leitner đổi giữa buổi không đổi danh sách mục tiêu
    # buổi theo buổi ĐANG DỞ (đã ghim), không theo `td.nut_i`: qua hết câu mới thì nut_i đã sang buổi sau trong lúc con còn ở S6–S8
    i0 = int(((b.get("gt") or {}).get("buoi") or {}).get("tu") or 0)
    ghim = None
    if "on_noi" in b:                            # buổi dựng trước #245 không có khoá này ⇒ chọn theo Leitner hiện tại
        ghim = next((j for j, x in enumerate(gt["nut"]) if x["id"] == b["on_noi"]), -1)
    mt = khuon_buoi.muc_tieu_buoi(gt, i0, kho.den_han_on(con["id"], sp["ma"]) if ghim is None else None, i_on=ghim)
    ten = loi_day.ten_goi(con.get("ten") or "")
    return {"buoi": {"so": mt["buoi"]["so"], "tong": mt["buoi"]["tong"]},
            "mucTieu": [{"id": x["id"], "idGoc": x["_id_goc"], "laOn": x["_vai"] == "on", "onBuoi": x.get("_on_buoi"),
                         "tinhHuong": x.get("tinh_huong") or "", "mauCau": _dien(x.get("muc_tieu"), ten),
                         "mauCauGoc": x.get("muc_tieu") or "", **truong_noi_chuyen(x, ten)} for x in mt["muc_tieu"]]}


def _buoc_noi(b: dict, ten_khoa: str = "", ma_khoa: str = "", ten: str = "") -> dict:
    """`loiRob`/`mauCau` điền tên gọi để HIỆN; `loiRobGoc`/`mauCauGoc` nguyên mẫu — TTS và L1 đọc bản gốc qua `o_bien.doc_to`
    (ví dụ trung tính, không tên thật của con)."""
    import giong_noi
    gb = b["gt"]
    x = gb["nut"][b["i"]]
    gd = x.get("giai_doan") or ""
    return {**truong_noi_chuyen(x, ten), "loai": "noi", "nodeId": x["id"], "viTri": b["i"], "tong": len(gb["nut"]),
            "giaiDoan": gd, "tenGiaiDoan": khuon_buoi.TEN_GD.get(gd, ""), "vai": x.get("_vai") or "",
            "tinhHuong": x.get("tinh_huong") or "", "loiRob": _dien(x.get("bot"), ten), "loiRobGoc": x.get("bot") or "",
            "mauCau": _dien(x.get("muc_tieu"), ten),
            "mauCauGoc": x.get("muc_tieu") or "",
            "ngonNgu": giong_noi.ngon_ngu_cau(ten_khoa, x.get("muc_tieu") or "", ma_khoa),   # nút «Nói» nghe đúng tiếng của khoá (#233)
            "tuMoi": [{"noiDung": m.get("noi_dung") or "", "nghia": m.get("nghia") or ""}
                      for m in (x.get("ngu_lieu") or []) if isinstance(m, dict) and m.get("noi_dung")][:6],
            "buoi": {"so": gb["buoi"]["so"], "tong": gb["buoi"]["tong"]}, "daSai": int((b.get("sai") or {}).get(str(b["i"]), 0))}


@kho.khoa_theo_con
def _ghi_noi(hv: str, ma: str, ban: int, luot: dict | None, nut_i: int, xong: bool, b: dict | None, leitner: bool = True,
             diem: tuple[int, int, bool] | None = None, het_buoi: dict | None = None) -> dict | None:
    """MỘT lần đọc–ghi: nối lượt (+ Leitner như `ghi_loat`, trừ `leitner=False`), vị trí, buổi đang dở (None = bỏ), điểm của buổi luyện:
    `diem` = (buổi, điểm vừa cộng, đang ở bước đầu buổi). Chỉ mở sổ ở bước đầu — buổi đang dở từ trước #307 không có số đủ thì để trống.
    `het_buoi` = giáo trình gốc khi vừa hết buổi. Buổi còn câu bỏ qua thì vị trí không sang buổi sau (con học lại cả buổi) nên báo cáo không suy ra
    được từ vị trí ⇒ cất tổng kết vào `luyen_xong`, lần học lại đếm lượt và điểm từ đầu (#324). → tổng kết buổi vừa hết, đúng bản báo cáo tuần dùng."""
    tk = None
    d = kho.doc_td(hv, ma)
    if d.get("ban") != ban:
        d["ban"], d["xong"], d["nut_i"] = ban, False, 0
    if luot:
        d["luot"].append(luot)
        if leitner:
            kho._ap_hoc(d, luot["nut"], luot["nhan"])
    if diem:
        import bao_cao
        so, cong, dau = diem
        k, dl = bao_cao.khoa_diem(ban, d.get("lan_hoc"), so), d.get("diem_luyen") or {}
        if dau or k in dl:
            dl[k] = int(dl.get(k) or 0) + cong
            d["diem_luyen"] = dict(list(dl.items())[-60:])
    d["nut_i"], d["xong"], d["sua_luc"] = nut_i, xong, kho.bay_gio()
    if het_buoi and diem:
        import bao_cao
        lan, so = int(d.get("lan_hoc") or 0), diem[0]
        k = bao_cao.khoa_diem(ban, lan, so)
        tk = bao_cao.mot_buoi_luyen(het_buoi, d, ban, lan, so - 1, kho.bay_gio())
        if not xong and nut_i < khuon_buoi.chia_buoi(het_buoi)[so - 1][1]:
            d["luyen_xong"] = ((d.get("luyen_xong") or []) + [tk])[-60:]
            d["luyen_tu"] = dict([*{**(d.get("luyen_tu") or {}), k: len(d["luot"])}.items()][-60:])
            d["diem_luyen"] = {**(d.get("diem_luyen") or {}), k: 0}
    if b is None:
        d.pop("buoi_dang", None)
    else:
        b["nut_i"] = nut_i
        d["buoi_dang"] = b
    kho._ghi_td(hv, ma, d)
    if xong:
        kho.xoa_con_tro(hv, ma)
    return tk


def _tom_buoi(con: dict, ma: str, gt: dict, tk: dict, b: dict, nut_i: int, xong: bool) -> dict:
    """#334 `tomBuoi` cho màn «Xong buổi» của luyện từng câu, từ tổng kết `tk` (cùng số với báo cáo tuần). `buoiSau` = buổi con học kế: còn câu bỏ qua
    thì vẫn là buổi này, xong khoá thì null. `diem` / `phut` null = không biết chắc, app không hiện."""
    import bao_cao
    import noi_chuyen as nc
    so = tk["buoi"]
    lai = nut_i < khuon_buoi.chia_buoi(gt)[so - 1][1]
    ten = loi_day.ten_goi(con.get("ten") or "")
    return {"buoi": so, "chuDe": nc._chu_de(gt, so - 1),
            "buoiSau": None if xong else {"so": so, "chuDe": nc._chu_de(gt, so - 1)} if lai else nc._buoi_sau(gt, so),
            "diem": tk["diem"] if tk["diem"] is not None else b.get("diem"), "soXong": tk["soXong"], "soMuc": tk["soMuc"],
            "dungLanDau": bao_cao.dung_lan_dau(tk["cauCon"]),
            "cauOn": [{"cau": c["cau"], "noiLai": c["noiLai"]} for c in bao_cao.cau_on([(tk, ma)], ten, 2)],
            "phut": max(1, round(tk["giay"] / 60)) if tk["giay"] else None}


def _tra_loi_noi(con, sp, gt, ban, b_td, node_id: str, tra_loi: str, bo_qua: bool, xong_ht: bool = False) -> dict:
    """`xong_ht` = học viên bấm xong phần trò chuyện AI ở S6 (`hoi_thoai.py`, Premium): máy chủ tự kiểm đã đủ lượt đạt, ghi như một lượt đúng
    của câu gốc (`cach` «app-hoi-thoai») để MCP và số liệu cũ đọc được."""
    import mcp_hoc
    hv, ma = con["id"], sp["ma"]
    b = _buoi_noi(con, sp, gt, ban, b_td)
    gb = b["gt"]
    i = b["i"]
    x = gb["nut"][i]
    if node_id and node_id != x["id"]:
        raise LoiHoc("lech_buoc", "Câu này đã qua rồi — mở lại bài để học tiếp nhé.", 409)
    xh, _ = _xh(sp)
    sai_truoc = int(b["sai"].get(str(i), 0))
    leitner, cach = True, "app"
    ht = None
    if (xong_ht or (bo_qua and sai_truoc < 2)) and x.get("giai_doan") == "S6":
        import hoi_thoai
        ht = hoi_thoai.ket_qua(con, (sp, gt, ban), da_dat=xong_ht)
    if xong_ht:
        if not ht or not hoi_thoai.xong_duoc(ht[1], "noi"):
            raise LoiHoc("chua_hoc", "Trò chuyện với Rob thêm vài câu nữa rồi mới sang phần tiếp nhé.", 409)
        dat = [t["noi_dung"] for t in ht[1]["tin"] if t["vai"] == "con" and t.get("dat")]
        cs = [(mcp_hoc.cham(t, x), t) for t in dat]
        c, tra_loi = max(cs, key=lambda z: (z[0]["ket_qua"] == "dung", z[0]["diem"]))
        # Leitner vẫn là chuyện của CÂU MẪU: bản sao S6 của câu đã luyện ở S5 chỉ lên hộp khi học viên có nói đúng câu đó. S6 soạn sẵn
        # (`_vai` moi — chỉ gặp một lần trong buổi) thì tính đã đạt, rồi ôn lại bằng khớp chuỗi như mọi câu.
        leitner = x.get("_vai") == "moi" or c["ket_qua"] == "dung"
        c, dung, cach = {**c, "ket_qua": "dung", "gan_dung": False}, True, "app-hoi-thoai"
    elif bo_qua:
        if sai_truoc < 2 and not (ht and hoi_thoai.bo_qua_duoc(ht[1], "noi")):
            raise LoiHoc("chua_bo_qua_duoc", "Thử thêm một lần nữa rồi mới bỏ qua được nhé.", 409)
        if not sai_truoc:                        # bỏ qua trò chuyện AI khi chưa sai lần nào: không để AiiGrow tính là câu đúng ngay
            b["sai"][str(i)] = 1
        c, dung = {"ket_qua": "bo_qua", "diem": 0.0, "gan_dung": False}, False
    else:
        if not tra_loi.strip():
            raise LoiHoc("thieu_tra_loi", "Gõ câu trả lời trước đã nhé.")
        c = mcp_hoc.cham(tra_loi, x)
        dung = c["ket_qua"] == "dung"
    luot = None
    if x.get("_id_goc") and not bo_qua:          # nút tổng hợp (chao, tu-moi, tong-ket) không ghi lượt — như save_progress
        luot = {"luc": kho.bay_gio(), "nut": khuon_buoi.id_ghi(x), "nguoi": tra_loi[:300], "nhan": c["ket_qua"], "ban": ban,
                "cach": cach, "giong": c["diem"], "buoi": gb["buoi"]["so"], **({"on_tap": True} if x.get("_vai") != "moi" else {})}
    diem = 0
    if dung or bo_qua:
        if dung:
            diem = DIEM_DUNG_LAN_DAU if sai_truoc == 0 else DIEM_DUNG_SAU
            if x.get("_vai") == "moi" and x.get("_goc") is not None and x["_goc"] not in b["da_qua"]:
                b["da_qua"].append(x["_goc"])
        b["i"] = i + 1
    else:
        b["sai"][str(i)] = sai_truoc + 1
    het_buoi = b["i"] >= len(gb["nut"])
    goc, _ = mcp_hoc._vi_tri(kho.doc_td(hv, ma), ban, len(gt["nut"]))
    nut_i = max(goc, khuon_buoi.vi_tri_goc(gb, set(b["da_qua"])) if b["da_qua"] else goc)
    xong = het_buoi and nut_i >= len(gt["nut"])
    if het_buoi:
        diem += DIEM_XONG_BUOI
    if "diem" in b:                              # buổi mở từ trước #334 không có số đủ ⇒ để trống
        b["diem"] += diem
    tk = _ghi_noi(hv, ma, ban, luot, min(nut_i, len(gt["nut"])), xong, None if het_buoi else b, leitner,
             (gb["buoi"]["so"], diem, i == 0 and goc == gb["buoi"].get("tu")), gt if het_buoi else None)
    if x.get("giai_doan") == "S6" and (dung or bo_qua):
        import hoi_thoai
        hoi_thoai.xoa(hv, ma)                    # xong phần trò chuyện ⇒ không giữ lời con nói
    if het_buoi:
        _bao_aiigrow(hv, sp, f"buoi-{gb['buoi']['so']}", f"buổi {gb['buoi']['so']}", _ty_le_dung(b))
    tong = cong_diem(hv, diem, f"{ma}:{x['id']}") if diem else diem_thuong(hv)
    goi = {} if dung or bo_qua else loi_day.goi_y_sai(tra_loi, x, xh)
    return {"dung": dung, "diem": c["diem"], "ganDung": bool(c.get("gan_dung")),
            "goiY": goi.get("goi_y") or None, "moiNoiLai": goi.get("moi_noi_lai") or None,
            "khen": (_dien(_mot(x.get("khen")), loi_day.ten_goi(con.get("ten") or "")) or loi_day.khen(x, i, xh)) if dung else None,
            "giaiThich": None,
            "xongBuoi": het_buoi, "xongKhoa": xong, "ket": (gb.get("ket") or "") if het_buoi else None,
            "tomBuoi": _tom_buoi(con, ma, gt, tk, b, nut_i, xong) if tk else None,
            "diemThuong": _diem_tra(hv, ma, diem, tong), "boQuaDuoc": (not dung) and sai_truoc + 1 >= 2}


# ---------------------------------------------------------------- khoá kiến thức

def _lang(sp: dict) -> str:
    return kien_thuc.chuan_lang("vi", sp)


def _buoc_kt(con: dict, sp: dict, gt: dict, ban: int, td: dict) -> dict | None:
    import dao_dien
    import mcp_hoc
    b = dao_dien.buoc(sp, gt, td, ban)
    if b["xong_khoa"]:
        return None
    lang = _lang(sp)
    x = mcp_hoc._nut_cho_chatgpt(sp, b["nut"], lang, b["da_dat"])
    dk = []
    for d in x["diem_kiem"]:
        m = {"id": d["ref"], "loai": d["loai"], "de": d.get("de") or "", "daDat": d["ref"] in b["da_dat"]}
        if d["loai"] == "trac_nghiem":
            m["nhieuDapAn"] = bool(d.get("nhieu_dap_an"))
            m["luaChon"] = [{"id": c["id"], "noiDung": c["noi_dung"]} for c in d.get("lua_chon", [])]
        if d.get("don_vi"):
            m["donVi"] = d["don_vi"]
        for k in ("muc", "trai", "phai"):
            if k in d:
                m[k] = [{"id": c["id"], "noiDung": c["noi_dung"]} for c in d[k]]
        dk.append(m)
    return {"loai": "kien_thuc", "nodeId": x["id"], "viTri": b["i"], "tong": b["tong"], "ten": x["ten"],
            "mucTieuHoc": x["muc_tieu_hoc"], "lang": lang,
            "kienThuc": [{"id": k["id"], "noiDung": k["noi_dung"]} for k in x["kien_thuc"]],
            "thuatNgu": [{"goc": t["goc"], "dich": t["dich"]} for t in x["thuat_ngu"]],
            "diemKiem": dk, "daDat": list(b["da_dat"])}


@kho.khoa_theo_con
def _ghi_diem_luot(hv: str, ma: str, diem: int) -> None:
    """Ghi điểm vừa cộng vào lượt vừa nộp (khoá kiến thức) cho báo cáo tuần (#307). Gọi trong khoá của con (`tra_loi`)."""
    d = kho.doc_td(hv, ma)
    d["luot"][-1]["diem"] = diem
    kho._ghi_td(hv, ma, d)


def _tra_loi_kt(con, sp, gt, ban, td, node_id: str, dk_id: str, tra_loi, khoa: str | None) -> dict:
    import dao_dien
    import mcp_hoc
    hv = con["id"]
    b = dao_dien.buoc(sp, gt, td, ban)
    if b["xong_khoa"]:
        raise LoiHoc("xong_khoa", "Khoá này đã xong rồi — học lại từ đầu nếu muốn ôn nhé.", 409)
    if node_id and node_id != b["nut"]["id"]:
        raise LoiHoc("lech_buoc", "Phần này đã qua rồi — mở lại bài để học tiếp nhé.", 409)
    nut = b["nut"]
    dk = kien_thuc.diem_kiem_theo_id(nut, dk_id or "")
    if not dk:
        raise LoiHoc("khong_thay_bai", "Không có bài tập này trong phần đang học.", 400)
    if tra_loi is None or tra_loi == "" or tra_loi == [] or tra_loi == {}:
        raise LoiHoc("thieu_tra_loi", "Chọn hoặc gõ câu trả lời trước đã nhé.")
    da_dat_truoc = set(b["da_dat"])
    tt = (td.get("kt") or {}).get(nut["id"]) or {} if td.get("ban") == ban else {}
    sai_truoc = int(tt.get("sai_lien") or 0)
    kq, loi = mcp_hoc._nop({"hv": hv}, sp, gt, ban, nut["id"], dk["id"], tra_loi, _lang(sp), "app", khoa)
    if loi:
        raise LoiHoc("tra_loi_loi", loi, 400)
    diem = 0
    if kq.dung and dk["id"] not in da_dat_truoc:
        diem = DIEM_DUNG_LAN_DAU if sai_truoc == 0 else DIEM_DUNG_SAU
    xong_phan = kq.hanh_dong in ("sang_nut", "xong_khoa")
    if xong_phan:
        diem += DIEM_XONG_BUOI
        _bao_aiigrow(hv, sp, nut["id"], kien_thuc.chu_hoac_nguon(nut.get("ten"), _lang(sp), kien_thuc.nguon_cua(sp)) or nut["id"], 100)
    if kq.dung and dk["id"] not in da_dat_truoc:
        _ghi_diem_luot(hv, sp["ma"], diem)
    tong = cong_diem(hv, diem, f"{sp['ma']}:{nut['id']}:{dk['id']}") if diem else diem_thuong(hv)
    goi_y = None
    if not kq.dung:
        goi_y = GOI_Y_KT.get(dk["loai"], "Chưa đúng rồi, thử lại nhé.")
        if dk["loai"] in ("sap_xep", "ghep_cap") and 0 < kq.diem < 1:
            goi_y += f" (Đúng được {round(kq.diem * 100)}%.)"
    return {"dung": kq.dung, "diem": kq.diem, "ganDung": False, "goiY": goi_y, "moiNoiLai": None,
            "khen": KHEN_KT[(len(da_dat_truoc) + b["i"]) % len(KHEN_KT)] if kq.dung else None,
            "giaiThich": kq.phan_hoi, "xongBuoi": xong_phan, "xongKhoa": kq.hanh_dong == "xong_khoa",
            "ket": None, "diemThuong": _diem_tra(hv, sp["ma"], diem, tong), "boQuaDuoc": False}


# ---------------------------------------------------------------- gói giáo trình (học bằng trò chuyện)

def _buoc_goi(con: dict, sp: dict, td: dict) -> dict | None:
    import giong_noi
    import goi_prompt
    if td.get("xong"):
        return None
    so_ds = goi_prompt.ds_so_ngay(sp)
    if not so_ds:
        return None
    so = goi_prompt.td_goi(td, sp)["ngay"]
    d = goi_prompt.doc_ngay(sp["ma"], so, td.get("ban")) or {}
    ten = (d.get("ten") or f"Ngày {so}").strip()
    xh, _ = _xh(sp)
    return {"loai": "goi", "nodeId": f"ngay-{so}", "viTri": so_ds.index(so) if so in so_ds else 0, "tong": len(so_ds),
            "ten": ten, "ngonNgu": giong_noi.ngon_ngu_cau(sp.get("ten") or "", "", sp["ma"]),
            "loiRob": f"Hôm nay {xh['bot']} với {xh['hoc_vien']} học «{ten}». Trò chuyện với {xh['bot']} ở khung bên dưới — "
                                  f"học xong thì bấm «Xong buổi hôm nay» nhé."}


def _xong_goi(con: dict, sp: dict, td: dict, node_id: str) -> dict:
    import gia_su
    import goi_prompt
    hv = con["id"]
    b = _buoc_goi(con, sp, td)
    if not b:
        raise LoiHoc("xong_khoa", "Gói này đã học xong rồi.", 409)
    if node_id and node_id != b["nodeId"]:
        raise LoiHoc("lech_buoc", "Buổi này đã qua rồi — mở lại bài nhé.", 409)
    import hoi_thoai
    ht = hoi_thoai.ket_qua(con, None, da_dat=True)
    if not (ht and hoi_thoai.xong_duoc(ht[1], "goi")) and not gia_su.da_hoi(hv, sp["ma"], b["nodeId"]):
        raise LoiHoc("chua_hoc", "Trò chuyện với Rob ít nhất một lần rồi mới xong buổi nhé.", 409)
    so = int(b["nodeId"].split("-", 1)[1])
    truoc = goi_prompt.td_goi(td, sp)["ngay"]
    moi = goi_prompt.ghi_ket_qua(hv, sp, so, True, "APP",
                                  f"Học trong app: {b['ten']}"[:200] + (". " + hoi_thoai.tom_tat(ht[1]) if ht and ht[1]["tin"] else ""), "", extra=0,
                                  diem=DIEM_XONG_BUOI)
    hoi_thoai.xoa(hv, sp["ma"])
    tien = goi_prompt.td_goi(moi, sp)["ngay"] != truoc or bool(moi.get("xong"))
    diem = DIEM_XONG_BUOI if tien else 0
    if tien:
        _bao_aiigrow(hv, sp, b["nodeId"], b["ten"], 100)
    tong = cong_diem(hv, diem, f"{sp['ma']}:{b['nodeId']}") if diem else diem_thuong(hv)
    return {"dung": True, "diem": 1.0, "ganDung": False, "goiY": None, "moiNoiLai": None, "khen": "Xong buổi rồi, giỏi quá!",
            "giaiThich": None, "xongBuoi": True, "xongKhoa": bool(moi.get("xong")), "ket": None,
            "diemThuong": _diem_tra(hv, sp["ma"], diem, tong), "boQuaDuoc": False}


# ---------------------------------------------------------------- mặt tiền cho api_m

def buoc_cho_app(con: dict, k=None) -> tuple[dict | None, dict | None, bool]:
    """`buoc_hien_tai` + `buoc.hoiThoai` (trò chuyện AI ở S6 / gói, chỉ Premium; None ⇒ app học theo cách cũ)."""
    import hoi_thoai
    k = k if k is not None else khoa_cua(con["id"])
    khoa, buoc, xong = buoc_hien_tai(con, k)
    if buoc and (buoc["loai"] == "goi" or buoc.get("giaiDoan") == "S6"):
        buoc["hoiThoai"] = hoi_thoai.trang_thai(con, k, buoc)
    return khoa, buoc, xong


def _nho_phan_hoi(con: dict, kq: dict):
    """Lời khen / lời kết vừa trả cho app, để Rob đọc to (`giong_noi`, nguon «phan_hoi»). CHỈ chữ dựng sẵn — gợi ý sai có nhắc lại chữ học viên
    gõ nên không đưa vào đây."""
    import giong_noi
    import luu_tru
    chu = (kq.get("ket") or kq.get("khen") or "") if kq.get("dung") else ""
    chu = giong_noi.an_ten(chu, con.get("ten") or "")   # câu khen soạn sẵn có {ten} (#245/#247) ⇒ không gửi tên thật ra TTS
    if chu and giong_noi.bat():
        luu_tru.ghi_tam(giong_noi.k_phan_hoi(con["id"]), chu, 3600)


def buoc_hien_tai(con: dict, k=None) -> tuple[dict | None, dict | None, bool]:
    """→ (thông tin khoá cho app | None, bước đang học | None, xong khoá?)."""
    import ngay_hoc
    k = k if k is not None else khoa_cua(con["id"])
    if not k:
        return None, None, False
    sp, gt, ban = k
    td = kho.doc_td(con["id"], sp["ma"])
    loai = loai_cua(sp)
    ngay, tong = ngay_hoc.ngay_cua(sp, td, gt)
    khoa = {"ma": sp["ma"], "ten": sp.get("ten") or sp["ma"], "loai": loai, "ngay": ngay, "soNgay": tong}
    if loai == "noi":
        if td.get("xong") and (td.get("ban") or 0) == (ban or 0):
            return khoa, None, True
        return khoa, _buoc_noi(_buoi_noi(con, sp, gt, ban, td), khoa["ten"], sp["ma"], loi_day.ten_goi(con.get("ten") or "")), False
    if loai == "kien_thuc":
        b = _buoc_kt(con, sp, gt, ban, td)
        return khoa, b, b is None
    b = _buoc_goi(con, sp, td)
    return khoa, b, b is None


def tra_loi(con: dict, body: dict) -> dict:
    """Chấm + ghi một câu trả lời → kết quả + bước kế (`nutKe`, None khi xong khoá)."""
    k = khoa_cua(con["id"])
    if not k:
        raise LoiHoc("chua_chon_khoa", "Chưa chọn khoá cho con — chọn khoá trước nhé.", 409)
    sp, gt, ban = k
    with _hoan_webhook(), kho.khoa_td(con["id"]):   # #254 (webhook gửi sau khi nhả khoá): đọc vị trí/buổi và ghi trong CÙNG một khoá — không thì hai lượt sát nhau ghi lùi
        td = kho.doc_td(con["id"], sp["ma"])
        loai = loai_cua(sp)
        node_id = body.get("nodeId") if isinstance(body.get("nodeId"), str) else ""
        tl = body.get("traLoi")
        if loai == "noi":
            if td.get("xong") and (td.get("ban") or 0) == (ban or 0):
                raise LoiHoc("xong_khoa", "Khoá này đã xong rồi — học lại từ đầu nếu muốn ôn nhé.", 409)
            kq = _tra_loi_noi(con, sp, gt, ban, td, node_id, tl if isinstance(tl, str) else "", body.get("boQua") is True,
                              body.get("xongHoiThoai") is True)
        elif loai == "kien_thuc":
            if isinstance(tl, str):
                tl = tl[:300]
            elif isinstance(tl, (list, dict)) and len(tl) > 40:
                raise LoiHoc("yeu_cau_sai", "Câu trả lời quá dài.")
            khoa = body.get("khoa") if isinstance(body.get("khoa"), str) and 8 <= len(body["khoa"]) <= 80 else None
            kq = _tra_loi_kt(con, sp, gt, ban, td, node_id, body.get("checkpointId") if isinstance(body.get("checkpointId"), str) else "",
                             tl, khoa)
        else:
            if body.get("xongNgay") is not True:
                raise LoiHoc("yeu_cau_sai", "Gói giáo trình học bằng trò chuyện: bấm «Xong buổi hôm nay» khi học xong.")
            kq = _xong_goi(con, sp, td, node_id)
        # bước kế dựng trong CÙNG khoá (có thể ghi buổi mới): lượt đã ghi mà bước kế lỗi «bận» thì app gửi lại ⇒ ghi lượt hai lần
        khoa, buoc, xong = buoc_cho_app(con, (sp, *kho.giao_trinh_cho(con["id"], sp["ma"])[:2]))
    _nho_phan_hoi(con, kq)
    kq["nutKe"] = buoc
    kq["xongKhoa"] = kq["xongKhoa"] or xong
    kq["khoa"] = khoa
    return kq


def hoc_lai(con: dict) -> None:
    import goi_prompt
    import hoi_thoai
    k = khoa_cua(con["id"])
    if not k:
        raise LoiHoc("chua_chon_khoa", "Chưa chọn khoá cho con — chọn khoá trước nhé.", 409)
    sp = k[0]
    hoi_thoai.xoa(con["id"], sp["ma"])
    if goi_prompt.la_goi(sp):
        goi_prompt.hoc_lai_tu_dau(con["id"], sp)
    else:
        kho.hoc_lai_tu_dau(con["id"], sp["ma"])


# ---------------------------------------------------------------- AiiGrow (app thưởng của Ba Mẹ): «Con học xong một bài»

def _ty_le_dung(b: dict) -> int:
    """Điểm buổi nói cho AiiGrow: % câu của buổi đúng ngay, không sai lần nào (bỏ qua = đã sai ≥ 2 lần)."""
    n = len((b.get("gt") or {}).get("nut") or []) or 1
    sai = sum(1 for v in (b.get("sai") or {}).values() if int(v or 0) > 0)
    return round(100 * max(0, n - sai) / n)


_HOAN = threading.local()


@contextlib.contextmanager
def _hoan_webhook():
    """Webhook AiiGrow là gọi mạng (tới timeout + 1 s): trong khoá tiến độ (`tra_loi`) thì gom lại, gửi SAU khi nhả khoá (#254)."""
    if getattr(_HOAN, "ds", None) is not None:
        yield
        return
    _HOAN.ds = []
    try:
        yield
    finally:
        ds, _HOAN.ds = _HOAN.ds, None
        for goi in ds:                             # gửi cả khi bước SAU lỗi: webhook chỉ vào hàng sau khi tiến độ đã ghi
            goi()                                  # (`_bao_aiigrow_ngay` tự nuốt lỗi — không che lỗi gốc)


def _bao_aiigrow(hv: str, sp: dict, duoi: str, ten: str, diem_so) -> None:
    """Xong buổi / xong phần trong app ⇒ webhook AiiGrow (chỉ khi con đã liên kết và máy chủ có khoá). Không bao giờ làm hỏng lượt học."""
    if getattr(_HOAN, "ds", None) is not None:
        _HOAN.ds.append(lambda: _bao_aiigrow_ngay(hv, sp, duoi, ten, diem_so))
        return
    _bao_aiigrow_ngay(hv, sp, duoi, ten, diem_so)


def _bao_aiigrow_ngay(hv: str, sp: dict, duoi: str, ten: str, diem_so) -> None:
    try:
        import aiigrow_webhook
        aiigrow_webhook.bao_bai_dat(hv, sp, duoi, ten, diem_so)
    except Exception:
        pass
