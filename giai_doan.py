"""Máy trạng thái buổi học 8 giai đoạn (FR-BOT-020…023, FRD mục 3.5.2 và 5.4).

Khuôn mẫu của FRD: S1 Chào → S2 Gợi nhớ → S3 Ôn giãn cách → S4 Giới thiệu → S5 Luyện có
hướng dẫn → S6 Giao tiếp tự do → S7 **Kiểm tra nắm bài** → S8 Tổng kết → S9 Ghi nhận.

Ba luật cứng, và đây là toàn bộ lý do module này tồn tại:
  · **Bot không được tự quyết nhảy giai đoạn** — bộ điều phối quyết định (FR-BOT-020).
  · **S7 không bao giờ bị bỏ.** Hết thời lượng thì cắt S3/S6 (`BO_QUA_DUOC`), không cắt S7 (FR-BOT-022).
  · **Buổi không đi qua S7 là KHÔNG HỢP LỆ, không tính vào tiến độ** (BR-12).

Quyết định cho POC, về chỗ mà issue #12 nêu: **S6 vẫn có `muc_tieu`**, chỉ là mở hơn. Giai
đoạn "giao tiếp tự do" đúng nghĩa của FRD không có câu đúng biết trước, mà mất cái đó là mất
luôn cơ chế suy đoán trước — tức đánh đổi cả concept cho một giai đoạn. Nên POC giữ S6 ở dạng
"tình huống mở nhưng vẫn có câu mẫu", và ghi rõ đây là chỗ bản thật phải quyết lại.

Đã quyết (#235, 16/12/2026): trong app, gia đình Premium học S6 bằng trò chuyện AI, hiểu theo nghĩa (`hoi_thoai.py`). `muc_tieu` của S6 VẪN giữ: là chủ đề
và trình độ cho cuộc trò chuyện, là lối đi khi AI hỏng, và là cách học của gia đình không Premium cùng đường MCP.
"""

# Thứ tự bắt buộc. S9 không có nút nội dung — nó là bước ghi nhận, `luot()` không đi qua.
THU_TU = ("S1", "S2", "S3", "S4", "S5", "S6", "S7", "S8")
BAT_BUOC = ("S7",)                  # bỏ là buổi không hợp lệ
BO_QUA_DUOC = ("S3", "S6")          # S3 rỗng hàng đợi thì bỏ; S6 cắt được khi hết thời lượng
MAC_DINH = "S5"                     # nút không khai giai đoạn → luyện có hướng dẫn

TEN = {
    "S1": "Chào và xác nhận", "S2": "Khởi động, gợi nhớ", "S3": "Ôn tập giãn cách",
    "S4": "Giới thiệu chủ đề mới", "S5": "Luyện tập có hướng dẫn", "S6": "Giao tiếp tự do",
    "S7": "Kiểm tra nắm bài", "S8": "Tổng kết và xem trước",
}


def cua_nut(nut: dict) -> str:
    gd = (nut.get("giai_doan") or "").strip().upper()
    return gd if gd in THU_TU else MAC_DINH


def xep(nut_ds: list[dict]) -> dict[str, list[int]]:
    """Gom chỉ số nút theo giai đoạn, giữ nguyên thứ tự trong từng giai đoạn."""
    out: dict[str, list[int]] = {g: [] for g in THU_TU}
    for i, n in enumerate(nut_ds):
        out[cua_nut(n)].append(i)
    return out


def co_giai_doan(nut_ds: list[dict]) -> bool:
    """Giáo trình này có khai giai đoạn thật không, hay tất cả rơi về mặc định?

    Giáo trình cũ (`giaotrinh.json` và mọi bài đã sinh trước 22/09) không có trường
    `giai_doan`. Chúng phải chạy y như trước — bật máy trạng thái cho một chuỗi nút phẳng
    chỉ tạo ra một giai đoạn S5 dài, tức thêm mã mà không thêm gì.
    """
    return any((n.get("giai_doan") or "").strip().upper() in THU_TU for n in nut_ds)


class DieuPhoi:
    """Quyết định nút kế tiếp. `Phien` hỏi nó, không tự cộng chỉ số."""

    def __init__(self, nut_ds, bo_qua_S3=False, luot_toi_da=None, log=None):
        self.nut_ds = nut_ds
        self.theo_gd = xep(nut_ds)
        self.log = log or (lambda *a: None)
        self.luot_toi_da = luot_toi_da        # hết thì CẮT S3/S6 để chừa chỗ cho S7
        self.da_luot = 0
        self.da_qua: list[str] = []
        self.bo_qua = set()
        if bo_qua_S3:
            self.bo_qua.add("S3")            # hàng đợi ôn tập rỗng
        self.i_gd = -1
        self.trong_gd = 0
        self._sang_gd_ke()

    # ---- điều hướng ------------------------------------------------------

    def _con_nut(self, g):
        return [i for i in self.theo_gd.get(g, []) if g not in self.bo_qua]

    def _sang_gd_ke(self) -> bool:
        while self.i_gd + 1 < len(THU_TU):
            self.i_gd += 1
            g = THU_TU[self.i_gd]
            if g in self.bo_qua or not self._con_nut(g):
                continue
            # Hết ngân sách lượt: cắt các giai đoạn LINH HOẠT để S7/S8 còn chỗ.
            if self._het_ngan_sach() and g in BO_QUA_DUOC:
                self.log("GIAI_DOAN", f"cắt {g} ({TEN[g]})", "hết ngân sách lượt",
                         "S7 phải được thực hiện")
                continue
            self.trong_gd = 0
            self.da_qua.append(g)
            self.log("GIAI_DOAN", f"vào {g} — {TEN[g]}", f"{len(self._con_nut(g))} nút")
            return True
        self.i_gd = len(THU_TU)
        return False

    def _het_ngan_sach(self):
        if not self.luot_toi_da:
            return False
        con_lai = sum(len(self._con_nut(g)) for g in BAT_BUOC if g not in self.da_qua)
        return self.da_luot + con_lai >= self.luot_toi_da

    def gd_hien_tai(self):
        return THU_TU[self.i_gd] if self.i_gd < len(THU_TU) else None

    def nut_hien_tai(self):
        g = self.gd_hien_tai()
        if g is None:
            return None
        ds = self._con_nut(g)
        return ds[self.trong_gd] if self.trong_gd < len(ds) else None

    def xong_nut(self) -> int | None:
        """Nút vừa xong → chỉ số nút kế, hoặc None nếu hết buổi."""
        self.da_luot += 1
        self.trong_gd += 1
        if self.nut_hien_tai() is None and not self._sang_gd_ke():
            return None
        return self.nut_hien_tai()

    def nhay_toi(self, i: int) -> bool:
        """Đi thẳng tới nút `i` (nối lại giữa buổi): đặt đúng giai đoạn + vị trí trong giai đoạn,
        `da_luot`/`da_qua` như thể đã đi từ đầu tới đó. Không log từng giai đoạn (một dòng thôi).
        Nút không có / thuộc giai đoạn bị bỏ → False, trạng thái giữ nguyên."""
        if not 0 <= i < len(self.nut_ds):
            return False
        g = cua_nut(self.nut_ds[i])
        ds = self._con_nut(g)
        if i not in ds:
            return False
        da_luot, da_qua = 0, []
        for gg in THU_TU[:THU_TU.index(g)]:
            truoc = self._con_nut(gg)
            if truoc:
                da_luot += len(truoc)
                da_qua.append(gg)
        self.i_gd = THU_TU.index(g)
        self.trong_gd = ds.index(i)
        self.da_luot = da_luot + self.trong_gd
        self.da_qua = da_qua + [g]
        self.log("GIAI_DOAN", f"nhảy tới {g} ({TEN[g]})", f"nút thứ {self.trong_gd + 1}/{len(ds)}")
        return True

    # ---- nghiệm thu buổi -------------------------------------------------

    def hop_le(self) -> tuple[bool, str]:
        """BR-12: buổi không đi qua S7 là không hợp lệ, không tính vào tiến độ."""
        thieu = [g for g in BAT_BUOC if g not in self.da_qua and self.theo_gd.get(g)]
        if thieu:
            return False, f"thiếu giai đoạn bắt buộc {', '.join(thieu)}"
        return True, "đủ giai đoạn bắt buộc"
