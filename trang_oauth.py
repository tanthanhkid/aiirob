"""HTML của trang đăng nhập OAuth: MỘT màn — mã học viên, hoặc một nút nếu trình duyệt đã nhớ người."""
import html
import os

GIU = ("client_id", "redirect_uri", "state", "code_challenge", "method", "response_type", "resource", "scope")
TEN_FORM = {"method": "code_challenge_method"}

# Kiểu Notion: nền phẳng, không thẻ bao, một cột hẹp, ô nhập mảnh, một nút xanh; đường đăng nhập
# phụ là nút viền (`details`) bấm mới mở. MỌI ô nhập đi chung một luật `.o` — trước đây CSS chỉ
# nhắm `input[type=text]` nên ô mật khẩu ra ô mặc định của trình duyệt.
CSS = """
:root{--nen:#fff;--chu:#37352f;--dam:#1f1e1b;--mo:#787774;--nhat:#9b9a97;--vien:rgba(55,53,47,.16);--vien-dam:rgba(55,53,47,.28);
--o:#fff;--lop:rgba(55,53,47,.06);--chinh:#2383e2;--chinh-dam:#0b6bcb;--chinh-chu:#fff;--vong:rgba(35,131,226,.28);
--loi:#c4302b;--loi-nen:#fdebec;--dung:#0f7b6c}
@media (prefers-color-scheme:dark){:root{--nen:#191919;--chu:#e6e6e4;--dam:#f5f5f4;--mo:#9b9b98;--nhat:#7d7d7a;
--vien:rgba(255,255,255,.13);--vien-dam:rgba(255,255,255,.24);--o:#202020;--lop:rgba(255,255,255,.055);
--chinh:#2f8ee8;--chinh-dam:#4a9ff0;--vong:rgba(47,142,232,.35);--loi:#ff7b72;--loi-nen:rgba(255,123,114,.12);--dung:#4dab9a}}
*{box-sizing:border-box}
html{-webkit-text-size-adjust:100%}
body{margin:0;min-height:100vh;background:var(--nen);color:var(--chu);
font:15px/1.5 Inter,ui-sans-serif,-apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,"Helvetica Neue",sans-serif;
-webkit-font-smoothing:antialiased;display:flex;flex-direction:column}
main{width:100%;max-width:352px;margin:0 auto;padding:max(48px,11vh) 16px 32px;flex:1}
.logo{width:44px;height:44px;margin:0 0 20px;display:block;color:var(--dam)}
h1{font-size:26px;line-height:1.2;font-weight:700;letter-spacing:-.02em;color:var(--dam);margin:0 0 6px}
p.phu{color:var(--mo);margin:0 0 28px;font-size:15px}
label{display:block;font-size:12px;font-weight:500;color:var(--mo);margin:14px 0 6px}
.o{width:100%;height:40px;padding:0 11px;border:1px solid var(--vien);border-radius:8px;background:var(--o);color:var(--chu);
font:inherit;font-size:15px;outline:none;transition:border-color .12s,box-shadow .12s;-webkit-appearance:none;appearance:none}
.o::placeholder{color:var(--nhat)}
.o:hover{border-color:var(--vien-dam)}
.o:focus{border-color:var(--chinh);box-shadow:0 0 0 3px var(--vong)}
.o.ma{letter-spacing:.12em;text-transform:uppercase;font-family:ui-monospace,SFMono-Regular,Menlo,monospace}
.o.ma::placeholder{letter-spacing:.12em}
button,.nut{display:flex;align-items:center;justify-content:center;width:100%;height:40px;margin-top:18px;padding:0 14px;border:0;
border-radius:8px;background:var(--chinh);color:var(--chinh-chu);font:inherit;font-size:15px;font-weight:500;cursor:pointer;
text-decoration:none;transition:background .12s}
button:hover,.nut:hover{background:var(--chinh-dam)}
button:focus-visible,.nut:focus-visible,summary:focus-visible{outline:none;box-shadow:0 0 0 3px var(--vong)}
.kq{min-height:20px;margin-top:6px;font-size:13px;color:var(--mo)}.kq.dung{color:var(--dung);font-weight:500}.kq.sai{color:var(--loi);font-weight:500}
.chia{display:flex;align-items:center;gap:12px;margin:26px 0 14px;color:var(--nhat);font-size:12px}
.chia::before,.chia::after{content:"";flex:1;height:1px;background:var(--vien)}
details{margin-top:8px}
summary{list-style:none;display:flex;align-items:center;justify-content:center;gap:8px;height:40px;padding:0 14px;
border:1px solid var(--vien);border-radius:8px;background:var(--o);color:var(--chu);font-size:14px;font-weight:500;cursor:pointer;
transition:background .12s;user-select:none}
summary::-webkit-details-marker{display:none}
summary:hover{background:var(--lop)}
summary svg{width:16px;height:16px;flex:none;color:var(--mo)}
details[open]>summary{background:var(--lop)}
details>form{padding:4px 0 6px}
details>form>label:first-of-type{margin-top:12px}
.loi{background:var(--loi-nen);color:var(--loi);padding:9px 12px;border-radius:8px;font-size:14px;margin:0 0 18px}
.nguoi{display:flex;align-items:center;gap:12px;padding:12px;border:1px solid var(--vien);border-radius:10px}
.vong-ten{width:36px;height:36px;border-radius:50%;flex:none;display:flex;align-items:center;justify-content:center;
background:var(--lop);color:var(--dam);font-weight:600;font-size:15px}
.nguoi b{display:block;color:var(--dam);font-weight:600}.nguoi small{color:var(--mo);font-size:13px}
.ma-lon{font:600 26px ui-monospace,SFMono-Regular,Menlo,monospace;letter-spacing:.14em;text-align:center;color:var(--dam);
margin:8px 0 4px;padding:18px 12px;border:1px dashed var(--vien-dam);border-radius:10px;user-select:all}
.ghi{color:var(--mo);font-size:13px;margin:22px 0 0;line-height:1.55}
footer{text-align:center;color:var(--nhat);font-size:12px;padding:0 16px 28px}
footer a,.ghi a{color:inherit;text-decoration:underline;text-decoration-color:var(--vien-dam);text-underline-offset:2px}
footer a:hover{color:var(--chu)}
"""

LOGO = ('<svg class="logo" viewBox="0 0 44 44" fill="none" aria-hidden="true">'
        '<rect x="2" y="2" width="40" height="40" rx="9" fill="var(--nen)" stroke="currentColor" stroke-width="3"/>'
        '<path d="M13.5 31 20.4 13h3.2l6.9 18h-3.6l-1.6-4.4h-6.6L17.1 31h-3.6Zm6.2-7.5h4.6L22 17.1l-2.3 6.4Z" fill="currentColor"/>'
        '</svg>')

MO_RONG = ('<svg viewBox="0 0 16 16" fill="none" aria-hidden="true"><path d="M8 3.5v9M3.5 8h9" stroke="currentColor" '
           'stroke-width="1.6" stroke-linecap="round"/></svg>')


def _e(s) -> str:
    return html.escape(str(s or ""), quote=True)


def _ten() -> str:
    return _e(os.environ.get("TEN_TRO_LY", "AiiRob"))


def _khung(than: str, chan: bool = True) -> str:
    cuoi = ('<footer><a href="/quyen-rieng-tu" target="_blank" rel="noopener">Quyền riêng tư</a> · '
            '<a href="/dieu-khoan" target="_blank" rel="noopener">Điều khoản</a></footer>') if chan else ""
    return (f'<!doctype html><html lang="vi"><head><meta charset="utf-8">'
            f'<meta name="viewport" content="width=device-width,initial-scale=1">'
            f'<meta name="referrer" content="no-referrer"><meta name="color-scheme" content="light dark">'
            f'<title>{_ten()} — Đăng nhập</title><style>{CSS}</style></head>'
            f'<body><main>{LOGO}{than}</main>{cuoi}</body></html>')


def _an(y: dict) -> str:
    return "".join(f'<input type="hidden" name="{TEN_FORM.get(k, k)}" value="{_e(y.get(k))}">' for k in GIU)


def _tieu_de(y: dict) -> str:
    return (f'<h1>Đăng nhập {_ten()}</h1>'
            f'<p class="phu">Kết nối với {_e(y.get("ten_client") or "ChatGPT")}.</p>')


def _bao(loi: str) -> str:
    return f'<div class="loi" role="alert">{_e(loi)}</div>' if loi else ""


def _mo(nhan: str, than: str, mo: bool = False) -> str:
    """Đường đăng nhập phụ: một nút viền, bấm mới mở form (không cần JS)."""
    return f'<details{" open" if mo else ""}><summary>{MO_RONG}{nhan}</summary>{than}</details>'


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
            '<input id="ma" class="o ma" name="ma" type="text" required maxlength="20" autocomplete="off" '
            'autocapitalize="characters" spellcheck="false" placeholder="ABCD-EFGH" inputmode="text">'
            '<div id="kq" class="kq" aria-live="polite"></div>'
            '<button type="submit">Tiếp tục bằng mã</button></form>')


def _form_lop(y: dict) -> str:
    return (f'<form method="post" action="/authorize">{_an(y)}<input type="hidden" name="buoc" value="lop">'
            '<label for="ma_lop">Mã lớp</label>'
            '<input id="ma_lop" class="o ma" name="ma_lop" type="text" required maxlength="20" autocomplete="off" '
            'autocapitalize="characters" spellcheck="false" placeholder="ABCD-EFGH">'
            '<label for="ten">Tên của bạn</label>'
            '<input id="ten" class="o" name="ten" type="text" required maxlength="60" autocomplete="name" '
            'placeholder="Nguyễn Văn An">'
            '<button type="submit">Vào lớp</button></form>')


def da_vao_lop(ten: str, ma: str, url_tiep: str) -> str:
    """Màn sau khi tự vào lớp: cho học viên chép mã cá nhân rồi mới quay về ChatGPT."""
    return _khung(f'<h1>Chào {_e(ten)}, bạn đã vào lớp</h1>'
                  '<p class="phu">Đây là mã học viên của riêng bạn. Lưu lại: lần sau đăng nhập ở máy khác sẽ cần.</p>'
                  f'<div class="ma-lon">{_e(ma)}</div>'
                  f'<a class="nut" href="{_e(url_tiep)}">Tiếp tục về ChatGPT</a>')


def _form_tk(y: dict, ten_dn: str = "") -> str:
    return (f'<form method="post" action="/authorize">{_an(y)}<input type="hidden" name="buoc" value="tk">'
            '<label for="ten_dn">Tên đăng nhập</label>'
            f'<input id="ten_dn" class="o" name="ten_dn" type="text" required maxlength="32" autocomplete="username" '
            f'autocapitalize="none" spellcheck="false" placeholder="Nhập tên đăng nhập" value="{_e(ten_dn)}"'
            f'{"" if ten_dn else " autofocus"}>'
            '<label for="mat_khau">Mật khẩu</label>'
            '<input id="mat_khau" class="o" name="mat_khau" type="password" required maxlength="128" '
            f'autocomplete="current-password" placeholder="Nhập mật khẩu"{" autofocus" if ten_dn else ""}>'
            '<button type="submit">Đăng nhập</button></form>')


def nhap_ma(y: dict, loi="", nho: dict | None = None, mo_lop: bool = False, ten_dn: str = "") -> str:
    """Màn đăng nhập duy nhất, cho cả học viên lẫn giáo viên (#42): tên đăng nhập + mật khẩu, hệ
    thống tự biết vai. `nho` = người trình duyệt này đã từng vào (cookie): một nút là xong. Mã học
    viên / mã giáo viên / mã lớp lui vào phần gập — đường lui cho người đang dùng mã."""
    phu = (_mo("Đăng nhập bằng mã học viên / giáo viên", _form_ma(y))
           + _mo("Lần đầu vào học? Nhập mã lớp", _form_lop(y), mo_lop))
    if nho:
        ten = str(nho["ten"] or "")
        than = (_tieu_de(y) + _bao(loi)
                + f'<div class="nguoi"><span class="vong-ten">{_e(ten[:1].upper() or "?")}</span>'
                f'<span><b>{_e(ten)}</b><small>Đã đăng nhập trên trình duyệt này</small></span></div>'
                + f'<form method="post" action="/authorize">{_an(y)}<input type="hidden" name="buoc" value="nho">'
                f'<button type="submit">Tiếp tục với tên {_e(ten)}</button></form>'
                + '<div class="chia">hoặc</div>'
                + _mo("Đăng nhập tài khoản khác", _form_tk(y, ten_dn), bool(ten_dn or loi))
                + phu)
    else:
        than = (_tieu_de(y) + _bao(loi) + _form_tk(y, ten_dn) + '<div class="chia">hoặc</div>' + phu
                + '<p class="ghi">Tài khoản do người phụ trách lớp hoặc quản trị viên cấp. Học viên và giáo viên '
                'dùng chung màn này, hệ thống tự nhận ra bạn.</p>')
    return _khung(than + f"<script>{JS_KIEM}</script>")


def nhap_ma_gv(y: dict, loi="") -> str:
    """Đăng nhập SOẠN BÀI (#40): ChatGPT hoặc Claude Code của giáo viên xin quyền vào /mcp-soan."""
    return _khung(
        f'<h1>{_ten()} — soạn bài</h1>'
        f'<p class="phu">{_e(y.get("ten_client") or "Ứng dụng")} xin quyền soạn và sửa khoá học thay bạn.</p>' + _bao(loi)
        + f'<form method="post" action="/authorize">{_an(y)}<input type="hidden" name="buoc" value="gv">'
        '<label for="ma">Mã giáo viên</label>'
        '<input id="ma" class="o ma" name="ma" type="text" required maxlength="20" autocomplete="off" '
        'autocapitalize="characters" spellcheck="false" placeholder="ABCDE-FGHJK" autofocus>'
        '<button type="submit">Cho phép</button></form>'
        '<p class="ghi">Mã giáo viên do quản trị viên AiiRob cấp. Chỉ cho phép ứng dụng bạn vừa tự kết nối.</p>')


def loi(thong_diep: str) -> str:
    return _khung(f'<h1>Không mở được trang đăng nhập</h1><p class="phu">Hãy quay lại ChatGPT và kết nối lại plugin.</p>'
                  f'<div class="loi">{_e(thong_diep)}</div>')
