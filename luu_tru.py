"""Tầng lưu dưới `kho.py`: file JSON trên đĩa, hoặc Redis (Upstash REST) khi chạy trên Vercel.

Chọn bằng `DULICH_KHO=redis` (cần `KV_REST_API_URL` + `KV_REST_API_TOKEN`). Mặc định là file,
để chạy máy và chạy test y như trước — JSON soi được bằng mắt vẫn là lý do `kho.py` tồn tại.

`kho.py` vẫn nghĩ bằng ĐƯỜNG DẪN (`du_lieu/san_pham/EN-DL.json`). Ở chế độ Redis, đường dẫn
tương đối so với `DU_LIEU` thành khoá `dl:san_pham/EN-DL.json`, và mỗi thư mục có một tập
chỉ mục `dl-idx:san_pham` để liệt kê — Redis không có `glob` rẻ (KEYS quét cả kho).
Nhờ vậy chuyển đi đâu cũng chỉ là đổi một biến môi trường: Redis nào nói REST kiểu Upstash
cũng được, hoặc quay về đĩa.

Gọi ĐỒNG BỘ: `kho` được gọi từ khắp nơi (MCP, so_lieu, test), đổi sang async là đụng mọi
chỗ gọi. Redis cùng region với function (Singapore) nên mỗi lệnh vài ms.
"""
import contextlib
import fcntl
import fnmatch
import json
import os
import pathlib
import secrets
import threading
import time

import httpx


def che_do() -> str:
    return "redis" if os.environ.get("DULICH_KHO") == "redis" else "tep"


class LoiLuu(RuntimeError):
    pass


class _Redis:
    def __init__(self):
        url = os.environ.get("KV_REST_API_URL") or os.environ.get("UPSTASH_REDIS_REST_URL")
        tok = os.environ.get("KV_REST_API_TOKEN") or os.environ.get("UPSTASH_REDIS_REST_TOKEN")
        if not (url and tok):
            raise LoiLuu("DULICH_KHO=redis nhưng thiếu KV_REST_API_URL / KV_REST_API_TOKEN")
        self.url = url.rstrip("/")
        self.c = httpx.Client(timeout=8, headers={"Authorization": f"Bearer {tok}"})

    def lenh(self, *args):
        r = self.c.post(self.url, json=[str(a) for a in args])
        d = r.json() if r.content else {}
        if r.status_code != 200 or "error" in d:
            raise LoiLuu(f"Redis {args[0]} hỏng: {r.status_code} {d.get('error', '')}")
        return d.get("result")

    def ong(self, *lenh_ds):
        """Pipeline: nhiều lệnh một vòng mạng."""
        r = self.c.post(self.url + "/pipeline", json=[[str(a) for a in l] for l in lenh_ds])
        if r.status_code != 200:
            raise LoiLuu(f"Redis pipeline hỏng: {r.status_code}")
        out = []
        for x in r.json():
            if "error" in x:
                raise LoiLuu(f"Redis hỏng: {x['error']}")
            out.append(x.get("result"))
        return out


_R: dict = {}
_KHOA = threading.Lock()


def redis() -> _Redis:
    with _KHOA:
        if "r" not in _R:
            _R["r"] = _Redis()
        return _R["r"]


# ---------------------------------------------------------------- tệp JSON (kho.py)

def _rel(p: pathlib.Path, goc: pathlib.Path) -> str:
    return pathlib.PurePath(p).relative_to(goc).as_posix()


# Cổng cách ly gia đình: `kho` gắn `kho._cong` vào đây lúc nạp. Gọi với (đường tương đối, có phải ghi không) TRƯỚC mọi
# lần đọc/ghi/xoá/kiểm tồn tại; không được thì nó ném lỗi (`kho.KhongThay`) và lệnh lưu không chạy.
CONG = None


def _qua_cong(p: pathlib.Path, goc: pathlib.Path, ghi: bool):
    if CONG is not None:
        CONG(_rel(p, goc), ghi)


def _thu_muc(rel: str) -> str:
    return rel.rsplit("/", 1)[0] if "/" in rel else ""


def doc(p: pathlib.Path, goc: pathlib.Path) -> str | None:
    _qua_cong(p, goc, False)
    if che_do() == "tep":
        return p.read_text() if p.exists() else None
    return redis().lenh("GET", "dl:" + _rel(p, goc))


def doc_nhieu(ps: list[pathlib.Path], goc: pathlib.Path) -> list[str | None]:
    for p in ps:
        _qua_cong(p, goc, False)
    if che_do() == "tep":
        return [doc(p, goc) for p in ps]
    if not ps:
        return []
    return redis().lenh("MGET", *["dl:" + _rel(p, goc) for p in ps])


def ghi(p: pathlib.Path, goc: pathlib.Path, s: str):
    _qua_cong(p, goc, True)
    if che_do() == "tep":
        # Ghi nguyên tử: file tạm cùng thư mục rồi `os.replace` — chết giữa chừng thì
        # không để lại JSON cụt (xem `kho._ghi_json`).
        p.parent.mkdir(parents=True, exist_ok=True)
        # Tên tạm riêng mỗi tiến trình/luồng (#254): tên chung `.tam` thì hai bên ghi cùng tệp giẫm tệp tạm của nhau ⇒ FileNotFoundError.
        tam = p.with_name(f"{p.name}.{os.getpid()}.{threading.get_ident()}.tam")
        try:
            tam.write_text(s)
            os.replace(tam, p)
        finally:
            tam.unlink(missing_ok=True)
        return
    rel = _rel(p, goc)
    redis().ong(["SET", "dl:" + rel, s], ["SADD", "dl-idx:" + _thu_muc(rel), rel.rsplit("/", 1)[-1]])


def ghi_neu_chua(p: pathlib.Path, goc: pathlib.Path, s: str) -> bool:
    """Ghi tệp CHỈ KHI chưa có — True nếu lần này ghi được. Nguyên tử ở cả hai chế độ (Redis `SET NX`, đĩa `O_EXCL`):
    hai request cùng lúc thì đúng một bên thắng. Dùng cho idempotent (giao dịch SePay theo id, kích hoạt đơn một lần)."""
    _qua_cong(p, goc, True)
    if che_do() == "tep":
        p.parent.mkdir(parents=True, exist_ok=True)
        # Ghi đủ vào tệp tạm rồi os.link (thất bại nếu đã có): bên đọc song song không bao giờ thấy tệp rỗng/ghi dở
        # (O_EXCL rồi mới ghi thì có khe — vd. liên kết IAP đọc ra rỗng ⇒ báo nhầm «đang dùng cho tài khoản khác»).
        tam = p.with_name(f".{p.name}.{os.getpid()}.{threading.get_ident()}.tmp")
        tam.write_text(s)
        try:
            os.link(tam, p)
        except FileExistsError:
            return False
        finally:
            tam.unlink(missing_ok=True)
        return True
    rel = _rel(p, goc)
    if redis().lenh("SET", "dl:" + rel, s, "NX") != "OK":
        return False
    redis().lenh("SADD", "dl-idx:" + _thu_muc(rel), rel.rsplit("/", 1)[-1])
    return True


def xoa(p: pathlib.Path, goc: pathlib.Path) -> bool:
    _qua_cong(p, goc, True)
    if che_do() == "tep":
        if p.exists():
            p.unlink()
            return True
        return False
    rel = _rel(p, goc)
    n, _ = redis().ong(["DEL", "dl:" + rel], ["SREM", "dl-idx:" + _thu_muc(rel), rel.rsplit("/", 1)[-1]])
    return bool(n)


def co(p: pathlib.Path, goc: pathlib.Path) -> bool:
    _qua_cong(p, goc, False)
    if che_do() == "tep":
        return p.exists()
    return bool(redis().lenh("EXISTS", "dl:" + _rel(p, goc)))


def ds(thu_muc: pathlib.Path, goc: pathlib.Path, mau: str = "*.json") -> list[pathlib.Path]:
    if che_do() == "tep":
        return sorted(thu_muc.glob(mau)) if thu_muc.exists() else []
    rel = _rel(thu_muc, goc) if pathlib.PurePath(thu_muc) != pathlib.PurePath(goc) else ""
    ten = redis().lenh("SMEMBERS", "dl-idx:" + rel) or []
    return [thu_muc / t for t in sorted(ten) if fnmatch.fnmatch(t, mau)]


# ---------------------------------------------------------------- bộ đếm có hạn (OAuth)

_TEP_DEM = pathlib.Path(os.environ.get("DULICH_DEM") or pathlib.Path(__file__).parent / "du_lieu" / "_dem")


def _p_dem(khoa: str) -> pathlib.Path:
    return _TEP_DEM / (khoa.replace(":", "__").replace("/", "_") + ".json")


@contextlib.contextmanager
def _khoa_tep():
    """Chế độ tệp: `flock` một tệp chung quanh mọi đoạn ĐỌC-rồi-XOÁ tệp khoá (lay_khoa gỡ khoá hết hạn, nha_khoa so-và-xoá, quét hết
    hạn) — không có khe giữa đọc và xoá: request A đọc thấy token của mình, B không thể gỡ-hết-hạn-rồi-tạo-mới chen vào trước khi A
    xoá (nếu không, A xoá mất khoá của B). flock khoá theo lần mở tệp nên chặn cả luồng cùng tiến trình lẫn tiến trình khác."""
    _TEP_DEM.mkdir(parents=True, exist_ok=True)
    fd = os.open(_TEP_DEM / ".khoa.lock", os.O_RDWR | os.O_CREAT, 0o644)
    try:
        fcntl.flock(fd, fcntl.LOCK_EX)
        yield
    finally:
        os.close(fd)                                       # đóng là nhả flock


_DON_LUC = [0.0]


def _don_het_han():
    """Kho kiểu file: khoá hết hạn chỉ bị xoá khi được ĐỌC lại, mà khoá chống đếm trùng của mỗi mã
    sai khác nhau thì không bao giờ được đọc lại ⇒ file dồn mãi. Quét bỏ tối đa mỗi phút một lần.
    Redis tự hết hạn nên không cần."""
    if time.time() - _DON_LUC[0] < 60 or not _TEP_DEM.exists():
        return
    _DON_LUC[0] = time.time()
    with _khoa_tep():                                      # đọc-hết-hạn-rồi-xoá không chen vào giữa lay_khoa/nha_khoa của bên khác
        for p in _TEP_DEM.glob("*.json"):
            try:
                if json.loads(p.read_text())["het"] < time.time():
                    p.unlink(missing_ok=True)
            except (ValueError, KeyError, TypeError):
                _go_neu_hong_cu(p)                         # tệp khoá hỏng/rỗng: trước đây nằm lại mãi
            except OSError:
                pass
        for p in _TEP_DEM.glob(".*.tmp"):                  # tệp tạm của tiến trình chết giữa ghi-tạm và os.link: không chặn khoá, chỉ rác
            try:
                if time.time() - p.stat().st_mtime > KHOA_HET_S:
                    p.unlink(missing_ok=True)
            except OSError:
                pass


def _go_neu_hong_cu(p: pathlib.Path) -> bool:
    """Tệp khoá đọc không ra (rỗng / ghi dở — bản trước Codex P1 #214 tạo tệp RỒI mới ghi, tiến trình chết giữa hai bước) mà đã cũ hơn
    `KHOA_HET_S` ⇒ coi như hết hạn và gỡ (không thì khoá thu tiền / IAP kẹt vĩnh viễn). Còn mới thì để yên — có thể là bên khác
    đang ghi theo cách cũ. → True nếu tệp không còn."""
    try:
        if time.time() - p.stat().st_mtime > KHOA_HET_S:
            p.unlink(missing_ok=True)
            return True
        return False
    except FileNotFoundError:
        return True


def _doc_dem(khoa: str):
    p = _p_dem(khoa)
    try:
        v = json.loads(p.read_text())
    except FileNotFoundError:                             # chưa có, hoặc request khác vừa gỡ (bo_tam) giữa chừng
        return None
    if v["het"] < time.time():
        p.unlink(missing_ok=True)
        return None
    return v


def dat_neu_chua(khoa: str, ttl: int) -> bool:
    """SET NX có hạn: True nếu khoá chưa từng có. Mã OAuth chỉ đổi được một lần nhờ nó."""
    if che_do() == "redis":
        return redis().lenh("SET", "he:" + khoa, "1", "NX", "EX", ttl) == "OK"
    # Kho kiểu file cũng phải NGUYÊN TỬ (thu_tien._khoa dựa vào nó): ghi đủ nội dung vào tệp tạm rồi os.link — link thất bại nếu
    # tên đã có, nên hai luồng cùng lúc đúng một bên thắng, và bên đọc không bao giờ thấy tệp ghi dở. Hết hạn ⇒ gỡ rồi thử lại.
    _don_het_han()
    _TEP_DEM.mkdir(parents=True, exist_ok=True)
    p = _p_dem(khoa)
    tam = p.with_name(f".{p.name}.{os.getpid()}.{threading.get_ident()}.tmp")
    tam.write_text(json.dumps({"v": 1, "het": time.time() + ttl}))
    try:
        for _ in range(2):
            try:
                os.link(tam, p)
                return True
            except FileExistsError:
                if _doc_dem(khoa):                        # còn hạn ⇒ người khác đang giữ; hết hạn thì _doc_dem đã gỡ
                    return False
        return False
    finally:
        tam.unlink(missing_ok=True)


KHOA_HET_S = 30          # khoá tự hết hạn nếu tiến trình chết giữa chừng (Vercel cắt hàm) — không kẹt vĩnh viễn
KHOA_CHO_S = 10          # chờ tối đa để lấy khoá; quá thì RuntimeError (request lỗi, bên gọi thử lại)


# So-và-xoá nguyên tử: chỉ gỡ khoá khi giá trị còn đúng token của người nhả.
_XOA_NEU_DUNG = "if redis.call('GET', KEYS[1]) == ARGV[1] then return redis.call('DEL', KEYS[1]) else return 0 end"


def lay_khoa(k: str, het_s: float | None = None) -> str | None:
    """Lấy khoá `k` MỘT lần (không chờ) → token chủ (chuỗi ngẫu nhiên), None nếu đang có người giữ. Redis `SET NX EX`; chế độ tệp ghi
    ĐỦ nội dung vào tệp tạm rồi `os.link` sang tên khoá — nguyên tử (link thất bại nếu tên đã có), và tệp khoá không bao giờ ở trạng
    thái rỗng/ghi dở (Codex P1 #214: `O_CREAT|O_EXCL` rồi mới ghi ⇒ chết giữa hai bước là tệp rỗng, mọi lần sau coi là «đang giữ»)."""
    tok = secrets.token_hex(12)
    ttl = het_s or KHOA_HET_S
    if che_do() == "redis":
        return tok if redis().lenh("SET", "he:" + k, tok, "NX", "EX", int(max(1, ttl))) == "OK" else None
    with _khoa_tep():
        p = _p_dem(k)
        tam = p.with_name(f".{p.name}.{os.getpid()}.{threading.get_ident()}.tmp")
        tam.write_text(json.dumps({"v": tok, "het": time.time() + ttl}))
        try:
            for _ in range(2):
                try:
                    os.link(tam, p)
                    return tok
                except FileExistsError:
                    try:
                        if _doc_dem(k) is not None:        # còn hạn (hết hạn thì _doc_dem tự gỡ ⇒ thử lại một lần)
                            return None
                    except (ValueError, KeyError, TypeError):
                        if not _go_neu_hong_cu(p):         # tệp hỏng còn mới ⇒ coi như đang giữ; cũ ⇒ đã gỡ, thử lại
                            return None
            return None
        finally:
            tam.unlink(missing_ok=True)


def nha_khoa(k: str, tok: str) -> bool:
    """Nhả khoá `k` CHỈ KHI còn đúng token `tok` (so-và-xoá). Request treo quá hạn khoá (`KHOA_HET_S`) rồi mới nhả thì khoá đã hết
    hạn và có thể đã thuộc request sau — không được gỡ khoá của người ta. → True nếu đã gỡ."""
    if che_do() == "redis":
        return bool(redis().lenh("EVAL", _XOA_NEU_DUNG, 1, "he:" + k, tok))
    with _khoa_tep():                                      # đọc và xoá trong cùng flock — không khe cho bên khác chen vào
        try:
            v = _doc_dem(k)
        except (ValueError, KeyError, TypeError):
            return False
        if v and v.get("v") == tok:
            _p_dem(k).unlink(missing_ok=True)
            return True
        return False


@contextlib.contextmanager
def khoa(ten: str, tien_to: str = "khoa:", cho_s: float | None = None, het_s: float | None = None):
    """Khoá loại trừ dùng chung cho một đoạn ĐỌC–SỬA–GHI (iap_apple, thu_tien, ai_danh_gia, ho_tro): lấy bằng `lay_khoa`, nhả trong
    `finally` bằng `nha_khoa` (chỉ khi còn đúng token của mình). Không lấy được trong `cho_s` (mặc định `KHOA_CHO_S`) ⇒ RuntimeError
    «đang bận». Khoá tự hết sau `het_s` (mặc định `KHOA_HET_S`) nếu tiến trình chết — đoạn được khoá phải ngắn hơn thế nhiều."""
    k = tien_to + ten
    het = time.monotonic() + (KHOA_CHO_S if cho_s is None else cho_s)
    while not (tok := lay_khoa(k, het_s)):
        if time.monotonic() > het:
            raise RuntimeError(f"Đang bận xử lý {ten} — thử lại sau ít phút")
        time.sleep(0.05)
    try:
        yield
    finally:
        nha_khoa(k, tok)


def ghi_tam(khoa: str, gt: str, ttl: int):
    """Một giá trị chuỗi có hạn (vd. mã dùng một lần của form → id học viên vừa tạo, #48)."""
    if che_do() == "redis":
        redis().lenh("SET", "he:" + khoa, gt, "EX", ttl)
        return
    _TEP_DEM.mkdir(parents=True, exist_ok=True)
    _p_dem(khoa).write_text(json.dumps({"v": gt, "het": time.time() + ttl}))


def doc_tam(khoa: str) -> str | None:
    if che_do() == "redis":
        return redis().lenh("GET", "he:" + khoa)
    v = _doc_dem(khoa)
    return str(v["v"]) if v else None


def dem(khoa: str, ttl: int) -> int:
    if che_do() == "redis":
        n, _ = redis().ong(["INCR", "he:" + khoa], ["EXPIRE", "he:" + khoa, ttl, "NX"])
        return int(n)
    v = _doc_dem(khoa)
    n = (v["v"] if v else 0) + 1
    _TEP_DEM.mkdir(parents=True, exist_ok=True)
    _p_dem(khoa).write_text(json.dumps({"v": n, "het": v["het"] if v else time.time() + ttl}))
    return n


def giam(khoa: str) -> int:
    """Trả lại một đơn vị cho bộ đếm `dem` (lượt bị từ chối không được giữ chỗ, #149)."""
    if che_do() == "redis":
        return int(redis().lenh("DECR", "he:" + khoa))
    v = _doc_dem(khoa)
    if not v:
        return 0
    n = max(0, int(v["v"]) - 1)
    _p_dem(khoa).write_text(json.dumps({"v": n, "het": v["het"]}))
    return n


def bo_tam(khoa: str):
    """Gỡ một khoá tạm (vd. mã `lan` của form khi lượt đầu hỏng, #149)."""
    if che_do() == "redis":
        redis().lenh("DEL", "he:" + khoa)
        return
    _p_dem(khoa).unlink(missing_ok=True)


def dat_so(khoa: str, n: int, ttl: int):
    """Đặt thẳng bộ đếm `dem` = `n` (đối soát một lần, vd chỗ lớp tính thừa trước #151)."""
    if che_do() == "redis":
        redis().lenh("SET", "he:" + khoa, int(n), "EX", int(ttl))
        return
    _TEP_DEM.mkdir(parents=True, exist_ok=True)
    _p_dem(khoa).write_text(json.dumps({"v": int(n), "het": time.time() + ttl}))


def doc_so(khoa: str) -> int:
    if che_do() == "redis":
        return int(redis().lenh("GET", "he:" + khoa) or 0)
    v = _doc_dem(khoa)
    return int(v["v"]) if v else 0
