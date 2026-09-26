"""HTML của trang đăng nhập OAuth: tên + mã truy cập + chọn sản phẩm."""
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
input[type=text],input[type=password]{width:100%;padding:11px 12px;border:1px solid var(--vien);border-radius:10px;background:var(--nen);color:var(--chu);font-size:16px}
fieldset{border:0;padding:0;margin:0}legend{font-weight:600;font-size:14px;margin:16px 0 6px;padding:0}
.sp{display:flex;gap:10px;align-items:flex-start;padding:12px;border:1px solid var(--vien);border-radius:10px;margin-bottom:8px;cursor:pointer}
.sp:has(input:checked){border-color:var(--chinh);box-shadow:0 0 0 1px var(--chinh)}
.sp input{margin-top:4px}.sp b{display:block}.sp small{color:var(--mo)}
button{width:100%;margin-top:20px;padding:12px;border:0;border-radius:10px;background:var(--chinh);color:var(--chinh-chu);font-size:16px;font-weight:600;cursor:pointer}
.loi{background:var(--loi-nen);color:var(--loi);padding:10px 12px;border-radius:10px;font-size:14px;margin-bottom:8px}
.cuoi{color:var(--mo);font-size:12px;margin-top:16px;text-align:center}
"""


def _e(s) -> str:
    return html.escape(str(s or ""), quote=True)


def _khung(than: str) -> str:
    ten = _e(os.environ.get("TEN_TRO_LY", "Luyện nói dulich"))
    return (f'<!doctype html><html lang="vi"><head><meta charset="utf-8">'
            f'<meta name="viewport" content="width=device-width,initial-scale=1">'
            f'<meta name="referrer" content="no-referrer">'
            f'<title>{ten} — Đăng nhập</title><style>{CSS}</style></head>'
            f'<body><main><div class="the">{than}</div></main></body></html>')


def dang_nhap(y: dict, ds_sp: list[dict], ten="", chon="", loi="") -> str:
    an = "".join(f'<input type="hidden" name="{TEN_FORM.get(k, k)}" value="{_e(y.get(k))}">' for k in GIU)
    if not chon and len(ds_sp) == 1:
        chon = ds_sp[0]["ma"]
    the_sp = "".join(
        f'<label class="sp"><input type="radio" name="san_pham" value="{_e(s["ma"])}" required'
        f'{" checked" if s["ma"] == chon else ""}><span><b>{_e(s["ten"])}</b>'
        f'<small>{s["so_nut"]} câu luyện nói</small></span></label>' for s in ds_sp)
    than = (f'<h1>{_e(os.environ.get("TEN_TRO_LY", "Luyện nói dulich"))}</h1>'
            f'<p class="phu">Kết nối với {_e(y.get("ten_client") or "ChatGPT")}. Chọn bài bạn muốn luyện, '
            f'ChatGPT sẽ dạy theo đúng bài đó.</p>'
            + (f'<div class="loi" role="alert">{_e(loi)}</div>' if loi else "")
            + f'<form method="post" action="/authorize">{an}'
            f'<label for="ten">Tên học viên</label>'
            f'<input id="ten" name="ten" type="text" required maxlength="60" autocomplete="name" value="{_e(ten)}">'
            f'<label for="ma">Mã truy cập</label>'
            f'<input id="ma" name="ma" type="password" required autocomplete="off">'
            f'<fieldset><legend>Bài học</legend>'
            + (the_sp or '<p class="loi">Chưa có bài nào được xuất bản.</p>')
            + '</fieldset><button type="submit">Vào học</button></form>'
            '<p class="cuoi">Muốn đổi bài: ngắt kết nối plugin trong ChatGPT rồi kết nối lại.</p>')
    return _khung(than)


def loi(thong_diep: str) -> str:
    return _khung(f'<h1>Không mở được trang đăng nhập</h1><div class="loi">{_e(thong_diep)}</div>'
                  '<p class="phu">Hãy quay lại ChatGPT và kết nối lại plugin.</p>')
