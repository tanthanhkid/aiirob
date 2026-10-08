"""Placement Test thích ứng (FR-ADM-060…065, FRD mục 3.6.2).

Cơ chế theo FRD: bắt đầu ở **bậc giữa** của thang, đạt ngưỡng trên thì nâng bậc, dưới
ngưỡng dưới thì hạ, nằm giữa thì làm thêm một cụm để tăng độ tin cậy. Dừng khi đã xác định
được bậc với độ tin cậy vượt ngưỡng, hoặc hết số vòng, hoặc hết bậc để thử.

POC **không dựng ngân hàng đề riêng**: nhiệm vụ lấy thẳng từ các nút của sản phẩm ở bậc
đang thử. Sản phẩm nào cũng đã có `muc_tieu` và `chap_nhan`, tức đã có sẵn thứ cần để chấm
— dựng thêm một kho đề song song là việc của bản thật, không phải của POC.

Hai luật cứng của FRD được tôn trọng:
  · **BR-08** — kết quả chỉ tạo ghi danh SAU khi người dùng xác nhận. Module này chỉ
    *khuyến nghị*; việc vào học vẫn đi qua `bat_dau` như thường.
  · **Độ tin cậy dưới ngưỡng thì gắn cờ cần rà soát thủ công**, không tự xếp bậc.
"""
import random

import ca_tinh
import kho
import kien_thuc

SO_NHIEM_VU = 2          # mỗi vòng hỏi 2 câu của bậc đang thử
VONG_TOI_DA = 5
NGUONG_LEN = 1.0         # đúng cả 2 → lên bậc
NGUONG_XUONG = 0.5       # đúng dưới một nửa → hạ bậc
TIN_CAY_TOI_THIEU = 0.6  # dưới mức này thì gắn cờ cần rà soát thủ công


def _bai_noi_xuat_ban() -> list[dict]:
    """Sản phẩm luyện nói đã xuất bản, kèm giáo trình và giọng (`ca`). Khoá KIẾN THỨC bị loại:
    nút của nó không có `bot`/`muc_tieu` (chấm khớp chuỗi không làm được) (#100)."""
    ds = []
    for d in kho.ds_san_pham(chi_xuat_ban=True):
        sp = kho.doc_sp(d["ma"])
        if not sp or kien_thuc.la_kien_thuc(sp) or not (sp.get("giaotrinh") or {}).get("nut"):
            continue
        ds.append({"ma": sp["ma"], "ten": sp.get("ten") or sp["ma"],
                   "bac": int(sp.get("bac") or 0), "nut": sp["giaotrinh"]["nut"],
                   # giọng của sản phẩm chứa nút (xưng hô quyết định «con không biết» có nhận không);
                   # `tre_em` là cùng phép nhận diện `ca_tinh` dùng từ #64, không phải một luật thứ hai
                   "ca": (ca := ca_tinh.ca_tinh_tu_sp(sp)), "tre_em": ca["tre_em"]})
    return ds


def thang_bac(tre_em: bool | None = None) -> list[dict]:
    """Các bài LUYỆN NÓI đã xuất bản, xếp theo bậc tăng dần. `tre_em` True/False chỉ giữ thang
    của một đối tượng — trộn bài bé với bài người lớn là hỏi bé 6 tuổi chuyện đặt phòng khách
    sạn (#100). None = không lọc (chỉ để soi)."""
    ds = [x for x in _bai_noi_xuat_ban() if tre_em is None or x["tre_em"] == tre_em]
    return sorted(ds, key=lambda x: (x["bac"], x["ma"]))


def hoc_vien_la_tre_em(hv: str, ds: list[dict] | None = None) -> bool:
    """Chọn thang theo học viên: bài họ học GẦN NHẤT là bài trẻ em ⇒ thang trẻ em. Chưa học gì
    thì xét bài được cấp quyền đích danh (cái cuối trong danh sách). Không có dấu vết nào ⇒ người
    lớn (mặc định cũ). Đọc tiến độ từng bài một, không quét cả kho."""
    ds = _bai_noi_xuat_ban() if ds is None else ds
    if not hv:
        return False
    gan = max(((kho.doc_td(hv, x["ma"]).get("sua_luc") or "", x) for x in ds
               if kho.doc_td(hv, x["ma"]).get("sua_luc")), key=lambda t: t[0], default=None)
    if gan:
        return gan[1]["tre_em"]
    theo_ma = {x["ma"]: x for x in ds}
    cap = [theo_ma[q["ma"]] for q in kho.doc_quyen(hv).get("quyen", [])
           if q.get("ma") in theo_ma and q.get("trang_thai") in (None, "hoat_dong")]
    return cap[-1]["tre_em"] if cap else False


def thang_cho(hv: str) -> list[dict]:
    ds = _bai_noi_xuat_ban()
    tre = hoc_vien_la_tre_em(hv, ds)
    return sorted((x for x in ds if x["tre_em"] == tre), key=lambda x: (x["bac"], x["ma"]))


def moi_xep_loai(hv: str) -> bool:
    """Thang của học viên đủ ≥ 2 bậc thì xếp loại mới có nghĩa (một bậc thì «xếp» đi đâu?)."""
    return len(thang_cho(hv)) >= 2


class PhienXepLoai:
    """Một bài kiểm tra xếp loại. Giữ trạng thái giữa các lượt, không lưu ra kho tới khi xong."""

    def __init__(self, hoc_vien, log):
        self.hoc_vien = hoc_vien
        self.log = log
        self.thang = thang_cho(hoc_vien)
        self.i_bac = len(self.thang) // 2 if self.thang else 0     # bắt đầu ở BẬC GIỮA
        self.vong = 0
        self.ket_qua = []          # [{bac, ma, dung, tong}]
        self.hang_doi = []         # nút còn phải hỏi trong vòng này
        self.dung_vong = 0
        self.da_thu = set()
        self.xong = False

    # ---- lưu / nạp (MCP không trạng thái: mỗi lần gọi tool là một tiến trình có thể khác) ----

    def thanh_dict(self) -> dict:
        return {"thang": [x["ma"] for x in self.thang], "i_bac": self.i_bac, "vong": self.vong,
                "ket_qua": self.ket_qua, "hang_doi": [n["id"] for n in self.hang_doi],
                "dung_vong": self.dung_vong, "da_thu": sorted(self.da_thu), "xong": self.xong,
                "vi_sao": getattr(self, "vi_sao", None)}

    @classmethod
    def tu_dict(cls, hoc_vien, d: dict, log) -> "PhienXepLoai | None":
        """Dựng lại phiên từ kho. Thang đã đổi (khoá bị gỡ / gỡ xuất bản giữa chừng) → None: làm lại."""
        p = cls(hoc_vien, log)
        theo_ma = {x["ma"]: x for x in p.thang}
        if any(m not in theo_ma for m in d.get("thang") or []) or not d.get("thang"):
            return None
        p.thang = [theo_ma[m] for m in d["thang"]]
        p.i_bac, p.vong = int(d.get("i_bac") or 0), int(d.get("vong") or 0)
        p.ket_qua, p.dung_vong = list(d.get("ket_qua") or []), int(d.get("dung_vong") or 0)
        p.da_thu, p.xong = set(d.get("da_thu") or []), bool(d.get("xong"))
        if d.get("vi_sao"):
            p.vi_sao = d["vi_sao"]
        nut = {n["id"]: n for n in p.bac_hien_tai()["nut"]}
        if any(i not in nut for i in d.get("hang_doi") or []):
            return None
        p.hang_doi = [nut[i] for i in d.get("hang_doi") or []]
        return p

    def co_bai(self) -> bool:
        return len(self.thang) >= 1

    def bac_hien_tai(self) -> dict:
        return self.thang[max(0, min(self.i_bac, len(self.thang) - 1))]

    def nhiem_vu_ke(self):
        """Nút kế tiếp cần hỏi, hoặc None nếu vòng này đã hỏi xong."""
        if not self.hang_doi:
            return None
        return self.hang_doi[0]

    def mo_vong(self):
        """Bốc `SO_NHIEM_VU` nút của bậc đang thử. Bốc NGẪU NHIÊN để thi lại không học tủ
        được (FR-ADM-062)."""
        sp = self.bac_hien_tai()
        nut = list(sp["nut"])
        random.shuffle(nut)
        self.hang_doi = nut[:SO_NHIEM_VU]
        self.dung_vong = 0
        self.vong += 1
        self.da_thu.add(sp["ma"])
        self.log("XEP_LOAI", f"vòng {self.vong}", f"bậc «{sp['ten']}»",
                 f"{len(self.hang_doi)} nhiệm vụ")
        return self.hang_doi

    def cham(self, dung: bool):
        """Ghi kết quả một nhiệm vụ, rồi quyết định: còn hỏi, lên bậc, hạ bậc, hay dừng."""
        self.hang_doi.pop(0)
        self.dung_vong += int(dung)
        if self.hang_doi:
            return "tiep"

        sp = self.bac_hien_tai()
        ti_le = self.dung_vong / SO_NHIEM_VU
        self.ket_qua.append({"bac": sp["bac"], "ma": sp["ma"], "ten": sp["ten"],
                             "dung": self.dung_vong, "tong": SO_NHIEM_VU})
        self.log("XEP_LOAI", f"bậc «{sp['ten']}»", f"đúng {self.dung_vong}/{SO_NHIEM_VU}",
                 f"tỉ lệ {ti_le:.0%}")

        if self.vong >= VONG_TOI_DA:
            return self._dung("hết số vòng cho phép")
        if ti_le >= NGUONG_LEN:
            if self.i_bac + 1 >= len(self.thang):
                return self._dung("đã đạt bậc cao nhất")
            self.i_bac += 1
            return "len"
        if ti_le < NGUONG_XUONG:
            if self.i_bac == 0:
                return self._dung("đã ở bậc thấp nhất")
            self.i_bac -= 1
            return "xuong"
        # nằm giữa: làm thêm một cụm ở CÙNG bậc để tăng độ tin cậy
        if sum(1 for k in self.ket_qua if k["ma"] == sp["ma"]) >= 2:
            return self._dung("đã xác nhận hai lần ở cùng bậc")
        return "xac_nhan"

    def _dung(self, vi_sao):
        self.xong = True
        self.vi_sao = vi_sao
        return "xong"

    def ket_luan(self) -> dict:
        """Bậc kết luận + độ tin cậy + sản phẩm khuyến nghị bắt đầu.

        Độ tin cậy = tỉ lệ đúng ở bậc được chọn, hạ xuống nếu chỉ có một cụm làm căn cứ.
        Dưới `TIN_CAY_TOI_THIEU` thì **gắn cờ cần rà soát thủ công**, không tự xếp.
        """
        if not self.ket_qua:
            return {"can_ra_soat": True, "vi_sao": "chưa làm nhiệm vụ nào"}

        # Bậc đạt = bậc CAO NHẤT mà học viên làm đúng quá nửa
        dat = [k for k in self.ket_qua if k["dung"] / k["tong"] > 0.5]
        chon = max(dat, key=lambda k: k["bac"]) if dat else min(self.ket_qua, key=lambda k: k["bac"])
        cum = [k for k in self.ket_qua if k["ma"] == chon["ma"]]
        ti_le = sum(k["dung"] for k in cum) / sum(k["tong"] for k in cum)
        tin_cay = round(ti_le * (1.0 if len(cum) > 1 else 0.8), 2)

        # Khuyến nghị: nếu đúng HẾT ở bậc cao nhất đã thử thì gợi bậc kế tiếp
        i = next((j for j, s in enumerate(self.thang) if s["ma"] == chon["ma"]), 0)
        khuyen = self.thang[i]
        if dat and ti_le >= 1.0 and i + 1 < len(self.thang):
            khuyen = self.thang[i + 1]

        kl = {"bac_dat": chon["ten"], "ma_bac_dat": chon["ma"],
              "khuyen_nghi": khuyen["ma"], "khuyen_nghi_ten": khuyen["ten"],
              "tin_cay": tin_cay, "so_vong": self.vong,
              "chi_tiet": self.ket_qua, "vi_sao_dung": getattr(self, "vi_sao", "hết nhiệm vụ"),
              "can_ra_soat": tin_cay < TIN_CAY_TOI_THIEU,
              "luc": kho.bay_gio()}
        self.log("XEP_LOAI", "KẾT LUẬN", f"bậc «{kl['bac_dat']}»",
                 f"tin cậy {tin_cay:.2f}", f"khuyến nghị «{khuyen['ten']}»",
                 "CẦN RÀ SOÁT THỦ CÔNG" if kl["can_ra_soat"] else "")
        if kl["can_ra_soat"]:
            kho.them_canh_bao("al_u02", "Kết quả xếp loại cần rà soát",
                              f"độ tin cậy {tin_cay:.2f} dưới ngưỡng {TIN_CAY_TOI_THIEU}",
                              self.hoc_vien, chon["ma"])
        return kl
