"""Giọng nói AIVE (giong_noi.py, #228) qua `/api/m/giong/*` — KHÔNG gọi mạng (monkeypatch `_goi_tts` / `_goi_stt`).

Bắt buộc: thiếu khoá hoặc cờ tắt ⇒ tắt (503, không gọi AIVE); chặn câu dài / tệp lớn; lượt/ngày theo gia đình (429) và trả lại lượt
khi AIVE hỏng; cache theo hash câu (đọc lại không gọi AIVE, không trừ lượt); chưa đăng nhập ⇒ 401; khoá không lọt ra phản hồi."""
import pytest

import giong_noi as gn
from test_api_m import _dk, _h, _tc
from test_chatgpt import ung_dung  # noqa: F401  (fixture)

KHOA = "khoa-aive-thu-bi-mat"
CHU_THAT = gn.chu_cua_bai
MP3 = b"ID3\x04\x00" + b"\x00" * 200


@pytest.fixture(autouse=True)
def _env(monkeypatch):
    for k in ("AIVE_API_KEY", "GIONG_NOI_BAT", "AIVE_BASE_URL", "GIONG_NOI_TOI_DA_CHU", "GIONG_NOI_DOC_NGAY", "GIONG_NOI_NGHE_NGAY",
              "GIONG_NOI_DOC_TONG_NGAY", "GIONG_NOI_NGHE_TONG_NGAY"):
        monkeypatch.delenv(k, raising=False)

    def cam(*a, **k):
        raise AssertionError("test không được gọi mạng thật")
    monkeypatch.setattr(gn.httpx, "post", cam)
    # phần lớn test kiểm proxy (trần, cache…) nên cho `nguon` đóng vai câu; lấy câu thật từ bài kiểm riêng ở cuối tệp (CHU_THAT)
    monkeypatch.setattr(gn, "chu_cua_bai", lambda con, nguon, ck="": nguon)
    _CON.clear()                                   # token có thể trùng giữa các test (cùng BI_MAT, cùng giây) — hồ sơ con thì không


def _bat(monkeypatch, **env):
    monkeypatch.setenv("AIVE_API_KEY", KHOA)
    monkeypatch.setenv("GIONG_NOI_BAT", "1")
    for k, v in env.items():
        monkeypatch.setenv(k, str(v))


def _gia_tts(monkeypatch, tra=MP3):
    goi = []

    def f(chu):
        goi.append(chu)
        if isinstance(tra, Exception):
            raise tra
        return tra
    monkeypatch.setattr(gn, "_goi_tts", f)
    return goi


def _gia_stt(monkeypatch, tra="I'd like a window seat, please."):
    goi = []

    def f(am, duoi, nn):
        goi.append((am, duoi, nn))
        if isinstance(tra, Exception):
            raise tra
        return tra
    monkeypatch.setattr(gn, "_goi_stt", f)
    return goi


_CON: dict = {}


def _doc(c, tok, chu, con=None):
    """POST giong/doc kèm conId (bắt buộc) — mỗi token một hồ sơ con «Na» tạo lần đầu."""
    if con is None:
        if tok not in _CON:
            _CON[tok] = c.post("/api/m/con", json={"ten": "Na"}, headers=_h(tok)).json()["moi"][0]["id"]
        con = _CON[tok]
    return c.post("/api/m/giong/doc", json={"nguon": chu, "conId": con}, headers=_h(tok))


def _am(c, tok, du_lieu=b"\x00\x00\x00\x18ftypM4A ", loai="audio/mp4", nn=None):
    q = f"?ngonNgu={nn}" if nn else ""
    return c.post(f"/api/m/giong/nghe{q}", content=du_lieu, headers={**_h(tok), "content-type": loai})


# ---------------------------------------------------------------- bật / tắt

@pytest.mark.parametrize("env", [{}, {"AIVE_API_KEY": KHOA}, {"GIONG_NOI_BAT": "1"}, {"AIVE_API_KEY": KHOA, "GIONG_NOI_BAT": "0"}])
def test_thieu_khoa_hoac_co_tat_thi_tat_va_khong_goi_aive(ung_dung, monkeypatch, env):
    for k, v in env.items():
        monkeypatch.setenv(k, v)
    tts, stt = _gia_tts(monkeypatch), _gia_stt(monkeypatch)
    with _tc(ung_dung) as c:
        assert c.get("/api/m/cau-hinh").json()["giongNoi"] == {"bat": False}
        tok = _dk(c)["token"]
        r = _doc(c, tok, "Xin chào")
        assert r.status_code == 503 and r.json()["error"] == "giong_noi_tat"
        r = _am(c, tok)
        assert r.status_code == 503 and r.json()["error"] == "giong_noi_tat"
    assert tts == [] and stt == []


def test_bat_khi_co_ca_khoa_va_co(ung_dung, monkeypatch):
    _bat(monkeypatch)
    with _tc(ung_dung) as c:
        r = c.get("/api/m/cau-hinh")
        assert r.json()["giongNoi"] == {"bat": True}
        assert KHOA not in r.text


def test_chua_dang_nhap_thi_401(ung_dung, monkeypatch):
    _bat(monkeypatch)
    tts, stt = _gia_tts(monkeypatch), _gia_stt(monkeypatch)
    with _tc(ung_dung) as c:
        assert c.post("/api/m/giong/doc", json={"chu": "Xin chào"}).status_code == 401
        assert c.post("/api/m/giong/nghe", content=b"abc", headers={"content-type": "audio/mp4"}).status_code == 401
    assert tts == [] and stt == []


# ---------------------------------------------------------------- đọc to + cache

def test_doc_sinh_mot_lan_roi_lay_cache_va_phat_mp3(ung_dung, monkeypatch):
    _bat(monkeypatch, GIONG_NOI_DOC_NGAY=1)
    tts = _gia_tts(monkeypatch)
    with _tc(ung_dung) as c:
        tok = _dk(c)["token"]
        r = _doc(c, tok, "  I'd like a   window seat, please. ")
        assert r.status_code == 200, r.text
        d = r.json()
        assert d["cache"] is False and d["url"].endswith(".mp3") and KHOA not in r.text
        # cùng câu (khác khoảng trắng) ⇒ cache: không gọi AIVE, không trừ lượt (trần 1 lượt/ngày vẫn qua)
        r2 = _doc(c, tok, "I'd like a window seat, please.")
        assert r2.status_code == 200 and r2.json() == {**d, "cache": True}
        # gia đình khác đọc cùng câu cũng lấy cache
        tok2 = _dk(c, ten="Anh Bình", dn="binh@gmail.com")["token"]
        assert _doc(c, tok2, "I'd like a window seat, please.").json()["cache"] is True
        duong = d["url"].split("hoc.example.test", 1)[-1] if "hoc.example.test" in d["url"] else d["url"][d["url"].index("/api/m/"):]
        a = c.get(duong)
        assert a.status_code == 200 and a.headers["content-type"] == "audio/mpeg" and a.content == MP3
    assert tts == ["I'd like a window seat, please."]


def test_am_khong_co_hoac_ten_sai_thi_404(ung_dung, monkeypatch):
    _bat(monkeypatch)
    with _tc(ung_dung) as c:
        assert c.get("/api/m/giong/am/" + "a" * 64 + ".mp3").status_code == 404
        assert c.get("/api/m/giong/am/..%2F..%2Fsecret.mp3").status_code == 404
        assert c.get("/api/m/giong/am/khong-phai-hash.mp3").status_code == 404


def test_chan_cau_rong_va_qua_dai(ung_dung, monkeypatch):
    _bat(monkeypatch, GIONG_NOI_TOI_DA_CHU=20)
    tts = _gia_tts(monkeypatch)
    with _tc(ung_dung) as c:
        tok = _dk(c)["token"]
        r = _doc(c, tok, "x" * 21)
        assert r.status_code == 400 and r.json()["error"] == "chu_qua_dai"
        r = _doc(c, tok, "   ")
        assert r.status_code == 400 and r.json()["error"] == "thieu_chu"
        assert _doc(c, tok, "x" * 20).status_code == 200
    assert tts == ["x" * 20]


def test_het_luot_doc_ngay_thi_429_va_tach_theo_gia_dinh(ung_dung, monkeypatch):
    _bat(monkeypatch, GIONG_NOI_DOC_NGAY=2)
    tts = _gia_tts(monkeypatch)
    with _tc(ung_dung) as c:
        tok = _dk(c)["token"]
        for i in range(2):
            assert _doc(c, tok, f"câu {i}").status_code == 200
        r = _doc(c, tok, "câu 3")
        assert r.status_code == 429 and r.json()["error"] == "het_luot"
        tok2 = _dk(c, ten="Anh Bình", dn="binh@gmail.com")["token"]
        assert _doc(c, tok2, "câu 3").status_code == 200
    assert len(tts) == 3


def test_aive_hong_tra_lai_luot_va_khong_cache(ung_dung, monkeypatch):
    _bat(monkeypatch, GIONG_NOI_DOC_NGAY=1)
    _gia_tts(monkeypatch, tra=RuntimeError(f"https://aive/v1 Bearer {KHOA}"))
    with _tc(ung_dung) as c:
        tok = _dk(c)["token"]
        hv = c.get("/api/m/toi", headers=_h(tok)).json()["ph"]["id"]
        r = _doc(c, tok, "Xin chào")
        assert r.status_code == 502 and r.json()["error"] == "aive_loi" and KHOA not in r.text
        assert gn.da_dung("doc", hv) == 0
        tts = _gia_tts(monkeypatch)
        r = _doc(c, tok, "Xin chào")
        assert r.status_code == 200 and r.json()["cache"] is False and tts == ["Xin chào"]


# ---------------------------------------------------------------- nghe bé nói

def test_nghe_tra_chu_va_chuyen_ngon_ngu(ung_dung, monkeypatch):
    _bat(monkeypatch)
    stt = _gia_stt(monkeypatch)
    with _tc(ung_dung) as c:
        tok = _dk(c)["token"]
        r = _am(c, tok, nn="en")
        assert r.status_code == 200 and r.json() == {"chu": "I'd like a window seat, please."}
        assert _am(c, tok, du_lieu=WEBM, loai="audio/webm;codecs=opus", nn="fr").status_code == 200
        assert _am(c, tok, nn="ja").status_code == 200
        assert _am(c, tok, nn="bad lang").status_code == 200
    # S1 chỉ nhận vi/en: mã ngôn ngữ khác (fr, ja…) ⇒ None = bỏ trường language, S1 tự nhận (#233); rác ⇒ vi như cũ
    assert [(x[1], x[2]) for x in stt] == [("m4a", "en"), ("webm", None), ("m4a", None), ("m4a", "vi")]


def test_nghe_chan_tep_rong_lon_va_sai_dinh_dang(ung_dung, monkeypatch):
    _bat(monkeypatch)
    stt = _gia_stt(monkeypatch)
    with _tc(ung_dung) as c:
        tok = _dk(c)["token"]
        assert _am(c, tok, du_lieu=b"").json()["error"] == "thieu_am"
        r = _am(c, tok, du_lieu=b"\x00" * (gn.TOI_DA_AM + 1))
        assert r.status_code == 413 and r.json()["error"] == "am_qua_dai"
        for loai in ("text/plain", "application/octet-stream", ""):
            r = _am(c, tok, du_lieu=b"khong phai am thanh", loai=loai)
            assert r.status_code == 415 and r.json()["error"] == "sai_dinh_dang", loai
    assert stt == []


# byte đầu tệp thật: m4a do MediaRecorder Android (mpeg4/aac) và AVAudioRecorder iOS ghi, 3gp, wav, webm, ogg, mp3 (ID3 + khung), ADTS
M4A = b"\x00\x00\x00\x1cftypisom\x00\x00\x02\x00isomiso2mp41"
M4A_IOS = b"\x00\x00\x00\x1cftypM4A \x00\x00\x00\x00M4A mp42isom"
GP3 = b"\x00\x00\x00\x18ftyp3gp4\x00\x00\x00\x00isom3gp4"
WAV = b"RIFF\x24\x08\x00\x00WAVEfmt "
WEBM = b"\x1a\x45\xdf\xa3\x9f\x42\x86\x81\x01"
OGG = b"OggS\x00\x02" + b"\x00" * 20
MP3_ID3 = b"ID3\x04\x00\x00\x00\x00\x00\x00"
MP3_KHUNG = b"\xff\xfb\x90\x64\x00"
ADTS = b"\xff\xf1\x50\x80\x02\x1f\xfc"


@pytest.mark.parametrize("b, duoi", [(M4A, "m4a"), (M4A_IOS, "m4a"), (GP3, "m4a"), (WAV, "wav"), (WEBM, "webm"), (OGG, "ogg"),
                                     (MP3_ID3, "mp3"), (MP3_KHUNG, "mp3"), (ADTS, "m4a"), (b"", None), (b"ftyp", None),
                                     (b"hello world, khong phai am", None), (b"RIFF\x00\x00\x00\x00AVI ", None)])
def test_nhan_dang_theo_byte(b, duoi):
    assert gn.nhan_dang(b) == duoi


@pytest.mark.parametrize("loai, duoi", [("audio/mp4", "m4a"), ("audio/x-m4a; charset=binary", "m4a"), ("AUDIO/WEBM;codecs=opus", "webm"),
                                        ("audio/mpeg", "mp3"), ("audio/3gpp", "m4a"), ("audio/mp4a-latm", "m4a"),
                                        ("application/octet-stream", None), ("", None), (None, None), ("text/plain", None),
                                        ("video/mp4", None)])
def test_duoi_cua_header(loai, duoi):
    assert gn.duoi_cua(loai) == duoi


def test_nghe_android_content_type_rong_hoac_octet_van_nhan(ung_dung, monkeypatch):
    """Lỗi Khang 15/12 (APK 1.0.0-4): expo/fetch ghi đè Content-Type bằng `blob.type` RỖNG ⇒ 415. Byte thắng header: m4a gửi với
    header rỗng / octet-stream / audio/mpeg (Android cũ gọi .m4a như vậy) đều tới AIVE dưới đuôi m4a."""
    _bat(monkeypatch)
    stt = _gia_stt(monkeypatch)
    with _tc(ung_dung) as c:
        tok = _dk(c)["token"]
        for loai in ("", "application/octet-stream", "audio/mpeg", "text/plain"):
            r = _am(c, tok, du_lieu=M4A + b"\x00" * 64, loai=loai)
            assert r.status_code == 200, (loai, r.text)
        assert _am(c, tok, du_lieu=WAV + b"\x00" * 64, loai="").status_code == 200
    assert [x[1] for x in stt] == ["m4a"] * 4 + ["wav"]


def test_het_luot_nghe_ngay_va_tra_lai_khi_hong(ung_dung, monkeypatch):
    _bat(monkeypatch, GIONG_NOI_NGHE_NGAY=1)
    _gia_stt(monkeypatch, tra=gn.LoiGiong("aive_loi", "hỏng", 502))
    with _tc(ung_dung) as c:
        tok = _dk(c)["token"]
        assert _am(c, tok).status_code == 502
        stt = _gia_stt(monkeypatch)
        assert _am(c, tok).status_code == 200
        r = _am(c, tok)
        assert r.status_code == 429 and r.json()["error"] == "het_luot"
    assert len(stt) == 1


def test_goi_aive_dung_header_va_dinh_dang(monkeypatch):
    """Hình dạng lệnh gọi AIVE (mock httpx): mp3, model T1/S1, User-Agent node, Bearer từ env — không gọi mạng."""
    _bat(monkeypatch)
    goi = []

    class R:
        def __init__(self, st, content=b"", js=None):
            self.status_code, self.content, self._js = st, content, js

        def json(self):
            return self._js

    def post(url, **k):
        goi.append((url, k))
        return R(200, MP3) if url.endswith("/audio/speech") else R(200, js={"text": " bảy cộng năm "})
    monkeypatch.setattr(gn.httpx, "post", post)
    assert gn._goi_tts("Xin chào") == MP3
    assert gn._goi_stt(b"abc", "m4a", "vi") == " bảy cộng năm "
    (u1, k1), (u2, k2) = goi
    assert u1 == "https://aive.s2speech.com/v1/audio/speech"
    assert k1["json"] == {"model": "T1", "input": "Xin chào", "response_format": "mp3"}
    assert k1["headers"] == {"Authorization": f"Bearer {KHOA}", "User-Agent": "node"}
    assert u2.endswith("/audio/transcriptions") and k2["data"] == {"model": "S1", "language": "vi"}
    assert k2["files"]["file"][0] == "q.m4a"
    gn._goi_stt(b"abc", "m4a", None)
    assert goi[-1][1]["data"] == {"model": "S1"}           # khoá ngoại ngữ khác: không gửi language (#233)


def test_tran_tong_he_thong_chan_nhieu_tai_khoan(ung_dung, monkeypatch):
    _bat(monkeypatch, GIONG_NOI_DOC_TONG_NGAY=2, GIONG_NOI_NGHE_TONG_NGAY=1)
    tts, stt = _gia_tts(monkeypatch), _gia_stt(monkeypatch)
    with _tc(ung_dung) as c:
        toks = [_dk(c, ten=f"PH {i}", dn=f"ph{i}@gmail.com")["token"] for i in range(3)]
        assert _doc(c, toks[0], "a").status_code == 200
        assert _doc(c, toks[1], "b").status_code == 200
        r = _doc(c, toks[2], "c")
        assert r.status_code == 429 and r.json()["error"] == "het_luot"
        hv2 = c.get("/api/m/toi", headers=_h(toks[2])).json()["ph"]["id"]
        assert gn.da_dung("doc", hv2) == 0                 # lượt gia đình được trả lại khi trần tổng chặn
        assert _am(c, toks[0]).status_code == 200
        assert _am(c, toks[1]).status_code == 429
    assert len(tts) == 2 and len(stt) == 1


def test_ten_tep_khong_tinh_duoc_tu_cau(ung_dung, monkeypatch):
    import hashlib
    _bat(monkeypatch)
    _gia_tts(monkeypatch)
    with _tc(ung_dung) as c:
        tok = _dk(c)["token"]
        url = _doc(c, tok, "Chào An").json()["url"]
    assert hashlib.sha256("T1|Chào An".encode()).hexdigest() not in url


def test_am_ho_tro_range_va_head(ung_dung, monkeypatch):
    _bat(monkeypatch)
    _gia_tts(monkeypatch)
    with _tc(ung_dung) as c:
        tok = _dk(c)["token"]
        url = _doc(c, tok, "Xin chào").json()["url"]
        duong = url[url.index("/api/m/"):]
        r = c.get(duong, headers={"Range": "bytes=0-1"})
        assert r.status_code == 206 and r.content == MP3[:2] and r.headers["content-range"] == f"bytes 0-1/{len(MP3)}"
        r = c.get(duong, headers={"Range": "bytes=10-"})
        assert r.status_code == 206 and r.content == MP3[10:]
        r = c.get(duong, headers={"Range": "bytes=-5"})
        assert r.status_code == 206 and r.content == MP3[-5:]
        assert c.get(duong, headers={"Range": f"bytes={len(MP3)}-"}).status_code == 416
        r = c.head(duong)
        assert r.status_code == 200 and r.headers["accept-ranges"] == "bytes" and r.headers["content-length"] == str(len(MP3))
        assert "public" not in r.headers["cache-control"]


def test_nghe_mime_audio_la_van_nhan_thanh_m4a(ung_dung, monkeypatch):
    _bat(monkeypatch)
    stt = _gia_stt(monkeypatch)
    with _tc(ung_dung) as c:
        tok = _dk(c)["token"]
        assert _am(c, tok, loai="audio/mp4a-latm").status_code == 200
    assert stt[0][1] == "m4a"


def test_lay_cau_tu_bai_dang_hoc_bo_ten_trong_loi_rob(ung_dung, monkeypatch):
    from test_hoc_app import _con
    monkeypatch.setattr(gn, "chu_cua_bai", CHU_THAT)
    _bat(monkeypatch)
    tts = _gia_tts(monkeypatch)
    with _tc(ung_dung) as c:
        tok = _dk(c)["token"]
        cid = _con(c, tok, ten="Nguyễn Văn An", ma="EN-T")
        b = c.get(f"/api/m/con/{cid}/hoc", headers=_h(tok)).json()["buoc"]
        assert b["loai"] == "noi"
        assert _doc(c, tok, "mau", cid).status_code == 200
        assert _doc(c, tok, "rob", cid).status_code == 200
        r = _doc(c, tok, "de", cid)
        assert r.status_code == 400 and r.json()["error"] == "nguon_sai"            # bài nói không có đề điểm kiểm
        assert _doc(c, tok, "chữ tuỳ ý", cid).json()["error"] == "nguon_sai"
        tok2 = _dk(c, ten="Anh Bình", dn="binh@gmail.com")["token"]
        assert _doc(c, tok2, "mau", cid).status_code == 404                           # con nhà khác
        assert c.post("/api/m/giong/doc", json={"nguon": "mau"}, headers=_h(tok2)).status_code == 404   # thiếu conId
    assert tts[0] == gn.chuan_chu(b["mauCau"])
    assert tts[1] == gn.chuan_chu(gn.an_ten(b["loiRob"], "Nguyễn Văn An"))


def test_an_ten_chi_doi_ten_viet_hoa_nguyen_tu():
    assert gn.an_ten("Giỏi lắm An! Nguyễn Văn An đi xe an toàn. Anh ơi", "Nguyễn Văn An") == "Giỏi lắm con! con đi xe an toàn. Anh ơi"
    assert gn.an_ten("May I help you, May?", "May") == "con I help you, con?"   # chỉ áp cho lời Rob, không cho câu mẫu


def test_tran_ip_chan_nhieu_tai_khoan_cung_mang(ung_dung, monkeypatch):
    _bat(monkeypatch, GIONG_NOI_DOC_IP_NGAY=1)
    _gia_tts(monkeypatch)
    with _tc(ung_dung) as c:
        t1, t2 = _dk(c)["token"], _dk(c, ten="Anh Bình", dn="binh@gmail.com")["token"]
        assert _doc(c, t1, "a").status_code == 200
        r = _doc(c, t2, "b")
        assert r.status_code == 429 and r.json()["error"] == "het_luot"


def test_aive_200_nhung_hong_thi_van_tinh_luot(ung_dung, monkeypatch):
    _bat(monkeypatch, GIONG_NOI_DOC_NGAY=1)
    _gia_tts(monkeypatch, tra=b"RIFF....WAVE")              # AIVE trả 200 nhưng không phải mp3 ⇒ đã tính tiền, giữ lượt
    with _tc(ung_dung) as c:
        tok = _dk(c)["token"]
        assert _doc(c, tok, "Xin chào").status_code == 502
        assert _doc(c, tok, "Xin chào").status_code == 429


def test_stt_200_nhung_than_hong_van_tinh_luot(ung_dung, monkeypatch):
    _bat(monkeypatch, GIONG_NOI_NGHE_NGAY=1)

    class R:
        status_code = 200

        def json(self):
            raise ValueError("không phải JSON")
    monkeypatch.setattr(gn.httpx, "post", lambda *a, **k: R())
    with _tc(ung_dung) as c:
        tok = _dk(c)["token"]
        assert _am(c, tok).status_code == 502
        assert _am(c, tok).status_code == 429


@pytest.mark.parametrize("ten,cau,ma", [
    ("Tiếng Nhật sơ cấp", "私は着物を着て京都を散歩しました。", "ja"),
    ("Tiếng Nhật sơ cấp", "Watashi wa gakusei desu", "ja"),       # romaji: theo tên khoá
    ("Tiếng Đức A1", "Guten Morgen", "de"),
    ("German A1", "Guten Morgen", "de"),
    ("Khoá bất kỳ", "Ich möchte einen Kaffee", "de"),            # ö không còn bị coi là tiếng Việt
    ("Tiếng Anh B1–B2", "I'm ready!", "en"),
    ("Luyện nói tiếng Việt", "Con chào cô ạ", "vi"),
    ("Kỹ năng giao tiếp", "Cảm ơn bạn", "vi"),
    ("Tiếng Hàn", "안녕하세요", "ko"),
    ("Tiếng Trung", "你好", "zh"),
    ("Tiếng Pháp", "Bonjour, ça va ?", "fr"),
    ("Du lịch Nhật Bản", "Thank you", "en"),                     # không phải «tiếng Nhật» ⇒ theo câu
    ("Kỹ năng giao tiếp", "Xin chào", "vi"),                     # chỉ dấu Latin-1 (à) vẫn là tiếng Việt
    ("Kỹ năng giao tiếp", "Tôi tên là An", "vi"),
    ("Tiếng Anh giao tiếp", "I live in Đà Nẵng", "en"),          # tên khoá thắng tên riêng tiếng Việt trong câu
    ("Khoá bất kỳ", "Ça va très bien", "en"),                    # có ç (Pháp) ⇒ không đoán là tiếng Việt
    ("Khoá bất kỳ", "Γεια σου", "en"),                           # Hy Lạp không phải tiếng Việt
    ("Khoá bất kỳ", "2 × 3", "en"),
    ("", "", "en"),
])
def test_ngon_ngu_cau_theo_khoa_va_chu(ten, cau, ma):
    assert gn.ngon_ngu_cau(ten, cau) == ma


def test_ngon_ngu_cau_ma_khoa_thang():
    assert gn.ngon_ngu_cau("Khách sạn A1", "A café latte, please", "EN-KS") == "en"
    assert gn.ngon_ngu_cau("Khách sạn A1", "Can I see the résumé?", "EN-KS") == "en"
    assert gn.ngon_ngu_cau("Sơ cấp", "Ohayou", "JA-SC") == "ja"
    assert gn.ngon_ngu_cau("Kỹ năng giao tiếp", "Xin chào", "KN-01") == "vi"
