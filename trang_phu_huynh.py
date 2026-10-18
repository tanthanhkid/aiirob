"""Trang PHỤ HUYNH `/phu-huynh` + màn chọn vai `/dang-nhap` (Thanh 18/10: «1 phụ huynh 2 ok 3 ko 4 có 5 bỏ hẳn»).

Phụ huynh là cha/mẹ cho con học, KHÔNG phải người học: trang này không có khoá «của phụ huynh». Mỗi con một thẻ — khoá
đang học, ngày x/y, lần học gần nhất, nút «Chép câu học cho <tên>» — xem MỌI con trên một màn.

Xem không đổi người học: trang này KHÔNG BAO GIỜ gọi `kho.chon_ho_so`. Chọn khoá cho một bé ghi `khoa_chon` của đúng bé
đó (`mcp_hoc.chon_khoa(id_bé, …)`), người đang học trong ChatGPT giữ nguyên. Câu mở buổi học mang tên bé, nên AI tự
chuyển hồ sơ (`start_lesson(learner=…)`) khi bé học. Trước 18/10, xem tiến độ bé Bin trên web phải bấm «Đổi sang Bin» —
và việc đó đổi luôn người đang học trong ChatGPT (bé Na đang học thành Bin).

Đăng nhập dùng chung `trang_chon_khoa.dang_nhap_post`: tài khoản học viên/giáo viên vào cửa này thì tự chuyển đúng trang.
"""
from starlette.requests import Request
from starlette.responses import HTMLResponse, RedirectResponse

import giao_dien as gd
import kho
import oauth
import trang_oauth as t

DUONG = "/phu-huynh"
H = {"Cache-Control": "no-store"}


def dang_nhap(loi: str = "", ten_dn: str = "") -> str:
    return t._khung(
        f'<div class="hinh-dau">{gd.robot("chao", 76)}<span class="tay">con học, bạn yên tâm</span></div>'
        '<h1>Đăng nhập phụ huynh</h1><p class="phu">Xem các con học tới đâu trên một màn và chọn khoá cho từng con. '
        'Học viên? Đăng nhập ở <a href="/chon-khoa">trang học viên</a>.</p>'
        + __import__("trang_chon_khoa").form_tk(DUONG, loi, ten_dn)
        + '<p class="ghi">Tài khoản phụ huynh do quản trị AiiLab cấp. Một tài khoản cho cả nhà, mỗi con một hồ sơ.</p>',
        tab="Phụ huynh")


def _nguoi_ph(req: Request) -> dict | None:
    ai = oauth.nguoi_nho(req)
    if not ai or not ai.get("hv"):
        return None
    return {**ai, "chu": ai["hv"], "ten": kho.ten_hv(ai["hv"])}


def cau_hoc(ten_con: str, ten_khoa: str) -> str:
    """Câu mở buổi học cho MỘT bé — mang tên bé để AI tự chuyển đúng hồ sơ trước khi học."""
    return (f"Dùng AiiRob: hôm nay {ten_con} học khoá «{ten_khoa}». Chuyển sang hồ sơ {ten_con}, mở bài của ngày hôm nay, "
            f"nói chuyện vui và vừa sức với bé, cuối buổi hỏi {ten_con} đã học được gì.")


def _gio(luc) -> str:
    x = str(luc or "")
    return f"{x[8:10]}/{x[5:7]} {x[11:16]}" if len(x) >= 16 else x


def tien_do_con(con: dict) -> dict:
    """Mọi thứ thẻ của một bé cần, đọc từ dữ liệu thật: các khoá được học (kèm ngày x/y), khoá đang chọn, lần học cuối."""
    import mcp_hoc
    import ngay_hoc
    ds = mcp_hoc.ds_bai(con["id"])
    for d in ds:
        sp, td = kho.doc_sp(d["ma"]) or {}, kho.doc_td(con["id"], d["ma"])
        d["ngay"], d["so_ngay"] = ngay_hoc.ngay_cua(sp, td, mcp_hoc._gt_cua(sp, td))
        d["lan_cuoi"] = td.get("sua_luc", "") if td.get("luot") else ""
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
        than = '<p class="phu" style="margin:4px 0 0">Chưa được cấp khoá. Nhắn AiiLab hoặc thầy cô phụ trách.</p>'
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
            + '</section>')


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
                '<p class="phu" style="margin-bottom:4px">Mỗi con khoá và tiến độ riêng. Xem ở đây không đổi bé đang học '
                'trong trợ lý AI.</p>' + f'<div class="the-ngang" style="grid-template-columns:repeat(auto-fit,minmax(min(300px,100%),1fr))">{the}</div>'
                if con else '<section class="the">' + gd.trong("Chưa có con nào", "Thêm tên các con — mỗi con một hồ sơ, "
                                                             "khoá và tiến độ riêng.", hinh="nghi") + '</section>')
    return t._khung(
        f'<h1>Chào {t._e(ai["ten"])}</h1><p class="phu">Trang phụ huynh — các con học cùng {t._ten()} trong '
        f'{t._e((kn or {}).get("client") or "trợ lý AI")} trên máy con dùng.</p>'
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
    if ai and not kho.la_phu_huynh(ai["chu"]):         # học viên vào cửa phụ huynh → trang học viên
        return RedirectResponse("/chon-khoa" + ("?nham=1" if req.method == "GET" else ""), 303)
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
               "Đã chọn khoá. Chép câu học của bé rồi dán vào trợ lý AI." if q.get("ok") else
               "Đã thêm con." if q.get("them") else "")
        return HTMLResponse(trang_chinh(ai, bao), headers=H)
    f = await req.form()
    buoc = str(f.get("buoc", ""))
    if buoc == "thoat":
        r = RedirectResponse(DUONG, 303)
        r.delete_cookie(oauth.COOKIE_NHO, path="/")
        return r
    if buoc in ("them_con", "chon"):
        if not ai:
            return HTMLResponse(dang_nhap("Phiên đăng nhập đã hết. Đăng nhập lại nhé."), 401, headers=H)
        if buoc == "them_con":
            moi, loi = them_con(ai["chu"], str(f.get("ten", "")))
            if loi:
                return HTMLResponse(trang_chinh(ai, f"Đã thêm {', '.join(h['ten'] for h in moi)}." if moi else "",
                                                "; ".join(loi)), 400, headers=H)
            return RedirectResponse(DUONG + "?them=1", 303)
        hv = str(f.get("hv", ""))
        if hv not in {h["id"] for h in kho.ds_ho_so(ai["chu"])}:
            return HTMLResponse(trang_chinh(ai, loi="Hồ sơ không thuộc tài khoản này."), 400, headers=H)
        d, _doi, bao = mcp_hoc.chon_khoa(hv, str(f.get("ma", "")))     # khoá của ĐÚNG bé đó; bé đang học giữ nguyên
        if not d:
            return HTMLResponse(trang_chinh(ai, loi=bao), 400, headers=H)
        return RedirectResponse(DUONG + "?ok=1", 303)
    return await tck.dang_nhap_post(req, f, DUONG, lambda loi, ten_dn: dang_nhap(loi, ten_dn))


# ---------------------------------------------------------------- màn chọn vai «Bạn là…»

VAI = [
    ("/chon-khoa", "🎒", "Học viên", "Tôi tự học trong ChatGPT hoặc Claude."),
    ("/phu-huynh", "👪", "Phụ huynh", "Tôi cho con học và muốn xem con học tới đâu."),
    ("/giao-vien", "🧑‍🏫", "Giáo viên", "Tôi soạn khoá và theo dõi lớp."),
]


def trang_chon_vai() -> str:
    the = "".join(f'<a class="chon" href="{d}" style="text-decoration:none"><span class="bieu" aria-hidden="true">{b}</span>'
                  f'<span class="chu-c"><b>{ten}</b><small>{mo}</small></span><span class="mui" aria-hidden="true">›</span></a>'
                  for d, b, ten, mo in VAI)
    return t._khung(f'<div class="hinh-dau">{gd.robot("chao", 76)}</div><h1>Bạn là…</h1>'
                    '<p class="phu">Chọn đúng vai để vào đúng trang. Nhầm cửa cũng không sao — AiiRob tự chuyển bạn sang trang '
                    'của mình.</p>' + the
                    + '<p class="ghi" style="margin-top:18px">Chưa có tài khoản? Tài khoản do quản trị AiiLab cấp; học viên vào lớp '
                    'lần đầu bằng mã lớp thầy cô đưa, ở trang học viên.</p>', tab="Đăng nhập")


async def chon_vai(req: Request):
    return HTMLResponse(trang_chon_vai(), headers=H)
