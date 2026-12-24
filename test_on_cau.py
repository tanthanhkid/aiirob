"""#329 Ôn lại câu con nói sai từ Báo cáo học tập (`on_cau.py`): đúng những câu đó, không đụng buổi đang học, không điểm, không tính buổi mới."""
import kho
from test_api_m import _dk, _h, _tc
from test_chatgpt import ung_dung  # noqa: F401  (fixture)
from test_hoc_app import _het_buoi


class _Nha:
    def __init__(self, c, *ma):
        self.c = c
        self.tok = _dk(c)["token"]
        self.id = c.post("/api/m/con", json={"ten": "Na"}, headers=_h(self.tok)).json()["moi"][0]["id"]
        for m in ma:
            assert c.post(f"/api/m/con/{self.id}/khoa", json={"ma": m}, headers=_h(self.tok)).status_code == 200

    def goi(self, duong, body=None):
        u = f"/api/m/con/{self.id}/{duong}"
        return self.c.get(u, headers=_h(self.tok)) if body is None else self.c.post(u, json=body, headers=_h(self.tok))

    def on(self):
        return self.goi("bao-cao").json()["tuan"]["cauOn"]

    def tuan(self):
        return self.goi("bao-cao").json()["tuan"]

    def tra(self, b, chu=None, **k):
        return self.goi("on-cau/tra-loi", {"ma": b["ma"], "id": b["id"], "traLoi": chu or b["mauCau"], **k})


def _khoa(ma, dau, n=6):
    nut = [{"id": f"{dau}{i}", "bot": f"Nói câu {i}.", "muc_tieu": f"Sentence {dau} number {i}.", "chap_nhan": [], "loi_thuong_gap": []} for i in range(n)]
    kho.ghi_sp({"ma": ma, "ten": f"Khoá {ma}", "master_prompt": "Bé.", "giaotrinh": {"ten": ma, "nut": nut}})
    kho.xuat_ban(ma)


def _mo(n, ds):
    r = n.goi("on-cau", {"cau": [{"ma": x["ma"], "id": x["id"]} for x in ds]})
    assert r.status_code == 200, r.text
    return r.json()["cau"]


def test_on_dung_cac_cau_sai_khong_dung_buoi_dang_hoc(ung_dung):
    with _tc(ung_dung) as c:
        _khoa("EN-A", "a")
        n = _Nha(c, "EN-A")
        _het_buoi(c, n.tok, n.id, {"a0": 1, "a1": 3, "a3": 2})
        for _ in range(2):                                            # đang dở buổi 2
            b = n.goi("hoc").json()["buoc"]
            n.goi("hoc/tra-loi", {"nodeId": b["nodeId"], "traLoi": b["mauCau"]})
        truoc, tuan, hoc = kho.doc_td(n.id, "EN-A"), n.tuan(), n.goi("hoc").json()
        assert tuan["onDuoc"] is True and [x["id"] for x in tuan["cauOn"]] == ["a1", "a3", "a0"]
        cau = _mo(n, tuan["cauOn"])
        assert [(b["id"], b["viTri"], b["tong"], b["mauCau"]) for b in cau] == [
            ("a1", 0, 3, "Sentence a number 1."), ("a3", 1, 3, "Sentence a number 3."), ("a0", 2, 3, "Sentence a number 0.")]
        r = n.tra(cau[0]).json()
        assert r["dung"] is True and r["khen"] and "diemThuong" not in r
        assert [x["id"] for x in n.on()] == ["a3", "a0"]                # ôn dở rồi thoát: câu chưa ôn vẫn còn
        r = n.tra(cau[1], "asdf").json()
        assert r["dung"] is False and r["ganDung"] is False and r["goiY"]
        assert n.tra(cau[1]).json()["dung"] is True
        assert [x["id"] for x in n.on()] == ["a3", "a0"]                # sai rồi mới đúng ⇒ giữ lại
        for b in _mo(n, n.on()):
            assert n.tra(b).json()["dung"] is True
        sau, t2 = kho.doc_td(n.id, "EN-A"), n.tuan()
        assert t2["cauOn"] == [] and {**t2, "cauOn": 0} == {**tuan, "cauOn": 0}      # số buổi, điểm, đúng lần đầu… không đổi
        assert {k: sau.get(k) for k in ("nut_i", "xong", "buoi_dang", "sua_luc", "lan_hoc")} == {k: truoc.get(k) for k in ("nut_i", "xong", "buoi_dang", "sua_luc", "lan_hoc")}
        them = sau["luot"][len(truoc["luot"]):]
        assert len(them) == 5 and all(l["on_tap"] and l["cach"] == "app-on" for l in them)
        assert n.goi("hoc").json() == hoc                               # vẫn ở đúng câu đang dở của buổi 2


def test_sai_lai_o_buoi_sau_thi_cau_quay_lai_danh_sach(ung_dung):
    with _tc(ung_dung) as c:
        _khoa("EN-A", "a", 4)
        n = _Nha(c, "EN-A")
        _het_buoi(c, n.tok, n.id, {"a0": 2})
        n.tra(_mo(n, n.on())[0])
        assert n.on() == []
        td = kho.doc_td(n.id, "EN-A")
        kho._ghi_json(kho._p_td(n.id, "EN-A"), {**td, "da_on": {"a0": "2026-01-01 08:00:00"}})     # lần ôn đó nằm TRƯỚC buổi con vướng
        assert [(x["id"], x["noiLai"]) for x in n.on()] == [("a0", 2)]


def test_cau_cua_hai_khoa_ngung_khoa_va_doi_giao_trinh(ung_dung):
    with _tc(ung_dung) as c:
        _khoa("EN-A", "a", 4)
        _khoa("EN-B", "b", 4)
        n = _Nha(c, "EN-A")
        _het_buoi(c, n.tok, n.id, {"a0": 1, "a1": 1})
        c.post(f"/api/m/con/{n.id}/khoa", json={"ma": "EN-B"}, headers=_h(n.tok))
        _het_buoi(c, n.tok, n.id, {"b2": 2})
        on = n.on()
        assert [(x["ma"], x["id"]) for x in on] == [("EN-B", "b2"), ("EN-A", "a0"), ("EN-A", "a1")]
        cau = _mo(n, on)
        assert [b["ma"] for b in cau] == ["EN-B", "EN-A", "EN-A"] and n.tra(cau[0]).json()["dung"] and n.tra(cau[1]).json()["dung"]
        assert [x["id"] for x in n.on()] == ["a1"]
        # giáo trình đổi bản làm mất câu a1 (khoá đã xong ⇒ con nhận bản mới)
        sp = kho.doc_sp("EN-A")
        sp["giaotrinh"]["nut"] = [x for x in sp["giaotrinh"]["nut"] if x["id"] != "a1"]
        kho.ghi_sp(sp)
        kho.xuat_ban("EN-A")
        assert n.on() == [] and [b["id"] for b in _mo(n, on)] == ["b2", "a0"]
        assert (r := n.tra({"ma": "EN-A", "id": "a1", "mauCau": "x"})).status_code == 409 and r.json()["error"] == "khong_con_cau"
        assert n.goi("khoa/ngung", {"ma": "EN-B"}).status_code == 200
        assert [b["id"] for b in _mo(n, on)] == ["a0"]


def test_tu_choi_khoa_khong_duoc_hoc_va_yeu_cau_sai(ung_dung, monkeypatch):
    with _tc(ung_dung) as c:
        _khoa("EN-A", "a", 4)
        n = _Nha(c, "EN-A")
        x = {"ma": "EN-A", "id": "a0"}
        that = kho.co_quyen
        monkeypatch.setattr(kho, "co_quyen", lambda hv, ma: (False, "") if ma == "EN-T" else that(hv, ma))
        for ma in ("EN-T", "KHONG-CO"):
            assert (r := n.goi("on-cau", {"cau": [x, {"ma": ma, "id": "n01"}]})).status_code == 403 and r.json()["error"] == "khong_duoc_hoc"
            assert n.goi("on-cau/tra-loi", {"ma": ma, "id": "n01", "traLoi": "hi"}).status_code == 403
        for sai in ({}, {"cau": []}, {"cau": [x] * 6}, {"cau": ["a0"]}, {"cau": [{"ma": "EN-A"}]}):
            assert n.goi("on-cau", sai).status_code == 400
        assert n.goi("on-cau/tra-loi", {**x, "traLoi": " "}).status_code == 400
        khac = _dk(c, ten="Nhà khác", dn="khac@gmail.com")["token"]
        assert c.post(f"/api/m/con/{n.id}/on-cau", json={"cau": [x]}, headers=_h(khac)).status_code == 404
        assert c.post(f"/api/m/con/{n.id}/on-cau", json={"cau": [x]}).status_code == 401


def test_gui_lai_cung_khoa_khong_ghi_hai_lan_va_mo_lai_dem_tu_dau(ung_dung):
    with _tc(ung_dung) as c:
        _khoa("EN-A", "a", 4)
        n = _Nha(c, "EN-A")
        _het_buoi(c, n.tok, n.id, {"a0": 1})
        b = _mo(n, n.on())[0]
        so = len(kho.doc_td(n.id, "EN-A")["luot"])
        for _ in range(2):
            assert n.tra(b, "asdf", khoa="khoa-lan-1").json()["dung"] is False
        td = kho.doc_td(n.id, "EN-A")
        assert len(td["luot"]) == so + 1 and td["on_cau"] == {"a0": 1}
        b = _mo(n, n.on())[0]                                           # thoát rồi mở lại: lượt ôn mới
        assert n.tra(b, khoa="khoa-lan-2").json()["dung"] is True and n.on() == []


def test_doc_to_dung_cau_dang_on(ung_dung):
    import giong_noi
    with _tc(ung_dung) as c:
        _khoa("EN-A", "a", 4)
        n = _Nha(c, "EN-A")
        con = kho.doc_hv(n.id)
        assert giong_noi.chu_cua_bai(con, "on_mau", "EN-A|a2") == "Sentence a number 2."
        for ck in ("KHONG-CO|a2", "EN-A", ""):
            try:
                giong_noi.chu_cua_bai(con, "on_mau", ck)
                raise AssertionError(ck)
            except giong_noi.LoiGiong as e:
                assert e.ma == "khong_co_bai"


def test_het_han_thi_khong_moi_on(ung_dung, monkeypatch):
    import api_m
    with _tc(ung_dung) as c:
        _khoa("EN-A", "a", 4)
        n = _Nha(c, "EN-A")
        _het_buoi(c, n.tok, n.id, {"a0": 1})
        monkeypatch.setattr(api_m, "_het_han", lambda id_: True)
        t = n.tuan()
        assert t["onDuoc"] is False and [x["id"] for x in t["cauOn"]] == ["a0"]
        assert n.goi("on-cau", {"cau": [{"ma": "EN-A", "id": "a0"}]}).status_code == 402
