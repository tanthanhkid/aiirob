"""Bộ giao diện chung của mọi trang web AiiRob (thiết kế lại 18/10 — Thanh: «theo tiêu chí Trinity, chuẩn Apple,
vẫn design system AiiLab, nhìn AI-native»). Một chỗ giữ token + thành phần; trang nào cũng lấy từ đây.

Luật (vault `Trinity software/Tiêu chí giao diện Trinity.md` + bài heyrico 18/10):
- Token AiiLab (`tokens.css`): nền kem `#FFF9F1`, mực navy `#0B1F3B`, indigo là màu của AI. Nút chính tô đặc navy,
  MỖI vùng một nút tô đặc; nút phụ viền; lựa chọn đang chọn tô nhạt indigo.
- Chữ người dùng: Nunito (AiiLab). Dữ liệu máy (trạng thái AI, mã, giờ, bằng chứng): chữ mono. Ghi chú tay: Patrick Hand.
- Màu đo bằng số (WCAG, đo 18/10): chữ 15,8 · chữ phụ 7,35 · chữ nhạt 4,76 · chữ AI trên nền AI 5,66 · xanh ok 5,29 ·
  vàng chờ 5,82 · đỏ lỗi 5,76 · viền ô nhập 3,37. Tối: chữ 15,6 · chữ nhạt 6,71 · AI 7,99.
- Vùng chạm ≥ 44px, ô nhập 16px (iOS khỏi phóng to), lề 16px trên điện thoại.
- Thành phần AI-native: `pill` trạng thái AI (chữ mono), `vach` tiến độ chia vạch, `chuoi` «AiiRob đã làm gì» (thẻ dọc nối
  đường mảnh, có bằng chứng), `ds_buoc` checklist «Bắt đầu i/n», `robot` minh hoạ vẽ tay (linh vật AiiRob), `trong` màn rỗng.
"""
import html
import pathlib

import icon_hang

LP = pathlib.Path(__file__).resolve().parent / "lp"

FONT = ('<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>'
        '<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Nunito:wght@400;600;700;800'
        '&family=Patrick+Hand&display=swap">')

CSS = """
:root{--nen:#FFF9F1;--the:#fff;--chu:#0B1F3B;--dam:#0B1F3B;--mo:#475467;--nhat:#667085;--vien:#ECE4D7;--vien-o:#8d8c88;
--o:#fff;--lop:#F6F0E6;--chinh:#0B1F3B;--chinh-dam:#1B3358;--chinh-chu:#fff;
--ai:#5443D6;--ai-nen:#EEEAFE;--ai-sang:#8B7CF6;--ok:#167357;--ok-nen:#E9F8F2;--cho:#8A5306;--cho-nen:#FFF4E5;
--loi:#B42318;--loi-nen:#FDECEC;--dung:#167357;--vang:#FBBF24;--coral:#FF6B5F;--teal:#14B8A6;
--mono:ui-monospace,"SF Mono",SFMono-Regular,Menlo,Consolas,monospace;--tay:"Patrick Hand","Comic Sans MS",cursive;
--bong:0 1px 2px rgba(11,31,59,.05)}
@media (prefers-color-scheme:dark){:root{--nen:#0E1420;--the:#161E2E;--chu:#E8ECF4;--dam:#F4F6FA;--mo:#B6BFCE;--nhat:#9AA5B8;
--vien:#273248;--vien-o:#6B778C;--o:#111827;--lop:#1D2638;--chinh:#E8ECF4;--chinh-dam:#fff;--chinh-chu:#0E1420;
--ai:#B4A9FF;--ai-nen:rgba(180,169,255,.14);--ok:#4FD1A5;--ok-nen:rgba(79,209,165,.12);--cho:#F5B95B;--cho-nen:rgba(245,185,91,.12);
--loi:#FF8A80;--loi-nen:rgba(255,138,128,.12);--dung:#4FD1A5;--logo:brightness(0) invert(1);--bong:none}}
*{box-sizing:border-box}
[hidden]{display:none!important}
html{-webkit-text-size-adjust:100%}
body{margin:0;min-height:100vh;background:var(--nen);color:var(--chu);
font:16px/1.55 Nunito,ui-rounded,-apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,sans-serif;
-webkit-font-smoothing:antialiased;display:flex;flex-direction:column}
a{color:inherit;text-decoration:underline;text-decoration-color:var(--vien-o);text-underline-offset:3px}
a:hover{text-decoration-color:currentColor}
.tren{display:flex;align-items:center;gap:10px;width:100%;max-width:var(--rong,440px);margin:0 auto;padding:16px 16px 0}
.tren .ten-sp{position:absolute;width:1px;height:1px;overflow:hidden;clip:rect(0 0 0 0);white-space:nowrap}
.tren .phai{margin-left:auto;display:flex;align-items:center;gap:8px;flex-wrap:wrap;justify-content:flex-end}
main{width:100%;max-width:var(--rong,440px);margin:0 auto;padding:28px 16px 40px;flex:1}
body.rong{--rong:880px}
.logo{width:auto;height:28px;display:block;filter:var(--logo,none)}
h1{font-size:28px;line-height:1.2;font-weight:800;letter-spacing:-.02em;color:var(--dam);margin:0 0 6px}
h2{font-size:19px;line-height:1.3;font-weight:800;color:var(--dam);margin:28px 0 10px}
h3{font-size:16px;font-weight:800;color:var(--dam);margin:18px 0 6px}
p{margin:0 0 12px}
main p,main li{max-width:72ch}
p.phu,.phu{color:var(--mo);font-size:15px}
p.phu{margin:0 0 22px}
.tay{font-family:var(--tay);font-size:19px;color:var(--ai);line-height:1.2}
label{display:block;font-size:14px;font-weight:700;color:var(--mo);margin:16px 0 6px}
.o{width:100%;height:46px;padding:0 14px;border:1px solid var(--vien-o);border-radius:12px;background:var(--o);color:var(--chu);
font:inherit;font-size:16px;outline:none;transition:border-color .12s,box-shadow .12s;-webkit-appearance:none;appearance:none}
.o::placeholder{color:var(--nhat)}
.o:hover{border-color:var(--chu)}
.o:focus{border-color:var(--ai);box-shadow:0 0 0 3px var(--ai-nen)}
.o.ma{letter-spacing:.12em;text-transform:uppercase;font-family:var(--mono)}
.o.ma::placeholder{letter-spacing:0;text-transform:none;font-family:inherit}
.o[aria-invalid=true]{border-color:var(--loi)}
.o[aria-invalid=true]:focus{box-shadow:0 0 0 3px var(--loi-nen)}
input[type=file].o{height:auto;padding:10px 12px;font-size:15px}
button,.nut{display:flex;align-items:center;justify-content:center;gap:8px;width:100%;min-height:48px;margin-top:18px;padding:12px 16px;border:0;
border-radius:12px;background:var(--chinh);color:var(--chinh-chu);font:inherit;font-size:16px;font-weight:800;cursor:pointer;
text-decoration:none;transition:background .12s,transform .06s}
button:hover,.nut:hover{background:var(--chinh-dam)}
button:active,.nut:active{transform:scale(.99)}
button:focus-visible,.nut:focus-visible,summary:focus-visible,a:focus-visible{outline:2px solid var(--ai);outline-offset:2px}
.nut-phu,button.nut-phu{background:var(--the);color:var(--chu);border:1px solid var(--vien-o);font-weight:700;margin-top:12px}
.nut-phu:hover,button.nut-phu:hover{background:var(--lop)}
.nut-chu{display:inline-flex;width:auto;min-height:44px;margin:0;padding:8px 4px;background:none;color:var(--mo);font-weight:700;
text-decoration:underline;text-decoration-color:var(--vien-o);text-underline-offset:3px}
.nut-chu:hover{background:none;color:var(--chu)}
.kq{min-height:20px;margin-top:6px;font-size:14px;color:var(--mo)}.kq.dung{color:var(--dung);font-weight:700}.kq.sai{color:var(--loi);font-weight:700}
.mxh{display:grid;gap:10px;margin-top:6px}.nut-mxh{display:flex;align-items:center;justify-content:center;gap:10px;min-height:48px;padding:10px 16px;border:1px solid var(--vien-o);border-radius:12px;background:var(--the);color:var(--chu);font-weight:700;text-decoration:none}.nut-mxh:hover{background:var(--lop)}
.chia{display:flex;align-items:center;gap:12px;margin:26px 0 14px;color:var(--nhat);font-size:14px}
.chia::before,.chia::after{content:"";flex:1;height:1px;background:var(--vien)}
details{margin-top:10px}
summary{list-style:none;display:flex;align-items:center;justify-content:center;gap:8px;min-height:48px;padding:10px 14px;text-align:center;
border:1px solid var(--vien-o);border-radius:12px;background:var(--the);color:var(--chu);font-size:15px;font-weight:700;cursor:pointer;
transition:background .12s;user-select:none}
summary::-webkit-details-marker{display:none}
summary:hover{background:var(--lop)}
summary svg{width:16px;height:16px;flex:none;color:var(--mo);transition:transform .15s}
details[open]>summary svg{transform:rotate(180deg)}
details[open]>summary{background:var(--lop)}
details>form{padding:4px 0 6px}
details>form>label:first-of-type{margin-top:12px}
details>form>.loi{margin:12px 0 0}
.an{position:absolute;width:1px;height:1px;overflow:hidden;clip:rect(0 0 0 0);white-space:nowrap}
.loi{background:var(--loi-nen);color:var(--loi);padding:10px 14px;border-radius:12px;font-size:15px;font-weight:600;margin:0 0 18px}
.ok{display:flex;gap:10px;align-items:flex-start;background:var(--ok-nen);color:var(--chu);padding:12px 14px;border-radius:12px;margin:14px 0 0}
.ok::before{content:"✓";color:var(--ok);font-weight:800}
.the{background:var(--the);border:1px solid var(--vien);border-radius:16px;padding:20px;margin-top:16px;box-shadow:var(--bong)}
.the>h2:first-child,.the>h3:first-child{margin-top:0}
.nguoi{display:flex;align-items:center;gap:12px;padding:12px 14px;border:1px solid var(--vien);border-radius:14px;background:var(--the)}
.vong-ten{width:38px;height:38px;border-radius:50%;flex:none;display:flex;align-items:center;justify-content:center;
background:var(--ai-nen);color:var(--ai);font-weight:800;font-size:16px}
.nguoi b{display:block;color:var(--dam);font-weight:800}.nguoi small{color:var(--mo);font-size:14px}
.ma-lon{font:600 26px var(--mono);letter-spacing:.14em;text-align:center;color:var(--dam);
margin:8px 0 4px;padding:18px 12px;border:1px dashed var(--vien-o);border-radius:14px;user-select:all;background:var(--the)}
.ghi{color:var(--mo);font-size:14px;margin:22px 0 0;line-height:1.55}
.mk{position:relative}.mk .o{padding-right:76px}
.hien{position:absolute;top:5px;right:5px;width:auto;min-height:36px;height:36px;margin:0;padding:0 12px;background:transparent;
color:var(--ai);font-size:14px;font-weight:800;border-radius:8px}
.hien:hover{background:var(--lop)}
footer{text-align:center;color:var(--nhat);font-size:14px;padding:0 16px 28px}
footer a{display:inline-block;padding:10px 6px}
code,pre{font:14px var(--mono)}
code{padding:2px 6px;border-radius:6px;background:var(--lop)}
pre{padding:12px 14px;white-space:pre-wrap;word-break:break-all;margin:8px 0;background:var(--lop);border-radius:12px}
table{border-collapse:collapse;width:100%;font-size:15px}
th,td{text-align:left;padding:10px;border-bottom:1px solid var(--vien);vertical-align:top}
th{font-size:13px;font-weight:700;color:var(--mo)}
.cuon{overflow-x:auto;-webkit-overflow-scrolling:touch}
/* ---- pill trạng thái AI: chữ mono, chấm màu ---- */
.pill{display:inline-flex;align-items:center;gap:7px;min-height:30px;padding:4px 12px 4px 10px;border:1px solid var(--vien);
border-radius:999px;background:var(--the);font:600 13px/1 var(--mono);color:var(--chu);white-space:nowrap}
.pill i{width:8px;height:8px;border-radius:50%;background:var(--nhat);flex:none}
.pill.p-ok i{background:#20B486}.pill.p-cho i{background:var(--vang);animation:nhip 1.4s ease-in-out infinite}
.pill.p-nghi i{background:var(--ai-sang);animation:nhip 1s ease-in-out infinite}.pill.p-loi i{background:var(--coral)}
.pill.p-ai{background:var(--ai-nen);border-color:transparent;color:var(--ai)}
@keyframes nhip{50%{opacity:.35;transform:scale(.7)}}
/* ---- thanh vạch tiến độ ---- */
.vach{display:flex;gap:3px;margin:8px 0 4px}.vach i{flex:1;height:8px;border-radius:2px;background:var(--lop);border:1px solid var(--vien)}
.vach i.da{background:var(--ai);border-color:var(--ai)}.vach i.nay{background:var(--vang);border-color:var(--vang)}
.so-may{font:600 13px var(--mono);color:var(--mo)}
/* ---- chuỗi «AiiRob đã làm gì» ---- */
.chuoi{list-style:none;margin:8px 0 0;padding:0;position:relative}
.chuoi li{position:relative;margin:0 0 10px 22px;padding:12px 14px;background:var(--the);border:1px solid var(--vien);border-radius:14px}
.chuoi li::before{content:"";position:absolute;left:-17px;top:20px;width:10px;height:10px;border-radius:50%;background:var(--the);
border:2px solid var(--ai)}
.chuoi li::after{content:"";position:absolute;left:-12px;top:34px;bottom:-12px;width:1px;background:var(--vien-o)}
.chuoi li:last-child::after{display:none}
.chuoi li.c-sap{background:transparent;border-style:dashed}.chuoi li.c-sap::before{border-color:var(--vien-o)}
.chuoi li.c-ok::before{background:var(--ai)}
.chuoi .nhan{display:inline-block;font:600 12px var(--mono);color:var(--ai);background:var(--ai-nen);padding:3px 8px;border-radius:6px;margin-bottom:6px}
.chuoi b{display:block;color:var(--dam);font-weight:800}.chuoi .mo{display:block;color:var(--mo);font-size:15px}
.bc{display:flex;flex-wrap:wrap;gap:6px;margin-top:8px}
.bc span{font:500 12.5px var(--mono);color:var(--mo);border:1px solid var(--vien);border-radius:6px;padding:3px 8px;background:var(--nen)}
/* ---- checklist «Bắt đầu i/n» ---- */
.ds-buoc{background:var(--the);border:1px solid var(--vien);border-radius:18px;padding:18px;box-shadow:var(--bong)}
.ds-buoc .dau{display:flex;align-items:baseline;justify-content:space-between;gap:12px}
.ds-buoc .dau b{font-weight:800;color:var(--dam)}
.ds-buoc ol{list-style:none;margin:12px 0 0;padding:0}
.ds-buoc li{display:flex;gap:12px;align-items:flex-start;padding:10px 0;border-top:1px solid var(--vien);color:var(--mo)}
.ds-buoc li:first-child{border-top:0}
.ds-buoc .dau-c{flex:none;width:24px;height:24px;margin-top:1px;border-radius:50%;border:2px dotted var(--vien-o);
display:flex;align-items:center;justify-content:center;font-size:13px;font-weight:800}
.ds-buoc li.xong .dau-c{border:0;background:var(--ai);color:#fff}
.ds-buoc li.xong .ten-b{text-decoration:line-through;text-decoration-color:var(--vien-o)}
.ds-buoc li.dang{display:block;color:var(--chu)}
.ds-buoc li.dang .hang{display:flex;gap:12px;align-items:center}
.ds-buoc li.dang .dau-c{border:2px solid var(--ai);color:var(--ai)}
.ds-buoc li.dang .ten-b{font-weight:800;color:var(--ai)}
.ds-buoc .mo-rong{padding:12px 0 4px}
.ds-buoc .mo-rong h1{font-size:24px}
/* ---- ô chép một chạm ---- */
.chep-o{margin:12px 0;border:1px solid var(--vien);border-radius:14px;background:var(--nen);overflow:hidden}
.chep-o .dau-chep{display:flex;align-items:center;justify-content:space-between;gap:8px;padding:6px 6px 6px 12px;
border-bottom:1px solid var(--vien);font:600 12px var(--mono);color:var(--mo)}
.chep-o code{display:block;padding:12px;background:none;font-size:14px;line-height:1.5;overflow-wrap:anywhere;white-space:pre-wrap;color:var(--chu)}
.chep-o button{width:auto;min-height:36px;margin:0;padding:6px 14px;font-size:14px;background:var(--the);color:var(--chu);
border:1px solid var(--vien-o);font-weight:800}
.chep-o button:hover{background:var(--lop)}
.chep-o.prompt code{font-family:inherit;font-size:15px}
/* ---- màn rỗng ---- */
.trong{text-align:center;padding:28px 16px;border:1px dashed var(--vien-o);border-radius:16px;background:var(--the)}
.trong .robot{margin:0 auto 8px}.trong b{display:block;color:var(--dam);font-size:17px}.trong p{color:var(--mo);margin:6px auto 0;max-width:36ch}
/* ---- minh hoạ ---- */
.robot{display:block;width:88px;height:88px;flex:none}
.robot .ang{transform-origin:60px 14px}
.robot.cho .bong-den{animation:nhip 1.2s ease-in-out infinite}
.hinh-dau{display:flex;align-items:flex-end;gap:14px;margin:0 0 6px}
.hinh-dau .tay{padding-bottom:12px}
/* ---- thẻ chọn (radio dạng thẻ) ---- */
.chon{display:flex;align-items:center;gap:12px;width:100%;min-height:60px;margin:10px 0 0;padding:12px 14px;text-align:left;
border:1px solid var(--vien);border-radius:14px;background:var(--the);color:var(--chu);font-weight:600;box-shadow:var(--bong)}
.chon:hover{background:var(--lop);border-color:var(--vien-o)}
.chon .bieu{flex:none;width:40px;height:40px;border-radius:12px;display:flex;align-items:center;justify-content:center;
background:var(--lop);font-size:20px;font-weight:800;color:var(--dam)}
.chon .chu-c{flex:1;min-width:0}.chon b{display:block;font-weight:800;color:var(--dam)}
.chon small{display:block;color:var(--mo);font-size:14px;font-weight:600}
.chon .mui{flex:none;color:var(--nhat);font-size:20px}
.chon.dang{background:var(--ai-nen);border-color:var(--ai)}.chon.dang .bieu{background:var(--ai);color:#fff}
.the-ngang{display:grid;gap:16px;align-items:start}
@media (min-width:760px){.the-ngang{grid-template-columns:1.25fr 1fr}}
.duoi{display:flex;flex-wrap:wrap;gap:4px 16px;margin-top:22px;color:var(--mo);font-size:15px}
.duoi a,.duoi button{color:var(--mo)}
.the-ai{border-color:var(--ai-nen);background:linear-gradient(180deg,var(--ai-nen),var(--the) 60%)}
@media (max-width:640px){h1{font-size:25px}main{padding-top:22px}.the{padding:16px}}
@media (prefers-reduced-motion:reduce){*{animation:none!important;transition:none!important}}
/* icon hãng (icon_hang.py) — Thanh 18/10: icon thật để nhận ra ngay công cụ */
.ic-hang{display:inline-flex;align-items:center;justify-content:center;flex:none;border-radius:24%;border:1px solid var(--vien);
 overflow:hidden;color:#0B0B0B}.ic-hang svg{width:68%;height:68%}
.ic-hang:has(> svg rect[fill="#1E1E1E"]){border:0}.ic-hang:has(> svg rect[fill="#1E1E1E"]) svg{width:100%;height:100%}
.ic-tron{display:inline-flex;flex:none;vertical-align:-3px}.ic-tron svg{width:100%;height:100%}
.chon .bieu:has(.ic-hang){background:none;width:auto;height:auto}
.ic-chu{white-space:nowrap}.ic-chu>.ic-tron,.ic-chu>.ic-em{margin-right:.3em}
"""

LOGO_SVG = None   # logo ở trang_oauth.LOGO (tệp lp/aiirob-logo-ngang.svg) — dùng chung, không nhân bản


def e(s) -> str:
    return html.escape(str(s if s is not None else ""), quote=True)


def pill(tt: str, chu: str, ic: str = "") -> str:
    """Trạng thái AI: tt ∈ ok (đã kết nối) · cho (đang chờ) · nghi (đang nghĩ) · tat (chưa kết nối) · loi.
    `ic` = mã icon hãng (icon_hang) đặt sau chấm trạng thái."""
    hinh = icon_hang.icon(ic, 16, o=False) if ic else ""
    return f'<span class="pill p-{tt}" role="status"><i aria-hidden="true"></i>{hinh}{e(chu)}</span>'


def pill_ket_noi(kn: dict | None) -> str:
    kn = kn or {}
    if kn.get("ts"):
        ten = kn.get("client") or "trợ lý AI"
        return pill("ok", "đã kết nối · " + ten, icon_hang.ma_theo_ten(ten) if kn.get("client") else "")
    return pill("tat", "chưa kết nối AI")


def vach(da: int, tong: int, so_vach: int = 30) -> str:
    """Tiến độ chia vạch (heyrico «14/25»): tối đa `so_vach` vạch tỉ lệ; vạch của hôm nay tô vàng."""
    tong = max(int(tong or 0), 1)
    da = max(0, min(int(da or 0), tong))
    n = min(tong, so_vach)
    to = round(da * n / tong)
    if da and not to:
        to = 1
    o = "".join(f'<i class="{"nay" if k == to - 1 and da < tong else "da" if k < to else ""}"></i>' for k in range(n))
    return f'<div class="vach" role="img" aria-label="{da} trên {tong}">{o}</div>'


def chuoi(muc: list[dict]) -> str:
    """«AiiRob đã làm gì»: mỗi mục {nhan, tieu, mo, bc: [..], tt: ok|sap}."""
    li = []
    for m in muc:
        bc = "".join(f"<span>{e(x)}</span>" for x in m.get("bc") or [] if x)
        li.append(f'<li class="c-{m.get("tt", "ok")}"><span class="nhan">{e(m["nhan"])}</span><b>{m["tieu"]}</b>'
                  + (f'<span class="mo">{m["mo"]}</span>' if m.get("mo") else "")
                  + (f'<span class="bc">{bc}</span>' if bc else "") + "</li>")
    return f'<ol class="chuoi">{"".join(li)}</ol>'


def ds_buoc(tieu: str, ten: list[str], dang: int, than: str) -> str:
    """Checklist «Bắt đầu i/n» (heyrico): bước xong tick + gạch ngang, bước đang làm mở rộng (`than`), bước sau vòng chấm."""
    n = len(ten)
    li = []
    for k, t in enumerate(ten):
        if k < dang:
            li.append(f'<li class="xong"><span class="dau-c" aria-hidden="true">✓</span><span class="ten-b">{e(t)}</span>'
                      '<span class="an">(xong)</span></li>')
        elif k == dang:
            li.append(f'<li class="dang" aria-current="step"><div class="hang"><span class="dau-c">{k + 1}</span>'
                      f'<span class="ten-b">{e(t)}</span></div><div class="mo-rong">{than}</div></li>')
        else:
            li.append(f'<li><span class="dau-c" aria-hidden="true"></span><span class="ten-b">{e(t)}</span></li>')
    return (f'<section class="ds-buoc"><div class="dau"><b>{e(tieu)}</b><span class="so-may">{min(dang, n)}/{n} xong</span></div>'
            f'{vach(min(dang, n), n, n)}<ol>{"".join(li)}</ol></section>')


def chep(gia_tri: str, nhan: str = "", prompt: bool = False, chinh: str = "") -> str:
    """Ô chép một chạm. `prompt=True`: câu nói cho AI (chữ thường), không thì lệnh/địa chỉ (chữ mono).
    `chinh` = chữ của nút CHÍNH tô đặc bên dưới (màn mà việc chính là «chép câu này»)."""
    nut = "" if chinh else f'<button type="button" class="chep" data-chep="{e(gia_tri)}">Chép</button>'
    o = (f'<div class="chep-o{" prompt" if prompt else ""}"><div class="dau-chep"><span>{e(nhan or ("câu nói cho AI" if prompt else "chép"))}</span>'
         f'{nut}</div><code>{e(gia_tri)}</code></div>')
    if chinh:
        o += f'<button type="button" class="chep chep-chinh" data-chep="{e(gia_tri)}" data-goc="{e(chinh)}">{e(chinh)}</button>'
    return o


def trong(tieu: str, loi: str, hanh_dong: str = "", hinh: str = "nghi") -> str:
    """Màn rỗng: minh hoạ + một câu nói chuyện gì + việc tiếp theo."""
    return f'<div class="trong">{robot(hinh)}<b>{e(tieu)}</b><p>{loi}</p>{hanh_dong}</div>'


def anh_tinh(ten: str) -> str:
    """Đường tới ảnh tĩnh `lp/<ten>.webp|.png` nếu có, không thì "". Ảnh minh hoạ/icon vai do master tạo (Thanh 18/10:
    bỏ robot SVG vẽ tay + emoji vai, thay bằng ảnh) — chưa có tệp thì nơi gọi giữ hình cũ làm dự phòng."""
    for duoi in (".webp", ".png"):
        if (LP / f"{ten}{duoi}").is_file():
            return f"/lp/{ten}{duoi}"
    return ""


def icon_vai(vai: str, du_phong: str = "", co: int = 22) -> str:
    """Icon vai (phu-huynh, giao-vien, quan-tri): ảnh `lp/vai-<vai>.webp|png` nếu đã có, không thì `du_phong` (emoji cũ)."""
    duong = anh_tinh(f"vai-{vai}")
    if duong:
        return (f'<img class="icon-vai" src="{duong}" width="{co}" height="{co}" alt="" '
                'style="vertical-align:-0.2em;display:inline-block">')
    return du_phong


def robot(kieu: str = "chao", co: int = 88) -> str:
    """Minh hoạ AiiRob vẽ tay (nét navy hơi lệch, màu pastel AiiLab) — linh vật AiiRob, không ảnh AI vô hồn.
    kieu: chao (vẫy tay) · cho (đèn ăng-ten nhấp nháy, đang chờ) · xong (pháo giấy) · nghi (tay chống cằm).
    Có ảnh `lp/robot-<kieu>.webp|png` (master tạo, Thanh 18/10 bỏ SVG vẽ tay) thì trả <img> cùng class `robot <kieu>`;
    chưa có tệp thì vẽ SVG cũ làm dự phòng."""
    duong = anh_tinh(f"robot-{kieu}") if kieu in ("chao", "cho", "xong", "nghi") else ""
    if duong:
        return (f'<img class="robot {e(kieu)}" src="{duong}" width="{co}" height="{co}" alt="" decoding="async" '
                f'style="width:{co}px;height:{co}px;object-fit:contain">')
    tay = {
        "chao": '<path d="M84 86c9-3 15-10 17-19" fill="none" stroke="#0B1F3B" stroke-width="2.6" stroke-linecap="round"/>'
                '<path d="M97 62c3-3 8-1 8 3s-3 6-6 6" fill="#fff" stroke="#0B1F3B" stroke-width="2.4" stroke-linecap="round"/>',
        "nghi": '<path d="M84 88c6 2 9-3 8-9" fill="none" stroke="#0B1F3B" stroke-width="2.6" stroke-linecap="round"/>',
        "xong": '<path d="M84 86c9-4 13-13 14-21" fill="none" stroke="#0B1F3B" stroke-width="2.6" stroke-linecap="round"/>'
                '<path d="M14 30l4 7M106 24l-5 6M100 46l7 1M20 52l-7 2" stroke="#FF6B5F" stroke-width="3" stroke-linecap="round"/>'
                '<path d="M30 18l3 3M92 14l2 4" stroke="#14B8A6" stroke-width="3" stroke-linecap="round"/>',
        "cho": '<path d="M84 88c7-1 11-6 11-12" fill="none" stroke="#0B1F3B" stroke-width="2.6" stroke-linecap="round"/>',
    }.get(kieu, "")
    return (f'<svg class="robot {e(kieu)}" width="{co}" height="{co}" viewBox="0 0 120 120" aria-hidden="true">'
            '<path d="M14 74c-5-27 16-47 46-47 31 0 50 18 46 46-3 26-22 39-46 39-26 0-42-13-46-38z" fill="#FFF1C9"/>'
            '<path d="M101 22l2.6 6.4 6.4 2.6-6.4 2.6-2.6 6.4-2.6-6.4-6.4-2.6 6.4-2.6z" fill="#FBBF24"/>'
            '<path d="M60 31c.5-6 .2-10-.4-14" fill="none" stroke="#0B1F3B" stroke-width="2.6" stroke-linecap="round"/>'
            '<circle class="bong-den" cx="59.6" cy="13" r="5.5" fill="#FF6B5F" stroke="#0B1F3B" stroke-width="2.2"/>'
            '<path d="M44 84c-1.5 8-1 15 .5 20 9 2 22 2 31 0 1.6-6 1.8-13 .4-20" fill="#fff" stroke="#0B1F3B" stroke-width="2.6" '
            'stroke-linejoin="round"/>'
            '<path d="M57 90l-3 6h5l-2 6 7-8h-5l2-4z" fill="#FBBF24" stroke="#0B1F3B" stroke-width="1.4" stroke-linejoin="round"/>'
            '<path d="M36 86c-7 2-11 8-12 15" fill="none" stroke="#0B1F3B" stroke-width="2.6" stroke-linecap="round"/>'
            + tay +
            '<path d="M31 40c10-7 48-8 58-.6 6.5 5 7.4 31 1.2 38.4-9.6 7.4-50 8-59 .8C25 72 25 46 31 40z" fill="#EEEAFE" '
            'stroke="#0B1F3B" stroke-width="2.6" stroke-linejoin="round"/>'
            '<path d="M28 52c-6 .5-6.5 10 0 10.5M92 52c6 .5 6.5 10 0 10.5" fill="none" stroke="#0B1F3B" stroke-width="2.4" '
            'stroke-linecap="round"/>'
            '<path d="M40 47.5c9-3 32-3.6 40 .2 3 3.4 3.2 17.2.2 20.4-8.4 3-32 3.2-40 .2-3.2-3.4-3.4-17.6-.2-20.8z" fill="#0B1F3B"/>'
            '<path d="M50 55.5v4.4M70 55.5v4.4" stroke="#7CF2D6" stroke-width="4.2" stroke-linecap="round"/>'
            '<path d="M53.5 63.4c4 2.8 9.5 2.8 13.4-.2" fill="none" stroke="#7CF2D6" stroke-width="2.6" stroke-linecap="round"/>'
            '<circle cx="40" cy="73" r="3" fill="#FF6B5F" opacity=".55"/><circle cx="80" cy="73" r="3" fill="#FF6B5F" opacity=".55"/>'
            '</svg>')


# Nút «Chép» cho mọi ô chép một chạm + màn chờ tự hỏi máy chủ (data-kiem) — dùng chung mọi trang.
JS_CHEP = """
document.querySelectorAll('button.chep').forEach(function(b){b.addEventListener('click',function(){
var v=b.dataset.chep,g=b.dataset.goc||'Chép',c=b.closest('.chep-o')||b.previousElementSibling,code=c&&c.querySelector('code');
(navigator.clipboard&&window.isSecureContext?navigator.clipboard.writeText(v):Promise.reject()).then(function(){b.textContent='Đã chép ✓';
setTimeout(function(){b.textContent=g},1800)}).catch(function(){if(!code)return;var r=document.createRange();r.selectNodeContents(code);
var s=getSelection();s.removeAllRanges();s.addRange(r);b.textContent='Bấm giữ để chép';});});});
(function(){var c=document.querySelector('[data-kiem]');if(!c)return;var u=c.dataset.kiem;
function hoi(){fetch(u,{credentials:'same-origin',cache:'no-store'}).then(function(r){return r.json()}).then(function(d){
if(d.ok){location.reload();}else{setTimeout(hoi,3000);}}).catch(function(){setTimeout(hoi,5000);});}setTimeout(hoi,3000);})();
"""
