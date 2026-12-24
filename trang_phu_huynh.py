"""Trang PHỤ HUYNH `/phu-huynh` + màn chọn vai `/dang-nhap` (Thanh 18/10: «1 phụ huynh 2 ok 3 ko 4 có 5 bỏ hẳn»).

Phụ huynh là cha/mẹ cho con học, KHÔNG phải người học: trang này không có khoá «của phụ huynh». Mỗi con một thẻ — khoá
đang học, ngày x/y, lần học gần nhất, nút «Chép câu học cho <tên>» — xem MỌI con trên một màn.

Xem không đổi người học: trang này KHÔNG BAO GIỜ gọi `kho.chon_ho_so`. Chọn khoá cho một bé ghi `khoa_chon` của đúng bé
đó (`mcp_hoc.chon_khoa(id_bé, …)`), người đang học trong ChatGPT giữ nguyên. Câu mở buổi học mang tên bé, nên AI tự
chuyển hồ sơ (`start_lesson(learner=…)`) khi bé học. Trước 18/10, xem tiến độ bé Bin trên web phải bấm «Đổi sang Bin» —
và việc đó đổi luôn người đang học trong ChatGPT (bé Na đang học thành Bin).

Từ 18/10 tối (Thanh: bỏ hẳn vai Học viên) đây là cửa DUY NHẤT của người dùng không phải giáo viên: đăng nhập / ĐĂNG KÝ
(email/SĐT + mật khẩu, Google/Facebook khi có env), thêm con, nhập MÃ LỚP cho từng con (`kho.con_vao_lop`). `/dang-nhap` hiện
đúng màn đăng nhập này kèm lối nhỏ «Tôi là giáo viên». Đăng nhập dùng chung `trang_chon_khoa.dang_nhap_post`: tài khoản
giáo viên vào cửa này thì tự chuyển /giao-vien.
"""
from starlette.requests import Request
from starlette.responses import HTMLResponse, RedirectResponse

import giao_dien as gd
import kho
import oauth
import trang_oauth as t

DUONG = "/phu-huynh"
H = {"Cache-Control": "no-store"}


def dang_nhap(loi: str = "", ten_dn: str = "", cho: str = "", giu: dict | None = None) -> str:
    """Màn đăng nhập + đăng ký phụ huynh (web). `cho` = "dk" khi lỗi thuộc form đăng ký."""
    import dang_nhap_mxh
    import trang_chon_khoa as tck
    cho = cho or ("tk" if loi else "")
    return t._khung(
        f'<div class="hinh-dau">{gd.anh_vai("phu-huynh", 76)}<span class="tay">con học, bạn yên tâm</span></div>'
        '<h1>Phụ huynh đăng nhập</h1><p class="phu">Một tài khoản cho cả nhà: thêm tên các con, mỗi con học bằng hồ sơ riêng '
        'ngay trong app AiiRob (hoặc trong ChatGPT, Claude nếu nhà đã dùng) — con không cần tài khoản. Dành cho học sinh từ 13 tuổi.</p>'
        + dang_nhap_mxh.nut(DUONG)
        + tck.form_tk(DUONG, loi if cho == "tk" else "", ten_dn)
        + t._mo("Chưa có tài khoản? Đăng ký phụ huynh", t.form_dang_ky(DUONG, "", loi if cho == "dk" else "", giu), cho == "dk")
        + '<p class="ghi" style="margin-top:22px;text-align:center"><a href="/giao-vien">Tôi là giáo viên</a></p>',
        tab="Phụ huynh")


def _nguoi_ph(req: Request) -> dict | None:
    ai = oauth.nguoi_nho(req)
    if not ai or not ai.get("hv"):
        return None
    return {**ai, "chu": ai["hv"], "ten": kho.ten_hv(ai["hv"])}


def cau_hoc(ten_con: str, ten_khoa: str) -> str:
    """Câu mở buổi học cho MỘT con — mang tên con để AI tự chuyển đúng hồ sơ trước khi học."""
    return (f"Dùng AiiRob: hôm nay {ten_con} học khoá «{ten_khoa}». Chuyển sang hồ sơ {ten_con}, mở bài của ngày hôm nay, "
            f"vừa sức với {ten_con}, cuối buổi hỏi {ten_con} đã học được gì.")


def _gio(luc) -> str:
    x = str(luc or "")
    return f"{x[8:10]}/{x[5:7]} {x[11:16]}" if len(x) >= 16 else x


def _da_hoc_ngoai_td(hv: str, d: dict) -> bool:
    """#292: dấu đã học không nằm trong tệp tiến độ — câu chấm đúng qua ChatGPT/Claude chưa lưu; gói giáo trình: con đã trò chuyện với Rob
    mà chưa bấm xong buổi. Chỉ hỏi cho khoá đang học chưa có lượt nào (mỗi khoá thêm một vài lần đọc kho)."""
    if kho.co_con_tro(hv, d["ma"]):
        return True
    if d.get("kieu") != "goi_prompt":
        return False
    import gia_su
    import hoi_thoai
    return any(t.get("vai") == "con" for t in [*gia_su.lich_su(hv, d["ma"]), *hoi_thoai.tin_dang(hv, d["ma"])])


def tien_do_con(con: dict) -> dict:
    """Mọi thứ thẻ của một bé cần, đọc từ dữ liệu thật: các khoá được học (kèm ngày x/y), khoá đang chọn, lần học cuối."""
    import mcp_hoc
    import ngay_hoc
    ds = mcp_hoc.ds_bai(con["id"])
    dang = set(kho.doc_dang_hoc(con["id"]))
    mon = kho.mon_theo_nhom() if any(d.get("nhom") for d in ds) else {}      # #331: một lần đọc cho cả danh sách
    for d in ds:
        d["mon"] = mon.get(d.get("nhom"))
        sp, td = kho.doc_sp(d["ma"]) or {}, kho.doc_td(con["id"], d["ma"])
        d["ngay"], d["so_ngay"] = ngay_hoc.ngay_cua(sp, td, mcp_hoc._gt_cua(sp, td))
        d["ngay_xong"] = ngay_hoc.ngay_xong(td, d["ngay"], d["so_ngay"])
        d["da_hoc"] = d["da_hoc"] or (d["ma"] in dang and _da_hoc_ngoai_td(con["id"], d))
        d["lan_cuoi"] = td.get("sua_luc", "") if d["da_hoc"] else ""
    chon = kho.doc_khoa_chon(con["id"])
    return {"con": con, "ds": ds, "chon": chon, "hien": next((d for d in ds if d["ma"] == chon), None),
            "lan_cuoi": max((d["lan_cuoi"] for d in ds), default="")}


def _the_con(x: dict) -> str:
    con, hien, ds = x["con"], x["hien"], x["ds"]
    ten = t._e(con["ten"])
    if hien:
        ngay, so = hien.get("ngay") or 0, hien.get("so_ngay") or 0
        tt = "đã xong" if hien.get("xong") else (f"ngày {ngay}/{so}" if so and hien.get("da_hoc") else
                                                 f"{so} ngày · chưa học" if so else "chưa học")
        than = (f'<p style="margin:2px 0 0"><b>{t._e(hien["ten"])}</b></p><div class="so-may">{t._e(tt)}'
                + (f' · học lần cuối {t._e(_gio(x["lan_cuoi"]))}' if x["lan_cuoi"] else "") + '</div>'
                + (gd.vach(ngay if not hien.get("xong") else so, so) if so else "")
                + gd.chep(cau_hoc(con["ten"], hien["ten"]), f"câu học cho {con['ten']}", True,
                          chinh=f"Chép câu học cho {con['ten']}"))
    elif ds:
        than = '<p class="phu" style="margin:4px 0 0">Chưa chọn khoá — chọn ở dưới.</p>'
    else:
        than = '<p class="phu" style="margin:4px 0 0">Chưa có khoá. Nhập mã lớp thầy cô đưa, hoặc nhắn AiiLab.</p>'
    khac = [d for d in ds if d.get("da_hoc") and d["ma"] != x["chon"]]
    if khac:
        than += ('<p class="phu" style="margin:10px 0 0;font-size:14px">Đã học: ' + " · ".join(
            f'{t._e(d["ten"])} ({"xong" if d.get("xong") else "ngày " + str(d.get("ngay") or 0) + "/" + str(d.get("so_ngay") or 0)})'
            for d in khac) + '</p>')
    chon = "".join(
        f'<form method="post" action="{DUONG}"><input type="hidden" name="buoc" value="chon">'
        f'<input type="hidden" name="hv" value="{t._e(con["id"])}"><input type="hidden" name="ma" value="{t._e(d["ma"])}">'
        f'<button type="submit" class="chon{" dang" if d["ma"] == x["chon"] else ""}" data-cho="Đang chọn…">'
        f'<span class="bieu">{"✓" if d["ma"] == x["chon"] else t._e(d["ten"][:1].upper())}</span>'
        f'<span class="chu-c"><b>{t._e(d["ten"])}</b><small>{"ĐANG HỌC" if d["ma"] == x["chon"] else "Chọn cho " + ten}</small></span>'
        '</button></form>' for d in ds)
    return (f'<section class="the the-con" data-con="{t._e(con["id"])}"><span class="tay">con</span>'
            f'<h2 style="margin:2px 0 6px">{ten}</h2>{than}'
            + __import__("trang_thanh_toan").khoi_goi(con["id"], con["ten"])
            + (t._mo(f"{'Đổi' if hien else 'Chọn'} khoá cho {ten}", chon, not hien) if ds else "")
            + _lop_con(con) + '</section>')


def _lop_con(con: dict) -> str:
    """Lớp của một con + ô nhập MÃ LỚP thầy cô đưa (Thanh 18/10 tối): phụ huynh nhập cho từng con, con vào lớp, giáo viên
    lớp thấy tiến độ."""
    lop = [kho.doc_lop(m) for m in con.get("lop") or []]
    co = " · ".join(t._e(l["ten"]) for l in lop if l)
    form = (f'<form method="post" action="{DUONG}"><input type="hidden" name="buoc" value="lop">'
            f'<input type="hidden" name="hv" value="{t._e(con["id"])}">'
            f'<label for="lop-{t._e(con["id"])}">Mã lớp thầy cô đưa cho {t._e(con["ten"])}</label>'
            f'<input id="lop-{t._e(con["id"])}" class="o ma" name="ma_lop" type="text" required maxlength="20" autocomplete="off" '
            'autocapitalize="characters" spellcheck="false" placeholder="VD: ABCD-EFGH">'
            '<button type="submit" class="nut-phu" data-cho="Đang gắn…">Vào lớp</button></form>')
    return ((f'<p class="phu" style="margin:10px 0 0;font-size:14px">Lớp: {co}</p>' if co else "")
            + t._mo(f"Nhập mã lớp cho {t._e(con['ten'])}", form))


def trang_chinh(ai: dict, bao: str = "", loi: str = "") -> str:
    import trang_onboard
    chu = ai["chu"]
    con = kho.ds_ho_so(chu)
    ob = kho.doc_ob(f"hv:{chu}")
    kn = ob.get("ket_noi") if trang_onboard.da_ket_noi(ob) else None
    the = "".join(_the_con(tien_do_con(c)) for c in con)
    them = (f'<form method="post" action="{DUONG}"><input type="hidden" name="buoc" value="them_con">'
            '<label for="ten_con">Tên các con (cách nhau dấu phẩy)</label>'
            '<input id="ten_con" class="o" name="ten" type="text" required maxlength="200" placeholder="VD: Na, Bin">'
            '<button type="submit" class="nut-phu" data-cho="Đang thêm…">Thêm con</button></form>')
    phan_con = (f'<h2>Các con <span class="so-may">({len(con)})</span></h2>'
                '<p class="phu" style="margin-bottom:4px">Mỗi con khoá và tiến độ riêng. Xem ở đây không đổi con đang học '
                'trong trợ lý AI.</p>' + f'<div class="the-ngang" style="grid-template-columns:repeat(auto-fit,minmax(min(300px,100%),1fr))">{the}</div>'
                if con else '<section class="the">' + gd.trong("Chưa có con nào", "Thêm tên các con — mỗi con một hồ sơ, "
                                                             "khoá và tiến độ riêng.", hinh="nghi") + '</section>')
    return t._khung(
        f'<h1>Chào {t._e(ai["ten"])}</h1><p class="phu">Trang phụ huynh — các con học cùng {t._ten()} ngay trong app'
        + (f' và trong {t._e(kn["client"])}' if (kn or {}).get("client") else '') + '. Tiến độ ở app và ở đây là một.</p>'
        + (f'<div class="ok" role="status"><span>{t._e(bao)}</span></div>' if bao else "") + t._bao(loi)
        + phan_con + t._mo("Thêm con", them, not con)
        + '<nav class="duoi"><a href="/phu-huynh/bat-dau?lai=1">Kết nối lại / đổi trợ lý AI</a>'
          '<a href="/huong-dan#phu-huynh">Hướng dẫn phụ huynh</a>'
          f'<form method="post" action="{DUONG}" style="display:inline"><input type="hidden" name="buoc" value="thoat">'
          '<button type="submit" class="nut-chu" style="min-height:auto;padding:0">Đăng xuất</button></form></nav>',
        tab="Phụ huynh", ai=gd.pill_ket_noi(kn), rong=True)


def them_con(chu: str, ten: str) -> tuple[list[dict], list[str]]:
    """Thêm một hoặc nhiều con một lần («Na, Bin») → (hồ sơ mới, lỗi). Không đổi bé đang học."""
    import mcp_hoc
    moi, loi = [], []
    for x in mcp_hoc.tach_ten(ten):
        try:
            moi.append(kho.them_ho_so(chu, x))
        except ValueError as e:
            loi.append(str(e))
    if not moi and not loi:
        loi.append("Thiếu tên con")
    return moi, loi


async def trang(req: Request):
    import mcp_hoc
    import trang_chon_khoa as tck
    ai = _nguoi_ph(req)
    if req.method == "GET":
        if not ai:
            nho = oauth.nguoi_nho(req)
            if nho and nho.get("gv"):
                return HTMLResponse(dang_nhap("Bạn đang đăng nhập bằng tài khoản giáo viên. Giáo viên dùng /giao-vien."),
                                    headers=H)
            return HTMLResponse(dang_nhap(), headers=H)
        import trang_onboard
        if trang_onboard.can_onboard(f"hv:{ai['chu']}"):
            return RedirectResponse(trang_onboard.D_PH, 303)
        q = req.query_params
        bao = ("Đây là tài khoản phụ huynh — đã chuyển bạn sang trang phụ huynh." if q.get("nham") else
               "Đã chọn khoá. Con mở app AiiRob, chạm «Học ngay» là học được (hoặc chép câu học dán vào ChatGPT/Claude)." if q.get("ok") else
               "Đã thêm con." if q.get("them") else "Đã gắn con vào lớp — giáo viên lớp sẽ thấy tiến độ." if q.get("lop") else "")
        return HTMLResponse(trang_chinh(ai, bao), headers=H)
    f = await req.form()
    buoc = str(f.get("buoc", ""))
    if buoc == "thoat":
        r = RedirectResponse(DUONG, 303)
        r.delete_cookie(oauth.COOKIE_NHO, path="/")
        return r
    if buoc == "dang_ky":
        giu = {"ten": f.get("ten", ""), "dinh_danh": f.get("dinh_danh", "")}
        tk, ly_do, cho_ma = await oauth.dang_ky_web(f, oauth.ip_cua(req))
        if not tk:
            return HTMLResponse(dang_nhap(ly_do, cho="dk", giu=giu | {"cho_ma": cho_ma}), 400 if ly_do else 200, headers=H)
        return oauth.dat_nho(RedirectResponse(DUONG, 303), {"hv": tk["hv"], "mm": oauth.dau_tk(tk), "tk": tk["ten_dang_nhap"]})
    if buoc in ("them_con", "chon", "lop"):
        if not ai:
            return HTMLResponse(dang_nhap("Phiên đăng nhập đã hết. Đăng nhập lại nhé."), 401, headers=H)
        if buoc == "them_con":
            moi, loi = them_con(ai["chu"], str(f.get("ten", "")))
            if loi:
                return HTMLResponse(trang_chinh(ai, f"Đã thêm {', '.join(h['ten'] for h in moi)}." if moi else "",
                                                "; ".join(loi)), 400, headers=H)
            return RedirectResponse(DUONG + "?them=1", 303)
        hv = str(f.get("hv", ""))
        if buoc == "lop":
            if oauth.bi_khoa(oauth.ip_cua(req), oauth.SAI_MA_IP):
                return HTMLResponse(trang_chinh(ai, loi="Nhập sai nhiều lần. Chờ 15 phút rồi thử lại."), 429, headers=H)
            con, ly_do = kho.con_vao_lop(ai["chu"], hv, str(f.get("ma_lop", "")))
            if not con:
                if ly_do == "Mã lớp không đúng":
                    oauth.ghi_sai(oauth.ip_cua(req), "lop:" + kho.chuan_ma(str(f.get("ma_lop", ""))))
                return HTMLResponse(trang_chinh(ai, loi=ly_do), 400, headers=H)
            return RedirectResponse(DUONG + "?lop=1", 303)
        try:
            kho.con_cua(hv, ghi=True)                 # cửa chung cách ly gia đình: con nhà khác = ID không có
        except kho.KhongThay as e:
            return HTMLResponse(trang_chinh(ai, loi=str(e)), 400, headers=H)
        d, _doi, bao = mcp_hoc.chon_khoa(hv, str(f.get("ma", "")))     # khoá của ĐÚNG bé đó; bé đang học giữ nguyên
        if not d:
            return HTMLResponse(trang_chinh(ai, loi=bao), 400, headers=H)
        return RedirectResponse(DUONG + "?ok=1", 303)
    return await tck.dang_nhap_post(req, f, DUONG, lambda loi, ten_dn: dang_nhap(loi, ten_dn))


# ---------------------------------------------------------------- /dang-nhap

async def chon_vai(req: Request):
    """`/dang-nhap` (Thanh 18/10 tối): không còn màn «Bạn là…» 3 thẻ — chỉ còn phụ huynh + lối nhỏ «Tôi là giáo viên».
    Đã đăng nhập thì vào thẳng trang của mình."""
    nho = oauth.nguoi_nho(req)
    if nho and nho.get("gv"):
        return RedirectResponse("/giao-vien", 303)
    if nho and nho.get("hv"):
        return RedirectResponse(DUONG, 303)
    return HTMLResponse(dang_nhap(), headers=H)
