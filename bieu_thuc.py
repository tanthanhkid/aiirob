"""Bộ tính biểu thức cho khối `mo_phong` — cùng MỘT ngữ pháp với widget (`widget/hoc.html`).

Vì sao tự viết thay vì `ast`/`eval`: công thức mô phỏng do admin khai trong kịch bản, rồi
widget tính lại mỗi lần học viên kéo thanh trượt. Hai phía phải hiểu công thức giống hệt
nhau, mà `ast` của Python nhận cả `**`, lời gọi hàm, thuộc tính — những thứ widget không có.
Kiểm ở server bằng ngữ pháp rộng hơn widget là để lọt công thức "hợp lệ ở server, hỏng ở
trang" — hỏng đúng lúc học viên đang học. Ngữ pháp ghi ở `docs/trang-hoc.md`.
"""
import re

_TOKEN = re.compile(r"\s*(?:(\d+(?:\.\d+)?)|([A-Za-z_][A-Za-z0-9_]*)|(.))")


class LoiBieuThuc(ValueError):
    pass


def _tach(s: str) -> list[tuple[str, str]]:
    out, i = [], 0
    s = s or ""
    while i < len(s):
        m = _TOKEN.match(s, i)
        if not m or m.end() == i:
            break
        i = m.end()
        so, ten, ky = m.groups()
        if so is not None:
            out.append(("so", so))
        elif ten is not None:
            out.append(("ten", ten))
        elif ky is not None and not ky.isspace():
            if ky not in "+-*/^()":
                raise LoiBieuThuc(f"ký tự không hợp lệ «{ky}»")
            out.append(("ky", ky))
    return out


class _Doc:
    def __init__(self, s: str, bien: dict | None):
        self.t = _tach(s)
        self.i = 0
        self.bien = bien
        self.ten_gap: set[str] = set()

    def _xem(self):
        return self.t[self.i] if self.i < len(self.t) else (None, None)

    def _an(self, ky):
        if self._xem() == ("ky", ky):
            self.i += 1
            return True
        return False

    def bieu_thuc(self):
        v = self.hang()
        while True:
            if self._an("+"):
                v = v + self.hang()
            elif self._an("-"):
                v = v - self.hang()
            else:
                return v

    def hang(self):
        v = self.dau()
        while True:
            if self._xem() == ("ky", "*"):
                self.i += 1
                if self._xem() == ("ky", "*"):
                    raise LoiBieuThuc("dùng ^ cho luỹ thừa, không dùng **")
                v = v * self.dau()
            elif self._an("/"):
                d = self.dau()
                if d == 0:
                    raise LoiBieuThuc("chia cho 0")
                v = v / d
            else:
                return v

    def luy(self):
        v = self.goc()
        if self._an("^"):
            mu = self.dau()               # kết hợp phải: 2^3^2 = 2^9; cho phép 2^-1
            try:
                return v ** mu
            except (OverflowError, ZeroDivisionError) as e:
                raise LoiBieuThuc(f"luỹ thừa không tính được: {e}") from e
        return v

    def dau(self):
        if self._an("-"):
            return -self.dau()            # -2^2 = -(2^2) = -4, đúng quy ước toán
        return self.luy()

    def goc(self):
        loai, gt = self._xem()
        if loai == "so":
            self.i += 1
            return float(gt)
        if loai == "ten":
            self.i += 1
            self.ten_gap.add(gt)
            if self.bien is None:
                return 1.0                # chỉ kiểm cú pháp
            if gt not in self.bien:
                raise LoiBieuThuc(f"biến lạ «{gt}»")
            return float(self.bien[gt])
        if self._an("("):
            v = self.bieu_thuc()
            if not self._an(")"):
                raise LoiBieuThuc("thiếu dấu )")
            return v
        raise LoiBieuThuc("biểu thức cụt hoặc sai chỗ" if loai is None else f"không chờ «{gt}» ở đây")


def tinh(s: str, bien: dict) -> float:
    """Giá trị của biểu thức với các biến đã cho. Sai cú pháp hay biến lạ → `LoiBieuThuc`."""
    d = _Doc(s, bien)
    v = d.bieu_thuc()
    if d.i != len(d.t):
        raise LoiBieuThuc(f"thừa «{d.t[d.i][1]}» ở cuối")
    if isinstance(v, complex):
        raise LoiBieuThuc("kết quả không phải số thực")
    return v


def ten_bien(s: str) -> set[str]:
    """Các tên biến có trong biểu thức; kèm kiểm cú pháp."""
    d = _Doc(s, None)
    d.bieu_thuc()
    if d.i != len(d.t):
        raise LoiBieuThuc(f"thừa «{d.t[d.i][1]}» ở cuối")
    return d.ten_gap
