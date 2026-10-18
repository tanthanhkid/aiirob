"""Icon chính hãng của từng trợ lý AI — để người dùng nhận ra ngay công cụ của mình (Thanh 18/10).

Nguồn: gói npm @lobehub/icons-static-svg 1.95.1 (giấy phép MIT, https://github.com/lobehub/lobe-icons). Logo là
nhãn hiệu của OpenAI, Anthropic, OpenClaw — chỉ dùng để chỉ đúng công cụ, không ngụ ý hợp tác. Terminal và «công cụ
khác» là hình tự vẽ. Nhúng thẳng vào HTML: không thêm request, dark mode ăn theo currentColor."""
import re

SVG = {
    "chatgpt": '<svg aria-hidden="true" focusable="false" fill="currentColor" fill-rule="evenodd" viewBox="0 0 24 24" xmlns="http://www.w3.org/2000/svg"><path d="M9.205 8.658v-2.26c0-.19.072-.333.238-.428l4.543-2.616c.619-.357 1.356-.523 2.117-.523 2.854 0 4.662 2.212 4.662 4.566 0 .167 0 .357-.024.547l-4.71-2.759a.797.797 0 00-.856 0l-5.97 3.473zm10.609 8.8V12.06c0-.333-.143-.57-.429-.737l-5.97-3.473 1.95-1.118a.433.433 0 01.476 0l4.543 2.617c1.309.76 2.189 2.378 2.189 3.948 0 1.808-1.07 3.473-2.76 4.163zM7.802 12.703l-1.95-1.142c-.167-.095-.239-.238-.239-.428V5.899c0-2.545 1.95-4.472 4.591-4.472 1 0 1.927.333 2.712.928L8.23 5.067c-.285.166-.428.404-.428.737v6.898zM12 15.128l-2.795-1.57v-3.33L12 8.658l2.795 1.57v3.33L12 15.128zm1.796 7.23c-1 0-1.927-.332-2.712-.927l4.686-2.712c.285-.166.428-.404.428-.737v-6.898l1.974 1.142c.167.095.238.238.238.428v5.233c0 2.545-1.974 4.472-4.614 4.472zm-5.637-5.303l-4.544-2.617c-1.308-.761-2.188-2.378-2.188-3.948A4.482 4.482 0 014.21 6.327v5.423c0 .333.143.571.428.738l5.947 3.449-1.95 1.118a.432.432 0 01-.476 0zm-.262 3.9c-2.688 0-4.662-2.021-4.662-4.519 0-.19.024-.38.047-.57l4.686 2.71c.286.167.571.167.856 0l5.97-3.448v2.26c0 .19-.07.333-.237.428l-4.543 2.616c-.619.357-1.356.523-2.117.523zm5.899 2.83a5.947 5.947 0 005.827-4.756C22.287 18.339 24 15.84 24 13.296c0-1.665-.713-3.282-1.998-4.448.119-.5.19-.999.19-1.498 0-3.401-2.759-5.947-5.946-5.947-.642 0-1.26.095-1.88.31A5.962 5.962 0 0010.205 0a5.947 5.947 0 00-5.827 4.757C1.713 5.447 0 7.945 0 10.49c0 1.666.713 3.283 1.998 4.448-.119.5-.19 1-.19 1.499 0 3.401 2.759 5.946 5.946 5.946.642 0 1.26-.095 1.88-.309a5.96 5.96 0 004.162 1.713z"></path></svg>',
    "claude": '<svg aria-hidden="true" focusable="false" viewBox="0 0 24 24" xmlns="http://www.w3.org/2000/svg"><path d="M4.709 15.955l4.72-2.647.08-.23-.08-.128H9.2l-.79-.048-2.698-.073-2.339-.097-2.266-.122-.571-.121L0 11.784l.055-.352.48-.321.686.06 1.52.103 2.278.158 1.652.097 2.449.255h.389l.055-.157-.134-.098-.103-.097-2.358-1.596-2.552-1.688-1.336-.972-.724-.491-.364-.462-.158-1.008.656-.722.881.06.225.061.893.686 1.908 1.476 2.491 1.833.365.304.145-.103.019-.073-.164-.274-1.355-2.446-1.446-2.49-.644-1.032-.17-.619a2.97 2.97 0 01-.104-.729L6.283.134 6.696 0l.996.134.42.364.62 1.414 1.002 2.229 1.555 3.03.456.898.243.832.091.255h.158V9.01l.128-1.706.237-2.095.23-2.695.08-.76.376-.91.747-.492.584.28.48.685-.067.444-.286 1.851-.559 2.903-.364 1.942h.212l.243-.242.985-1.306 1.652-2.064.73-.82.85-.904.547-.431h1.033l.76 1.129-.34 1.166-1.064 1.347-.881 1.142-1.264 1.7-.79 1.36.073.11.188-.02 2.856-.606 1.543-.28 1.841-.315.833.388.091.395-.328.807-1.969.486-2.309.462-3.439.813-.042.03.049.061 1.549.146.662.036h1.622l3.02.225.79.522.474.638-.079.485-1.215.62-1.64-.389-3.829-.91-1.312-.329h-.182v.11l1.093 1.068 2.006 1.81 2.509 2.33.127.578-.322.455-.34-.049-2.205-1.657-.851-.747-1.926-1.62h-.128v.17l.444.649 2.345 3.521.122 1.08-.17.353-.608.213-.668-.122-1.374-1.925-1.415-2.167-1.143-1.943-.14.08-.674 7.254-.316.37-.729.28-.607-.461-.322-.747.322-1.476.389-1.924.315-1.53.286-1.9.17-.632-.012-.042-.14.018-1.434 1.967-2.18 2.945-1.726 1.845-.414.164-.717-.37.067-.662.401-.589 2.388-3.036 1.44-1.882.93-1.086-.006-.158h-.055L4.132 18.56l-1.13.146-.487-.456.061-.746.231-.243 1.908-1.312-.006.006z" fill="#D97757" fill-rule="nonzero"></path></svg>',
    "claude_code": '<svg aria-hidden="true" focusable="false" viewBox="0 0 24 24" xmlns="http://www.w3.org/2000/svg"><path clip-rule="evenodd" d="M20.998 10.949H24v3.102h-3v3.028h-1.487V20H18v-2.921h-1.487V20H15v-2.921H9V20H7.488v-2.921H6V20H4.487v-2.921H3V14.05H0V10.95h3V5h17.998v5.949zM6 10.949h1.488V8.102H6v2.847zm10.51 0H18V8.102h-1.49v2.847z" fill="#D97757" fill-rule="evenodd"></path></svg>',
    "codex": '<svg aria-hidden="true" focusable="false" viewBox="0 0 24 24" xmlns="http://www.w3.org/2000/svg"><path d="M19.503 0H4.496A4.496 4.496 0 000 4.496v15.007A4.496 4.496 0 004.496 24h15.007A4.496 4.496 0 0024 19.503V4.496A4.496 4.496 0 0019.503 0z" fill="#fff"></path><path d="M9.064 3.344a4.578 4.578 0 012.285-.312c1 .115 1.891.54 2.673 1.275.01.01.024.017.037.021a.09.09 0 00.043 0 4.55 4.55 0 013.046.275l.047.022.116.057a4.581 4.581 0 012.188 2.399c.209.51.313 1.041.315 1.595a4.24 4.24 0 01-.134 1.223.123.123 0 00.03.115c.594.607.988 1.33 1.183 2.17.289 1.425-.007 2.71-.887 3.854l-.136.166a4.548 4.548 0 01-2.201 1.388.123.123 0 00-.081.076c-.191.551-.383 1.023-.74 1.494-.9 1.187-2.222 1.846-3.711 1.838-1.187-.006-2.239-.44-3.157-1.302a.107.107 0 00-.105-.024c-.388.125-.78.143-1.204.138a4.441 4.441 0 01-1.945-.466 4.544 4.544 0 01-1.61-1.335c-.152-.202-.303-.392-.414-.617a5.81 5.81 0 01-.37-.961 4.582 4.582 0 01-.014-2.298.124.124 0 00.006-.056.085.085 0 00-.027-.048 4.467 4.467 0 01-1.034-1.651 3.896 3.896 0 01-.251-1.192 5.189 5.189 0 01.141-1.6c.337-1.112.982-1.985 1.933-2.618.212-.141.413-.251.601-.33.215-.089.43-.164.646-.227a.098.098 0 00.065-.066 4.51 4.51 0 01.829-1.615 4.535 4.535 0 011.837-1.388zm3.482 10.565a.637.637 0 000 1.272h3.636a.637.637 0 100-1.272h-3.636zM8.462 9.23a.637.637 0 00-1.106.631l1.272 2.224-1.266 2.136a.636.636 0 101.095.649l1.454-2.455a.636.636 0 00.005-.64L8.462 9.23z" fill="url(#lobe-icons-codex-_R_0_)"></path><defs><linearGradient gradientUnits="userSpaceOnUse" id="lobe-icons-codex-_R_0_" x1="12" x2="12" y1="3" y2="21"><stop stop-color="#B1A7FF"></stop><stop offset=".5" stop-color="#7A9DFF"></stop><stop offset="1" stop-color="#3941FF"></stop></linearGradient></defs></svg>',
    "openclaw": '<svg aria-hidden="true" focusable="false" viewBox="0 0 24 24" xmlns="http://www.w3.org/2000/svg"><path d="M12 2.568c-6.33 0-9.495 5.275-9.495 9.495 0 4.22 3.165 8.44 6.33 9.494v2.11h2.11v-2.11s1.055.422 2.11 0v2.11h2.11v-2.11c3.165-1.055 6.33-5.274 6.33-9.494S18.33 2.568 12 2.568z" fill="url(#lobe-icons-open-claw-0-_R_0_)"></path><path d="M3.56 9.953C.396 8.898-.66 11.008.396 13.118c1.055 2.11 3.164 1.055 4.22-1.055.632-1.477 0-2.11-1.056-2.11z" fill="url(#lobe-icons-open-claw-1-_R_0_)"></path><path d="M20.44 9.953c3.164-1.055 4.22 1.055 3.164 3.165-1.055 2.11-3.164 1.055-4.22-1.055-.632-1.477 0-2.11 1.056-2.11z" fill="url(#lobe-icons-open-claw-2-_R_0_)"></path><path d="M5.507 1.875c.476-.285 1.036-.233 1.615.037.577.27 1.223.774 1.937 1.488a.316.316 0 01-.447.447c-.693-.693-1.279-1.138-1.757-1.361-.475-.222-.795-.205-1.022-.069a.317.317 0 01-.326-.542zM16.877 1.913c.58-.27 1.14-.323 1.616-.038a.317.317 0 01-.326.542c-.227-.136-.547-.153-1.022.069-.478.223-1.064.668-1.756 1.361a.316.316 0 11-.448-.447c.714-.714 1.36-1.218 1.936-1.487z" fill="#FF4D4D"></path><path d="M8.835 9.109a1.266 1.266 0 100-2.532 1.266 1.266 0 000 2.532zM15.165 9.109a1.266 1.266 0 100-2.532 1.266 1.266 0 000 2.532z" fill="#050810"></path><path d="M9.046 8.16a.527.527 0 100-1.056.527.527 0 000 1.055zM15.376 8.16a.527.527 0 100-1.055.527.527 0 000 1.054z" fill="#00E5CC"></path><defs><linearGradient gradientUnits="userSpaceOnUse" id="lobe-icons-open-claw-0-_R_0_" x1="-.659" x2="27.023" y1=".458" y2="22.855"><stop stop-color="#FF4D4D"></stop><stop offset="1" stop-color="#991B1B"></stop></linearGradient><linearGradient gradientUnits="userSpaceOnUse" id="lobe-icons-open-claw-1-_R_0_" x1="0" x2="4.311" y1="9.672" y2="14.949"><stop stop-color="#FF4D4D"></stop><stop offset="1" stop-color="#991B1B"></stop></linearGradient><linearGradient gradientUnits="userSpaceOnUse" id="lobe-icons-open-claw-2-_R_0_" x1="19.385" x2="24.399" y1="9.953" y2="14.462"><stop stop-color="#FF4D4D"></stop><stop offset="1" stop-color="#991B1B"></stop></linearGradient></defs></svg>',
    "terminal": '<svg aria-hidden="true" focusable="false" viewBox="0 0 24 24"><rect x="1" y="2.5" width="22" height="19" rx="4.5" fill="#1E1E1E"/><rect x="1" y="2.5" width="22" height="4.5" rx="2.2" fill="#3A3A3A"/><path d="M5.5 10.5l3.5 3-3.5 3" fill="none" stroke="#fff" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round"/><path d="M11 17h6.5" stroke="#fff" stroke-width="1.9" stroke-linecap="round"/></svg>',
    "khac": '<svg aria-hidden="true" focusable="false" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M9 2v5M15 2v5M6 7h12v4a6 6 0 01-12 0V7zM12 17v5"/></svg>',
}

# nền ô icon theo hãng (ChatGPT ô trắng viền, Claude ô kem, …) — để logo rõ trên cả nền sáng lẫn tối
NEN = {"chatgpt": "#fff", "claude": "#F5EFE6", "claude_code": "#F5EFE6", "codex": "#fff", "openclaw": "#FFF1EE",
       "terminal": "transparent", "khac": "var(--ai-nen)"}
TEN = {"chatgpt": "ChatGPT", "claude": "Claude", "claude_code": "Claude Code", "codex": "Codex", "openclaw": "OpenClaw",
       "terminal": "Terminal", "khac": "Công cụ khác"}
# tên client OAuth (đi trong pill «đã kết nối · X») → mã icon
THEO_TEN = {"chatgpt": "chatgpt", "openai": "chatgpt", "claude": "claude", "claude code": "claude_code",
            "codex": "codex", "openclaw": "openclaw"}


def icon(ma: str, co: int = 28, o: bool = True) -> str:
    """Icon hãng; `o` = đặt trong ô bo góc (thẻ chọn, đầu bước), không thì icon trơn (trong pill)."""
    svg = SVG.get(ma) or SVG["khac"]
    if not o:
        return f'<span class="ic-tron" style="width:{co}px;height:{co}px">{svg}</span>'
    return (f'<span class="ic-hang" style="width:{co}px;height:{co}px;background:{NEN.get(ma, "#fff")}">{svg}</span>')


def ma_theo_ten(ten: str) -> str:
    t = (ten or "").strip().lower()
    for k, v in sorted(THEO_TEN.items(), key=lambda x: -len(x[0])):     # «claude code» trước «claude»
        if t == k or t.startswith(k):
            return v
    return "khac"


# ---------------------------------------------------------------- logo cạnh tên hãng trong chữ (Thanh 18/10)
# «mấy cái phần áp dụng logo thật của các hãng vẫn áp dụng nha, coi cái nào chưa áp dụng thì áp dụng đi»: mọi chỗ chữ
# nhắc tên công cụ đều có logo đứng trước. Làm MỘT chỗ — `GanLogo` lọc mọi trang HTML trả ra — thay vì sửa từng chuỗi.

# dài trước ngắn: «Claude Code» trước «Claude»; tên miền đi cùng hãng của nó
CHU_HANG = (("Claude Code", "claude_code"), ("ChatGPT", "chatgpt"), ("chatgpt.com", "chatgpt"), ("OpenAI", "chatgpt"),
            ("OpenClaw", "openclaw"), ("claude.ai", "claude"), ("Claude", "claude"), ("Codex", "codex"),
            ("Terminal", "terminal"))
_TEN_RE = re.compile(r"(?<![\w./@-])(" + "|".join(re.escape(c) for c, _ in CHU_HANG) + r")(?![\w-])")
_MA = dict(CHU_HANG)
_THE = re.compile(r"<!--.*?-->|<![^>]*>|</?([a-zA-Z][\w-]*)([^>]*)>", re.S)
# không gắn: chữ để chép/đọc máy, chỗ đã có icon (pill, thẻ chọn), ô nhập
BO_THE = {"head", "title", "script", "style", "code", "pre", "textarea", "select", "option", "svg", "kbd", "noscript"}
BO_LOP = {"pill", "ic-chu", "ic-hang", "ic-tron", "chon", "chep", "khong-logo"}
RONG = {"br", "img", "input", "meta", "link", "hr", "source", "wbr", "area", "base", "col", "embed", "param", "track"}
# trong một khối chữ chỉ gắn logo ở lần nhắc ĐẦU của mỗi hãng — câu «Quay về ChatGPT … ChatGPT» không rối mắt
KHOI = {"p", "li", "h1", "h2", "h3", "h4", "div", "td", "th", "dt", "dd", "summary", "label", "blockquote", "figcaption",
        "section", "article", "header", "footer", "main", "nav", "aside", "details", "ul", "ol", "form", "button"}
# logo nằm trên dòng chữ (inline-block hạ .2em), không inline-flex — flex làm lệch chân chữ hai bên
CSS_LOGO = (".ic-chu{white-space:nowrap}.ic-chu>.ic-tron,.ic-chu>.ic-em{margin-right:.3em}"
            ".ic-em{display:inline-block;width:1.1em;height:1.1em;vertical-align:-.2em}.ic-em svg{display:block;width:100%;height:100%}")


def logo_chu(chu: str) -> str:
    """«ChatGPT» → logo cỡ theo chữ (1.1em) + tên, không xuống dòng giữa hai thứ."""
    return (f'<span class="ic-chu" data-ma="{_MA[chu]}"><span class="ic-em" aria-hidden="true">{SVG[_MA[chu]]}</span>{chu}</span>')


def _gan_chu(s: str, da: set) -> str:
    def thay(m):
        ma = _MA[m.group(1)]
        if ma in da:
            return m.group(1)
        da.add(ma)
        return logo_chu(m.group(1))
    return _TEN_RE.sub(thay, s)


def gan_logo(html: str, css: bool = True) -> str:
    """Gắn logo hãng trước tên công cụ trong CHỮ hiển thị của trang (không đụng thuộc tính, script, code, title).
    `css=False` cho mẩu HTML lắp vào trang bằng JS (câu trả lời khung «Cần giúp?»): trang chủ đã có khối CSS."""
    if not _TEN_RE.search(html):
        return html
    ra, ngan, da, vi, co = [], [], set(), 0, False
    while True:
        m = _THE.search(html, vi)
        chu = html[vi:m.start() if m else len(html)]
        if chu:
            if any(b for _, b in ngan):
                ra.append(chu)
            else:
                moi = _gan_chu(chu, da)
                co |= moi != chu
                ra.append(moi)
        if not m:
            break
        the, ten, vi = m.group(0), (m.group(1) or "").lower(), m.end()
        if ten in ("script", "style") and not the.startswith("</"):
            het = html.lower().find(f"</{ten}", vi)            # nhảy qua thân script: «a<b>c» trong JS không phải thẻ
            het = len(html) if het < 0 else het
            ra.append(the + html[vi:het])
            vi = het
            continue
        ra.append(the)
        if not ten:
            continue
        if ten in KHOI:
            da = set()
        if the.startswith("</"):
            while ngan:
                if ngan.pop()[0] == ten:
                    break
        elif ten not in RONG and not the.endswith("/>"):
            ma = re.search(r'data-ma="([\w-]+)"', m.group(2) or "")
            if ma:
                da.add(ma.group(1))                            # logo gắn sẵn (trang_onboard._dien) tính là đã có
            lop = re.search(r'class\s*=\s*["\']([^"\']*)', m.group(2) or "")
            ngan.append((ten, ten in BO_THE or bool(lop and BO_LOP & set(lop.group(1).split()))))
    kq = "".join(ra)
    if co and css:
        cs = f'<style id="logo-hang">{CSS_LOGO}</style>'
        kq = kq.replace("</head>", cs + "</head>", 1) if "</head>" in kq else cs + kq
    return kq


class GanLogo:
    """Middleware ASGI: mọi phản hồi text/html đi qua `gan_logo`. Trừ /admin/widget — đó là trang đúng như ChatGPT vẽ."""

    BO_DUONG = ("/admin/widget",)

    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http" or scope.get("path", "").startswith(self.BO_DUONG):
            return await self.app(scope, receive, send)
        dau, than = None, []

        async def gui(msg):
            nonlocal dau
            if msg["type"] == "http.response.start":
                h = {k.lower(): v for k, v in msg.get("headers", [])}
                if h.get(b"content-type", b"").startswith(b"text/html") and b"content-encoding" not in h:
                    dau = msg
                    return
                return await send(msg)
            if dau is None or msg["type"] != "http.response.body":
                return await send(msg)
            than.append(msg.get("body", b""))
            if msg.get("more_body"):
                return
            b = gan_logo(b"".join(than).decode("utf-8")).encode("utf-8")
            hd = [(k, v) for k, v in dau.get("headers", []) if k.lower() != b"content-length"]
            await send({**dau, "headers": hd + [(b"content-length", str(len(b)).encode())]})
            await send({"type": "http.response.body", "body": b})

        await self.app(scope, receive, gui)


def js_logo() -> str:
    """Bản trình duyệt cho trang dựng chữ bằng JS (admin): cùng luật, chạy lại khi DOM đổi."""
    import json
    svg = {c: SVG[m] for c, m in CHU_HANG}
    bo = ",".join(sorted(BO_THE) + ["." + l for l in sorted(BO_LOP)] + ["[contenteditable]"])
    return ("(function(){var S=" + json.dumps(svg, ensure_ascii=False) + ",R=" + json.dumps(_TEN_RE.pattern) + ",BO="
            + json.dumps(bo) + ";var re=new RegExp(R,'g');"
            "if(!document.getElementById('logo-hang')){var st=document.createElement('style');st.id='logo-hang';"
            "st.textContent=" + json.dumps(CSS_LOGO) + ";document.head.appendChild(st)}"
            "function quet(goc){var w=document.createTreeWalker(goc,NodeFilter.SHOW_TEXT),ds=[],n;"
            "while(n=w.nextNode()){re.lastIndex=0;if(re.test(n.data)&&n.parentElement&&!n.parentElement.closest(BO))ds.push(n)}"
            "ds.forEach(function(n){var t=n.data,f=document.createDocumentFragment(),vi=0,m;re.lastIndex=0;"
            "while(m=re.exec(t)){f.appendChild(document.createTextNode(t.slice(vi,m.index)));"
            "var s=document.createElement('span');s.className='ic-chu';s.innerHTML='<span class=\"ic-em\" aria-hidden=\"true\">'+S[m[1]]+'</span>';"
            "s.appendChild(document.createTextNode(m[1]));f.appendChild(s);vi=re.lastIndex}"
            "f.appendChild(document.createTextNode(t.slice(vi)));n.parentNode.replaceChild(f,n)})}"
            "var cho=0;function lai(){if(cho)return;cho=requestAnimationFrame(function(){cho=0;ob.disconnect();quet(document.body);"
            "ob.observe(document.body,{childList:true,subtree:true,characterData:true})})}"
            "var ob=new MutationObserver(lai);lai()})();")
