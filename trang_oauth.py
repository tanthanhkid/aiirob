"""HTML của trang đăng nhập OAuth: MỘT màn — mã học viên, hoặc một nút nếu trình duyệt đã nhớ người."""
import html
import os
import secrets

GIU = ("client_id", "redirect_uri", "state", "code_challenge", "method", "response_type", "resource", "scope")
TEN_FORM = {"method": "code_challenge_method"}

# Kiểu Notion: nền phẳng, không thẻ bao, một cột hẹp, ô nhập mảnh, một nút xanh; đường đăng nhập
# phụ là nút viền (`details`) bấm mới mở. MỌI ô nhập đi chung một luật `.o` — trước đây CSS chỉ
# nhắm `input[type=text]` nên ô mật khẩu ra ô mặc định của trình duyệt.
# Ô nhập 16px: dưới 16px iOS tự phóng to cả trang khi chạm (#46). Vùng chạm 44px, cao theo
# nội dung (min-height) để nhãn dài xuống dòng ở khổ 320px không tràn.
# Màu đo 02/10 (#45): chữ nút 7,2 (tối 7,01); viền ô 3,37 (3,43); chữ phụ ≥ 4,8. Nút dùng xanh logo
# AiiLab `#2155a6`, không dùng xanh Notion `#2383e2` (3,88 — dưới 4,5). Viền mờ `--vien` chỉ để trang trí.
CSS = """
:root{--nen:#fff;--chu:#37352f;--dam:#1f1e1b;--mo:#6f6e69;--nhat:#73726e;--vien:rgba(55,53,47,.16);--vien-o:#8d8c88;
--o:#fff;--lop:#f2f2f1;--chinh:#2155a6;--chinh-dam:#1a4689;--chinh-chu:#fff;
--loi:#c4302b;--loi-nen:#fdebec;--dung:#0f7b6c}
@media (prefers-color-scheme:dark){:root{--nen:#191919;--chu:#e6e6e4;--dam:#f5f5f4;--mo:#a3a3a0;--nhat:#8f8f8c;
--vien:rgba(255,255,255,.13);--vien-o:#737370;--o:#202020;--lop:#262626;
--chinh:#5aa9f0;--chinh-dam:#7db9f2;--chinh-chu:#191919;--logo:brightness(0) invert(1);--loi:#ff7b72;--loi-nen:rgba(255,123,114,.12);--dung:#4dab9a}}
*{box-sizing:border-box}
[hidden]{display:none!important}
html{-webkit-text-size-adjust:100%}
body{margin:0;min-height:100vh;background:var(--nen);color:var(--chu);
font:15px/1.5 Inter,ui-sans-serif,-apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,"Helvetica Neue",sans-serif;
-webkit-font-smoothing:antialiased;display:flex;flex-direction:column}
main{width:100%;max-width:352px;margin:0 auto;padding:max(48px,11vh) 16px 32px;flex:1}
.logo{width:38px;height:44px;margin:0 0 22px;display:block;filter:var(--logo,none)}
h1{font-size:26px;line-height:1.2;font-weight:700;letter-spacing:-.02em;color:var(--dam);margin:0 0 6px}
p.phu{color:var(--mo);margin:0 0 28px;font-size:15px}
label{display:block;font-size:12px;font-weight:500;color:var(--mo);margin:14px 0 6px}
.o{width:100%;height:44px;padding:0 12px;border:1px solid var(--vien-o);border-radius:8px;background:var(--o);color:var(--chu);
font:inherit;font-size:16px;outline:none;transition:border-color .12s,box-shadow .12s;-webkit-appearance:none;appearance:none}
.o::placeholder{color:var(--nhat)}
.o:hover{border-color:var(--chu)}
.o:focus{border-color:var(--chinh);box-shadow:0 0 0 1px var(--chinh)}
.o.ma{letter-spacing:.12em;text-transform:uppercase;font-family:ui-monospace,SFMono-Regular,Menlo,monospace}
.o.ma::placeholder{letter-spacing:0;text-transform:none;font-family:inherit}
.o[aria-invalid=true]{border-color:var(--loi)}
.o[aria-invalid=true]:focus{box-shadow:0 0 0 1px var(--loi)}
button,.nut{display:flex;align-items:center;justify-content:center;width:100%;min-height:44px;margin-top:18px;padding:10px 14px;border:0;
border-radius:8px;background:var(--chinh);color:var(--chinh-chu);font:inherit;font-size:15px;font-weight:500;cursor:pointer;
text-decoration:none;transition:background .12s}
button:hover,.nut:hover{background:var(--chinh-dam)}
button:focus-visible,.nut:focus-visible,summary:focus-visible{outline:2px solid var(--chinh);outline-offset:2px}
.kq{min-height:20px;margin-top:6px;font-size:13px;color:var(--mo)}.kq.dung{color:var(--dung);font-weight:500}.kq.sai{color:var(--loi);font-weight:500}
.chia{display:flex;align-items:center;gap:12px;margin:26px 0 14px;color:var(--nhat);font-size:12px}
.chia::before,.chia::after{content:"";flex:1;height:1px;background:var(--vien)}
details{margin-top:8px}
summary{list-style:none;display:flex;align-items:center;justify-content:center;gap:8px;min-height:44px;padding:10px 14px;text-align:center;
border:1px solid var(--vien-o);border-radius:8px;background:var(--o);color:var(--chu);font-size:14px;font-weight:500;cursor:pointer;
transition:background .12s;user-select:none}
summary::-webkit-details-marker{display:none}
summary:hover{background:var(--lop)}
summary svg{width:16px;height:16px;flex:none;color:var(--mo);transition:transform .15s}
details[open]>summary svg{transform:rotate(180deg)}
.an{position:absolute;width:1px;height:1px;overflow:hidden;clip:rect(0 0 0 0);white-space:nowrap}
details[open]>summary{background:var(--lop)}
details>form{padding:4px 0 6px}
details>form>label:first-of-type{margin-top:12px}
details>form>.loi{margin:12px 0 0}
.loi{background:var(--loi-nen);color:var(--loi);padding:9px 12px;border-radius:8px;font-size:14px;margin:0 0 18px}
.nguoi{display:flex;align-items:center;gap:12px;padding:12px;border:1px solid var(--vien-o);border-radius:10px}
.vong-ten{width:36px;height:36px;border-radius:50%;flex:none;display:flex;align-items:center;justify-content:center;
background:var(--lop);color:var(--dam);font-weight:600;font-size:15px}
.nguoi b{display:block;color:var(--dam);font-weight:600}.nguoi small{color:var(--mo);font-size:13px}
.ma-lon{font:600 26px ui-monospace,SFMono-Regular,Menlo,monospace;letter-spacing:.14em;text-align:center;color:var(--dam);
margin:8px 0 4px;padding:18px 12px;border:1px dashed var(--vien-o);border-radius:10px;user-select:all}
.ghi{color:var(--mo);font-size:13px;margin:22px 0 0;line-height:1.55}
.mk{position:relative}.mk .o{padding-right:72px}
.hien{position:absolute;top:4px;right:4px;width:auto;min-height:36px;height:36px;margin:0;padding:0 12px;background:transparent;
color:var(--chinh);font-size:14px;font-weight:600;border-radius:6px}
.hien:hover{background:var(--lop)}
.nut-phu{background:var(--o);color:var(--chu);border:1px solid var(--vien-o);margin-top:12px}.nut-phu:hover{background:var(--lop)}
footer{text-align:center;color:var(--nhat);font-size:12px;padding:0 16px 28px}
footer a{display:inline-block;padding:8px 4px}
footer a,.ghi a{color:inherit;text-decoration:underline;text-decoration-color:var(--vien-o);text-underline-offset:2px}
footer a:hover{color:var(--chu)}
"""

# Logo AiiLab lấy từ aiilab.vn (/landing/aiilab-logo-blue.png), thu về 91×104 cho màn retina.
# Nhúng thẳng data URI: khỏi thêm route, khỏi khai thêm `includeFiles` trong vercel.json.
LOGO = ('<img class="logo" width="38" height="44" alt="AiiLab" '
        'src="data:image/png;base64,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">')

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


def _khung(than: str, chan: bool = True, tab: str = "Đăng nhập") -> str:
    cuoi = ('<footer><a href="/quyen-rieng-tu" target="_blank" rel="noopener">Quyền riêng tư</a> · '
            '<a href="/dieu-khoan" target="_blank" rel="noopener">Điều khoản</a></footer>') if chan else ""
    return (f'<!doctype html><html lang="vi"><head><meta charset="utf-8">'
            f'<meta name="viewport" content="width=device-width,initial-scale=1">'
            f'<meta name="referrer" content="no-referrer"><meta name="color-scheme" content="light dark">'
            f'<title>{_e(tab)} — {_ten()}</title><style>{CSS}</style></head>'
            f'<body><main>{LOGO}{than}</main>{cuoi}<script>{JS_GUI}</script></body></html>')


def _an(y: dict) -> str:
    return "".join(f'<input type="hidden" name="{TEN_FORM.get(k, k)}" value="{_e(y.get(k))}">' for k in GIU)


def _tieu_de(y: dict) -> str:
    return (f'<h1>Đăng nhập {_ten()}</h1>'
            f'<p class="phu">Để học cùng giáo viên AI {_ten()}.</p>')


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


# Trang báo lỗi điền lại mã vừa sai (#47). Lần chạy `ve()` lúc TẢI TRANG thì không hỏi lại /ma/kiem
# cho mã đó (#146): hỏi lại là đếm thêm một lần sai và hiện lời báo thứ hai dưới hộp lỗi của server.
JS_KIEM = """
(function(){var o=document.getElementById('ma'),kq=document.getElementById('kq'),doc=document.getElementById('kq-doc');if(!o||!doc)return;
function bao(t){doc.textContent=t;}
var CHU='ABCDEFGHJKLMNPQRSTUVWXYZ23456789',cuoi='',dau=true;
function ve(){var c=o.value.toUpperCase().replace(/[^A-Z0-9]/g,'').slice(0,10);
var h=c.length>8?c.slice(0,5)+'-'+c.slice(5):c.length>4?c.slice(0,4)+'-'+c.slice(4):c;if(o.value!==h)o.value=h;
if(dau&&o.getAttribute('aria-invalid')==='true'){cuoi=c;return;}
if(c.length>8){kq.className='kq';kq.textContent=c.length==10?'Mã giáo viên':'';cuoi='';return;}
if(c.length<8){kq.className='kq';kq.textContent=c.length?'Còn '+(8-c.length)+' ký tự':'';cuoi='';return;}
for(var i=0;i<8;i++){if(CHU.indexOf(c[i])<0){kq.className='kq sai';
kq.textContent='Mã không có chữ '+c[i]+(c[i]=='0'||c[i]=='O'?' (mã không dùng 0 và O)':c[i]=='1'||c[i]=='I'?' (mã không dùng 1 và I)':'');bao(kq.textContent);return;}}
if(c===cuoi)return;cuoi=c;kq.className='kq';kq.textContent='Đang kiểm…';
fetch('/ma/kiem',{method:'POST',body:new URLSearchParams({ma:c})}).then(function(r){return r.json()}).then(function(d){
if(c!==cuoi)return;if(d.ten){kq.className='kq dung';kq.textContent='✓ '+d.ten;bao('Mã đúng: '+d.ten);}
else{kq.className='kq sai';kq.textContent=d.loi||'Mã không đúng';bao(kq.textContent);}}).catch(function(){kq.className='kq';kq.textContent='';});}
o.addEventListener('input',function(){if(o.getAttribute('aria-invalid')){o.removeAttribute('aria-invalid');
o.setAttribute('aria-describedby','kq');var l=document.getElementById('loi-ma');if(l)l.hidden=true;}ve();});ve();dau=false;})();
"""


def _form_ma(y: dict, loi: str = "", ma: str = "") -> str:
    sai = "loi-ma" if loi else ""
    return (f'<form method="post" action="/authorize">{_an(y)}<input type="hidden" name="buoc" value="ma">'
            + _bao(loi, "loi-ma", "Kiểm lại từng ký tự, hoặc hỏi người phụ trách lớp.")
            + '<label for="ma">Mã học viên hoặc mã giáo viên</label>'
            '<input id="ma" class="o ma" name="ma" type="text" required maxlength="20" autocomplete="off" '
            f'autocapitalize="characters" spellcheck="false" placeholder="Nhập mã" inputmode="text" value="{_e(ma)}"'
            f'{_o("ma", sai, "ma", "kq")}>'
            '<div id="kq" class="kq"></div><span id="kq-doc" class="an" aria-live="polite"></span>'
            '<button type="submit" data-cho="Đang kiểm mã…">Tiếp tục bằng mã</button></form>')


def _form_lop(y: dict, loi: str = "", ma_lop: str = "", ten: str = "") -> str:
    sai = "loi-lop" if loi else ""
    nhay = "ten" if "tên" in loi else "ma_lop"
    return (f'<form method="post" action="/authorize">{_an(y)}<input type="hidden" name="buoc" value="lop">'
            f'<input type="hidden" name="lan" value="{secrets.token_urlsafe(16)}">'
            + _bao(loi, "loi-lop", "Hỏi người phụ trách lớp nếu chưa có mã." if "Mã lớp" in loi else "")
            + '<label for="ma_lop">Mã lớp</label>'
            '<input id="ma_lop" class="o ma" name="ma_lop" type="text" required maxlength="20" autocomplete="off" '
            f'autocapitalize="characters" spellcheck="false" placeholder="Nhập mã lớp" value="{_e(ma_lop)}"'
            f'{_o("ma_lop", sai, nhay)}>'
            '<label for="ten">Tên của bạn</label>'
            '<input id="ten" class="o" name="ten" type="text" required maxlength="60" autocomplete="name" '
            f'placeholder="Ví dụ: Nguyễn Văn An" value="{_e(ten)}"{_o("ten", sai, nhay)}>'
            '<button type="submit" data-cho="Đang vào lớp…">Vào lớp</button></form>')


def da_vao_lop(ten: str, ma: str, url_tiep: str) -> str:
    """Màn sau khi tự vào lớp: cho học viên chép mã cá nhân rồi mới quay về ChatGPT."""
    return _khung(f'<h1>Chào {_e(ten)}, bạn đã vào lớp</h1>'
                  '<p class="phu">Đây là mã học viên của riêng bạn. Lưu lại: lần sau đăng nhập ở máy khác sẽ cần.</p>'
                  f'<div class="ma-lon">{_e(ma)}</div>'
                  f'<button type="button" id="chep" class="nut-phu" hidden data-ma="{_e(ma)}">Sao chép mã</button>'
                  '<p class="ghi" style="margin-top:10px">Chụp màn hình lại cũng được.</p>'
                  f'<a class="nut" href="{_e(url_tiep)}">Tiếp tục học</a>', tab="Đã vào lớp")


def _form_tk(y: dict, ten_dn: str = "", loi: str = "") -> str:
    sai = "loi-tk" if loi else ""
    nhay = "mat_khau" if ten_dn else "ten_dn"
    return (f'<form method="post" action="/authorize">{_an(y)}<input type="hidden" name="buoc" value="tk">'
            + _bao(loi, "loi-tk")
            + '<label for="ten_dn">Tên đăng nhập</label>'
            f'<input id="ten_dn" class="o" name="ten_dn" type="text" required maxlength="32" autocomplete="username" '
            f'autocapitalize="none" spellcheck="false" placeholder="Nhập tên đăng nhập" value="{_e(ten_dn)}"'
            f'{_o("ten_dn", sai, nhay)}>'
            '<label for="mat_khau">Mật khẩu</label>'
            + o_mat_khau("mat_khau", "mat_khau", _o("mat_khau", sai, nhay))
            + '<button type="submit" data-cho="Đang đăng nhập…">Đăng nhập</button></form>')


def nhap_ma(y: dict, loi="", nho: dict | None = None, mo_lop: bool = False, ten_dn: str = "",
            cho: str = "", giu: dict | None = None) -> str:
    """Màn đăng nhập duy nhất, cho cả học viên lẫn giáo viên (#42): tên đăng nhập + mật khẩu, hệ
    thống tự biết vai. `nho` = người trình duyệt này đã từng vào (cookie): một nút là xong. Mã học
    viên / mã giáo viên / mã lớp lui vào phần gập — đường lui cho người đang dùng mã.

    `cho` = lỗi thuộc form nào: "tk", "ma", "lop"; rỗng = lỗi chung, hiện ở đầu (#47). Lỗi nằm
    NGAY TRONG form bị sai, form đó mở ra, giá trị đã gõ (`giu`, trừ mật khẩu) điền lại. Trước
    đây lỗi luôn ở đầu trang: sai mã thì phần gập đóng lại, mã mất, focus nhảy sang ô tên."""
    giu = giu or {}
    cho = cho or ("lop" if mo_lop else "tk" if ten_dn else "")
    l_ = {cho: loi} if cho else {}
    chung = "" if cho else _bao(loi)
    phu = (_mo("Dùng mã học viên hoặc giáo viên", _form_ma(y, l_.get("ma", ""), giu.get("ma", "")), cho == "ma")
           + _mo("Lần đầu vào học? Nhập mã lớp",
                 _form_lop(y, l_.get("lop", ""), giu.get("ma_lop", ""), giu.get("ten", "")), cho == "lop"))
    tk = _form_tk(y, ten_dn, l_.get("tk", ""))
    if nho:
        ten = str(nho["ten"] or "")
        than = (_tieu_de(y) + chung
                + f'<div class="nguoi"><span class="vong-ten">{_e(ten[:1].upper() or "?")}</span>'
                f'<span><b>{_e(ten)}</b><small>Đã đăng nhập trên trình duyệt này</small></span></div>'
                + f'<form method="post" action="/authorize">{_an(y)}<input type="hidden" name="buoc" value="nho">'
                f'<button type="submit" data-cho="Đang tiếp tục…">Tiếp tục với tên {_e(ten)}</button></form>'
                + '<div class="chia">hoặc</div>'
                + _mo("Đăng nhập tài khoản khác", tk, cho == "tk")
                + phu)
    else:
        than = (_tieu_de(y) + chung + tk + '<div class="chia">hoặc</div>' + phu
                + '<p class="ghi">Tài khoản do người phụ trách lớp hoặc quản trị viên cấp. Học viên và giáo viên '
                'dùng chung màn này, hệ thống tự nhận ra bạn.</p>')
    return _khung(than + f"<script>{JS_KIEM}</script>")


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
    return _khung(f'<h1>Không mở được trang đăng nhập</h1><p class="phu">Hãy quay lại ứng dụng trò chuyện và kết nối lại AiiRob.</p>'
                  f'<div class="loi">{_e(thong_diep)}</div>')
