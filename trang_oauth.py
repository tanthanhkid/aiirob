"""HTML của trang đăng nhập OAuth: MỘT màn — mã học viên, hoặc một nút nếu trình duyệt đã nhớ người."""
import html
import os

GIU = ("client_id", "redirect_uri", "state", "code_challenge", "method", "response_type", "resource", "scope")
TEN_FORM = {"method": "code_challenge_method"}

CSS = """
:root{--nen:#f6f7f9;--the:#fff;--chu:#16181d;--mo:#5b6270;--vien:#dfe3ea;--chinh:#0f7a5c;--chinh-chu:#fff;--loi:#b42318;--loi-nen:#fdecea}
@media (prefers-color-scheme:dark){:root{--nen:#101215;--the:#1a1d22;--chu:#eef0f3;--mo:#a2a9b6;--vien:#2c313a;--chinh:#34b98c;--chinh-chu:#08110d;--loi:#ffb4ab;--loi-nen:#3b1714}}
*{box-sizing:border-box}body{margin:0;background:var(--nen);color:var(--chu);font:16px/1.5 system-ui,-apple-system,"Segoe UI",Roboto,sans-serif}
main{max-width:440px;margin:0 auto;padding:32px 16px}
.the{background:var(--the);border:1px solid var(--vien);border-radius:14px;padding:24px}
h1{font-size:22px;margin:0 0 4px}p.phu{color:var(--mo);margin:0 0 20px;font-size:14px}
label{display:block;font-weight:600;font-size:14px;margin:16px 0 6px}
input[type=text]{width:100%;padding:11px 12px;border:1px solid var(--vien);border-radius:10px;background:var(--nen);color:var(--chu);font-size:16px}
.kq{min-height:22px;margin-top:8px;font-size:14px;color:var(--mo)}.kq.dung{color:var(--chinh);font-weight:600}.kq.sai{color:var(--loi);font-weight:600}
details{margin-top:18px}summary{cursor:pointer;color:var(--mo);font-size:14px}
button.phu{background:transparent;color:var(--chu);border:1px solid var(--vien)}
button{width:100%;margin-top:20px;padding:12px;border:0;border-radius:10px;background:var(--chinh);color:var(--chinh-chu);font-size:16px;font-weight:600;cursor:pointer}
.loi{background:var(--loi-nen);color:var(--loi);padding:10px 12px;border-radius:10px;font-size:14px;margin-bottom:8px}
.cuoi{color:var(--mo);font-size:12px;margin-top:16px;text-align:center}
.chao{margin:0 0 4px}
#ma{letter-spacing:.12em;text-transform:uppercase;font-family:ui-monospace,Menlo,monospace}
"""


def _e(s) -> str:
    return html.escape(str(s or ""), quote=True)


def _khung(than: str) -> str:
    ten = _e(os.environ.get("TEN_TRO_LY", "AiiRob"))
    return (f'<!doctype html><html lang="vi"><head><meta charset="utf-8">'
            f'<meta name="viewport" content="width=device-width,initial-scale=1">'
            f'<meta name="referrer" content="no-referrer">'
            f'<title>{ten} — Đăng nhập</title><style>{CSS}</style></head>'
            f'<body><main><div class="the">{than}</div></main></body></html>')


def _an(y: dict) -> str:
    return "".join(f'<input type="hidden" name="{TEN_FORM.get(k, k)}" value="{_e(y.get(k))}">' for k in GIU)


def _tieu_de(y: dict) -> str:
    return (f'<h1>{_e(os.environ.get("TEN_TRO_LY", "AiiRob"))}</h1>'
            f'<p class="phu">Kết nối với {_e(y.get("ten_client") or "ChatGPT")}.</p>')


JS_KIEM = """
(function(){var o=document.getElementById('ma'),kq=document.getElementById('kq');if(!o)return;
var CHU='ABCDEFGHJKLMNPQRSTUVWXYZ23456789',cuoi='';
function ve(){var c=o.value.toUpperCase().replace(/[^A-Z0-9]/g,'').slice(0,10);
var h=c.length>8?c.slice(0,5)+'-'+c.slice(5):c.length>4?c.slice(0,4)+'-'+c.slice(4):c;if(o.value!==h)o.value=h;
if(c.length>8){kq.className='kq';kq.textContent=c.length==10?'Mã giáo viên':'';cuoi='';return;}
if(c.length<8){kq.className='kq';kq.textContent=c.length?'Còn '+(8-c.length)+' ký tự':'';cuoi='';return;}
for(var i=0;i<8;i++){if(CHU.indexOf(c[i])<0){kq.className='kq sai';
kq.textContent='Mã không có chữ '+c[i]+(c[i]=='0'||c[i]=='O'?' (mã không dùng 0 và O)':c[i]=='1'||c[i]=='I'?' (mã không dùng 1 và I)':'');return;}}
if(c===cuoi)return;cuoi=c;kq.className='kq';kq.textContent='Đang kiểm…';
fetch('/ma/kiem',{method:'POST',body:new URLSearchParams({ma:c})}).then(function(r){return r.json()}).then(function(d){
if(c!==cuoi)return;if(d.ten){kq.className='kq dung';kq.textContent='✓ '+d.ten;}
else{kq.className='kq sai';kq.textContent=d.loi||'Mã không đúng';}}).catch(function(){kq.className='kq';kq.textContent='';});}
o.addEventListener('input',ve);ve();})();
"""


def _form_ma(y: dict) -> str:
    return (f'<form method="post" action="/authorize">{_an(y)}<input type="hidden" name="buoc" value="ma">'
            '<label for="ma">Mã học viên hoặc mã giáo viên</label>'
            '<input id="ma" name="ma" type="text" required maxlength="20" autocomplete="off" '
            'autocapitalize="characters" spellcheck="false" placeholder="ABCD-EFGH" inputmode="text">'
            '<div id="kq" class="kq" aria-live="polite"></div>'
            '<button type="submit">Tiếp tục</button></form>')


def _form_lop(y: dict, mo: bool) -> str:
    return (f'<details{" open" if mo else ""}><summary>Lần đầu vào học? Nhập mã lớp</summary>'
            f'<form method="post" action="/authorize">{_an(y)}<input type="hidden" name="buoc" value="lop">'
            '<label for="ma_lop">Mã lớp</label>'
            '<input id="ma_lop" name="ma_lop" type="text" required maxlength="20" autocomplete="off" '
            'autocapitalize="characters" spellcheck="false" placeholder="ABCD-EFGH">'
            '<label for="ten">Tên của bạn</label>'
            '<input id="ten" name="ten" type="text" required maxlength="60" autocomplete="name">'
            '<button type="submit" class="phu">Vào lớp</button></form></details>')


def _chan_trang() -> str:
    return ('<p class="cuoi"><a href="/quyen-rieng-tu" target="_blank" rel="noopener">Quyền riêng tư</a> · '
            '<a href="/dieu-khoan" target="_blank" rel="noopener">Điều khoản</a></p>')


def da_vao_lop(ten: str, ma: str, url_tiep: str) -> str:
    """Màn sau khi tự vào lớp: cho học viên chép mã cá nhân rồi mới quay về ChatGPT."""
    return _khung(f'<h1>Chào {_e(ten)}, bạn đã vào lớp</h1>'
                  '<p class="phu">Đây là mã học viên của riêng bạn. Lưu lại: lần sau đăng nhập ở máy khác sẽ cần.</p>'
                  f'<p style="font:700 28px ui-monospace,Menlo,monospace;letter-spacing:.12em;text-align:center;margin:18px 0">{_e(ma)}</p>'
                  f'<a href="{_e(url_tiep)}" style="display:block;text-align:center;margin-top:20px;padding:12px;border-radius:10px;'
                  'background:var(--chinh);color:var(--chinh-chu);font-weight:600;text-decoration:none">Tiếp tục về ChatGPT</a>'
                  + _chan_trang())


def _form_tk(y: dict, ten_dn: str = "") -> str:
    return (f'<form method="post" action="/authorize">{_an(y)}<input type="hidden" name="buoc" value="tk">'
            '<label for="ten_dn">Tên đăng nhập</label>'
            f'<input id="ten_dn" name="ten_dn" type="text" required maxlength="32" autocomplete="username" '
            f'autocapitalize="none" spellcheck="false" value="{_e(ten_dn)}">'
            '<label for="mat_khau">Mật khẩu</label>'
            '<input id="mat_khau" name="mat_khau" type="password" required maxlength="128" autocomplete="current-password">'
            '<button type="submit">Đăng nhập</button></form>')


def nhap_ma(y: dict, loi="", nho: dict | None = None, mo_lop: bool = False, ten_dn: str = "") -> str:
    """Màn đăng nhập duy nhất, cho cả học viên lẫn giáo viên (#42): tên đăng nhập + mật khẩu, hệ
    thống tự biết vai. `nho` = người trình duyệt này đã từng vào (cookie): một nút là xong. Mã học
    viên / mã giáo viên / mã lớp lui vào phần gập — đường lui cho người đang dùng mã."""
    bao = f'<div class="loi" role="alert">{_e(loi)}</div>' if loi else ""
    phu = ('<details><summary>Có mã học viên hoặc mã giáo viên?</summary>' + _form_ma(y) + '</details>'
           + _form_lop(y, mo_lop))
    if nho:
        than = (_tieu_de(y) + bao
                + f'<p class="chao">Xin chào, <b>{_e(nho["ten"])}</b>.</p>'
                + f'<form method="post" action="/authorize">{_an(y)}<input type="hidden" name="buoc" value="nho">'
                f'<button type="submit">Tiếp tục với tên {_e(nho["ten"])}</button></form>'
                + '<details><summary>Không phải bạn? Đăng nhập tài khoản khác</summary>' + _form_tk(y, ten_dn) + '</details>'
                + phu)
    else:
        than = (_tieu_de(y) + bao + _form_tk(y, ten_dn) + phu
                + '<p class="cuoi">Tài khoản do người phụ trách lớp hoặc quản trị viên cấp. Học viên và giáo viên '
                'dùng chung màn này — hệ thống tự nhận ra bạn.</p>')
    return _khung(than + _chan_trang() + f"<script>{JS_KIEM}</script>")


def nhap_ma_gv(y: dict, loi="") -> str:
    """Đăng nhập SOẠN BÀI (#40): ChatGPT hoặc Claude Code của giáo viên xin quyền vào /mcp-soan."""
    bao = f'<div class="loi" role="alert">{_e(loi)}</div>' if loi else ""
    return _khung(
        f'<h1>{_e(os.environ.get("TEN_TRO_LY", "AiiRob"))} — soạn bài</h1>'
        f'<p class="phu">{_e(y.get("ten_client") or "Ứng dụng")} xin quyền soạn và sửa khoá học thay bạn.</p>' + bao
        + f'<form method="post" action="/authorize">{_an(y)}<input type="hidden" name="buoc" value="gv">'
        '<label for="ma">Mã giáo viên</label>'
        '<input id="ma" name="ma" type="text" required maxlength="20" autocomplete="off" '
        'autocapitalize="characters" spellcheck="false" placeholder="ABCDE-FGHJK">'
        '<button type="submit">Cho phép</button></form>'
        '<p class="cuoi">Mã giáo viên do quản trị viên AiiRob cấp. Chỉ cho phép ứng dụng bạn vừa tự kết nối.</p>'
        + _chan_trang())


def loi(thong_diep: str) -> str:
    return _khung(f'<h1>Không mở được trang đăng nhập</h1><div class="loi">{_e(thong_diep)}</div>'
                  '<p class="phu">Hãy quay lại ChatGPT và kết nối lại plugin.</p>')
