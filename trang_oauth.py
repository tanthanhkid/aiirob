"""HTML của trang đăng nhập OAuth (màn hiện ra khi kết nối AiiRob trong ChatGPT/Claude): phụ huynh ĐĂNG NHẬP hoặc ĐĂNG KÝ
ngay tại đây — email/SĐT + mật khẩu, Google, Facebook (nút chỉ hiện khi có env) — giáo viên dùng cùng ô đăng nhập hoặc mã
giáo viên. Không còn vai Học viên, mã học viên, vào lớp bằng mã lớp (Thanh 18/10 tối)."""
import html
import os
import secrets
import urllib.parse

GIU = ("client_id", "redirect_uri", "state", "code_challenge", "method", "response_type", "resource", "scope")
TEN_FORM = {"method": "code_challenge_method"}

# CSS chung nằm ở `giao_dien.py` (thiết kế lại 18/10 — token AiiLab, AI-native). Giữ tên lớp cũ (.o, .phu, .nguoi,
# .nut-phu, .loi, .chia, .ghi…) để mọi trang đăng nhập dùng tiếp không phải sửa.
import giao_dien as gd

CSS = gd.CSS

# Logo AiiRob (18/10, bộ `vault AiiLab/logo-aiirob`): hạt cà phê AiiCafe + chữ AiiRob Nunito ExtraBold, #2369B7.
# Tệp tĩnh ở lp/ (Vercel phục vụ trước rewrite, local qua /lp/{ten}). Chữ «AiiRob» đã nằm trong logo nên `.ten-sp`
# chỉ còn cho trình đọc màn hình. Chế độ tối: CSS `--logo` lật thành trắng (SVG nền trong suốt).
LOGO = ('<img class="logo" src="/lp/aiirob-logo-ngang.svg" width="121" height="28" alt="AiiRob">')
ICON_HEAD = ('<link rel="icon" href="/favicon.svg" type="image/svg+xml">'
             '<link rel="apple-touch-icon" href="/lp/aiirob-icon-180.png">'
             '<meta property="og:image" content="https://aiirob.aiilab.vn/lp/og-aiirob.png">')

MO_RONG = ('<svg viewBox="0 0 16 16" fill="none" aria-hidden="true"><path d="m4 6 4 4 4-4" stroke="currentColor" '
           'stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round"/></svg>')


# Gửi form thì khoá nút và đổi chữ (#48): bấm đúp "Vào lớp" từng tạo hai học viên. Không có JS thì
# form vẫn gửi bình thường; server còn chặn trùng bằng mã `lan`. Quay lại bằng nút Back (bfcache)
# thì mở khoá lại, không thì nút kẹt "Đang …" mãi. Gõ lại vào một ô đang báo sai thì gỡ dấu sai của
# CẢ form (ô, aria-describedby trỏ hộp lỗi, hộp lỗi) — lời báo cũ không còn đúng với giá trị mới.
JS_GUI = """
(function(){var ds=document.querySelectorAll('form');
function mo(){ds.forEach(function(f){var b=f.querySelector('button[type=submit]');if(b&&b.dataset.goc){b.disabled=false;
b.textContent=b.dataset.goc;b.removeAttribute('aria-busy');}});}
document.querySelectorAll('.hien').forEach(function(h){var o=document.getElementById(h.getAttribute('aria-controls'));
if(!o)return;h.hidden=false;h.addEventListener('click',function(){var an=o.type==='password';o.type=an?'text':'password';
h.textContent=an?'Ẩn':'Hiện';h.setAttribute('aria-pressed',an?'true':'false');
h.setAttribute('aria-label',an?'Ẩn mật khẩu':'Hiện mật khẩu');o.focus();});});
var c=document.getElementById('chep');if(c&&navigator.clipboard&&window.isSecureContext){c.hidden=false;
c.addEventListener('click',function(){navigator.clipboard.writeText(c.dataset.ma).then(function(){c.textContent='Đã chép mã ✓';
setTimeout(function(){c.textContent='Sao chép mã';},2500);},function(){c.textContent='Không chép được, hãy chụp màn hình';});});}
ds.forEach(function(f){f.addEventListener('submit',function(e){f.querySelectorAll('.hien').forEach(function(h){
var o=document.getElementById(h.getAttribute('aria-controls'));if(o)o.type='password';});
var b=f.querySelector('button[type=submit]');if(!b)return;
if(b.disabled){e.preventDefault();return;}b.dataset.goc=b.textContent;b.textContent=b.dataset.cho||'Đang xử lý…';
b.setAttribute('aria-busy','true');setTimeout(function(){b.disabled=true;},0);});});
document.querySelectorAll('.o[aria-invalid=true]').forEach(function(o){o.addEventListener('input',function(){
if(!o.getAttribute('aria-invalid'))return;var f=o.form;f.querySelectorAll('.o[aria-invalid]').forEach(function(x){
x.removeAttribute('aria-invalid');var d=(x.getAttribute('aria-describedby')||'').split(' ').filter(function(k){
var e=document.getElementById(k);return !(e&&e.classList.contains('loi'));}).join(' ');
if(d)x.setAttribute('aria-describedby',d);else x.removeAttribute('aria-describedby');});
f.querySelectorAll('.loi').forEach(function(l){l.hidden=true;});});});
addEventListener('pageshow',function(e){if(e.persisted)mo();});})();
"""


def _e(s) -> str:
    return html.escape(str(s or ""), quote=True)


def _ten() -> str:
    return _e(os.environ.get("TEN_TRO_LY", "AiiRob"))


def _khung(than: str, chan: bool = True, tab: str = "Đăng nhập", ai: str = "", rong: bool = False, phai: str = "") -> str:
    """Khung mọi trang: thanh trên (logo + tên + `ai` = pill trạng thái AI + `phai`), nội dung, chân trang.
    `rong` = trang tổng quan (880px); mặc định cột hẹp 440px cho một việc một màn."""
    cuoi = ('<footer><a href="/huong-dan" target="_blank" rel="noopener">Hướng dẫn</a> · '
            '<a href="/quyen-rieng-tu" target="_blank" rel="noopener">Quyền riêng tư</a> · '
            '<a href="/dieu-khoan" target="_blank" rel="noopener">Điều khoản</a></footer>') if chan else ""
    return (f'<!doctype html><html lang="vi"><head><meta charset="utf-8">'
            f'<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">'
            f'<meta name="referrer" content="no-referrer"><meta name="color-scheme" content="light dark">'
            f'{ICON_HEAD}'
            f'<title>{_e(tab)} — {_ten()}</title>{gd.FONT}<style>{CSS}</style></head>'
            f'<body{" class=rong" if rong else ""}><header class="tren"><a href="/" aria-label="{_ten()} — trang chủ">{LOGO}</a>'
            f'<a class="ten-sp" href="/">{_ten()}</a><span class="phai">{phai}{ai}</span></header>'
            f'<main>{than}</main>{cuoi}<script>{JS_GUI}{gd.JS_CHEP}</script></body></html>')


def _an(y: dict) -> str:
    return "".join(f'<input type="hidden" name="{TEN_FORM.get(k, k)}" value="{_e(y.get(k))}">' for k in GIU)


def _tieu_de(y: dict) -> str:
    return (f'<h1>Đăng nhập {_ten()}</h1>'
            '<p class="phu">Tài khoản của phụ huynh — con học bằng hồ sơ trong tài khoản này, không cần tài khoản riêng. '
            'Chưa có tài khoản? Đăng ký ngay bên dưới.</p>')


def o_mat_khau(id_: str, ten: str, them: str = "") -> str:
    """Ô mật khẩu kèm nút Hiện/Ẩn (#49). Nút `hidden` sẵn, JS mới bật: không JS thì không có nút chết."""
    return (f'<div class="mk"><input id="{id_}" class="o" name="{ten}" type="password" required maxlength="128" '
            f'autocomplete="current-password" placeholder="Nhập mật khẩu"{them}>'
            f'<button type="button" class="hien" hidden aria-controls="{id_}" aria-pressed="false" '
            'aria-label="Hiện mật khẩu">Hiện</button></div>')


def _bao(loi: str, id_: str = "loi", goi_y: str = "") -> str:
    if not loi:
        return ""
    loi = loi.strip()
    loi += "" if loi[-1:] in ".!?…" else "."
    return f'<div class="loi" id="{id_}" role="alert">{_e(loi)}{(" " + _e(goi_y)) if goi_y else ""}</div>'


def _o(id_: str, sai: str, nhay: str, mo_ta: str = "") -> str:
    """Thuộc tính lỗi cho một ô (#47): `sai` = id hộp lỗi của form chứa ô (rỗng = form không lỗi),
    `nhay` = id ô nhận focus. autofocus CHỈ khi đang báo lỗi: mở trang mà bật bàn phím ngay thì
    Android che mất tiêu đề, trình đọc màn hình bỏ qua luôn tiêu đề."""
    ds = " ".join(x for x in (sai, mo_ta) if x)
    a = (' aria-invalid="true"' if sai else "") + (f' aria-describedby="{ds}"' if ds else "")
    return a + (" autofocus" if sai and nhay == id_ else "")


def _mo(nhan: str, than: str, mo: bool = False) -> str:
    """Đường đăng nhập phụ: một nút viền, bấm mới mở form (không cần JS)."""
    return f'<details{" open" if mo else ""}><summary>{MO_RONG}{nhan}</summary>{than}</details>'


def _form_ma(y: dict, loi: str = "", ma: str = "") -> str:
    """Mã GIÁO VIÊN (10 ký tự) — đường lui của giáo viên cũ. Mã học viên đã bỏ hẳn (Thanh 18/10)."""
    sai = "loi-ma" if loi else ""
    return (f'<form method="post" action="/authorize">{_an(y)}<input type="hidden" name="buoc" value="ma">'
            + _bao(loi, "loi-ma", "Kiểm lại từng ký tự, hoặc hỏi quản trị AiiLab.")
            + '<label for="ma">Mã giáo viên</label>'
            '<input id="ma" class="o ma" name="ma" type="text" required maxlength="20" autocomplete="off" '
            f'autocapitalize="characters" spellcheck="false" placeholder="Nhập mã giáo viên" inputmode="text" value="{_e(ma)}"'
            f'{_o("ma", sai, "ma")}>'
            '<button type="submit" data-cho="Đang kiểm mã…">Tiếp tục bằng mã</button></form>')


def form_dang_ky(action: str, an: str = "", loi: str = "", giu: dict | None = None) -> str:
    """Phụ huynh tự ĐĂNG KÝ: tên + email hoặc SĐT + mật khẩu (Thanh 18/10 tối). Dùng ở màn ChatGPT/Claude (/authorize) và
    web /dang-nhap. SĐT: một bước. Email: gửi mã 6 số rồi hiện `_form_ma_email` (`giu["cho_ma"]`, #310)."""
    giu = giu or {}
    if giu.get("cho_ma"):
        return _form_ma_email(action, an, loi, giu)
    sai = "loi-dk" if loi else ""
    l = loi.lower()
    nhay = "dk_ten" if "tên" in l else "dk_mk" if "mật khẩu" in l else "dk_dd"
    return (f'<form method="post" action="{action}">{an}<input type="hidden" name="buoc" value="dang_ky">'
            + _bao(loi, "loi-dk")
            + '<label for="dk_ten">Tên phụ huynh</label>'
            '<input id="dk_ten" class="o" name="ten" type="text" required maxlength="60" autocomplete="name" '
            f'placeholder="Ví dụ: Nguyễn Thị Lan" value="{_e(giu.get("ten"))}"{_o("dk_ten", sai, nhay)}>'
            '<label for="dk_dd">Email hoặc số điện thoại</label>'
            '<input id="dk_dd" class="o" name="dinh_danh" type="text" required maxlength="120" autocomplete="username" '
            f'autocapitalize="none" spellcheck="false" inputmode="email" placeholder="ten@gmail.com hoặc 0912 345 678" '
            f'value="{_e(giu.get("dinh_danh"))}"{_o("dk_dd", sai, nhay)}>'
            '<label for="dk_mk">Đặt mật khẩu (từ 6 ký tự)</label>'
            + o_mat_khau("dk_mk", "mat_khau", _o("dk_mk", sai, nhay)).replace(
                'autocomplete="current-password"', 'autocomplete="new-password" minlength="6"')
            + '<button type="submit" data-cho="Đang tạo tài khoản…">Tạo tài khoản phụ huynh</button>'
            '<p class="ghi">Tài khoản dành cho phụ huynh/người lớn. Con từ 13 tuổi học bằng hồ sơ trong tài khoản này.</p></form>')


def _form_ma_email(action: str, an: str, loi: str, giu: dict) -> str:
    """Bước 2 đăng ký bằng email: mã 6 số trong thư + mật khẩu (không điền lại mật khẩu đã gõ ở bước 1 vào HTML)."""
    sai = "loi-dk" if loi else ""
    nhay = "dk_mk" if "mật khẩu" in loi.lower() else "dk_ma"
    an += (f'<input type="hidden" name="buoc" value="dang_ky"><input type="hidden" name="ten" value="{_e(giu.get("ten"))}">'
           f'<input type="hidden" name="dinh_danh" value="{_e(giu.get("dinh_danh"))}">')
    return (f'<form method="post" action="{action}">{an}' + _bao(loi, "loi-dk")
            + f'<p class="phu" role="status">AiiRob đã gửi thư tới <b>{_e(giu.get("dinh_danh"))}</b>. Nhập mã 6 số trong thư để tạo tài khoản. '
            'Không thấy thư thì xem mục Thư rác.</p>'
            '<label for="dk_ma">Mã xác nhận</label>'
            '<input id="dk_ma" class="o ma" name="ma_xn" type="text" required maxlength="6" pattern="[0-9]{6}" inputmode="numeric" '
            f'autocomplete="one-time-code" placeholder="6 chữ số"{_o("dk_ma", sai, nhay)}>'
            '<label for="dk_mk">Nhập lại mật khẩu (từ 6 ký tự)</label>'
            + o_mat_khau("dk_mk", "mat_khau", _o("dk_mk", sai, nhay)).replace(
                'autocomplete="current-password"', 'autocomplete="new-password" minlength="6"')
            + '<button type="submit" data-cho="Đang tạo tài khoản…">Tạo tài khoản phụ huynh</button></form>'
            f'<form method="post" action="{action}">{an}<button type="submit" class="nut-phu" data-cho="Đang gửi…">Gửi lại mã</button></form>')


def _form_tk(y: dict, ten_dn: str = "", loi: str = "") -> str:
    sai = "loi-tk" if loi else ""
    nhay = "mat_khau" if ten_dn else "ten_dn"
    return (f'<form method="post" action="/authorize">{_an(y)}<input type="hidden" name="buoc" value="tk">'
            + _bao(loi, "loi-tk")
            + '<label for="ten_dn">Email hoặc số điện thoại</label>'
            f'<input id="ten_dn" class="o" name="ten_dn" type="text" required maxlength="120" autocomplete="username" '
            f'autocapitalize="none" spellcheck="false" placeholder="Email, SĐT (giáo viên: tên đăng nhập)" value="{_e(ten_dn)}"'
            f'{_o("ten_dn", sai, nhay)}>'
            '<label for="mat_khau">Mật khẩu</label>'
            + o_mat_khau("mat_khau", "mat_khau", _o("mat_khau", sai, nhay))
            + '<button type="submit" data-cho="Đang đăng nhập…">Đăng nhập</button></form>')


def nhap_ma(y: dict, loi="", nho: dict | None = None, mo_dk: bool = False, ten_dn: str = "",
            cho: str = "", giu: dict | None = None) -> str:
    """Màn đăng nhập duy nhất trong ChatGPT/Claude (Thanh 18/10 tối): PHỤ HUYNH đăng nhập hoặc ĐĂNG KÝ ngay tại đây
    (kho ChatGPT từ chối app bắt đăng ký ở nơi khác) — Google/Facebook (nếu có env), email/SĐT + mật khẩu. Giáo viên dùng
    cùng ô đăng nhập (tên đăng nhập) hoặc «mã giáo viên» trong phần gập. `nho` = trình duyệt đã nhớ người: một nút là xong.

    `cho` = lỗi thuộc form nào: "tk", "dk", "ma"; rỗng = lỗi chung, hiện ở đầu (#47). Lỗi nằm NGAY TRONG form bị sai,
    form đó mở ra, giá trị đã gõ (`giu`, trừ mật khẩu) điền lại."""
    import dang_nhap_mxh
    giu = giu or {}
    cho = cho or ("dk" if mo_dk else "tk" if ten_dn else "")
    l_ = {cho: loi} if cho else {}
    chung = "" if cho else _bao(loi)
    tiep = "/authorize?" + urllib.parse.urlencode({TEN_FORM.get(k, k): str(y[k]) for k in GIU if y.get(k)})
    mxh = dang_nhap_mxh.nut(tiep)
    dk = _mo("Chưa có tài khoản? Đăng ký phụ huynh", form_dang_ky("/authorize", _an(y), l_.get("dk", ""), giu), cho == "dk")
    gv = ('<p class="ghi" style="margin:18px 0 6px">Giáo viên</p>'
          + _mo("Giáo viên có mã giáo viên? Dùng mã", _form_ma(y, l_.get("ma", ""), giu.get("ma", "")), cho == "ma"))
    tk = _form_tk(y, ten_dn, l_.get("tk", ""))
    if nho:
        ten = str(nho["ten"] or "")
        than = (_tieu_de(y) + chung
                + f'<div class="nguoi"><span class="vong-ten">{_e(ten[:1].upper() or "?")}</span>'
                f'<span><b>{_e(ten)}</b><small>Đã đăng nhập trên trình duyệt này</small></span></div>'
                + f'<form method="post" action="/authorize">{_an(y)}<input type="hidden" name="buoc" value="nho">'
                f'<button type="submit" data-cho="Đang tiếp tục…">Tiếp tục với tên {_e(ten)}</button></form>'
                + '<div class="chia">hoặc</div>'
                + _mo("Đăng nhập tài khoản khác", mxh + tk, cho == "tk")
                + dk + gv)
    else:
        than = _tieu_de(y) + chung + mxh + tk + dk + gv
    return _khung(than)


def nhap_ma_gv(y: dict, loi="", ma: str = "") -> str:
    """Đăng nhập SOẠN BÀI (#40): ChatGPT hoặc Claude Code của giáo viên xin quyền vào /mcp-soan."""
    sai = "loi" if loi else ""
    return _khung(
        f'<h1>{_ten()} — soạn bài</h1>'
        '<p class="phu">Trợ lý AI của bạn xin quyền soạn và sửa khoá học thay bạn.</p>'
        + f'<form method="post" action="/authorize">{_an(y)}<input type="hidden" name="buoc" value="gv">' + _bao(loi)
        + '<label for="ma">Mã giáo viên</label>'
        '<input id="ma" class="o ma" name="ma" type="text" required maxlength="20" autocomplete="off" '
        f'autocapitalize="characters" spellcheck="false" placeholder="Nhập mã giáo viên" value="{_e(ma)}"{_o("ma", sai, "ma")}>'
        '<button type="submit" data-cho="Đang kiểm mã…">Cho phép</button></form>'
        '<p class="ghi">Mã giáo viên do quản trị viên AiiRob cấp. Chỉ cho phép ứng dụng bạn vừa tự kết nối.</p>',
        tab="Soạn bài")


def loi(thong_diep: str) -> str:
    return _khung(f'<div class="hinh-dau">{gd.robot("nghi", 76)}</div>'
                  f'<h1>Không mở được trang đăng nhập</h1><div class="loi">{_e(thong_diep)}</div>'
                  '<p>Việc tiếp theo: quay lại ChatGPT hoặc Claude, xoá kết nối AiiRob cũ rồi thêm lại theo '
                  '<a href="/huong-dan">hướng dẫn</a>. Vẫn lỗi thì gọi hotline 0707 678 469.</p>', tab="Lỗi kết nối")
