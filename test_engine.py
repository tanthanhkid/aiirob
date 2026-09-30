"""Test lõi `engine.py` — một phiên đi hết bài bằng giáo trình giả, KHÔNG gọi mạng.

Mọi lệnh ra ngoài (`models.llm`, `models.jev_chon`, `models.tts`) đều bị thay bằng hàm giả,
nên bộ test chạy dưới một giây và không tốn đồng nào. Cái đang kiểm là **máy trạng thái**:
cổng khớp chuỗi, chuyển nút, đếm lần sai, đường lui khi Jev hỏng — chứ không phải chất
lượng model.
"""
import asyncio
import json

import pytest

import engine
import kho
import models


GT = {
    "ten": "Bài thử", "ket": "Hết bài rồi, giỏi lắm.",
    "nut": [
        {"id": "n01", "tinh_huong": "Nhà hàng", "bot": "Hãy nói: A table for two, please.",
         "muc_tieu": "A table for two, please.", "chap_nhan": ["Two people, please."],
         "loi_thuong_gap": ["quên please"]},
        {"id": "n02", "tinh_huong": "Thực đơn", "bot": "Hãy nói: Can I see the menu?",
         "muc_tieu": "Can I see the menu?", "chap_nhan": [], "loi_thuong_gap": []},
    ],
}


@pytest.fixture(autouse=True)
def khong_ra_mang(tmp_path, monkeypatch):
    """Chặn mọi đường ra ngoài. Thiếu một chỗ là test chạy thật và tốn tiền."""
    monkeypatch.setattr(kho, "DU_LIEU", tmp_path)
    monkeypatch.setattr(kho, "SAN_PHAM", tmp_path / "san_pham")
    monkeypatch.setattr(kho, "TIEN_DO", tmp_path / "tien_do")
    monkeypatch.setattr(kho, "BAN", tmp_path / "ban")
    monkeypatch.setattr(kho, "NHOM", tmp_path / "nhom")      # thiếu dòng này thì seed ghi nhóm vào kho THẬT
    monkeypatch.setattr(engine, "CACHE", tmp_path / "cache")
    monkeypatch.setattr(engine, "LOG_DIR", tmp_path / "log")
    (tmp_path / "cache").mkdir(); (tmp_path / "log").mkdir()

    async def tts_gia(text):
        return b"MP3:" + text[:20].encode()

    async def llm_gia(model, prompt, json_out=False, max_tokens=400):
        if "Trả JSON đúng 3 khoá" in prompt:          # sinh 3 nhánh
            return json.dumps({"dung": "Giỏi quá!", "sai": "Chưa đúng, thử lại nhé.",
                               "lac_de": "Mình quay lại bài nhé."})
        return "khac"

    async def jev_gia(state, tieu_chi, huong_dan, timeout=8.0):
        return NHAN_GIA[0], 0.9

    monkeypatch.setattr(models, "tts", tts_gia)
    monkeypatch.setattr(models, "llm", llm_gia)
    monkeypatch.setattr(models, "jev_chon", jev_gia)


NHAN_GIA = ["dung"]      # test đổi phần tử này để lái nhãn mà bộ phân loại giả trả về


def phien(**kw):
    return engine.Phien(GT, **kw)


def chay(coro):
    """Chạy MỘT coroutine. Chỉ dùng cho test một bước."""
    return asyncio.run(coro)


def kich_ban(fn):
    """Chạy cả kịch bản trong MỘT event loop.

    `suy_doan` tạo task nền; gọi `asyncio.run` nhiều lần là mỗi lượt một loop mới, task của
    lượt trước bị huỷ và lượt sau chết với CancelledError. Kịch bản nhiều lượt phải đi qua
    đây, đừng gọi `chay` liên tiếp.
    """
    return asyncio.run(fn())


# ---------------------------------------------------------------- khớp chuỗi

def test_khop_chuoi_dung_cau_muc_tieu():
    assert phien().khop_chuoi("A table for two, please.") is not None


def test_khop_chuoi_bo_qua_dau_cau_va_hoa_thuong():
    assert phien().khop_chuoi("a table for two please") is not None


def test_khop_chuoi_nhan_bien_the_da_liet_ke():
    assert phien().khop_chuoi("Two people, please.") is not None


def test_khop_chuoi_tu_choi_cau_khac():
    assert phien().khop_chuoi("Where is the station") is None


def test_khop_chuoi_tu_choi_cau_cut():
    assert phien().khop_chuoi("a table") is None


# ---------------------------------------------------------------- phân loại

def test_khop_chuoi_chan_truoc_khong_ton_lenh_nao():
    nhan, cach, ms = chay(phien().phan_loai("A table for two, please."))
    assert nhan == "dung" and "khop_chuoi" in cach and ms == 0


def test_chu_khong_latin_thanh_lac_de():
    """STT từng trả «तुम हटवा» cho tiếng ồn, và LLM đem chấm ra `sai` oan."""
    nhan, cach, _ = chay(phien().phan_loai("तुम हटवा"))
    assert nhan == "lac_de" and "Latin" in cach


def test_dung_jev_khi_khong_khop_chuoi():
    NHAN_GIA[0] = "nghe_lai"
    nhan, cach, _ = chay(phien().phan_loai("Nói lại giùm tôi"))
    assert nhan == "nghe_lai" and "jev" in cach


def test_jev_hong_thi_roi_ve_llm_chu_khong_chet(monkeypatch):
    async def jev_hong(*a, **kw):
        raise RuntimeError("OpenRouter sập")
    monkeypatch.setattr(models, "jev_chon", jev_hong)
    nhan, cach, _ = chay(phien().phan_loai("Cho hỏi một câu"))
    assert nhan == "khac" and "llm" in cach


def test_jev_tra_nhan_la_thi_roi_ve_llm(monkeypatch):
    async def jev_la(*a, **kw):
        return "nhãn-không-có-thật", 0.9
    monkeypatch.setattr(models, "jev_chon", jev_la)
    nhan, cach, _ = chay(phien().phan_loai("Cho hỏi một câu"))
    assert "llm" in cach


# ---------------------------------------------------------------- một lượt

def test_tra_loi_dung_thi_sang_nut_ke():
    async def m():
        p = phien()
        await p.bat_dau()
        NHAN_GIA[0] = "dung"
        await p.luot("A table for two, please.")
        return p
    p = kich_ban(m)
    assert p.i == 1 and p.nut()["id"] == "n02"


def test_tra_loi_dung_dung_audio_sinh_san():
    async def m():
        p = phien()
        await p.bat_dau()
        NHAN_GIA[0] = "dung"
        return (await p.luot("A table for two, please."))[1]
    assert kich_ban(m)["trung"] is True, "phải trúng nhánh đã đoán, không đi đường đầy đủ"


def test_loi_bot_nhanh_dung_chua_san_yeu_cau_nut_ke():
    """Nhờ vậy `suy_doan(i+1)` bắt đầu lúc người học còn đang nghe bot khen."""
    async def m():
        p = phien()
        await p.bat_dau()
        NHAN_GIA[0] = "dung"
        return (await p.luot("A table for two, please."))[2]
    assert GT["nut"][1]["bot"] in kich_ban(m)["text"]


def test_sai_lan_hai_dung_nhanh_sai2():
    async def m():
        p = phien()
        await p.bat_dau()
        NHAN_GIA[0] = "sai"
        b1 = (await p.luot("table two"))[2]
        b2 = (await p.luot("table two"))[2]
        return p, b1, b2
    p, b1, b2 = kich_ban(m)
    assert b1["text"] != b2["text"]
    assert GT["nut"][0]["muc_tieu"] in b2["text"], "sai2 phải đọc lại câu mẫu"
    assert p.i == 0, "sai thì ở nguyên nút"


def test_sai_roi_dung_thi_dem_sai_ve_khong():
    async def m():
        p = phien()
        await p.bat_dau()
        NHAN_GIA[0] = "sai"
        await p.luot("table two")
        NHAN_GIA[0] = "dung"
        await p.luot("A table for two, please.")
        return p
    assert kich_ban(m).lan_sai == 0


def test_nghe_lai_phat_lai_dung_cau_mo_bai():
    async def m():
        p = phien()
        await p.bat_dau()
        NHAN_GIA[0] = "nghe_lai"
        return p, (await p.luot("Nói lại đi"))[2]
    p, bot = kich_ban(m)
    assert bot["text"] == GT["nut"][0]["bot"] and p.i == 0


def test_doi_cau_sang_nut_ke_va_khong_goi_tts_moi():
    async def m():
        p = phien()
        await p.bat_dau()
        NHAN_GIA[0] = "doi_cau"
        return p, (await p.luot("Đổi câu khác đi"))[1]
    p, do = kich_ban(m)
    assert p.i == 1 and do["trung"] is True


def test_het_bai_thi_bao_ket_thuc():
    async def m():
        p = phien()
        await p.bat_dau()
        NHAN_GIA[0] = "dung"
        await p.luot("A table for two, please.")
        return (await p.luot("Can I see the menu?"))[4]
    assert kich_ban(m) is True


def test_bat_dau_tu_giua_bai():
    p = phien(bat_dau_tu=1)
    assert p.nut()["id"] == "n02"


# ---------------------------------------------------------------- tiến độ

def test_luot_ghi_tien_do_khi_co_ten():
    async def m():
        p = phien(hoc_vien="Bé An", ma_sp="EN-X")
        await p.bat_dau()
        NHAN_GIA[0] = "dung"
        await p.luot("A table for two, please.")
    kich_ban(m)
    d = kho.doc_td("Bé An", "EN-X")
    assert d["nut_i"] == 1 and d["luot"][-1]["nhan"] == "dung"


def test_khong_co_ten_thi_khong_ghi_nhung_van_hoc_duoc():
    async def m():
        p = phien()
        await p.bat_dau()
        NHAN_GIA[0] = "dung"
        await p.luot("A table for two, please.")
        return p
    assert kich_ban(m).i == 1, "thiếu tên vẫn phải học được"
    assert not kho.ds_td()


def test_cau_ke_cuoi_bai_la_loi_ket():
    assert phien().cau_ke(1) == GT["ket"]


# ---------------------------------------------------------------- quyền (lớp 3/3)

def test_con_quyen_khi_chua_siet():
    assert phien(hoc_vien="Bé An", ma_sp="EN-X").con_quyen()[0] is True


def test_phien_chay_thu_khong_bi_chan_quyen():
    kho.ghi_cau_hinh({"siet_quyen": True})
    assert phien().con_quyen()[0] is True, "sandbox của admin không phải xin quyền"


def test_thu_hoi_quyen_giua_phien_thi_con_quyen_thanh_False():
    """Kiểm một lần lúc bat_dau là KHÔNG đủ — quyền có thể bị thu hồi giữa buổi."""
    kho.ghi_cau_hinh({"siet_quyen": True})
    kho.ghi_quyen("Bé An", [{"pham_vi": "san_pham", "ma": "EN-X", "trang_thai": "hoat_dong"}])
    p = phien(hoc_vien="Bé An", ma_sp="EN-X")
    assert p.con_quyen()[0] is True
    kho.ghi_quyen("Bé An", [])                      # CSKH thu hồi giữa buổi
    assert p.con_quyen()[0] is False


# ---------------------------------------------------------------- cảnh báo

def test_tre_qua_nguong_thi_sinh_al_b09():
    p = phien(hoc_vien="Bé An", ma_sp="EN-X")
    p.soi_canh_bao(GT["nut"][0], "dung", 9999)
    assert any(c["ma"] == "al_b09" for c in kho.ds_canh_bao())


def test_tre_duoi_nguong_thi_khong_sinh_gi():
    p = phien(hoc_vien="Bé An", ma_sp="EN-X")
    p.soi_canh_bao(GT["nut"][0], "dung", 100)
    assert not kho.ds_canh_bao()


def test_sai_lien_tiep_qua_nguong_thi_sinh_al_b06():
    p = phien(hoc_vien="Bé An", ma_sp="EN-X")
    p.lan_sai = kho.NGUONG_MAC_DINH["al_b06_sai_lien_tiep"]
    p.soi_canh_bao(GT["nut"][0], "sai", 100)
    assert any(c["ma"] == "al_b06" for c in kho.ds_canh_bao())


def test_lech_chu_de_chi_bao_MOT_lan_moi_buoi():
    """Báo mỗi lượt là làm ngập hàng đợi, đúng rủi ro FRD nêu ở mục 9.4."""
    p = phien(hoc_vien="Bé An", ma_sp="EN-X")
    p.lich_su = [{"nhan": "lac_de", "nguoi": "x"}] * 4
    p.soi_canh_bao(GT["nut"][0], "lac_de", 100)
    p.soi_canh_bao(GT["nut"][0], "lac_de", 100)
    assert sum(1 for c in kho.ds_canh_bao() if c["ma"] == "al_b01") == 1


# ---------------------------------------------------------------- chạy đua / hedge

def test_jev_nhanh_thi_khong_ban_duong_hai(monkeypatch):
    """Jev trung vị 420 ms nên đường hai gần như không bao giờ chạy — đừng tốn gấp đôi lệnh."""
    goi_llm = []
    async def llm_dem(*a, **kw):
        goi_llm.append(1)
        return "khac"
    monkeypatch.setattr(models, "llm", llm_dem)
    NHAN_GIA[0] = "doi_cau"
    nhan, cach, _ = chay(phien().phan_loai("Đổi câu khác đi"))
    assert nhan == "doi_cau" and "jev" in cach
    assert not goi_llm, "Jev về kịp thì không được gọi LLM"


def test_jev_treo_thi_duong_hai_cuu_duoc(monkeypatch):
    async def jev_treo(*a, **kw):
        await asyncio.sleep(30)
    monkeypatch.setattr(models, "jev_chon", jev_treo)
    monkeypatch.setattr(engine, "HEDGE_MS", 50)          # rút ngắn để test chạy nhanh
    async def llm_nhanh(model, prompt, json_out=False, max_tokens=400):
        return "nghe_lai"
    monkeypatch.setattr(models, "llm", llm_nhanh)
    nhan, cach, _ = chay(phien().phan_loai("Nói lại giùm tôi"))
    assert nhan == "nghe_lai" and "llm" in cach


def test_moi_duong_hong_thi_dung_du_phong_an_toan(monkeypatch):
    """FR-BOT-062: mọi model lỗi thì dùng phản hồi dự phòng an toàn, đừng để lượt bay mất.

    `lac_de` là nhãn an toàn nhất: audio đã sinh sẵn, bot chỉ kéo về bài — không mắng ai
    vì nói sai, cũng không khen oan.
    """
    async def hong(*a, **kw):
        raise RuntimeError("sập")
    monkeypatch.setattr(models, "jev_chon", hong)
    monkeypatch.setattr(models, "llm", hong)
    monkeypatch.setattr(engine, "HEDGE_MS", 50)
    nhan, cach, _ = chay(phien(hoc_vien="Bé An", ma_sp="EN-X").phan_loai("Cho hỏi một câu"))
    assert nhan == "lac_de" and cach == "du_phong_an_toan"
    assert any(c["ma"] == "al_b09" for c in kho.ds_canh_bao()), "phải bắn cảnh báo hiệu năng"
