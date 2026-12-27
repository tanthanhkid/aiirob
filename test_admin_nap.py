"""Nạp giáo trình luyện nói vào kho tạm, không sửa bản xuất bản."""
import json

import pytest
from starlette.testclient import TestClient

import admin_nap
import kho
from test_chatgpt import ung_dung  # noqa: F401


@pytest.fixture
def b1(ung_dung):
    kho.seed_nhom()
    p = kho.HERE / "tests" / "fixtures" / "EN-B1-GT20-cum1.json"
    return json.loads(p.read_text(encoding="utf-8"))


def test_nap_b1_tu_admin(ung_dung, b1):
    ma = b1["ma"]
    b1.update(ban=99, trang_thai=kho.XUAT_BAN, so_nut=1, gui_duyet={"id": "gia"})
    with TestClient(ung_dung, base_url="https://testserver") as tc:
        tc.post("/admin/dang-nhap", data={"mk": "mat-khau-admin"})
        assert 'id="moNapNoi"' in tc.get("/admin").text
        with tc.websocket_connect("wss://testserver/ws-admin") as ws:
            def gui(luu, lan):
                ws.send_json({"type": "nap_noi_luu" if luu else "nap_noi_xem",
                              "lan": lan, "json": json.dumps(b1, ensure_ascii=False)})
                m = ws.receive_json()
                assert m["type"] == "nap_noi" and m["lan"] == lan, m
                return m

            m = gui(False, 1)
            assert m["tom"] == {"ma": ma, "ten": b1["ten"], "nhom": "EN",
                                "buoi": 5, "cau": 20, "luyen": 67, "kiem": 20}
            assert not m["daLuu"] and kho.doc_sp(ma) is None
            assert gui(True, 2)["daLuu"]
            sp = kho.doc_sp(ma)
            assert sp["trang_thai"] == kho.NHAP and sp["so_nut"] == 20
            assert not sp.get("ban") and not sp.get("gui_duyet")
            for k in ("giaotrinh", "master_prompt", "khoi", "xung_ho"):
                assert sp[k] == b1[k]
            assert "đã tồn tại" in gui(True, 3)["loi"]
            assert kho.doc_sp(ma) == sp
            assert kho.doc_ban(ma, 1) is None
            ws.send_json({"type": "xuat_ban", "ma": ma})
            assert ws.receive_json()["sp"]["ban"] == 1
            assert kho.doc_ban(ma, 1)["giaotrinh"] == b1["giaotrinh"]


def test_trung_ma_khong_doi_ban(ung_dung, b1):
    ma = "EN-T"
    cu = kho.doc_sp(ma)
    ban = kho.doc_ban(ma, 2)
    raw = json.dumps({**b1, "ma": ma})
    for luu in (False, True):
        assert "đã tồn tại" in admin_nap.nap(raw, luu)["loi"]
    assert kho.doc_sp(ma) == cu and kho.doc_ban(ma, 2) == ban


def test_kiem_lai_khi_luu(b1):
    assert "tom" in admin_nap.nap(json.dumps(b1))
    b1["giaotrinh"]["nut"][0]["bot"] = "Thiếu câu mẫu"
    assert "muc_tieu" in admin_nap.nap(json.dumps(b1), True)["loi"]
    assert kho.doc_sp(b1["ma"]) is None


def test_khong_ghi_khi_luat_sai(b1):
    b1["giaotrinh"]["luat"] = "sai"
    assert "luật" in admin_nap.nap(json.dumps(b1), True)["loi"]
    assert kho.doc_sp(b1["ma"]) is None


def test_tranh_ghi_de_giua_hai_phien(b1, monkeypatch):
    raw = json.dumps(b1)
    assert "tom" in admin_nap.nap(raw)
    monkeypatch.setattr(admin_nap.luu_tru, "ghi_neu_chua", lambda *a: False)
    assert "đã tồn tại" in admin_nap.nap(raw, True)["loi"]
    assert kho.doc_sp(b1["ma"]) is None


@pytest.mark.parametrize("raw", ["", "{", "[]", '{"ma":"A","ma":"B"}', "x" * 1048577])
def test_loi_tep(raw):
    assert admin_nap.nap(raw, True)["loi"]


@pytest.mark.parametrize("doi", [{"ma": "../a"}, {"ten": " "}, {"kieu": "kien_thuc"},
                                 {"nhom": "KHONG_CO"}, {"xung_ho": 42}, {"tuoi_tu": 99, "tuoi_den": 13},
                                 {"giaotrinh": {"nut": []}}, {"khoi": [1]}])
def test_loi_san_pham(b1, doi):
    assert admin_nap.nap(json.dumps({**b1, **doi}), True)["loi"]
    assert kho.doc_sp(b1["ma"]) is None
