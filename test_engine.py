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


# ---------------------------------------------------------------- #63: thang hỗ trợ khi bé kẹt

@pytest.mark.parametrize("noi", [
    "I don't know", "I dont know", "i do not know", "Con không biết", "không biết", "Khó quá", "kho qua",
    "dạ", "Dạ.", "um", "con quên rồi", "no idea", "Con không nói được ạ",
])
def test_can_giup_nhan_ra_kieu_khong_biet(noi):
    assert engine.la_can_giup(noi), noi


@pytest.mark.parametrize("noi", [
    "A table for two", "Where is the station", "Đổi câu khác đi", "window nghĩa là gì",
    "con không biết câu này nghĩa là gì", "hôm nay trời đẹp quá", "dạ con muốn nghe lại câu mẫu nhé ạ",
])
def test_can_giup_khong_bat_nham_cau_hoi_hay_cau_dai(noi):
    assert not engine.la_can_giup(noi), noi


def test_khong_biet_la_lac_de_bang_luat_tat_dinh_khong_ton_lenh(monkeypatch):
    goi = []
    async def hong(*a, **kw):
        goi.append(1)
        raise AssertionError("«không biết» không được tốn LLM")
    monkeypatch.setattr(models, "jev_chon", hong)
    monkeypatch.setattr(models, "llm", hong)
    nhan, cach, ms = chay(phien().phan_loai("I dont know"))
    assert (nhan, ms) == ("lac_de", 0.0) and "can_giup" in cach and not goi


def test_hai_duong_cham_cung_noi_khong_biet_la_lac_de_khong_phai_doi_cau():
    """Jev (TIEU_CHI) và flash-lite (prompt) phải cùng luật — chỉ lộ ra khi đường lui được dùng."""
    p = engine.prompt_phan_loai(GT["nut"][0], "x")
    dong = {l.split("-")[0].strip(): l for l in p.splitlines() if " - " in l}
    assert "không biết" in dong["lac_de"] and "không biết" in engine.TIEU_CHI["lac_de"]
    assert "không biết" not in dong["doi_cau"] and "không biết" not in engine.TIEU_CHI["doi_cau"]
    assert "CHỦ ĐỘNG" in dong["doi_cau"] and "CHỦ ĐỘNG" in engine.TIEU_CHI["doi_cau"]


def test_chia_cum_ghep_lai_ra_dung_cau_mau():
    for mt in ("Can I see the menu, please?", "A table for two, please.", "Thank you.", "Hello", "I'd like a window seat, please."):
        assert " ".join(engine.chia_cum(mt)) == mt
        assert all(len(c.split()) >= 2 for c in engine.chia_cum(mt)) or len(mt.split()) <= 2


def test_hai_bac_doc_cham_khac_nhau_va_deu_chua_cau_mau():
    mt = GT["nut"][0]["muc_tieu"]
    assert engine.cau_cham(mt) != engine.cau_cham2(mt)
    assert mt in engine.cau_cham(mt) and mt in engine.cau_cham2(mt)
    assert "… " in engine.cau_cham(mt), "phải tách cụm"


def _lac_de_n_lan(n, noi="Hôm nay trời đẹp quá"):
    """n lượt lac_de liền ở nút đầu → (phiên, danh sách bot)."""
    async def m():
        p = phien()
        await p.bat_dau()
        NHAN_GIA[0] = "lac_de"
        bots = [(await p.luot(noi))[2] for _ in range(n)]
        return p, bots
    return kich_ban(m)


def test_lac_de_lap_di_lap_lai_thi_moi_bac_mot_loi_khac_roi_tu_qua():
    """#63: trước đây lượt thứ 12 vẫn là NGUYÊN CÂU của lượt thứ nhất."""
    p, bots = _lac_de_n_lan(4)
    mt = GT["nut"][0]["muc_tieu"]
    assert [b["nhanh"] for b in bots] == ["lac_de", "ho_tro", "ho_tro", "tu_qua"]
    assert bots[1]["text"] == engine.cau_cham(mt) and bots[2]["text"] == engine.cau_cham2(mt)
    assert len({b["text"] for b in bots}) == 4, "không được có hai lượt liền nói y nguyên nhau"
    assert engine.QUA_CAU in bots[3]["text"] and GT["nut"][1]["bot"] in bots[3]["text"]
    assert p.i == 1 and p.ket == 0, "tự qua nút kế và đếm lại từ đầu"


def test_khong_biet_di_thang_bac_doc_cham():
    p, bots = _lac_de_n_lan(1, noi="I don't know")
    assert bots[0]["nhanh"] == "ho_tro" and bots[0]["text"] == engine.cau_cham(GT["nut"][0]["muc_tieu"])


def test_khong_biet_lap_lai_cung_tu_qua_o_luot_thu_tu():
    p, bots = _lac_de_n_lan(4, noi="con không biết")
    assert [b["nhanh"] for b in bots] == ["ho_tro", "ho_tro", "ho_tro", "tu_qua"]
    assert p.nut()["id"] == "n02"


def test_sai_lien_tiep_cung_di_het_thang_roi_tu_qua_khong_on_bu_nguoc_lai():
    async def m():
        p = phien()
        await p.bat_dau()
        NHAN_GIA[0] = "sai"
        bots = [(await p.luot("table two"))[2] for _ in range(4)]
        return p, bots
    p, bots = kich_ban(m)
    assert [b["nhanh"] for b in bots] == ["sai", "sai", "ho_tro", "tu_qua"]
    assert bots[1]["text"].startswith("Chưa đúng lắm"), "bậc 2 của sai vẫn là sai2"
    assert p.nut()["id"] == "n02", "vừa nói «học câu khác rồi quay lại sau» thì không được ôn bù ngược về ngay"


def test_im_lang_nhac_cung_tinh_vao_thang():
    async def m():
        p = phien()
        await p.bat_dau()
        await p.nhac()
        NHAN_GIA[0] = "lac_de"
        bots = [(await p.luot("Hôm nay trời đẹp quá"))[2] for _ in range(3)]
        return p, bots
    p, bots = kich_ban(m)
    assert [b["nhanh"] for b in bots] == ["ho_tro", "ho_tro", "tu_qua"], "nhắc + 3 lượt = 4 lượt chưa đúng"


def test_dung_giua_chung_thi_dem_lai_tu_dau():
    async def m():
        p = phien()
        await p.bat_dau()
        NHAN_GIA[0] = "lac_de"
        await p.luot("trời đẹp quá")
        await p.luot("trời đẹp quá")
        assert p.ket == 2
        NHAN_GIA[0] = "dung"
        await p.luot("A table for two, please.")
        return p
    assert kich_ban(m).ket == 0


def test_khac_va_nghe_lai_khong_tinh_la_ket():
    """Bé HỎI hay xin nghe lại là đang tham gia, không phải kẹt."""
    async def m():
        p = phien()
        await p.bat_dau()
        NHAN_GIA[0] = "nghe_lai"
        for _ in range(5):
            await p.luot("Nói lại đi")
        return p
    p = kich_ban(m)
    assert p.ket == 0 and p.i == 0


def test_tu_qua_danh_dau_nut_can_on_va_canh_bao():
    async def m():
        p = phien(hoc_vien="Bé An", ma_sp="EN-X")
        await p.bat_dau()
        NHAN_GIA[0] = "lac_de"
        for _ in range(4):
            await p.luot("trời đẹp quá")
        return p
    p = kich_ban(m)
    d = kho.doc_td("Bé An", "EN-X")
    assert any(x["nut"] == "n01" for x in d["on_tap"]), "nút bị bỏ qua phải vào hàng ôn Leitner"
    assert d["nang_luc"]["n01"] == "dang_luyen"
    assert d["luot"][-1].get("tu_qua") is True and d["nut_i"] == 1
    assert any(c["ma"] == "al_b06" for c in kho.ds_canh_bao())


def test_thang_ho_tro_van_la_audio_sinh_san_khong_llm_tren_duong_nong(monkeypatch):
    p0 = []
    async def llm_dem(model, prompt, json_out=False, max_tokens=400):
        if "Trả JSON đúng 3 khoá" in prompt:
            return json.dumps({"dung": "Giỏi quá!", "sai": "Chưa đúng, thử lại nhé.", "lac_de": "Mình quay lại bài nhé."})
        p0.append(prompt)             # mọi lệnh LLM KHÁC sinh nhánh = nằm trên đường nóng
        return "khac"
    monkeypatch.setattr(models, "llm", llm_dem)
    NHAN_GIA[0] = "lac_de"

    async def m():
        p = phien()
        await p.bat_dau()
        return [(await p.luot("I don't know"))[1] for _ in range(4)]
    dos = kich_ban(m)
    assert all(d["trung"] is True for d in dos)
    assert not p0, "«không biết» không được bắn LLM đoán trước (du_phong) hay phân loại"


def test_tu_qua_o_nut_cuoi_thi_ket_thuc_bai():
    async def m():
        p = phien(bat_dau_tu=1)
        await p.bat_dau()
        NHAN_GIA[0] = "lac_de"
        r = None
        for _ in range(4):
            r = await p.luot("trời đẹp quá")
        return r
    r = kich_ban(m)
    assert r[4] is True and GT["ket"] in r[2]["text"]


# ---------------------------------------------------------------- #103: lịch sử buổi qua tiep / noi_lai

GT8 = {"ten": "Bài tám nút", "ket": "Hết bài.",
       "nut": [{"id": f"n0{k}", "tinh_huong": "x", "bot": f"Hãy nói: Câu số {k}.",
                "muc_tieu": f"Câu số {k}.", "chap_nhan": [], "loi_thuong_gap": []}
               for k in range(1, 9)]}


def _p8(hv="an", ma="EN-8", ban=1, tiep=False, on_tap=False):
    """Làm như server: buổi mới thì `mo_buoi`, tiep/noi_lai thì nạp lại lịch sử buổi."""
    kho.ghim_ban(hv, ma, ban)
    if not tiep and not on_tap:
        kho.mo_buoi(hv, ma)
    tu = kho.doc_td(hv, ma).get("nut_i", 0) if tiep else 0
    return engine.Phien(GT8, bat_dau_tu=tu, hoc_vien=hv, ma_sp=ma, ban=ban,
                        on_tap=on_tap, nap_lai=tiep)


async def _hoc(p, tu, den):
    NHAN_GIA[0] = "dung"
    for k in range(tu, den + 1):
        await p.luot(f"Câu số {k}.")


def _bat_prompt_cham(monkeypatch):
    got = []

    async def llm(model, prompt, json_out=False, max_tokens=400):
        if "Trả JSON đúng 3 khoá" in prompt:
            return json.dumps({"dung": "Giỏi quá!", "sai": "Chưa đúng.", "lac_de": "Quay lại."})
        if "giáo viên chấm" in prompt:
            got.append(prompt)
            return json.dumps({"tieu_chi": {}, "nhan_xet": "", "can_luyen_them": []})
        return "khac"
    monkeypatch.setattr(models, "llm", llm)
    return got


@pytest.mark.parametrize("noi_lai", [False, True])
def test_tiep_nap_lai_luot_cua_buoi_va_cham_du_tam_luot(monkeypatch, noi_lai):
    got = _bat_prompt_cham(monkeypatch)

    async def m():
        p1 = _p8()
        await p1.bat_dau()
        await _hoc(p1, 1, 3)
        p2 = _p8(tiep=True)                    # noi_lai gửi tiep=True nên cùng đường với tiep
        assert [l["nut"] for l in p2.lich_su] == ["n01", "n02", "n03"]
        assert p2.lich_su[0]["nguoi"] == "Câu số 1." and p2.lich_su[0]["ban"] == 1
        await p2.bat_dau()
        await _hoc(p2, 4, 8)
        return await p2.cham_buoi()
    kich_ban(m)
    assert len(got) == 1
    for k in range(1, 9):
        assert f"nút n0{k} → dung: «Câu số {k}.»" in got[0]
    assert "\n8. nút n08" in got[0]


def test_buoi_moi_khong_keo_luot_cu(monkeypatch):
    got = _bat_prompt_cham(monkeypatch)

    async def m():
        p1 = _p8()
        await p1.bat_dau()
        await _hoc(p1, 1, 8)
        p2 = _p8()                              # không tiep: buổi mới sau khi đã học xong
        assert p2.lich_su == []
        await p2.bat_dau()
        await _hoc(p2, 1, 2)
        return await p2.cham_buoi()
    kich_ban(m)
    assert "\n2. nút n02" in got[0] and "\n3. " not in got[0]


def test_tien_do_cu_khong_co_moc_buoi_thi_khong_nap_gi():
    async def m():
        p1 = _p8()
        await p1.bat_dau()
        await _hoc(p1, 1, 2)
        d = kho.doc_td("an", "EN-8")
        d.pop("buoi_tu"); d.pop("buoi_luc")
        kho._ghi_json(kho._p_td("an", "EN-8"), d)
        return _p8(tiep=True).lich_su
    assert kich_ban(m) == []


def test_buoi_on_tap_khong_nap_va_khong_bi_dem_vao_buoi_chinh():
    async def m():
        p1 = _p8()
        await p1.bat_dau()
        await _hoc(p1, 1, 2)
        po = _p8(tiep=True, on_tap=True)       # ôn: không nạp, không mở buổi
        assert po.lich_su == []
        po.ghi_tien_do(luot={"luc": kho.bay_gio(), "nut": "n01", "nguoi": "x", "nhan": "dung",
                             "ban": 1, "on_tap": True})
        return _p8(tiep=True).lich_su
    assert [l["nut"] for l in kich_ban(m)] == ["n01", "n02"]    # lượt ôn không lọt vào buổi chính


def test_server_mo_buoi_khi_khong_tiep_va_nap_lai_khi_tiep():
    nguon = open("server.py", encoding="utf-8").read()
    assert "if not tiep:\n                kho.mo_buoi(" in nguon and "nap_lai=bool(tiep)" in nguon


# ---------------------------------------------------------------- khuôn buổi 8 giai đoạn (docs/khuon-buoi.md, nhóm B)

import khuon_buoi  # noqa: E402


def _pb(nut_i=0, hv="an", ma="EN-8", ban=1, tiep=False, **kw):
    """Làm như server: dựng buổi, lưu `buoi_dang`, Phien nhận `gt_buoi` (tiep → dùng lại bản đã lưu)."""
    kho.ghim_ban(hv, ma, ban)
    luu = kho.doc_buoi(hv, ma, ban) if tiep else None
    if luu:
        gt, tu, da_qua = luu["gt"], luu["i"], luu["da_qua"]
    else:
        kho.mo_buoi(hv, ma)
        gt, tu, da_qua = khuon_buoi.dung_buoi(GT8, nut_i, kho.den_han_on(hv, ma)), 0, []
        kho.ghi_buoi(hv, ma, {"gt": gt, "i": 0, "ban": ban, "da_qua": []})
    return engine.Phien(gt, bat_dau_tu=tu, hoc_vien=hv, ma_sp=ma, ban=ban, nap_lai=tiep, da_qua=da_qua, **kw)


async def _noi_dung(p, n):
    """Nói ĐÚNG câu mục tiêu của nút hiện tại, n lần → tin bot / kết thúc của lượt cuối."""
    NHAN_GIA[0] = "dung"
    cuoi = None
    for _ in range(n):
        cuoi = await p.luot(p.nut()["muc_tieu"])
    return cuoi


def test_buoi_1_tin_bot_co_giai_doan_ten_va_buoi():
    async def m():
        p = _pb()
        bot0 = (await p.bat_dau())[0]
        _, _, bot1, _, _, _ = await _noi_dung(p, 1)           # xong S1 → S4
        return bot0, bot1, p
    bot0, bot1, p = kich_ban(m)
    assert (bot0["giai_doan"], bot0["ten_giai_doan"], bot0["buoi"]) == ("S1", khuon_buoi.TEN_GD["S1"], {"so": 1, "tong": 2})
    # giai_doan/buoi là của nút bot đang MỜI nói (nút kế sau khi con trỏ nhích), cùng chỗ với `muc_tieu`
    assert (bot1["giai_doan"], bot1["ten_giai_doan"], bot1["buoi"]) == ("S4", khuon_buoi.TEN_GD["S4"], {"so": 1, "tong": 2})
    assert bot1["muc_tieu"] == p.nut()["muc_tieu"] and p.nut()["id"] == "tu-moi"


def test_giao_trinh_phang_tin_bot_khong_co_truong_giai_doan():
    async def m():
        p = phien()
        bot0 = (await p.bat_dau())[0]
        NHAN_GIA[0] = "dung"
        return bot0, (await p.luot("A table for two, please."))[2]
    for bot in kich_ban(m):
        assert not {"giai_doan", "ten_giai_doan", "buoi"} & set(bot)


def test_khuon_buoi_ghi_luot_va_leitner_theo_id_goc_khong_ghi_nut_tong_hop():
    async def m():
        p = _pb(4)                                              # buổi 2: có S2 gợi nhớ n04~goi_nho
        await p.bat_dau()
        await _noi_dung(p, len(p.nut_ds))
    kich_ban(m)
    td = kho.doc_td("an", "EN-8")
    ids = [l["nut"] for l in td["luot"]]
    assert ids[0] == "chao" and ids[-1] == "tong-ket", "lượt của nút tổng hợp vẫn ghi lại, id riêng"
    assert "n04" in ids and not any("~" in i for i in ids), "bản sao ôn ghi về id gốc"
    leitner = {x["nut"] for x in td["on_tap"]}
    assert leitner == {"n04", "n05", "n06", "n07", "n08"} & leitner and "n04" in leitner
    assert not leitner & {"chao", "tu-moi", "tong-ket"} and not any("~" in i for i in leitner)
    assert set(td["nang_luc"]) == leitner


def test_khuon_buoi_tien_do_theo_vi_tri_goc_va_xong_chi_khi_het_buoi_va_het_khoa():
    async def m():
        p = _pb()                                               # buổi 1/2: chưa hết khoá
        await p.bat_dau()
        thu = []
        while p.i < len(p.nut_ds):
            await _noi_dung(p, 1)
            d = kho.doc_td("an", "EN-8")
            thu.append((p.nut_ds[p.i - 1]["id"] if p.i else "", d["nut_i"], d["xong"], bool(d.get("buoi_dang"))))
        return thu
    thu = kich_ban(m)
    nut_i = dict(((t[0], t[1]) for t in thu))
    assert nut_i["tu-moi"] == 0 and nut_i["n01"] == 1 and nut_i["n03"] == 3
    assert nut_i["n04"] == 4, "qua hết câu mới của buổi → buoi.den"
    assert nut_i["tong-ket"] == 4 and all(not t[2] for t in thu), "hết buổi 1 chưa hết khoá: xong=False"
    assert thu[-1][3] is False and all(t[3] for t in thu[:-1]), "hết buổi thì bỏ buoi_dang"

    async def m2():                                              # buổi cuối (2/2): nối tiếp từ nut_i = 4
        p = _pb(kho.doc_td("an", "EN-8")["nut_i"])
        await p.bat_dau()
        kq = await _noi_dung(p, len(p.nut_ds))
        return p, kq
    p, kq = kich_ban(m2)
    d = kho.doc_td("an", "EN-8")
    assert p.buoi["so"] == 2 and p.buoi["het_khoa"] and kq[4] is True
    assert d["xong"] is True and d["nut_i"] == 8 and "buoi_dang" not in d


def test_khuon_buoi_het_buoi_dung_loi_ket_cua_buoi():
    async def m():
        p = _pb()
        await p.bat_dau()
        await _noi_dung(p, len(p.nut_ds) - 1)
        return p, await p.luot(p.nut()["muc_tieu"])
    p, kq = kich_ban(m)
    assert kq[4] is True and kq[2]["text"].endswith("Xong buổi 1/2! Buổi sau mình học tiếp nhé.")
    assert kq[2]["muc_tieu"] == "" and "giai_doan" not in kq[2]


def test_khuon_buoi_nut_ket_buoi_cuoi_dung_ket_goc():
    async def m():
        p = _pb(4)
        await p.bat_dau()
        await _noi_dung(p, len(p.nut_ds) - 1)
        return await p.luot(p.nut()["muc_tieu"])
    assert kich_ban(m)[2]["text"].endswith(GT8["ket"])


def test_noi_lai_giua_buoi_tiep_dung_nut_va_giu_da_qua():
    async def m():
        p1 = _pb()
        await p1.bat_dau()
        await _noi_dung(p1, 5)                                  # chao, tu-moi, n01, n02, n03 → đang ở n04
        d = kho.doc_td("an", "EN-8")
        p2 = _pb(tiep=True)
        return d, p1, p2
    d, p1, p2 = kich_ban(m)
    assert d["buoi_dang"]["i"] == 5 and d["buoi_dang"]["da_qua"] == [0, 1, 2]
    assert p2.i == p1.i == 5 and p2.nut()["id"] == "n04"
    assert p2.dp.gd_hien_tai() == "S5" and p2.dp.da_luot == 5
    assert p2.da_qua_goc == {0, 1, 2}
    assert [l["nut"] for l in p2.lich_su] == ["chao", "tu-moi", "n01", "n02", "n03"], "lịch sử buổi nạp lại"


def test_noi_lai_roi_hoc_tiep_toi_het_buoi_tien_do_dung():
    async def m():
        p1 = _pb()
        await p1.bat_dau()
        await _noi_dung(p1, 4)
        p2 = _pb(tiep=True)
        await p2.bat_dau()
        kq = None
        while p2.i < len(p2.nut_ds):
            kq = await _noi_dung(p2, 1)
        return kq
    assert kich_ban(m)[4] is True
    d = kho.doc_td("an", "EN-8")
    assert d["nut_i"] == 4 and d["xong"] is False and "buoi_dang" not in d
    assert len([l for l in d["luot"] if l["nut"] == "n01"]) == 2, "n01 (S5) và n01~kiem (S7) đều ghi về id gốc"
    assert not any("~" in l["nut"] for l in d["luot"])


def test_nhay_toi_o_cac_giai_doan_khac_nhau():
    b = khuon_buoi.dung_buoi(GT8, 4, ["n01"])
    import giai_doan
    dp = giai_doan.DieuPhoi(b["nut"])
    for i in range(len(b["nut"])):
        dp2 = giai_doan.DieuPhoi(b["nut"])
        assert dp2.nhay_toi(i) and dp2.nut_hien_tai() == i
        # từ đó đi tiếp phải ra ĐÚNG phần còn lại, y như đi từ đầu
        con, k = [], dp2.nut_hien_tai()
        while k is not None:
            con.append(k)
            k = dp2.xong_nut()
        assert con == list(range(i, len(b["nut"])))
        assert dp2.da_luot == len(b["nut"]) and dp2.hop_le()[0]
    assert not dp.nhay_toi(99) and not dp.nhay_toi(-1)
    assert dp.nut_hien_tai() == 0


def test_khong_con_bo_qua_s3_theo_den_han_khoa_soan_san_co_nut_s3_chay_that():
    gt = {"ten": "B1", "ket": "Hết.", "nut": [
        {"id": f"b{k}", "giai_doan": g, "tinh_huong": "x", "bot": f"Hãy nói: Câu {k}.", "muc_tieu": f"Câu {k}.",
         "chap_nhan": [], "loi_thuong_gap": []} for k, g in enumerate(["S1", "S3", "S5", "S7", "S8"])]}

    async def m():
        p = engine.Phien(gt, hoc_vien="an", ma_sp="EN-B1")       # học viên chưa có câu nào đến hạn ôn
        NHAN_GIA[0] = "dung"
        thu = [p.nut()["id"]]
        for _ in range(4):
            await p.luot(p.nut()["muc_tieu"])
            thu.append(p.nut_ds[p.i]["id"] if p.i < len(p.nut_ds) else None)
        return thu
    assert kich_ban(m) == ["b0", "b1", "b2", "b3", "b4"], "S3 không bị bỏ nữa"


def test_gt_co_giai_doan_khong_co_buoi_van_ghi_tien_do_nhu_cu():
    """Test cũ dựng Phien(gt) trực tiếp: gt không có `buoi` → ghi `nut_i = i`, `xong` như trước."""
    async def m():
        p = engine.Phien({**GT, "nut": [{**n, "giai_doan": g} for n, g in zip(GT["nut"], ["S5", "S7"])]},
                         hoc_vien="an", ma_sp="EN-X")
        await p.bat_dau()
        NHAN_GIA[0] = "dung"
        await p.luot("A table for two, please.")
        return kho.doc_td("an", "EN-X")
    d = kich_ban(m)
    assert d["nut_i"] == 1 and d["xong"] is False and "buoi_dang" not in d
