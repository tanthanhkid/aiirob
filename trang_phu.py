"""Trang phụ không cần JavaScript: quyền riêng tư, điều khoản (L5), và trang giáo viên (L3).

Trang pháp lý mô tả ĐÚNG những gì mã đang làm (dữ liệu nào, lưu ở đâu, ai xem) — đọc từ mã,
không chép mẫu. Sửa hành vi lưu dữ liệu thì sửa cả ở đây.

Trang giáo viên chỉ đọc: tiến độ của học viên trong các lớp được giao, và hàng báo lỗi của các
trang học viên lớp đó đã gặp. Không hiện mã học viên (giáo viên có mã là vào học thay được).
"""
import html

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
<p class="phu">Áp dụng cho trang học AiiRob, trang quản trị, và ứng dụng AiiRob trong ChatGPT. Do AiiLab vận hành.</p>
<h2>Chúng tôi lưu gì</h2>
<ul>
<li><b>Tên hiển thị</b> bạn hoặc người phụ trách lớp nhập, và <b>mã học viên</b> do hệ thống cấp. Chúng tôi không hỏi email, số điện thoại hay mật khẩu.</li>
<li><b>Tiến độ học</b>: khoá đang học, phần đang mở, các điểm kiểm đã đạt, và câu trả lời bạn nộp cho điểm kiểm (để chấm và để giáo viên xem lại).</li>
<li><b>Trang học</b> ChatGPT dựng cho bạn, và nội dung bạn gửi khi bấm "Báo nội dung sai". Trang được lưu để người soạn khoá kiểm tra nội dung.</li>
<li><b>Ngôn ngữ</b> bạn hay học, để lần sau dạy đúng ngôn ngữ đó.</li>
<li>Với bài luyện nói trên web: đoạn âm thanh được gửi tới dịch vụ nhận dạng giọng nói để chuyển thành chữ; chúng tôi không lưu âm thanh của bạn.</li>
</ul>
<h2>Chúng tôi không lưu gì</h2>
<ul>
<li>Nội dung cuộc trò chuyện của bạn với ChatGPT. ChatGPT chỉ gửi cho chúng tôi những gì các công cụ của AiiRob cần: mã khoá học, phần đang học, câu trả lời điểm kiểm, và trang học.</li>
<li>Thông tin sức khoẻ hay tài chính cá nhân. Khoá y tế và tài chính dạy kiến thức chung; đừng nhập số đo hay số liệu của chính bạn nếu không muốn nó nằm trong câu trả lời đã nộp.</li>
</ul>
<h2>Lưu ở đâu, ai xem được</h2>
<p>Dữ liệu nằm trên máy chủ Vercel và cơ sở dữ liệu Upstash Redis đặt tại Singapore. Người xem được: quản trị viên AiiLab; giáo viên được giao lớp của bạn (chỉ tên, tiến độ và báo lỗi, không có mã học viên). Nhật ký máy chủ không ghi tên thật hay nội dung câu trả lời.</p>
<h2>Quyền của bạn</h2>
<p>Bạn có thể nhờ người phụ trách lớp hoặc AiiLab xem, sửa tên, đổi mã, hoặc xoá tiến độ của bạn. Đổi mã thì mọi kết nối cũ (kể cả ChatGPT) ngừng hoạt động ngay.</p>
<h2>Liên hệ</h2>
<p>AiiLab — <a href="https://aiilab.vn" rel="noopener">aiilab.vn</a>.</p>
""")

DIEU_KHOAN = _khung("Điều khoản sử dụng", """
<h1>Điều khoản sử dụng AiiRob</h1>
<p class="phu">Do AiiLab vận hành.</p>
<h2>AiiRob là gì</h2>
<p>AiiRob là hệ thống học theo khoá: người soạn khoá quản lý kịch bản, kiến thức gốc và điểm kiểm; ChatGPT dạy theo kịch bản đó và dựng trang học cho bạn.</p>
<h2>Nội dung chỉ để học</h2>
<ul>
<li>Khoá y tế không phải chẩn đoán hay chỉ định điều trị. Có triệu chứng nặng như đau ngực, khó thở, yếu liệt, lú lẫn: gọi cấp cứu 115 ngay.</li>
<li>Khoá tài chính không phải lời khuyên đầu tư dành riêng cho bạn.</li>
<li>Lời giảng do ChatGPT viết theo kiến thức gốc của khoá. Máy móc có thể diễn đạt sai; thấy chỗ nào sai, bấm "Báo nội dung sai" trên trang học.</li>
</ul>
<h2>Mã học viên</h2>
<p>Mã là của riêng bạn, đừng chia sẻ. Ai có mã sẽ học và nộp bài dưới tên bạn. Mất mã thì nhờ người phụ trách lớp đổi mã mới.</p>
<h2>Sử dụng hợp lý</h2>
<p>Không dùng AiiRob để dò mã của người khác, làm quá tải hệ thống, hay đưa nội dung trái pháp luật vào phần báo lỗi. Chúng tôi có thể khoá mã vi phạm.</p>
<h2>Liên hệ</h2>
<p>AiiLab — <a href="https://aiilab.vn" rel="noopener">aiilab.vn</a>.</p>
""")


def gv_dang_nhap(loi: str = "") -> str:
    bao = f'<p class="loi" role="alert">{_e(loi)}</p>' if loi else ""
    return _khung("Giáo viên", f"""
<h1>Trang giáo viên</h1><p class="phu">Xem tiến độ các lớp được giao. Mã giáo viên do quản trị viên cấp.</p>
<div class="the">{bao}<form method="post" action="/giao-vien"><label for="ma"><b>Mã giáo viên</b></label>
<input id="ma" name="ma" required maxlength="20" autocomplete="off" autocapitalize="characters" spellcheck="false">
<button type="submit">Vào</button></form></div>""")


def gv_trang(gv: dict) -> str:
    lop_ds = kho.lop_cua_gv(gv["ma"])
    phan = [f'<h1>Chào {_e(gv["ten"])}</h1><p class="phu">{len(lop_ds)} lớp được giao. '
            f'<a href="/giao-vien/thoat">Đăng xuất</a></p>']
    if not lop_ds:
        phan.append('<div class="the">Chưa có lớp nào được giao cho bạn. Nhờ quản trị viên gắn bạn vào lớp.</div>')
    for lop in lop_ds:
        bang = so_lieu_kt.tien_do_lop(lop["ma"])
        dong = []
        for hv in bang:
            for k in hv["khoa"]:
                tt = ('<span class="ok">xong</span>' if k["xong"] else
                      f'phần {k["nut_i"] + 1}/{k["so_nut"]}' if k["lan_cuoi"] else '<span class="phu">chưa học</span>')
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
