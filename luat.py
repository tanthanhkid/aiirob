"""Luật rẽ nhánh: đo trạng thái buổi học rồi đổi lộ trình (ALP-SCHEMA-001 mục 3.17).

Không có module này thì `DieuPhoi` đi tuyến tính: sai cả buổi vẫn ra bài kế. Bot ĐO được
học viên yếu — `nang_luc`, `loi_hay_mac`, lịch sử nhãn đều đang ghi — mà không làm gì với
thông tin đó.

**Hành động `CHEN_ON` cố ý quay lại một nút ĐÃ CÓ, không dựng nút mới.** Hai lý do, và lý do
thứ hai mới là lý do thật:

  · nút mới phải chèn vào `nut_ds`, mà `Phien.nhanh` đánh khoá theo CHỈ SỐ — chèn giữa chừng
    là mọi nhánh đã sinh sẵn trỏ nhầm nút, hỏng im lặng đúng kiểu tệ nhất;
  · nút đã đi qua thì 4 audio của nó **đã nằm trong `cache/`**, nên ôn bù ra tiếng ngay,
    không tốn thêm một lệnh TTS nào. Ôn bù mà bắt chờ 5 giây là ôn bù không ai dùng.

**`max_lap` (BR-19) không phải tuỳ chọn.** Chèn ôn bù không trần lặp thì học viên yếu bị kẹt
trong vòng lặp vô hạn — lỗi đó tệ hơn lỗi đang có. Chạm trần thì ĐI TIẾP và bắn cảnh báo.
"""

PHEP = {
    ">": lambda a, b: a > b, ">=": lambda a, b: a >= b,
    "<": lambda a, b: a < b, "<=": lambda a, b: a <= b,
    "==": lambda a, b: a == b, "!=": lambda a, b: a != b,
}

TRUONG = ("sai_lien_tiep", "ti_le_sai_buoi", "so_luot", "so_nut_can_on", "ti_le_lech")

LUAT_MAC_DINH = [
    {"ma": "on_khi_sai_lien_tiep",
     "dieu_kien": {"truong": "sai_lien_tiep", "phep": ">=", "tri": 2},
     "hanh_dong": {"kieu": "CHEN_ON", "chon": "nut_yeu_nhat"},
     "max_lap": 2, "leo_thang": True},
    {"ma": "on_khi_sai_qua_nua_buoi",
     "dieu_kien": {"truong": "ti_le_sai_buoi", "phep": ">", "tri": 0.5},
     "hanh_dong": {"kieu": "CHEN_ON", "chon": "nut_yeu_nhat"},
     "max_lap": 1, "leo_thang": True},
]


def kiem(ds) -> list[str]:
    """Danh sách lỗi của một bộ luật. Rỗng = dùng được."""
    loi = []
    if not isinstance(ds, list):
        return ["bộ luật phải là danh sách"]
    ma_thay = set()
    for i, r in enumerate(ds, 1):
        v = f"luật thứ {i}"
        if not isinstance(r, dict):
            loi.append(f"{v}: không phải object")
            continue
        ma = (r.get("ma") or "").strip()
        if not ma:
            loi.append(f"{v}: thiếu `ma`")
        elif ma in ma_thay:
            loi.append(f"{v}: `ma` trùng «{ma}»")
        else:
            ma_thay.add(ma)
            v = f"luật «{ma}»"
        dk = r.get("dieu_kien") or {}
        if dk.get("truong") not in TRUONG:
            loi.append(f"{v}: `truong` «{dk.get('truong')}» không thuộc {'/'.join(TRUONG)}")
        if dk.get("phep") not in PHEP:
            loi.append(f"{v}: `phep` «{dk.get('phep')}» không thuộc {'/'.join(PHEP)}")
        if not isinstance(dk.get("tri"), (int, float)):
            loi.append(f"{v}: `tri` phải là số")
        if (r.get("hanh_dong") or {}).get("kieu") != "CHEN_ON":
            loi.append(f"{v}: `hanh_dong.kieu` chỉ hỗ trợ CHEN_ON")
        n = r.get("max_lap")
        if not isinstance(n, int) or n < 1:
            loi.append(f"{v}: `max_lap` phải là số nguyên ≥ 1 (BR-19) — "
                       "chèn ôn bù không trần lặp là vòng lặp vô hạn")
    return loi


def cham(dk: dict, tt: dict) -> bool:
    f = PHEP.get(dk.get("phep"))
    if not f or dk.get("truong") not in tt:
        return False
    try:
        return bool(f(tt[dk["truong"]], dk["tri"]))
    except TypeError:
        return False


class BoLuat:
    """Giữ bộ luật VÀ bộ đếm lặp. Bộ đếm sống theo buổi, không theo lượt.

    Tách làm hai bước — `hoi` chấm điều kiện, `duoc_chen` đếm trần — vì trần lặp phải đếm
    theo nút ĐƯỢC CHÈN, không phải nút vừa xong. Đếm theo nút vừa xong thì mỗi nút chỉ kích
    được một lần trong đời, nên trần lặp không bao giờ chạm tới: nó có mặt trong mã mà không
    có tác dụng, tức tệ hơn không có, vì nhìn vào tưởng đã được bảo vệ.
    """

    def __init__(self, ds=None, log=None):
        self.ds = ds if ds is not None else LUAT_MAC_DINH
        self.log = log or (lambda *a: None)
        self.dem: dict[tuple[str, str], int] = {}      # (mã luật, id nút ĐƯỢC CHÈN) → số lần
        self.da_chen = 0

    def hoi(self, tt: dict) -> dict | None:
        """Trạng thái buổi → luật đầu tiên khớp, hoặc None. CHƯA đếm gì cả.

        `tt` cần: sai_lien_tiep, ti_le_sai_buoi, so_luot, so_nut_can_on, ti_le_lech.
        """
        for r in self.ds:
            if cham(r.get("dieu_kien") or {}, tt):
                return r
        return None

    def duoc_chen(self, ma: str, nut_id: str, max_lap: int) -> bool:
        """Còn được chèn nút này nữa không (BR-19). Còn thì đếm luôn."""
        khoa = (ma, nut_id)
        da = self.dem.get(khoa, 0)
        if da >= max(1, int(max_lap or 1)):
            self.log("LUAT", ma, f"nút {nut_id} đã ôn bù {da} lần — chạm trần",
                     "→ ĐI TIẾP, không chèn nữa")
            return False
        self.dem[khoa] = da + 1
        self.da_chen += 1
        return True

    def so_lan(self, ma: str, nut_id: str) -> int:
        return self.dem.get((ma, nut_id), 0)


def nut_yeu_nhat(lich_su, nut_ds) -> int | None:
    """Chỉ số nút bị sai nhiều nhất trong buổi. Hoà thì lấy nút GẦN ĐÂY nhất — lỗi vừa mắc
    còn nóng, ôn lại có ích hơn lỗi từ đầu buổi."""
    dem: dict[str, int] = {}
    for l in lich_su:
        if l.get("nhan") == "sai":
            dem[l["nut"]] = dem.get(l["nut"], 0) + 1
    if not dem:
        return None
    thu_tu = {n["id"]: i for i, n in enumerate(nut_ds)}
    ma = max(dem, key=lambda k: (dem[k], thu_tu.get(k, -1)))
    return thu_tu.get(ma)


def trang_thai(lich_su, sai_lien_tiep: int, so_nut_can_on: int = 0) -> dict:
    tra_loi = [l for l in lich_su if l.get("nhan") in ("dung", "sai")]
    lech = [l for l in lich_su if l.get("nhan") in ("lac_de", "khac")]
    return {
        "sai_lien_tiep": sai_lien_tiep,
        "ti_le_sai_buoi": (sum(1 for l in tra_loi if l["nhan"] == "sai") / len(tra_loi)) if tra_loi else 0.0,
        "so_luot": len(lich_su),
        "so_nut_can_on": so_nut_can_on,
        "ti_le_lech": (len(lech) / len(lich_su)) if lich_su else 0.0,
    }
