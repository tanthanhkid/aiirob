"""Test ngữ liệu buổi học và hâm nóng cache (#24). KHÔNG gọi mạng."""
import asyncio

import pytest

import engine
import models
import soan


def nut(ngu_lieu=None):
    d = {"id": "n01", "tinh_huong": "Nhà hàng", "bot": "Hãy nói: Three coffees, please.",
         "muc_tieu": "Three coffees, please.", "chap_nhan": [], "loi_thuong_gap": ["âm th"]}
    if ngu_lieu is not None:
        d["ngu_lieu"] = ngu_lieu
    return d


def gt(nuts):
    return {"ten": "Bài", "ket": "Hết bài rồi.", "nut": nuts}


# ---------------------------------------------------------------- schema

def test_ngu_lieu_khong_bat_buoc():
    assert soan.kiem(gt([nut()])) == []


def test_ngu_lieu_sai_kieu_bi_chan():
    assert any("ngu_lieu" in e for e in soan.kiem(gt([nut("ba từ")])))
    assert any("noi_dung" in e for e in soan.kiem(gt([nut([{"nghia": "ba"}])])))


def test_ngu_lieu_dung_kieu_thi_qua():
    assert soan.kiem(gt([nut([{"noi_dung": "three", "nghia": "ba", "phien_am": "/θriː/"}])])) == []


def test_ngu_lieu_khong_lot_vao_muc_tieu():
    """Ngữ liệu mẫu của schema có dạng 'My name is ...' — dấu lửng ở `muc_tieu` vẫn bị chặn."""
    n = nut([{"noi_dung": "My name is ...", "nghia": "Tôi tên là"}])
    n["muc_tieu"] = "My name is ..."
    n["bot"] = "Hãy nói: My name is ..."
    assert any("dấu lửng" in e for e in soan.kiem(gt([n])))


# ---------------------------------------------------------------- vào prompt

def test_ngu_lieu_vao_prompt_sinh_nhanh():
    p = engine.prompt_sinh(nut([{"noi_dung": "three", "nghia": "ba", "phien_am": "/θriː/"}]))
    assert "/θriː/" in p and "three" in p


def test_khong_co_ngu_lieu_thi_prompt_khong_doi():
    assert engine.dong_ngu_lieu(nut()) == ""
    assert "Từ vựng của nút này" not in engine.prompt_sinh(nut())


def test_ngu_lieu_rong_hoac_rac_bi_bo_qua():
    assert engine.dong_ngu_lieu(nut([{"noi_dung": "  "}, "rác"])) == ""


# ---------------------------------------------------------------- hâm nóng

def test_ham_nong_tong_hop_moi_loi_mo_va_loi_ket(tmp_path, monkeypatch):
    monkeypatch.setattr(engine, "CACHE", tmp_path / "cache")
    monkeypatch.setattr(engine, "LOG_DIR", tmp_path / "log")
    (tmp_path / "cache").mkdir(); (tmp_path / "log").mkdir()
    goi = []

    async def tts_gia(text):
        goi.append(text)
        return b"MP3"

    monkeypatch.setattr(models, "tts", tts_gia)
    g = gt([nut(), {**nut(), "id": "n02", "bot": "Hãy nói: Two teas, please."}])
    kq = asyncio.run(engine.ham_nong(g, engine.Log()))
    # lời mở + lời kết + 3 lời cố định (doi_cau, qua_cau, on_bu) + 2 bậc đọc chậm mỗi nút (#63)
    cho_doi = {g["nut"][0]["bot"], g["nut"][1]["bot"], g["ket"], engine.DOI_CAU, engine.QUA_CAU, engine.ON_BU,
               *(f(n["muc_tieu"]) for n in g["nut"] for f in (engine.cau_cham, engine.cau_cham2))}
    assert kq == {"tong": len(cho_doi), "da_co": 0, "moi": len(cho_doi), "ms": kq["ms"]}
    assert set(goi) == cho_doi

    # Lần hai: cache đã ấm, không gọi TTS thêm câu nào.
    goi.clear()
    kq2 = asyncio.run(engine.ham_nong(g, engine.Log()))
    assert kq2["da_co"] == len(cho_doi) and kq2["moi"] == 0 and goi == []


def test_ham_nong_khong_dung_den_ba_nhanh_dap(tmp_path, monkeypatch):
    """Ba nhánh do LLM sinh mỗi lần một khác — tổng hợp trước là đốt tiền vào chỗ không trúng."""
    monkeypatch.setattr(engine, "CACHE", tmp_path / "cache")
    monkeypatch.setattr(engine, "LOG_DIR", tmp_path / "log")
    (tmp_path / "cache").mkdir(); (tmp_path / "log").mkdir()
    goi = []

    async def tts_gia(text):
        goi.append(text)
        return b"MP3"

    monkeypatch.setattr(models, "tts", tts_gia)
    g = gt([nut()])
    asyncio.run(engine.ham_nong(g, engine.Log()))
    # Chỉ chữ BIẾT TRƯỚC: lời mở, lời kết, lời cố định, hai bậc đọc chậm. Không có nhánh dung/sai/lac_de do LLM sinh.
    assert set(goi) == {g["nut"][0]["bot"], g["ket"], engine.DOI_CAU, engine.QUA_CAU, engine.ON_BU,
                        engine.cau_cham(g["nut"][0]["muc_tieu"]), engine.cau_cham2(g["nut"][0]["muc_tieu"])}
