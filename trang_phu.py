"""Trang phụ không cần JavaScript: quyền riêng tư, điều khoản (L5), và trang giáo viên (L3).

Trang pháp lý mô tả ĐÚNG những gì mã đang làm (dữ liệu nào, lưu ở đâu, ai xem) — đọc từ mã,
không chép mẫu. Sửa hành vi lưu dữ liệu thì sửa cả ở đây.

Trang giáo viên: phần SOẠN BÀI (#40) — quyền, cách nối ChatGPT / Claude Code vào `/mcp-soan`,
khoá API (hiện một lần, thu hồi được), các khoá mình đã soạn. Phần còn lại chỉ đọc: tiến độ của học viên trong các lớp được giao, và hàng báo lỗi của các
trang học viên lớp đó đã gặp. Không hiện mã học viên (giáo viên có mã là vào học thay được).
"""
import html
import os

import kho
import so_lieu_kt

CSS = """
:root{--nen:#FFF9F1;--the:#fff;--chu:#0B1F3B;--mo:#667085;--vien:#E9EAF0;--chinh:#6C5CE7;--ok:#1B8C69;--loi:#D94D4D}
@media (prefers-color-scheme:dark){:root{--nen:#0E1420;--the:#161E2E;--chu:#E8ECF4;--mo:#8C97AA;--vien:#273248;--chinh:#9A8CFF;--ok:#4FD1A5;--loi:#FF8A80}}
*{box-sizing:border-box}body{margin:0;background:var(--nen);color:var(--chu);font:16px/1.6 ui-rounded,system-ui,-apple-system,"Segoe UI",Roboto,sans-serif}
main{max-width:860px;margin:0 auto;padding:32px 16px 64px}
h1{font-size:28px;margin:0 0 6px;line-height:1.2}h2{font-size:20px;margin:28px 0 8px}p,li{max-width:70ch}
.phu{color:var(--mo);font-size:14px}.the{background:var(--the);border:1px solid var(--vien);border-radius:16px;padding:20px;margin-top:16px}
table{border-collapse:collapse;width:100%;font-size:14.5px}th,td{text-align:left;padding:8px 10px;border-bottom:1px solid var(--vien);vertical-align:top}
th{font-size:12px;letter-spacing:.06em;text-transform:uppercase;color:var(--mo)}.cuon{overflow-x:auto}
input{font:inherit;padding:10px 12px;border:1px solid var(--vien);border-radius:10px;background:var(--nen);color:var(--chu);width:100%;letter-spacing:.1em;text-transform:uppercase}
button{font:inherit;font-weight:700;margin-top:12px;padding:10px 18px;border:0;border-radius:999px;background:var(--chinh);color:#fff;cursor:pointer}
.ok{color:var(--ok);font-weight:700}code,pre{font:13.5px ui-monospace,Menlo,monospace;background:var(--nen);border:1px solid var(--vien);border-radius:8px}
code{padding:1px 6px}pre{padding:10px 12px;white-space:pre-wrap;word-break:break-all;margin:8px 0}
button.phu{background:transparent;color:var(--loi);border:1px solid var(--vien);margin:0;padding:4px 12px;font-size:13px}
.ok{color:var(--ok);font-weight:700}.loi{color:var(--loi);font-weight:700}a{color:var(--chinh)}
"""


def _e(s) -> str:
    return html.escape(str(s if s is not None else ""), quote=True)


def _khung(tieu_de: str, than: str) -> str:
    return (f'<!doctype html><html lang="vi"><head><meta charset="utf-8">'
            f'<meta name="viewport" content="width=device-width,initial-scale=1"><meta name="referrer" content="no-referrer">'
            f'<title>{_e(tieu_de)} — AiiRob</title><style>{CSS}</style></head><body><main>{than}</main></body></html>')


QUYEN_RIENG_TU = _khung("Quyền riêng tư", """
<h1>Quyền riêng tư của AiiRob</h1>
<p class="phu">Áp dụng cho trang học AiiRob, trang quản trị, và ứng dụng giáo viên AI AiiRob trong các ứng dụng trò chuyện AI. Do AiiLab vận hành.</p>
<h2>Chúng tôi lưu gì</h2>
<ul>
<li><b>Tên hiển thị</b> bạn hoặc người phụ trách lớp nhập, và <b>mã học viên</b> do hệ thống cấp. Nếu bạn đăng nhập bằng tài khoản, chúng tôi lưu <b>tên đăng nhập</b> và <b>bản băm</b> của mật khẩu (không lưu mật khẩu gốc). Chúng tôi không hỏi email hay số điện thoại.</li>
<li><b>Tiến độ học</b>: khoá đang học, phần đang mở, các điểm kiểm đã đạt, và câu trả lời bạn nộp cho điểm kiểm (để chấm và để giáo viên xem lại).</li>
<li><b>Trang học</b> giáo viên AI dựng cho bạn, và nội dung bạn gửi khi bấm "Báo nội dung sai". Trang được lưu để người soạn khoá kiểm tra nội dung.</li>
<li><b>Ngôn ngữ</b> bạn hay học, để lần sau dạy đúng ngôn ngữ đó.</li>
<li>Với bài luyện nói trên web: đoạn âm thanh được gửi tới dịch vụ nhận dạng giọng nói để chuyển thành chữ; chúng tôi không lưu âm thanh của bạn.</li>
</ul>
<h2>Chúng tôi không lưu gì</h2>
<ul>
<li>Nội dung cuộc trò chuyện của bạn với giáo viên AI. Ứng dụng trò chuyện chỉ gửi cho chúng tôi những gì các công cụ của AiiRob cần: mã khoá học, phần đang học, câu trả lời điểm kiểm, và trang học.</li>
<li>Thông tin sức khoẻ hay tài chính cá nhân. Khoá y tế và tài chính dạy kiến thức chung; đừng nhập số đo hay số liệu của chính bạn nếu không muốn nó nằm trong câu trả lời đã nộp.</li>
</ul>
<h2>Lưu ở đâu, ai xem được</h2>
<p>Dữ liệu nằm trên máy chủ Vercel và cơ sở dữ liệu Upstash Redis đặt tại Singapore. Người xem được: quản trị viên AiiLab; giáo viên được giao lớp của bạn (chỉ tên, tiến độ và báo lỗi, không có mã học viên). Nhật ký máy chủ không ghi tên thật hay nội dung câu trả lời.</p>
<h2>Quyền của bạn</h2>
<p>Bạn có thể nhờ người phụ trách lớp hoặc AiiLab xem, sửa tên, đổi mã, hoặc xoá tiến độ của bạn. Đổi mã thì mọi kết nối cũ (kể cả ứng dụng trò chuyện AI) ngừng hoạt động ngay.</p>
<h2>Liên hệ</h2>
<p>AiiLab — <a href="https://aiilab.vn" rel="noopener">aiilab.vn</a>.</p>
""")

DIEU_KHOAN = _khung("Điều khoản sử dụng", """
<h1>Điều khoản sử dụng AiiRob</h1>
<p class="phu">Do AiiLab vận hành.</p>
<h2>AiiRob là gì</h2>
<p>AiiRob là hệ thống học theo khoá: người soạn khoá quản lý kịch bản, kiến thức gốc và điểm kiểm; giáo viên AI dạy theo kịch bản đó và dựng trang học cho bạn.</p>
<h2>Nội dung chỉ để học</h2>
<ul>
<li>Khoá y tế không phải chẩn đoán hay chỉ định điều trị. Có triệu chứng nặng như đau ngực, khó thở, yếu liệt, lú lẫn: gọi cấp cứu 115 ngay.</li>
<li>Khoá tài chính không phải lời khuyên đầu tư dành riêng cho bạn.</li>
<li>Lời giảng do giáo viên AI viết theo kiến thức gốc của khoá. Máy móc có thể diễn đạt sai; thấy chỗ nào sai, bấm "Báo nội dung sai" trên trang học.</li>
</ul>
<h2>Mã học viên</h2>
<p>Mã là của riêng bạn, đừng chia sẻ. Ai có mã sẽ học và nộp bài dưới tên bạn. Mất mã thì nhờ người phụ trách lớp đổi mã mới.</p>
<h2>Sử dụng hợp lý</h2>
<p>Không dùng AiiRob để dò mã của người khác, làm quá tải hệ thống, hay đưa nội dung trái pháp luật vào phần báo lỗi. Chúng tôi có thể khoá mã vi phạm.</p>
<h2>Liên hệ</h2>
<p>AiiLab — <a href="https://aiilab.vn" rel="noopener">aiilab.vn</a>.</p>
""")


def gv_dang_nhap(loi: str = "", ten_dn: str = "", cho: str = "", ma: str = "") -> str:
    """`cho` = "tk" | "ma": lỗi nằm trong đúng form đó, form mở, giữ tên đăng nhập / mã (#47, #150)."""
    import trang_oauth as t
    cho = cho or ("tk" if loi and ten_dn else "")
    sai_tk, sai_ma = ("loi-tk" if cho == "tk" else ""), ("loi-ma" if cho == "ma" else "")
    nhay = "mk" if ten_dn else "ten_dn"
    return t._khung(
        '<h1>Trang giáo viên</h1><p class="phu">Xem tiến độ các lớp được giao và soạn bài. '
        'Lần đầu dùng? <a href="/huong-dan#giao-vien">Hướng dẫn từng bước</a>.</p>'
        + ("" if cho else t._bao(loi))
        + '<form method="post" action="/giao-vien">' + (t._bao(loi, "loi-tk") if sai_tk else "")
        + '<label for="ten_dn">Tên đăng nhập</label>'
        '<input id="ten_dn" class="o" name="ten_dn" required maxlength="32" autocomplete="username" '
        f'autocapitalize="none" spellcheck="false" placeholder="Nhập tên đăng nhập" value="{_e(ten_dn)}"'
        f'{t._o("ten_dn", sai_tk, nhay)}>'
        '<label for="mk">Mật khẩu</label>'
        + t.o_mat_khau("mk", "mat_khau", t._o("mk", sai_tk, nhay))
        + '<button type="submit" data-cho="Đang đăng nhập…">Đăng nhập</button></form>'
        '<div class="chia">hoặc</div>'
        + t._mo("Dùng mã giáo viên",
                '<form method="post" action="/giao-vien">' + (t._bao(loi, "loi-ma") if sai_ma else "")
                + '<label for="ma">Mã giáo viên</label>'
                '<input id="ma" class="o ma" name="ma" required maxlength="20" autocomplete="off" '
                f'autocapitalize="characters" spellcheck="false" placeholder="Nhập mã giáo viên" value="{_e(ma)}"'
                f'{t._o("ma", sai_ma, "ma")}>'
                '<button type="submit" data-cho="Đang kiểm mã…">Tiếp tục bằng mã</button></form>', cho == "ma")
        + '<p class="ghi">Tài khoản và mã giáo viên do quản trị viên cấp.</p>', tab="Giáo viên")


def _phan_nap_goi(gv: dict, bao: str | None = None) -> str:
    """Nạp gói giáo trình soạn sẵn (góp ý Khang 10/10): file có Master Prompt + prompt từng ngày → khoá học được ngay."""
    if not any(q in (gv.get("quyen") or []) for q in ("soan", "sua_tat_ca")):
        return ""
    return (
        '<div class="the"><h2 style="margin-top:0">Nạp gói giáo trình soạn sẵn</h2>'
        '<p>File <b>.docx</b> hoặc <b>.txt</b> có sẵn <b>Master Prompt</b> (giữa hai dòng <code>=== MASTER PROMPT … ===</code> và '
        '<code>=== END OF MASTER PROMPT ===</code>) và prompt từng ngày (mỗi ngày bắt đầu bằng dòng <code>Ngày N · …</code>). '
        'Hệ thống giữ <b>nguyên văn</b>, tự nhớ ngày học và thẻ tổng kết của từng học viên — học viên không phải copy-dán gì. '
        'Nạp lại cùng mã là thay nội dung, tiến độ học viên giữ nguyên.</p>'
        + (f'<p class="ok" role="status">{_e(bao)}</p>' if bao else '')
        + '<form method="post" action="/giao-vien/nap-goi" enctype="multipart/form-data">'
          '<label>File giáo trình<input type="file" name="tep" accept=".docx,.txt" required></label>'
          '<label>Mã khoá<input name="ma" maxlength="30" required placeholder="vd. DE-350" style="text-transform:none"></label>'
          '<label>Tên khoá<input name="ten" maxlength="80" required placeholder="vd. German A1–C1 · Deutsch Sprechen 350 ngày" style="text-transform:none;letter-spacing:0"></label>'
          '<label>Từ khoá học viên hay gọi (cách nhau dấu phẩy)<input name="tu_khoa" maxlength="200" placeholder="German, tiếng Đức, Deutsch" style="text-transform:none;letter-spacing:0"></label>'
          '<label>Câu hỏi đúc kết cuối buổi (bỏ trống = «Hôm nay bạn đã học được gì?»)<input name="cau_dut_ket" maxlength="200" style="text-transform:none;letter-spacing:0"></label>'
          '<button type="submit">Nạp gói</button></form></div>')


def _phan_soan(gv: dict, khoa_moi: str | None) -> str:
    goc = os.environ.get("BASE_URL", "").rstrip("/")
    url = f"{goc}/mcp-soan"
    quyen = gv.get("quyen") or []
    soan_duoc = any(q in quyen for q in ("soan", "sua_tat_ca"))
    dong_q = "".join(f'<li>{"✓" if q in quyen else "—"} <b>{_e(q)}</b>: {_e(m)}</li>' for q, m in kho.QUYEN_GV.items())
    khoa = ""
    if khoa_moi:
        khoa = ('<div class="the" style="border-color:var(--ok)"><b class="ok">Khoá mới — chép ngay, trang này không hiện lại.</b>'
                '<p class="phu">Chạy trong terminal của máy có Claude Code:</p>'
                f'<pre>claude mcp add --transport http aiirob-soan {_e(url)} --header "Authorization: Bearer {_e(khoa_moi)}"</pre></div>')
    ds_khoa = "".join(
        f'<tr><td>{_e(k.get("nhan"))}</td><td>{_e(k.get("luc"))}</td><td><form method="post" action="/giao-vien/khoa-api" style="margin:0">'
        f'<input type="hidden" name="thu_hoi" value="{_e(k["jti"])}"><button class="phu" type="submit">Thu hồi</button></form></td></tr>'
        for k in gv.get("khoa_api") or [])
    cua_toi = [d for d in kho.ds_san_pham() if d.get("tac_gia") == gv.get("id")]
    ds_khoa_hoc = "".join(f'<tr><td>{_e(d["ten"])}</td><td><code>{_e(d["ma"])}</code></td><td>{_e(d["trang_thai"])}</td>'
                          f'<td>{_e((d.get("tham_dinh") or {}).get("ket_luan") or "—")}</td></tr>' for d in cua_toi)
    return (
        '<div class="the"><h2 style="margin-top:0">Soạn bài bằng trợ lý AI</h2>'
        '<p>Bạn soạn khoá bằng chính tài khoản trợ lý AI của mình; AiiRob kiểm kịch bản, lưu, cho học thử, '
        'nhận thẩm định và xuất bản. Không tốn chi phí AI phía hệ thống.</p>'
        f'<ul>{dong_q}</ul>'
        + ('' if soan_duoc else '<p class="loi">Bạn chưa có quyền soạn. Nhờ quản trị viên cấp.</p>')
        + '<h3>Ứng dụng trò chuyện AI</h3><p>Dùng chính app <b>AiiRob</b> như học viên, đăng nhập bằng <b>tài khoản giáo viên</b>: '
        'hệ thống tự nhận ra bạn là giáo viên và mở các tool soạn bài.</p>'
        f'<h3>Claude Code</h3><p>Cách 1 — đăng nhập bằng trình duyệt: <code>claude mcp add --transport http aiirob-soan {_e(url)}</code> '
        'rồi gõ <code>/mcp</code> trong Claude Code để đăng nhập. Cách 2 — khoá API (agent chạy không có trình duyệt):</p>'
        + khoa
        + (f'<form method="post" action="/giao-vien/khoa-api"><input name="nhan" maxlength="40" placeholder="Tên máy, vd. MacBook" '
           'style="text-transform:none;letter-spacing:0"><button type="submit">Tạo khoá API</button></form>' if soan_duoc else '')
        + (f'<div class="cuon"><table><thead><tr><th>Khoá</th><th>Tạo lúc</th><th></th></tr></thead><tbody>{ds_khoa}</tbody></table></div>' if ds_khoa else '')
        + (f'<h3>Khoá bạn đã tạo</h3><div class="cuon"><table><thead><tr><th>Tên</th><th>Mã</th><th>Trạng thái</th><th>Thẩm định</th></tr></thead>'
           f'<tbody>{ds_khoa_hoc}</tbody></table></div>' if ds_khoa_hoc else '')
        + '</div>')


def _bat_dau(gv: dict, lop_ds: list) -> str:
    """Khung onboard của giáo viên (góp ý Khang 17/10): các bước tự đánh dấu theo dữ liệu thật — không hỏi AI, không đoán.
    "Đã kết nối AI" chỉ suy được gián tiếp: có khoá nháp / khoá API thì chắc chắn đã nối."""
    quyen = gv.get("quyen") or []
    cua_toi = [d for d in kho.ds_san_pham() if d.get("tac_gia") == gv.get("id")]
    buoc = [
        ("Có quyền soạn bài", any(q in quyen for q in ("soan", "sua_tat_ca")), "Nhờ quản trị viên cấp quyền «soạn»."),
        ("Kết nối trợ lý AI (ChatGPT hoặc Claude Code)", bool(cua_toi or gv.get("khoa_api")),
         'Làm theo <a href="/huong-dan#giao-vien">bước 2 trang hướng dẫn</a>, rồi gõ «Mình là ai?» trong chat để kiểm.'),
        ("Soạn khoá đầu tiên (bản nháp)", bool(cua_toi), "Nói với AI «Soạn khoá … cho trẻ …», hoặc nạp gói giáo trình bên dưới."),
        ("Thẩm định đạt", any((d.get("tham_dinh") or {}).get("ket_luan") == "dat" or d.get("kieu") == "goi_prompt" for d in cua_toi),
         "Nói «Thẩm định khoá &lt;mã&gt;»."),
        ("Gửi duyệt / xuất bản", any(d.get("trang_thai") in (kho.CHO_DUYET, kho.XUAT_BAN) for d in cua_toi),
         "Nói «Xuất bản khoá &lt;mã&gt;» — chưa có quyền xuất bản thì khoá vào hàng chờ duyệt."),
        ("Được giao lớp", bool(lop_ds), "Nhờ quản trị viên gắn bạn vào lớp."),
    ]
    xong = sum(1 for _, ok, _ in buoc if ok)
    dong = "".join(f'<li>{"<span class=ok>✓</span>" if ok else "○"} <b>{_e(ten)}</b>'
                   + ("" if ok else f'<br><span class="phu">{goi_y}</span>') + '</li>' for ten, ok, goi_y in buoc)
    return ('<div class="the"><h2 style="margin-top:0">Bắt đầu — ' + f'{xong}/{len(buoc)} bước</h2>'
            f'<ul style="list-style:none;padding:0;margin:0">{dong}</ul>'
            '<p class="phu" style="margin-top:10px">Hướng dẫn từng bước cho mọi vai: <a href="/huong-dan#giao-vien">/huong-dan</a> · <a href="/giao-vien/bat-dau?lai=1">Kết nối lại / đổi trợ lý AI</a></p></div>')


def gv_trang(gv: dict, loi: str | None = None, khoa_moi: str | None = None, bao_goi: str | None = None) -> str:
    lop_ds = kho.lop_cua_gv(gv["ma"])
    phan = [f'<h1>Chào {_e(gv["ten"])}</h1><p class="phu">{len(lop_ds)} lớp được giao. '
            f'<a href="/giao-vien/thoat">Đăng xuất</a></p>'
            + (f'<p class="loi" role="alert">{_e(loi)}</p>' if loi else ''),
            _bat_dau(gv, lop_ds), _phan_soan(gv, khoa_moi), _phan_nap_goi(gv, bao_goi)]
    if not lop_ds:
        phan.append('<div class="the">Chưa có lớp nào được giao cho bạn. Nhờ quản trị viên gắn bạn vào lớp.</div>')
    for lop in lop_ds:
        bang = so_lieu_kt.tien_do_lop(lop["ma"])
        dong = []
        for hv in bang:
            for k in hv["khoa"]:
                tt = ('<span class="ok">xong</span>' if k["xong"] else
                      f'ngày {k["ngay"]}/{k["so_ngay"]}' if k["lan_cuoi"] else '<span class="phu">chưa học</span>')
                dk = f'{k["diem_kiem_dat"]}/{k["diem_kiem_tong"]}' if k["diem_kiem_tong"] else "—"
                dong.append(f'<tr><td>{_e(hv["hoc_vien"])}</td><td>{_e(k["ten"])}</td><td>{tt}</td>'
                            f'<td>{dk}</td><td>{_e(hv.get("ngon_ngu") or "—")}</td><td>{_e(k["lan_cuoi"] or "—")}</td></tr>')
        ten_hv = {h.get("ten") for h in kho.hv_cua_lop(lop["ma"])}
        id_hv = {h["id"] for h in kho.hv_cua_lop(lop["ma"])}
        bao = []
        for b in kho.ds_bao_loi():
            t = kho.doc_trang(b["trang"]) or {}
            if t.get("hv") in id_hv:
                for x in t.get("bao_loi", []):
                    bao.append(f'<tr><td>{_e(x.get("luc"))}</td><td>{_e(t.get("lesson"))} · {_e(t.get("node_id"))}</td>'
                               f'<td>{_e(x.get("ly_do"))}</td></tr>')
        phan.append(
            f'<div class="the"><h2 style="margin-top:0">{_e(lop["ten"])}</h2>'
            f'<p class="phu">{len(ten_hv)} học viên · {lop.get("da_dung", 0)}/{lop["so_cho"]} chỗ'
            + (f' · hạn {_e(lop["han"])}' if lop.get("han") else "") + '</p>'
            + ('<div class="cuon"><table><thead><tr><th>Học viên</th><th>Khoá</th><th>Tiến độ</th><th>Điểm kiểm</th>'
               '<th>Ngôn ngữ</th><th>Lần cuối</th></tr></thead><tbody>' + "".join(dong) + '</tbody></table></div>'
               if dong else '<p>Chưa có học viên nào vào lớp.</p>')
            + ('<h2>Báo nội dung sai</h2><div class="cuon"><table><thead><tr><th>Lúc</th><th>Trang</th><th>Lý do</th></tr></thead>'
               '<tbody>' + "".join(bao) + '</tbody></table></div>' if bao else '')
            + '</div>')
    return _khung("Giáo viên", "".join(phan))
