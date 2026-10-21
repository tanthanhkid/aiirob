"""Trang phụ không cần JavaScript: quyền riêng tư, điều khoản (L5), và trang giáo viên (L3).

Trang pháp lý mô tả ĐÚNG những gì mã đang làm (dữ liệu nào, lưu ở đâu, ai xem) — đọc từ mã,
không chép mẫu. Sửa hành vi lưu dữ liệu thì sửa cả ở đây.

Trang giáo viên: phần SOẠN BÀI (#40) — quyền, cách nối ChatGPT / Claude Code vào `/mcp-soan`,
khoá API (hiện một lần, thu hồi được), các khoá mình đã soạn. Phần còn lại chỉ đọc: tiến độ của học viên trong các lớp được giao, và hàng báo lỗi của các
trang học viên lớp đó đã gặp. Không hiện mã/tài khoản của học viên.
"""
import html
import os

import kho
import so_lieu_kt

import giao_dien as gd

CSS = gd.CSS


def _e(s) -> str:
    return html.escape(str(s if s is not None else ""), quote=True)


def _khung(tieu_de: str, than: str, ai: str = "", rong: bool = True) -> str:
    import trang_oauth as t
    return t._khung(than, tab=tieu_de, ai=ai, rong=rong)


LIEN_HE = ('AiiLab — 76 Cách Mạng, phường Phú Thọ Hoà, TP.HCM · Hotline <a href="tel:0707678469">0707 678 469</a> · <a href="https://aiilab.vn" rel="noopener">aiilab.vn</a> · <a href="https://facebook.com/aiilab.fanpage" rel="noopener">facebook.com/aiilab.fanpage</a>')

# Kho ChatGPT (app-submission-guidelines, Privacy): nêu loại dữ liệu, mục đích, bên nhận, thời hạn lưu, quyền người dùng.
# Sửa hành vi lưu dữ liệu thì sửa cả ở đây (test_nop_kho.py kiểm đủ các mục).
QUYEN_RIENG_TU = _khung("Quyền riêng tư", """
<h1>Quyền riêng tư của AiiRob</h1>
<p class="phu">Áp dụng cho trang web AiiRob (aiirob.aiilab.vn), app AiiRob trên điện thoại/máy tính bảng, và ứng dụng AiiRob trong các ứng dụng trò chuyện AI (ChatGPT, Claude). Do AiiLab vận hành. Cập nhật 20/10/2026.</p>
<h2>Dữ liệu chúng tôi thu</h2>
<ul>
<li><b>Tài khoản phụ huynh</b>: tên hiển thị, <b>email hoặc số điện thoại</b> dùng để đăng nhập, <b>bản băm</b> của mật khẩu (không lưu mật khẩu gốc). Đăng nhập bằng Apple, Google hoặc Facebook: chúng tôi nhận mã định danh tài khoản, tên và email từ bên đó (với Apple, email có thể là địa chỉ ẩn danh do Apple chuyển tiếp; không nhận mật khẩu, không đăng gì thay bạn).</li>
<li><b>Tên gọi các con</b> phụ huynh tự thêm (không cần họ tên đầy đủ). Con không có tài khoản, không đăng nhập; chúng tôi không hỏi tuổi, ngày sinh, trường, ảnh hay thông tin liên lạc của con.</li>
<li>Tài khoản giáo viên: tên hiển thị, tên đăng nhập và bản băm mật khẩu.</li>
<li><b>Tiến độ học</b>: khoá đang chọn, phần đang học, câu/điểm kiểm đã đạt hoặc chưa đạt, câu trả lời được nộp để chấm, nhận xét buổi học do trợ lý AI gửi, ngôn ngữ hay học.</li>
<li><b>Hỏi gia sư Rob trong app</b>: tối đa 60 tin gần nhất con hỏi Rob và Rob trả lời, theo từng khoá — để Rob nhớ đang nói gì; điểm thưởng của con; và nhật ký mỗi lượt hỏi (thời điểm, khoá, số token, chi phí — không chứa nội dung câu hỏi).</li>
<li><b>Trang học</b> trợ lý AI dựng trong buổi học, và nội dung người học gửi khi bấm «Báo nội dung sai» — để người soạn khoá kiểm tra.</li>
<li><b>Kết nối</b>: tên ứng dụng AI đã kết nối (vd ChatGPT, Claude) và thời điểm kết nối gần nhất — để trang hướng dẫn báo «đã kết nối».</li>
<li><b>Bảo vệ đăng nhập</b>: bộ đếm lần nhập sai theo <b>bản băm</b> địa chỉ IP, tự xoá sau tối đa 1 giờ. Không dùng để theo dõi hay lập hồ sơ hành vi.</li>
<li>Gói học và giao dịch chuyển khoản (chỉ khi thu tiền được bật, thanh toán làm trên trang web, không trong ứng dụng AI): mã đơn, số tiền, thời điểm, nội dung chuyển khoản — để kích hoạt gói cho đúng con.</li>
</ul>
<h2>Chúng tôi không thu</h2>
<ul>
<li>Nội dung cuộc trò chuyện của bạn trong ChatGPT hay Claude. Ứng dụng AI chỉ gửi cho AiiRob những gì từng công cụ cần (tên khoá, phần đang học, câu trả lời để chấm, trang học); AiiRob không đọc hay dựng lại lịch sử trò chuyện.</li>
<li>Mật khẩu, mã OTP hay khoá truy cập qua công cụ của ứng dụng AI — đăng nhập chỉ diễn ra trên trang đăng nhập của AiiRob.</li>
<li>Vị trí chính xác, số giấy tờ tuỳ thân, thông tin thẻ thanh toán, thông tin sức khoẻ hay tài chính cá nhân. Khoá y tế và tài chính dạy kiến thức chung; đừng nhập số liệu của chính bạn.</li>
<li>Quảng cáo, bán hay chia sẻ dữ liệu cho bên quảng cáo.</li>
</ul>
<h2>Dùng để làm gì</h2>
<p>Chỉ để vận hành việc học: đăng nhập, nhớ con đang học tới đâu, chấm bài theo kịch bản khoá, cho phụ huynh và giáo viên của lớp xem tiến độ, sửa nội dung khoá bị báo sai, và kích hoạt gói học (khi có thu tiền).</p>
<h2>Bên nhận và nơi lưu</h2>
<ul>
<li><b>Vercel</b> (máy chủ) và <b>Upstash Redis</b> (cơ sở dữ liệu) đặt tại Singapore — lưu và xử lý thay AiiLab.</li>
<li><b>Apple / Google / Facebook</b> — chỉ khi bạn chọn đăng nhập bằng tài khoản đó.</li>
<li><b>SePay</b> và ngân hàng nhận tiền — chỉ thông tin giao dịch chuyển khoản, khi thu tiền được bật.</li>
<li><b>Nhà cung cấp AI của gia sư Rob</b> (Google Gemini, OpenAI hoặc Anthropic, tuỳ cấu hình) — chỉ khi con bấm «Hỏi Rob» trong app: nhận câu con hỏi, nội dung bài đang học và vài tin gần nhất, trong đó tên thật của con đã được thay bằng cách gọi; không nhận email, số điện thoại hay tài khoản của phụ huynh.</li>
<li><b>Ứng dụng AI bạn kết nối</b> (OpenAI ChatGPT, Anthropic Claude) nhận kết quả của công cụ AiiRob để dạy; họ xử lý theo chính sách riêng của họ.</li>
<li>Người xem được trong AiiRob: quản trị viên AiiLab; phụ huynh (các con trong tài khoản của mình); giáo viên của lớp mà con được nhập mã lớp hoặc được quản trị gắn vào (tên gọi, tiến độ, báo lỗi).</li>
</ul>
<h2>Thời hạn lưu</h2>
<ul>
<li>Tài khoản, hồ sơ các con và tiến độ: lưu tới khi phụ huynh yêu cầu xoá. Khi xoá, chúng tôi xoá tài khoản, hồ sơ các con, tiến độ và trang học gắn với họ trong vòng 30 ngày. Riêng mã giao dịch App Store đã được hoàn tiền (không kèm tên, email hay tài khoản) được giữ để gói đã hoàn tiền không bị mở lại.</li>
<li>Bộ đếm bảo vệ đăng nhập: tối đa 1 giờ. Nhật ký máy chủ của Vercel: giữ ngắn hạn theo chính sách của Vercel, không ghi tên hay câu trả lời.</li>
<li>Giao dịch chuyển khoản: giữ theo quy định kế toán.</li>
</ul>
<h2>Quyền của bạn</h2>
<p>Phụ huynh xem tiến độ của mọi con ở trang <a href="/phu-huynh">Phụ huynh</a>, tự thêm/đổi tên con. Bạn có quyền yêu cầu AiiLab <b>xem bản sao</b> dữ liệu, <b>sửa</b>, <b>xoá tiến độ</b> hoặc <b>xoá hẳn tài khoản</b> cùng hồ sơ các con, và rút lại kết nối với ứng dụng AI bất cứ lúc nào (ngắt kết nối trong ứng dụng AI, hoặc đổi mật khẩu để mọi kết nối cũ phải đăng nhập lại). Gửi yêu cầu qua hotline hoặc fanpage bên dưới; chúng tôi trả lời trong 7 ngày làm việc.</p>
<h2>Trẻ em</h2>
<p>Tài khoản do phụ huynh hoặc người lớn (từ 18 tuổi) tạo và quản lý. Nội dung phù hợp và dành cho người học từ 13 tuổi trở lên.</p>
<h2>Liên hệ</h2>
<p>""" + LIEN_HE + """</p>
<h2 lang="en">Summary in English</h2>
<p lang="en">AiiRob (operated by AiiLab, Vietnam) stores: the parent account (display name, email or phone, hashed password; Apple/Google/Facebook ID, name and email if you sign in with them (Apple may give a private relay email)), children's first names added by the parent, learning progress and submitted answers, reward points, the last 60 messages per course between the child and the in-app tutor Rob (plus a per-question usage log with tokens and cost, no content), study pages the AI built, content reports, the name of the connected AI app and last connection time, hashed-IP sign-in attempt counters (deleted within 1 hour), and bank-transfer records when paid plans are enabled (payment happens on our website only). We do not collect ChatGPT/Claude chat transcripts, passwords or OTP codes through tools, precise location, government IDs, card data, health or personal financial data, and we show no ads. Purpose: running the courses only. Recipients: Vercel and Upstash (hosting, Singapore), Apple/Google/Facebook (only for social sign-in), SePay and the receiving bank (only for transfers), the AI provider behind the in-app tutor (Google Gemini, OpenAI or Anthropic — receives the child's question and lesson context with the child's real name replaced), and the AI app you connect (ChatGPT, Claude). Retention: until the parent asks for deletion (completed within 30 days); only the IDs of refunded App Store transactions (no name, email or account) are kept so a refunded plan cannot be reactivated. Rights: access, correction, deletion of progress or the whole account, and disconnecting AI apps at any time — contact hotline +84 707 678 469 or facebook.com/aiilab.fanpage. Accounts are created by adults; content suits learners aged 13+, not children under 13.</p>
""")

# Trang THÔNG TIN gói học — đích duy nhất mà công cụ trong ChatGPT/Claude được link tới khi gói hết hạn (luật kho ChatGPT:
# «link to an informational plans page», không link trang mua). KHÔNG đặt giá, nút trả tiền hay link /thanh-toan ở đây.
GOI = _khung("Gói học", """
<h1>Gói học AiiRob</h1>
<p class="phu">Trang thông tin. Gói học không mua trong ChatGPT hay Claude.</p>
<h2>Gói học là gì</h2>
<p>Mỗi con trong tài khoản phụ huynh có một gói học riêng. Gói đang hiệu lực thì con mở được bài mới trong ứng dụng AI.</p>
<h2>Cần gói đang hiệu lực</h2>
<ul><li>Mở bài học mới, học tiếp ngày kế</li><li>Ôn tập theo lịch</li><li>Bài xếp loại trình độ</li><li>Trang học tương tác</li></ul>
<h2>Khi gói hết hạn</h2>
<ul><li>Tiến độ của con được giữ nguyên.</li><li>Kết quả buổi đang học dở vẫn được lưu.</li><li>Vẫn xem được trang tiến độ.</li>
<li>Con thuộc lớp do trường hay trung tâm quản lý thì không cần gói riêng.</li></ul>
<h2>Ai quản lý gói</h2>
<p>Phụ huynh quản lý gói của từng con khi đăng nhập trang web AiiRob (aiirob.aiilab.vn), mục Trang phụ huynh.</p>
<h2>Liên hệ</h2>
<p>""" + LIEN_HE + """</p>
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
<h2>Ai dùng AiiRob</h2>
<p>Người đăng ký và sở hữu tài khoản là <b>phụ huynh hoặc người lớn</b> (từ 18 tuổi). Người học là các con của phụ huynh — học bằng hồ sơ trong tài khoản phụ huynh, không có tài khoản riêng. Nội dung khoá học phù hợp người học <b>từ 13 tuổi</b>; phụ huynh chịu trách nhiệm cho việc con dùng AiiRob và ứng dụng trò chuyện AI (ChatGPT, Claude) theo điều khoản của các ứng dụng đó.</p>
<h2>Tài khoản</h2>
<p>Email/số điện thoại và mật khẩu là của riêng bạn, đừng chia sẻ. Ai có chúng sẽ học và nộp bài dưới tên các con trong tài khoản. Mỗi email hoặc số điện thoại chỉ đăng ký một tài khoản. Quên mật khẩu thì nhờ AiiLab đặt lại.</p>
<h2>Sử dụng hợp lý</h2>
<p>Không dùng AiiRob để dò mật khẩu hay mã lớp của người khác, làm quá tải hệ thống, hay đưa nội dung trái pháp luật vào phần báo lỗi. Chúng tôi có thể khoá tài khoản vi phạm.</p>
<h2>Liên hệ</h2>
<p>""" + LIEN_HE + """</p>
""")


def gv_dang_nhap(loi: str = "", ten_dn: str = "", cho: str = "", ma: str = "") -> str:
    """`cho` = "tk" | "ma": lỗi nằm trong đúng form đó, form mở, giữ tên đăng nhập / mã (#47, #150)."""
    import trang_oauth as t
    cho = cho or ("tk" if loi and ten_dn else "")
    sai_tk, sai_ma = ("loi-tk" if cho == "tk" else ""), ("loi-ma" if cho == "ma" else "")
    nhay = "mk" if ten_dn else "ten_dn"
    return t._khung(
        f'<div class="hinh-dau">{gd.anh_vai("giao-vien", 76)}</div>'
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
    o = 'class="o"'
    than = ('<p class="phu" style="margin:12px 0 0">File <b>.docx</b> hoặc <b>.txt</b> có sẵn <b>Master Prompt</b> (giữa hai dòng '
            '<code>=== MASTER PROMPT … ===</code> và <code>=== END OF MASTER PROMPT ===</code>) và prompt từng ngày (mỗi ngày bắt đầu '
            'bằng dòng <code>Ngày N · …</code>). AiiRob giữ nguyên văn, tự nhớ ngày học của từng học viên. Nạp lại cùng mã là thay '
            'nội dung, tiến độ học viên giữ nguyên.</p>'
            '<form method="post" action="/giao-vien/nap-goi" enctype="multipart/form-data">'
            f'<label for="tep">File giáo trình</label><input id="tep" {o} type="file" name="tep" accept=".docx,.txt" required>'
            f'<label for="ma-g">Mã khoá</label><input id="ma-g" {o} name="ma" maxlength="30" required placeholder="VD: DE-350">'
            f'<label for="ten-g">Tên khoá</label><input id="ten-g" {o} name="ten" maxlength="80" required '
            'placeholder="VD: German A1–C1 · Deutsch Sprechen 350 ngày">'
            f'<label for="tk-g">Từ học viên hay gọi khoá này (cách nhau dấu phẩy)</label><input id="tk-g" {o} name="tu_khoa" '
            'maxlength="200" placeholder="German, tiếng Đức, Deutsch">'
            f'<label for="dk-g">Câu hỏi đúc kết cuối buổi</label><input id="dk-g" {o} name="cau_dut_ket" maxlength="200" '
            'placeholder="Bỏ trống = «Hôm nay bạn đã học được gì?»">'
            '<button type="submit" class="nut-phu" data-cho="Đang nạp…">Nạp gói</button></form>')
    return ((f'<div class="ok" role="status"><span>{_e(bao)}</span></div>' if bao else '')
            + '<details' + (' open' if bao else '') + '><summary>Nạp gói giáo trình soạn sẵn (.docx, .txt)</summary>' + than + '</details>')


def _phan_ket_noi(gv: dict, khoa_moi: str | None) -> str:
    """Cách kết nối dành cho người rành máy (gập sẵn): lệnh Claude Code, khoá cho máy chạy tự động."""
    goc = os.environ.get("BASE_URL", "").rstrip("/")
    url = f"{goc}/mcp-soan"
    quyen = gv.get("quyen") or []
    soan_duoc = any(q in quyen for q in ("soan", "sua_tat_ca"))
    khoa = ""
    if khoa_moi:
        khoa = ('<div class="ok" role="status"><span><b>Khoá mới — chép ngay, trang này không hiện lại.</b></span></div>'
                + gd.chep(f'claude mcp add --transport http aiirob-soan {url} --header "Authorization: Bearer {khoa_moi}"',
                          "lệnh Terminal (máy có Claude Code)"))
    ds_khoa = "".join(
        f'<tr><td>{_e(k.get("nhan"))}</td><td class="so-may">{_e(k.get("luc"))}</td><td><form method="post" action="/giao-vien/khoa-api" '
        f'style="margin:0"><input type="hidden" name="thu_hoi" value="{_e(k["jti"])}"><button class="nut-chu" type="submit" '
        'style="color:var(--loi)">Thu hồi</button></form></td></tr>' for k in gv.get("khoa_api") or [])
    than = ('<p class="phu" style="margin:12px 0 0">Trong ChatGPT hoặc Claude: dùng chính ứng dụng AiiRob như học viên, đăng nhập '
            'bằng tài khoản giáo viên — AiiRob tự mở phần soạn bài cho bạn.</p>'
            '<h3>Claude Code — đăng nhập bằng trình duyệt</h3>'
            + gd.chep(f"claude mcp add --transport http aiirob-soan {url}", "lệnh Terminal")
            + '<p class="phu">Rồi trong Claude Code gõ <code>/mcp</code> → chọn aiirob-soan → đăng nhập.</p>'
            '<h3>Máy chạy tự động (không có trình duyệt)</h3>' + khoa
            + (f'<form method="post" action="/giao-vien/khoa-api"><label for="nhan-k">Tên máy</label>'
               '<input id="nhan-k" class="o" name="nhan" maxlength="40" placeholder="VD: MacBook của cô Hoa">'
               '<button type="submit" class="nut-phu">Tạo khoá cho máy này</button></form>' if soan_duoc else '')
            + (f'<div class="cuon" style="margin-top:12px"><table><thead><tr><th>Máy</th><th>Tạo lúc</th><th></th></tr></thead>'
               f'<tbody>{ds_khoa}</tbody></table></div>' if ds_khoa else ''))
    return ('<details' + (' open' if khoa_moi else '') + '><summary>Cách kết nối khác (Claude Code, máy chạy tự động)</summary>'
            + than + '</details>')


def _buoc_gv(gv: dict, lop_ds: list) -> list:
    """Các bước đo bằng dữ liệu thật (góp ý Khang 17/10) — không hỏi AI, không đoán. Mỗi bước kèm câu chép cho AI."""
    import trang_onboard
    quyen = gv.get("quyen") or []
    cua_toi = [d for d in kho.ds_san_pham() if d.get("tac_gia") == gv.get("id")]
    ob = kho.doc_ob(f"gv:{gv['id']}")
    ten = (cua_toi[0].get("ten") or cua_toi[0]["ma"]) if cua_toi else "của tôi"
    return [
        ("Có quyền soạn bài", any(q in quyen for q in ("soan", "sua_tat_ca")), "Nhờ quản trị viên cấp quyền soạn bài.", ""),
        ("Kết nối trợ lý AI", bool(trang_onboard.da_ket_noi(ob) or cua_toi or gv.get("khoa_api")),
         "Làm lại bước kết nối — chỉ mất 2 phút.", ""),
        ("Soạn khoá đầu tiên (bản nháp)", bool(cua_toi), "Dán câu này vào trợ lý AI:",
         "Dùng công cụ AiiRob: tạo cho tôi một khoá học NHÁP 3 ngày cho học sinh lớp 8, chủ đề chào hỏi tiếng Anh. Mỗi ngày 10–15 phút, "
         "có trò chơi nhỏ và câu hỏi đúc kết cuối buổi. Lưu bản nháp, chưa xuất bản."),
        ("Thẩm định đạt", any((d.get("tham_dinh") or {}).get("ket_luan") == "dat" or d.get("kieu") == "goi_prompt" for d in cua_toi),
         "Dán câu này vào trợ lý AI:", f"Dùng công cụ AiiRob: thẩm định khoá «{ten}», chỉ ra chỗ chưa đạt và sửa giúp tôi."),
        ("Gửi duyệt / xuất bản", any(d.get("trang_thai") in (kho.CHO_DUYET, kho.XUAT_BAN) for d in cua_toi),
         "Dán câu này vào trợ lý AI:", f"Dùng công cụ AiiRob: xuất bản khoá «{ten}» (chưa có quyền xuất bản thì gửi duyệt)."),
        ("Được giao lớp", bool(lop_ds), "Nhờ quản trị viên gắn bạn vào lớp — có lớp là tiến độ học viên hiện ở đây.", ""),
    ]


def _bat_dau(gv: dict, lop_ds: list) -> str:
    """Checklist «Bắt đầu i/6» kiểu heyrico: bước đầu tiên chưa xong mở rộng, có câu chép cho AI (nút chính duy nhất)."""
    buoc = _buoc_gv(gv, lop_ds)
    dang = next((k for k, b in enumerate(buoc) if not b[1]), len(buoc))
    if dang == len(buoc):
        return ""
    ten, _ok, goi_y, cau = buoc[dang]
    than = f'<p class="phu" style="margin:0 0 4px">{goi_y}</p>'
    if cau:
        than += gd.chep(cau, "câu dán vào trợ lý AI", True, chinh="Chép câu này")
    elif dang == 1:
        than += '<a class="nut" href="/giao-vien/bat-dau?lai=1">Kết nối trợ lý AI</a>'
    than += '<p class="ghi" style="margin-top:12px">Kẹt? <a href="/huong-dan#giao-vien">Hướng dẫn từng bước</a></p>'
    # bước đã xong phía sau bước đang làm vẫn hiện tick: ds_buoc đánh dấu theo vị trí, nên xếp bước xong lên trước
    thu_tu = [b for b in buoc if b[1]] + [buoc[dang]] + [b for k, b in enumerate(buoc) if not b[1] and k != dang]
    return gd.ds_buoc(f"Bắt đầu soạn bài", [b[0] for b in thu_tu], sum(1 for b in buoc if b[1]), than)


def _da_lam_gv(gv: dict, lop_ds: list) -> str:
    """«AiiRob đã làm gì» cho giáo viên — bằng chứng đọc từ dữ liệu thật."""
    import trang_onboard
    ob = kho.doc_ob(f"gv:{gv['id']}")
    kn = ob.get("ket_noi") or {}
    cua_toi = sorted([d for d in kho.ds_san_pham() if d.get("tac_gia") == gv.get("id")],
                     key=lambda d: d.get("sua_luc", ""), reverse=True)
    muc = []
    if trang_onboard.da_ket_noi(ob):
        muc.append({"nhan": "kết nối", "tieu": f'Đã kết nối với {_e(kn.get("client") or "trợ lý AI")}',
                    "bc": [_gio(kn.get("luc")), kn.get("client") or ""]})
    if cua_toi:
        d = cua_toi[0]
        tt = {"nhap": "bản nháp", kho.CHO_DUYET: "chờ duyệt", kho.XUAT_BAN: "đã xuất bản"}.get(d.get("trang_thai"), d.get("trang_thai"))
        muc.append({"nhan": "soạn khoá", "tieu": f"Đã lưu {len(cua_toi)} khoá bạn soạn",
                    "mo": f'Gần nhất: «{_e(d.get("ten") or d["ma"])}» — {_e(tt)}.', "bc": [d["ma"], _gio(d.get("sua_luc"))]})
        td = [x for x in cua_toi if (x.get("tham_dinh") or {}).get("ket_luan")]
        if td:
            kl = (td[0].get("tham_dinh") or {}).get("ket_luan")
            muc.append({"nhan": "thẩm định", "tieu": f'Đã thẩm định «{_e(td[0].get("ten") or td[0]["ma"])}»',
                        "mo": "Đạt — sẵn sàng xuất bản." if kl == "dat" else "Chưa đạt — nhờ AI sửa theo góp ý.",
                        "bc": [td[0]["ma"], kl]})
    if lop_ds:
        muc.append({"nhan": "lớp", "tieu": f"Theo dõi {len(lop_ds)} lớp của bạn",
                    "mo": "Tiến độ từng học viên ở bên dưới.", "bc": [l["ma"] for l in lop_ds[:3]]})
    if not muc:
        return ('<section><h2 style="margin-top:0">AiiRob đã làm gì</h2>'
                + gd.trong("Chưa có gì", "Kết nối trợ lý AI và soạn khoá đầu tiên — mọi việc AiiRob làm sẽ hiện ở đây kèm bằng chứng.")
                + '</section>')
    return '<section><h2 style="margin-top:0">AiiRob đã làm gì</h2>' + gd.chuoi(muc) + '</section>'


def _gio(luc) -> str:
    x = str(luc or "")
    return f"{x[8:10]}/{x[5:7]} {x[11:16]}" if len(x) >= 16 else x


def _khoa_da_tao(gv: dict) -> str:
    cua_toi = [d for d in kho.ds_san_pham() if d.get("tac_gia") == gv.get("id")]
    if not cua_toi:
        return ""
    tt_p = {"nhap": ("tat", "nháp"), kho.CHO_DUYET: ("cho", "chờ duyệt"), kho.XUAT_BAN: ("ok", "đã xuất bản")}
    dong = "".join(
        f'<tr><td><b>{_e(d["ten"])}</b><br><span class="so-may">{_e(d["ma"])}</span></td>'
        f'<td>{gd.pill(*tt_p.get(d.get("trang_thai"), ("tat", d.get("trang_thai") or "—")))}</td>'
        f'<td>{_e({"dat": "đạt", "chua_dat": "chưa đạt"}.get((d.get("tham_dinh") or {}).get("ket_luan"), "—"))}</td></tr>'
        for d in cua_toi)
    return (f'<h2>Khoá bạn đã soạn <span class="so-may">({len(cua_toi)})</span></h2><div class="the" style="padding:6px 14px">'
            f'<div class="cuon"><table><thead><tr><th>Khoá</th><th>Trạng thái</th><th>Thẩm định</th></tr></thead><tbody>{dong}'
            '</tbody></table></div></div>')


def gv_trang(gv: dict, loi: str | None = None, khoa_moi: str | None = None, bao_goi: str | None = None,
             bao: str | None = None) -> str:
    import trang_onboard
    lop_ds = kho.lop_cua_gv(gv["ma"])
    ob = kho.doc_ob(f"gv:{gv['id']}")
    kn = ob.get("ket_noi") if trang_onboard.da_ket_noi(ob) else None
    soan_duoc = any(q in (gv.get("quyen") or []) for q in ("soan", "sua_tat_ca"))
    bd = _bat_dau(gv, lop_ds)
    phan = [f'<h1>Chào {_e(gv["ten"])}</h1><p class="phu">{len(lop_ds)} lớp được giao · soạn bài bằng '
            f'{_e((kn or {}).get("client") or "trợ lý AI")} của bạn.</p>'
            + (f'<div class="loi" role="alert">{_e(loi)}</div>' if loi else '')
            + (f'<div class="ok" role="status"><span>{_e(bao)}</span></div>' if bao else ''),
            f'<div class="the-ngang">{bd or ""}{_da_lam_gv(gv, lop_ds)}</div>' if bd else _da_lam_gv(gv, lop_ds),
            _khoa_da_tao(gv)]
    if not soan_duoc:
        phan.append('<div class="loi" style="margin-top:16px">Bạn chưa có quyền soạn bài. Nhờ quản trị viên cấp.</div>')
    quyen = [m for q, m in kho.QUYEN_GV.items() if q in (gv.get("quyen") or [])]
    phan.append('<h2>Lớp của bạn</h2>')
    if not lop_ds:
        phan.append(gd.trong("Chưa có lớp nào", "Nhờ quản trị viên gắn bạn vào lớp — có lớp là tiến độ từng học viên hiện ở đây."))
    for lop in lop_ds:
        bang = so_lieu_kt.tien_do_lop(lop["ma"])
        dong = []
        for hv in bang:
            for k in hv["khoa"]:
                tt = ('<span style="color:var(--ok);font-weight:800">xong</span>' if k["xong"] else
                      f'ngày {k["ngay"]}/{k["so_ngay"]}' if k["lan_cuoi"] else '<span class="phu">chưa học</span>')
                dk = f'{k["diem_kiem_dat"]}/{k["diem_kiem_tong"]}' if k["diem_kiem_tong"] else "—"
                dong.append(f'<tr><td>{_e(hv["hoc_vien"])}</td><td>{_e(k["ten"])}</td><td>{tt}</td>'
                            f'<td class="so-may">{dk}</td><td>{_e(hv.get("ngon_ngu") or "—")}</td>'
                            f'<td class="so-may">{_e(k["lan_cuoi"] or "—")}</td></tr>')
        ten_hv = {h.get("ten") for h in kho.hv_cua_lop(lop["ma"])}
        id_hv = {h["id"] for h in kho.hv_cua_lop(lop["ma"])}
        bao = []
        for b in kho.ds_bao_loi():
            t = kho.doc_trang(b["trang"]) or {}
            if t.get("hv") in id_hv:
                for x in t.get("bao_loi", []):
                    bao.append(f'<tr><td class="so-may">{_e(x.get("luc"))}</td><td>{_e(t.get("lesson"))} · {_e(t.get("node_id"))}</td>'
                               f'<td>{_e(x.get("ly_do"))}</td></tr>')
        phan.append(
            f'<div class="the"><h3>{_e(lop["ten"])}</h3>'
            f'<p class="phu" style="margin:0 0 8px">{len(ten_hv)} học viên · {lop.get("da_dung", 0)}/{lop["so_cho"]} chỗ'
            + (f' · hạn {_e(lop["han"])}' if lop.get("han") else "") + '</p>'
            + ('<div class="cuon"><table><thead><tr><th>Học viên</th><th>Khoá</th><th>Tiến độ</th><th>Điểm kiểm</th>'
               '<th>Ngôn ngữ</th><th>Lần cuối</th></tr></thead><tbody>' + "".join(dong) + '</tbody></table></div>'
               if dong else '<p class="phu">Chưa có học viên nào vào lớp. Gửi mã lớp cho học viên để họ tự vào.</p>')
            + ('<h3>Học viên báo nội dung sai</h3><div class="cuon"><table><thead><tr><th>Lúc</th><th>Trang</th><th>Lý do</th></tr></thead>'
               '<tbody>' + "".join(bao) + '</tbody></table></div>' if bao else '')
            + '</div>')
    phan.append('<h2>Công cụ</h2>' + _phan_nap_goi(gv, bao_goi) + _phan_ket_noi(gv, khoa_moi)
                + (f'<p class="phu" style="margin-top:14px">Quyền của bạn: {_e(" · ".join(quyen))}.</p>' if quyen else ""))
    phan.append('<nav class="duoi"><a href="/giao-vien/bat-dau?lai=1">Kết nối lại / đổi trợ lý AI</a>'
                '<a href="/huong-dan#giao-vien">Hướng dẫn</a><a href="/giao-vien/thoat">Đăng xuất</a></nav>')
    return _khung("Giáo viên", "".join(phan), ai=gd.pill_ket_noi(kn))
