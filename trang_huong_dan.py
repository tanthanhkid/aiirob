"""Trang /huong-dan — onboard theo vai (góp ý Khang 17/10/2026; Thanh 18/10 tối bỏ vai Học viên): phụ huynh, giáo viên, quản trị.

Mỗi vai là các bước đánh số, có ô «Đã xong» (nhớ trong trình duyệt, không gửi máy chủ) và nút chép địa chỉ kết nối.
Khung «Hỏi AiiRob về cách dùng» là hỏi-đáp SOẠN SẴN: câu hỏi được khớp từ khoá với `HOI_DAP` ngay trong trình duyệt,
máy chủ KHÔNG gọi AI nào (luật #153). Không khớp thì chỉ cách hỏi chính AiiRob trong ChatGPT, rồi tới hotline AiiLab.

Không JavaScript vẫn đọc được: ba vai hiện nối nhau, tab là liên kết neo (#phu-huynh…; #hoc-vien và #cha-me cũ tự chuyển), hỏi-đáp hiện thành danh sách.
Nội dung bám đúng hành vi đang chạy (đường /dang-nhap, /phu-huynh, /giao-vien, /admin, /mcp, /mcp-soan) — đổi luồng thì sửa ở đây.
"""
import html
import json
import os

HOTLINE = "0707 678 469"


def _goc() -> str:
    return (os.environ.get("BASE_URL") or "https://aiirob.aiilab.vn").rstrip("/")


def _e(s) -> str:
    return html.escape(str(s if s is not None else ""), quote=True)


# ---------------------------------------------------------------- nội dung từng vai
# Mỗi bước: (tiêu đề, nội dung HTML). {goc} được thay bằng địa chỉ máy chủ.

KET_NOI_CHATGPT = (
    "Làm MỘT lần trên máy tính, ở <b>chatgpt.com</b>:"
    "<ol class='con'>"
    "<li>Mở <b>Cài đặt → Ứng dụng</b> (Settings → Apps). Không thấy nút tạo mới thì bật <b>Developer mode</b> ở mục Nâng cao (Advanced).</li>"
    "<li>Bấm <b>Thêm / Tạo</b> (Add → Create) một ứng dụng mới. Tên: <b>AiiRob</b>.</li>"
    "<li>Ô địa chỉ máy chủ (Server URL): dán <span class='chep' data-chep='{goc}/mcp'><code>{goc}/mcp</code></span> "
    "— đăng nhập kiểu <b>OAuth</b>, đánh dấu ô «Tôi hiểu…» rồi bấm <b>Tạo</b>.</li>"
    "<li>ChatGPT mở trang đăng nhập AiiRob: đăng nhập (hoặc <b>đăng ký phụ huynh</b> ngay tại đó) bằng email/số điện thoại + mật khẩu, "
    "Google hoặc Facebook. Quay về ChatGPT là xong.</li>"
    "</ol>"
    "Kết nối xong trên web thì app ChatGPT trên điện thoại (kể cả nói chuyện bằng giọng) cũng dùng được AiiRob."
)

VAI = [
    {
        "id": "phu-huynh", "ten": "Phụ huynh", "bieu_tuong": "👪",
        "mo": "AiiRob dành cho học sinh từ 13 tuổi, học cùng phụ huynh. Tài khoản là của phụ huynh; mỗi con một hồ sơ với khoá và "
              "tiến độ riêng — con không cần tài khoản.",
        "buoc": [
            ("Đăng ký tài khoản phụ huynh", "Vào <a href='/dang-nhap'>{goc}/dang-nhap</a> → <b>Đăng ký phụ huynh</b>: tên, email hoặc số "
             "điện thoại, mật khẩu. Hoặc bấm <b>Tiếp tục với Google / Facebook</b> (nếu có). Đăng ký ngay trong app AiiRob cũng được."),
            ("Cài app AiiRob", "Cài app <b>AiiRob</b> trên điện thoại hoặc máy tính bảng (iPhone, Android) và đăng nhập bằng tài khoản phụ huynh. "
             "Con học ngay trong app — không cần ChatGPT hay Claude."),
            ("Thêm các con", "Gõ tên các con một lần, cách nhau dấu phẩy: <b>«Na, Bin»</b>. Thêm con sau cũng được trong app hoặc ở "
             "<a href='/phu-huynh'>trang phụ huynh</a>."),
            ("Mã lớp của thầy cô (nếu có)", "Thầy cô đưa <b>mã lớp</b>? Trên thẻ của con ở <a href='/phu-huynh'>/phu-huynh</a> bấm "
             "<b>Nhập mã lớp cho …</b> — con vào lớp, được các khoá của lớp, giáo viên lớp thấy tiến độ."),
            ("Chọn khoá cho từng con", "Mỗi con một màn chọn khoá. Đổi khoá ở trang phụ huynh: thẻ của con → <b>Đổi khoá cho …</b> — "
             "đổi khoá cho Bin không làm Na đang học bị đổi người."),
            ("Mỗi lần học", "Mở app → tab <b>Học</b> → chạm tên con rồi đưa máy cho con. Con làm bài, được chấm ngay; chưa hiểu thì bấm "
             "<b>Hỏi Rob</b> (gia sư AI theo đúng bài đang học). Làm đúng được <b>điểm thưởng</b>."),
            ("Xem các con học tới đâu", "App và trang <a href='/phu-huynh'>/phu-huynh</a> hiện mọi con trên một màn: khoá đang học, ngày mấy, "
             "điểm thưởng, lần học gần nhất. Con học trong lớp của thầy cô thì giáo viên lớp đó cũng thấy. Xem AiiRob lưu gì ở "
             "<a href='/quyen-rieng-tu'>Quyền riêng tư</a>."),
            ("Học cùng ChatGPT/Claude (tuỳ chọn)", "Nhà đã dùng ChatGPT hoặc Claude? Con học trong đó cũng được, chung khoá và tiến độ với app. "
             "Kết nối một lần ở <a href='/phu-huynh/bat-dau?lai=1'>{goc}/phu-huynh/bat-dau?lai=1</a>, rồi con mở chat mới và chào "
             "<b>«hello»</b> (nhà nhiều con thì AiiRob hiện thẻ tên để con chọn), hoặc dán <b>Chép câu học cho Na</b> trên thẻ của con."
             "<details><summary>Các bước trên ChatGPT</summary>" + KET_NOI_CHATGPT + "</details>"),
        ],
    },
    {
        "id": "giao-vien", "ten": "Giáo viên", "bieu_tuong": "🧑‍🏫",
        "mo": "Soạn khoá bằng chính trợ lý AI của bạn (ChatGPT hoặc Claude Code). AiiRob kiểm kịch bản, lưu, cho học thử và xuất bản — không tốn chi phí AI phía hệ thống.",
        "buoc": [
            ("Nhận tài khoản giáo viên", "Quản trị viên tạo tài khoản và cấp quyền <b>soạn</b>. Đăng nhập <a href='/giao-vien'>{goc}/giao-vien</a> "
             "để xem quyền của bạn và khung <b>Bắt đầu</b> (tự đánh dấu các bước đã làm)."),
            ("Kết nối AI của bạn", "<b>ChatGPT</b> hoặc <b>Claude:</b> thêm AiiRob như phụ huynh, nhưng đăng nhập bằng <b>tài khoản giáo viên</b> — AiiRob tự mở các công cụ soạn bài."
             "<details><summary>Các bước trên ChatGPT</summary>" + KET_NOI_CHATGPT + "</details>"
             "<b>Claude Code:</b> chạy <span class='chep' data-chep='claude mcp add --transport http aiirob-soan {goc}/mcp-soan'>"
             "<code>claude mcp add --transport http aiirob-soan {goc}/mcp-soan</code></span> rồi gõ <code>/mcp</code> → Authenticate → đăng nhập."),
            ("Kiểm kết nối", "Trong chat gõ <b>«Mình là ai?»</b>. AiiRob trả lời bạn là <b>giáo viên</b> và liệt kê quyền — vậy là đã nối đúng."),
            ("Soạn khoá", "Nói với AI: <b>«Soạn khoá giao tiếp tiếng Anh cho học sinh lớp 8, 10 ngày»</b>. AI soạn từng ngày học, AiiRob kiểm và lưu "
             "<b>bản nháp</b>. Đã có file soạn sẵn (Master Prompt + «Ngày 1 · …», «Ngày 2 · …») thì nạp ở /giao-vien mục <b>Nạp gói giáo trình</b>."),
            ("Học thử", "Nói <b>«Học thử khoá &lt;mã khoá&gt;»</b> — bạn học như một người học thật, tiến độ học thử tách riêng."),
            ("Thẩm định và gửi duyệt", "Nói <b>«Thẩm định khoá &lt;mã&gt; rồi xuất bản»</b>. AI chấm theo tiêu chí; đạt thì AiiRob xuất bản "
             "(hoặc đưa vào hàng <b>Chờ duyệt</b> của quản trị nếu bạn chưa có quyền xuất bản)."),
            ("Theo dõi lớp", "Trang /giao-vien hiện từng người học trong lớp bạn phụ trách — con được phụ huynh nhập mã lớp hoặc được quản trị gắn "
             "vào lớp: đang ở <b>ngày</b> mấy, điểm kiểm, lần học cuối, nội dung bị báo sai."),
        ],
    },
    {
        "id": "quan-tri", "ten": "Quản trị", "bieu_tuong": "🛠️",
        "mo": "Tạo tài khoản giáo viên, tạo lớp, duyệt khoá giáo viên gửi và theo dõi toàn hệ thống ở trang /admin. Phụ huynh tự đăng ký.",
        "buoc": [
            ("Đăng nhập trang quản trị", "Vào <a href='/admin'>{goc}/admin</a> bằng mật khẩu quản trị."),
            ("Tạo tài khoản", "Mục <b>Tài khoản</b>: tạo <b>Giáo viên</b> (cần quyền <b>soạn</b>, thêm <b>xuất bản</b> nếu được tự xuất bản). "
             "Phụ huynh tự đăng ký và tự thêm các con; quản trị vẫn tạo được tài khoản <b>Phụ huynh</b> khi cần."),
            ("Tạo lớp, gắn giáo viên và khoá", "Mục <b>Lớp và giáo viên</b>: tạo lớp, số chỗ, hạn, khoá của lớp và giáo viên phụ trách."),
            ("Cấp quyền học, gắn lớp", "Mục <b>Quyền truy cập</b>: mở khoá cho từng người học (khi bật siết quyền; quyền của phụ huynh dùng chung "
             "cho các con), và bấm tên lớp để gắn từng con vào lớp — giáo viên lớp đó thấy tiến độ."),
            ("Duyệt khoá", "Mục <b>Chờ duyệt</b>: soát khoá giáo viên gửi, <b>Xuất bản</b> hoặc <b>Trả lại</b> kèm lý do."),
            ("Theo dõi", "<b>Tiến độ</b> (con nào đang ở ngày mấy), <b>Sức khoẻ bài học</b>, <b>Duyệt trang</b>, <b>Cảnh báo</b>."),
            ("Gửi hướng dẫn cho người dùng", "Gửi đúng đường cho từng vai: "
             "<span class='chep' data-chep='{goc}/huong-dan#phu-huynh'><code>/huong-dan#phu-huynh</code></span> · "
             "<span class='chep' data-chep='{goc}/huong-dan#giao-vien'><code>/huong-dan#giao-vien</code></span>"),
        ],
    },
]

# ---------------------------------------------------------------- hỏi-đáp soạn sẵn (không AI)
# (câu hỏi; từ khoá — không dấu, chữ thường, khớp NGUYÊN TỪ; câu trả lời HTML; vai được ưu tiên khi đang mở tab đó)

HOI_DAP = [
    ('Muốn kết nối lại hoặc đổi sang trợ lý AI khác?', ["ket noi lai", "doi tro ly", "doi cong cu", "mat ket noi", "claude", "codex", "openclaw", "doi sang"],
     "Phụ huynh: "
     "<a href='/phu-huynh/bat-dau?lai=1'>{goc}/phu-huynh/bat-dau?lai=1</a>; giáo viên: "
     "<a href='/giao-vien/bat-dau?lai=1'>{goc}/giao-vien/bat-dau?lai=1</a>. Chọn trợ lý (ChatGPT, Claude; giáo viên thêm Claude Code, "
     "Codex, OpenClaw), làm từng bước trên màn hình — AiiRob tự báo khi nhận được tin đầu tiên từ trợ lý mới.", ""),
    ('Kết nối AiiRob vào ChatGPT thế nào?', ["ket noi", "noi chatgpt", "them aiirob", "cai aiirob", "add", "connector", "ung dung", "plugin", "mcp"],
     "Không bắt buộc — con học ngay trong app AiiRob. Muốn học thêm trong ChatGPT: làm một lần trên chatgpt.com: Cài đặt → Ứng dụng → "
     "Thêm/Tạo, dán địa chỉ <code>{goc}/mcp</code>, chọn OAuth, rồi đăng nhập bằng tài khoản AiiRob. Xem bước «Học cùng ChatGPT/Claude» "
     "ở tab <a href='#phu-huynh'>Phụ huynh</a>.", ""),
    ('Con học ở đâu, có cần ChatGPT không?', ["hoc o dau", "can chatgpt", "khong co chatgpt", "hoc trong app", "gia su", "hoi rob", "bat buoc"],
     "Con học ngay trong app AiiRob: tab Học → chạm tên con → làm bài, được chấm ngay, bấm «Hỏi Rob» khi chưa hiểu, làm đúng được điểm "
     "thưởng. Không cần ChatGPT hay Claude; nhà đã dùng thì kết nối thêm cũng được, chung tiến độ với app.", "phu-huynh"),
    ('Không thấy nút tạo ứng dụng trong ChatGPT?', ["khong thay", "developer", "nut tao", "khong co nut", "khong tao duoc"],
     "Không thấy nút tạo ứng dụng: vào Cài đặt → Ứng dụng → Nâng cao (Advanced) và bật <b>Developer mode</b>. Mục này cần tài khoản "
     "ChatGPT có hỗ trợ ứng dụng tuỳ chỉnh và làm trên trình duyệt máy tính, không làm trong app điện thoại.", ""),
    ('Quên mật khẩu / không đăng nhập được?', ["mat khau", "quen", "dang nhap khong duoc", "sai mat khau", "khong dang nhap", "khoa tai khoan"],
     "Sai mật khẩu 5 lần sẽ bị chặn 15 phút. Đăng ký bằng Google/Facebook thì đăng nhập lại bằng Google/Facebook. Quên mật khẩu thì nhờ AiiLab đặt lại "
     "(hotline " + HOTLINE + ") — AiiRob chưa tự gửi mã qua email/SMS.", ""),
    ('Chọn hoặc đổi khoá ở đâu?', ["chon khoa", "doi khoa", "khoa khac", "hoc khoa", "chon giao trinh"],
     "Chọn khoá cho từng con trong app (hồ sơ con → Đổi khoá), ở <a href='/phu-huynh'>/phu-huynh</a>, hoặc nói tên khoá trong chat "
     "ChatGPT/Claude («Hôm nay học German»). Mọi cách dùng chung một bản ghi: chọn ở đâu thì chỗ kia thấy ngay.", "phu-huynh"),
    ('Xem mình học tới đâu?', ["hoc toi dau", "dang o dau", "tien do", "ngay may", "hoc den dau"],
     "Trong app: tab Học và hồ sơ con ghi ngày đang học, điểm thưởng; trang /phu-huynh cũng vậy. Học trong ChatGPT/Claude thì hỏi "
     "«Mình học tới đâu rồi?» — AiiRob báo ngày đang học và đưa ba lựa chọn Ôn lại / Học lại từ đầu / Học tiếp.", ""),
    ('«Ngày học» là gì?', ["nut", "ngay hoc", "buoi", "don vi"],
     "AiiRob đếm tiến độ theo <b>ngày học</b>: khoá luyện nói mỗi ngày là một buổi vài câu; gói giáo trình mỗi ngày một bài; "
     "khoá kiến thức mỗi phần là một ngày.", ""),
    ('Nhà có nhiều con thì sao?', ["nhieu be", "hai be", "hai con", "nhieu con", "ho so", "them be", "them con", "nguoi hoc", "anh chi em", "phu huynh"],
     "Một tài khoản phụ huynh cho cả nhà: trong app hoặc ở /phu-huynh → Thêm con, gõ «Na, Bin». Mỗi con có khoá và tiến độ riêng, "
     "app và trang phụ huynh hiện mọi con trên một màn; vào tab Học chạm tên con nào là con đó học.", "phu-huynh"),
    ('Con có cần tài khoản riêng không?', ["tai khoan rieng", "hoc vien", "ma hoc vien", "ma 8", "ma ca nhan", "dung ma", "con dang nhap"],
     "Không. AiiRob chỉ có tài khoản phụ huynh; con là hồ sơ trong tài khoản đó và không đăng nhập. Mã học viên cũ đã bỏ; mã lớp của "
     "thầy cô thì phụ huynh nhập cho từng con ở trang phụ huynh.", ""),
    ('Có mã lớp thì nhập ở đâu?', ["ma lop", "vao lop", "lop cua thay co"],
     "Phụ huynh vào /phu-huynh, trên thẻ của con bấm «Nhập mã lớp cho …», gõ mã thầy cô đưa. Con vào lớp và được các khoá của lớp.", "phu-huynh"),
    ('Giáo viên có thấy con tôi học không?', ["giao vien thay", "giao vien xem", "lop cua con", "thay co thay"],
     "Có, nếu con thuộc lớp của thầy cô: phụ huynh nhập mã lớp cho con ở /phu-huynh, hoặc quản trị gắn ở /admin → Quyền truy cập. Giáo viên chỉ thấy người trong lớp mình.", "phu-huynh"),
    ('Ôn lại, học lại từ đầu, học tiếp khác nhau thế nào?', ["on lai", "hoc lai", "tu dau", "lam lai"],
     "Nói «Ôn lại» để ôn các câu đến hạn, «Học lại từ đầu» để quay về ngày 1 (lịch sử vẫn giữ), «Học tiếp» để vào đúng chỗ đang học.", "phu-huynh"),
    ('Dùng trên điện thoại, nói bằng giọng được không?', ["dien thoai", "giong noi", "voice", "iphone", "android", "app"],
     "Có. App AiiRob chạy trên điện thoại và máy tính bảng (iPhone, Android) — con học ngay trong app. Muốn nói bằng giọng thì dùng "
     "ChatGPT: kết nối một lần trên chatgpt.com (máy tính) là app ChatGPT điện thoại dùng được AiiRob, cả khi nói chuyện bằng giọng.", ""),
    ('Giáo viên soạn khoá thế nào?', ["soan khoa", "tao khoa", "soan bai", "giao trinh moi", "nap goi", "master prompt", "file docx"],
     "Giáo viên soạn bằng AI của mình: nói «Soạn khoá … cho học sinh lớp …», AiiRob kiểm và lưu nháp. Có sẵn file Master Prompt + «Ngày 1 · …» "
     "thì nạp ở /giao-vien mục Nạp gói giáo trình. Xem tab <a href='#giao-vien'>Giáo viên</a>.", "giao-vien"),
    ('Giáo viên dùng Claude Code thế nào?', ["claude code", "khoa api", "terminal", "mcp-soan"],
     "Claude Code: <code>claude mcp add --transport http aiirob-soan {goc}/mcp-soan</code> rồi gõ /mcp để đăng nhập. "
     "Máy không có trình duyệt thì tạo khoá API ở /giao-vien.", "giao-vien"),
    ('Xuất bản và duyệt khoá ra sao?', ["xuat ban", "duyet", "cho duyet", "tra lai", "tham dinh"],
     "Giáo viên nói «Thẩm định khoá &lt;mã&gt; rồi xuất bản». Có quyền xuất bản thì lên ngay; chưa có thì vào hàng Chờ duyệt ở /admin, "
     "quản trị Xuất bản hoặc Trả lại kèm lý do.", "giao-vien"),
    ('Quản trị tạo tài khoản, lớp ở đâu?', ["tao tai khoan", "cap tai khoan", "them giao vien", "lop hoc", "tao lop", "gan lop"],
     "Phụ huynh tự đăng ký. Quản trị tạo tài khoản Giáo viên (hoặc Phụ huynh khi cần) ở /admin → Tài khoản, tạo lớp và gắn giáo viên ở → Lớp và giáo viên, "
     "mở khoá và gắn người học vào lớp ở → Quyền truy cập.", "quan-tri"),
    ('Không thấy khoá nào?', ["chua duoc cap", "khong co khoa", "khong thay khoa", "danh sach trong"],
     "Danh sách khoá trống nghĩa là con chưa được cấp khoá nào. Nhập mã lớp thầy cô đưa, hoặc nhờ AiiLab mở khoá.", ""),
    ('AiiRob không trả lời / bị lỗi?', ["khong tra loi", "loi", "bi loi", "khong chay", "khong hoat dong", "dung"],
     "Trong app: kiểm mạng, kéo màn xuống để tải lại, hoặc đăng xuất rồi đăng nhập lại. Trong ChatGPT/Claude: mở chat mới và gọi "
     "«AiiRob ơi …»; kiểm AiiRob còn bật trong Cài đặt → Ứng dụng; đăng nhập lại nếu ChatGPT báo hết phiên. "
     "Vẫn lỗi thì gọi hotline " + HOTLINE + ", nói lúc nào và câu đã gõ.", ""),
    ('Có tốn phí AI không?', ["chi phi", "tien", "mat phi", "token", "tra phi", "luot"],
     "Học trong app: chấm bài không tốn lượt; gia sư Rob do AiiRob trả phí AI, mỗi gia đình có số lượt hỏi Rob mỗi tháng (gói miễn "
     "phí ít lượt, Premium nhiều lượt hơn). Học trong ChatGPT/Claude thì buổi học chạy bằng tài khoản AI của chính bạn.", ""),
    ('AiiRob lưu những gì?', ["rieng tu", "luu gi", "du lieu", "bao mat"],
     "AiiRob lưu tên hiển thị, tiến độ, câu trả lời bài tập và các câu con hỏi Rob gần nhất trong app (để Rob nhớ đang nói gì). "
     "Câu hỏi gửi tới nhà cung cấp AI không kèm tên thật của con. Cuộc trò chuyện trong ChatGPT/Claude thì AiiRob không lưu. Chi tiết ở "
     "<a href='/quyen-rieng-tu'>Quyền riêng tư</a>.", ""),
]

CHU_KHONG_KHOP = ("Mình chưa có câu trả lời soạn sẵn cho câu này. Bạn có thể: (1) mở app AiiRob → Hỗ trợ để nhắn AiiLab; "
                  "(2) gọi hotline AiiLab " + HOTLINE + ".")

GOI_Y_HOI = ["Con học ở đâu?", "Kết nối ChatGPT thế nào?", "Quên mật khẩu", "Nhà có hai con thì sao?",
             "Ngày học là gì?", "Giáo viên soạn khoá thế nào?"]


def tra_loi(cau: str, vai: str = "") -> str:
    """Bản Python của bộ khớp trong trình duyệt (để test): câu hỏi → câu trả lời soạn sẵn, hoặc CHU_KHONG_KHOP."""
    q = " " + bo_dau(cau) + " "
    tot, diem = None, 0
    for _, tu, tl, v in HOI_DAP:
        d = sum(len(t) for t in tu if f" {t} " in q) + (1 if v and v == vai else 0)
        if d > diem:
            tot, diem = tl, d
    return (tot if diem >= 3 else CHU_KHONG_KHOP).replace("{goc}", _goc())


def bo_dau(s: str) -> str:
    import unicodedata
    s = unicodedata.normalize("NFD", (s or "").lower().replace("đ", "d"))
    s = "".join(c for c in s if unicodedata.category(c) != "Mn")
    return " ".join("".join(c if c.isalnum() else " " for c in s).split())


# ---------------------------------------------------------------- dựng trang

# Dùng chung bộ giao diện `giao_dien.py` (18/10); khối dưới chỉ là phần riêng của trang hướng dẫn. Màu nhấn của trang
# là màu AI (indigo); nút tô đặc duy nhất là «Cần giúp?».
import giao_dien as gd
import trang_oauth as t

CSS = gd.CSS + """
:root{--chinh-nhat:var(--ai-nen);--ok-nhat:var(--ok-nen)}
html{scroll-behavior:smooth}
main{padding-bottom:120px}
h2{margin:0 0 4px}
.vai .phu{margin:0}
.tab{display:flex;gap:8px;flex-wrap:wrap;margin:22px 0 16px;padding:0;list-style:none}
.tab a{display:inline-flex;gap:6px;align-items:center;min-height:44px;padding:9px 16px;border-radius:999px;border:1px solid var(--vien);background:var(--the);
  color:var(--chu);text-decoration:none;font-weight:700;font-size:15px}
.tab a[aria-current=true]{background:var(--ai-nen);border-color:var(--ai);color:var(--ai)}
.vai{background:var(--the);border:1px solid var(--vien);border-radius:18px;padding:22px 20px;margin-bottom:18px;scroll-margin-top:12px}
.tien{display:flex;align-items:center;gap:10px;margin:12px 0 4px;font-size:14px;color:var(--mo)}
.thanh{flex:1;height:8px;background:var(--vien);border-radius:99px;overflow:hidden}.thanh i{display:block;height:100%;width:0;background:var(--ai);transition:width .3s}
ol.buoc{list-style:none;margin:14px 0 0;padding:0;counter-reset:b}
ol.buoc>li{counter-increment:b;position:relative;padding:14px 14px 14px 58px;border:1px solid var(--vien);border-radius:14px;margin-top:10px}
ol.buoc>li::before{content:counter(b);position:absolute;left:14px;top:14px;width:30px;height:30px;border-radius:50%;background:var(--chinh-nhat);
  color:var(--ai);font-weight:800;display:flex;align-items:center;justify-content:center}
ol.buoc>li{background:var(--the)}ol.buoc>li.xong{background:var(--ok-nhat);border-color:transparent}ol.buoc>li.xong::before{content:"✓";background:var(--ai);color:#fff}ol.buoc>li.xong h3{text-decoration:line-through;text-decoration-color:var(--vien-o)}
ol.buoc h3{font-size:17px;margin:2px 0 4px}ol.buoc p{margin:0}
ol.con{margin:6px 0;padding-left:20px}ol.con li{margin:3px 0}
label.da{display:inline-flex;gap:6px;align-items:center;margin-top:8px;font-size:14px;color:var(--mo);cursor:pointer}
label.da input{width:18px;height:18px;accent-color:var(--ok)}
code{overflow-wrap:anywhere}
.chep button{display:inline-flex;width:auto;min-height:32px;margin:0 0 0 6px;font-size:14px;font-weight:800;padding:2px 12px;border:1px solid var(--vien-o);border-radius:8px;
  background:var(--the);color:var(--chu);cursor:pointer}

.hd{background:var(--the);border:1px solid var(--vien);border-radius:18px;padding:20px;margin-top:8px}
.hd dl{margin:8px 0 0}.hd dt{font-weight:700;margin-top:10px}.hd dd{margin:2px 0 0}
#mo-hoi{position:fixed;right:16px;bottom:16px;z-index:5;width:auto;margin:0;font:inherit;font-weight:800;padding:12px 18px;border:0;border-radius:99px;
  background:var(--chinh);color:var(--chinh-chu);box-shadow:0 6px 20px rgba(0,0,0,.18);cursor:pointer}
#hoi{position:fixed;right:16px;bottom:16px;z-index:6;width:min(380px,calc(100vw - 32px));height:min(540px,calc(100vh - 32px));display:flex;
  flex-direction:column;background:var(--the);border:1px solid var(--vien);border-radius:18px;box-shadow:0 12px 40px rgba(0,0,0,.25)}
#hoi[hidden]{display:none}
#hoi header{display:flex;gap:8px;align-items:center;justify-content:space-between;padding:12px 14px;border-bottom:1px solid var(--vien)}
#hoi header button{width:44px;min-height:44px;margin:0;padding:0;border:0;background:transparent;color:var(--mo);font-size:24px;cursor:pointer;line-height:1}
#log{flex:1;overflow:auto;padding:12px 14px;display:flex;flex-direction:column;gap:8px}
.bong{max-width:88%;padding:9px 12px;border-radius:14px;font-size:14.5px}.bong.toi{align-self:flex-end;background:var(--chinh);color:var(--chinh-chu)}
.bong.rob{align-self:flex-start;background:var(--nen);border:1px solid var(--vien)}.bong.rob a{font-weight:700}
.goi-y{display:flex;flex-wrap:wrap;gap:6px;padding:0 14px 8px}
.goi-y button{width:auto;min-height:36px;margin:0;font:inherit;font-size:14px;font-weight:600;padding:5px 12px;border:1px solid var(--vien);border-radius:99px;background:var(--nen);color:var(--chu);cursor:pointer}
#hoi form{display:flex;gap:8px;padding:10px 14px;border-top:1px solid var(--vien)}
#hoi input{flex:1;min-width:0;font:inherit;font-size:16px;padding:9px 14px;border:1px solid var(--vien);border-radius:99px;background:var(--nen);color:var(--chu)}
#hoi form button{width:auto;min-height:44px;margin:0;padding:9px 18px;border-radius:99px}
.an{position:absolute;width:1px;height:1px;overflow:hidden;clip:rect(0 0 0 0)}
footer{padding-bottom:90px}
@media (max-width:560px){ol.buoc>li{padding-left:50px}ol.buoc>li::before{left:10px}}
"""

JS = r"""
(function(){
  var VAI = __VAI__, HD = __HD__, KHONG = __KHONG__;
  function lay(k){try{return JSON.parse(localStorage.getItem(k)||"null")}catch(e){return null}}
  function dat(k,v){try{localStorage.setItem(k,JSON.stringify(v))}catch(e){}}
  // tab: chỉ hiện một vai; mặc định theo #neo, rồi theo lần trước
  var tabs=[].slice.call(document.querySelectorAll(".tab a"));
  function moVai(id,cuon){
    if(VAI.indexOf(id)<0) id=VAI[0];
    VAI.forEach(function(v){document.getElementById(v).hidden = v!==id});
    tabs.forEach(function(a){a.setAttribute("aria-current", a.hash==="#"+id ? "true":"false")});
    dat("hd_vai",id); if(cuon) document.getElementById(id).scrollIntoView({block:"start"});
  }
  tabs.forEach(function(a){a.addEventListener("click",function(e){e.preventDefault();history.replaceState(null,"",a.hash);moVai(a.hash.slice(1),false)})});
  window.addEventListener("hashchange",function(){if(VAI.indexOf(location.hash.slice(1))>=0) moVai(location.hash.slice(1),true)});
  if(location.hash==="#cha-me"||location.hash==="#hoc-vien")history.replaceState(null,"","#phu-huynh");   // link cũ trước 18/10
  moVai(VAI.indexOf(location.hash.slice(1))>=0 ? location.hash.slice(1) : (VAI.indexOf(lay("hd_vai"))>=0?lay("hd_vai"):VAI[0]),false);
  // ô "Đã xong": nhớ trong trình duyệt này
  VAI.forEach(function(v){
    var sec=document.getElementById(v), o=[].slice.call(sec.querySelectorAll("ol.buoc>li")), luu=lay("hd_xong_"+v)||[];
    var thanh=sec.querySelector(".thanh i"), chu=sec.querySelector(".tien span");
    function ve(){var n=0;o.forEach(function(li,i){var x=luu.indexOf(i)>=0;li.classList.toggle("xong",x);li.querySelector("input").checked=x;if(x)n++});
      thanh.style.width=(o.length?100*n/o.length:0)+"%";chu.textContent=n+"/"+o.length+" bước đã xong"}
    o.forEach(function(li,i){li.querySelector("input").addEventListener("change",function(e){
      luu=luu.filter(function(k){return k!==i}); if(e.target.checked) luu.push(i); dat("hd_xong_"+v,luu); ve()})});
    ve();
  });
  // nút Chép
  [].slice.call(document.querySelectorAll(".chep")).forEach(function(s){
    var b=document.createElement("button");b.type="button";b.textContent="Chép";s.appendChild(b);
    b.addEventListener("click",function(){var t=s.getAttribute("data-chep");
      (navigator.clipboard?navigator.clipboard.writeText(t):Promise.reject()).then(function(){b.textContent="Đã chép ✓"},function(){window.prompt("Chép địa chỉ này:",t)});
      setTimeout(function(){b.textContent="Chép"},2000)})});
  // hỏi-đáp soạn sẵn: khớp từ khoá, KHÔNG gọi AI
  function boDau(s){return (s||"").toLowerCase().replace(/đ/g,"d").normalize("NFD").replace(/[̀-ͯ]/g,"").replace(/[^a-z0-9]+/g," ").trim()}
  function traLoi(c){var q=" "+boDau(c)+" ",tot=null,diem=0,vai=(lay("hd_vai")||"");
    HD.forEach(function(h){var d=0;h[0].forEach(function(t){if(q.indexOf(" "+t+" ")>=0)d+=t.length});if(h[2]&&h[2]===vai)d+=1;if(d>diem){diem=d;tot=h[1]}});
    return diem>=3?tot:KHONG}
  var hoi=document.getElementById("hoi"),mo=document.getElementById("mo-hoi"),log=document.getElementById("log"),f=document.getElementById("f-hoi"),o=document.getElementById("o-hoi");
  function bong(ai,html){var d=document.createElement("div");d.className="bong "+ai;if(ai==="toi")d.textContent=html;else d.innerHTML=html;log.appendChild(d);log.scrollTop=log.scrollHeight}
  function hoiCau(c){if(!c.trim())return;bong("toi",c);setTimeout(function(){bong("rob",traLoi(c))},250)}
  mo.hidden=false;
  mo.addEventListener("click",function(){hoi.hidden=false;mo.hidden=true;if(!log.children.length)bong("rob","Chào bạn! Mình trả lời các câu hay gặp về cách dùng AiiRob. Bạn cần giúp gì?");o.focus()});
  document.getElementById("dong-hoi").addEventListener("click",function(){hoi.hidden=true;mo.hidden=false;mo.focus()});
  document.addEventListener("keydown",function(e){if(e.key==="Escape"&&!hoi.hidden){hoi.hidden=true;mo.hidden=false}});
  f.addEventListener("submit",function(e){e.preventDefault();hoiCau(o.value);o.value=""});
  [].slice.call(document.querySelectorAll("#hoi .goi-y button")).forEach(function(b){b.addEventListener("click",function(){hoiCau(b.textContent)})});
  document.getElementById("hd-tinh").hidden=true;
})();
"""


def _buoc(b: tuple[str, str], goc: str) -> str:
    tieu, noi = b
    return (f'<li><h3>{_e(tieu)}</h3><p>{noi.replace("{goc}", _e(goc))}</p>'
            '<label class="da"><input type="checkbox"> Đã xong bước này</label></li>')


def trang() -> str:
    goc = _goc()
    tab = "".join(f'<li><a href="#{v["id"]}" aria-current="false"><span aria-hidden="true">{gd.icon_vai(v["id"], v["bieu_tuong"])}</span>{_e(v["ten"])}</a></li>'
                  for v in VAI)
    vai = "".join(
        f'<section class="vai" id="{v["id"]}" aria-labelledby="t-{v["id"]}"><h2 id="t-{v["id"]}"><span aria-hidden="true">{gd.icon_vai(v["id"], v["bieu_tuong"], 40)}</span> {_e(v["ten"])}</h2>'
        f'<p class="phu">{_e(v["mo"])}</p><div class="tien"><div class="thanh"><i></i></div><span>0/{len(v["buoc"])} bước đã xong</span></div>'
        f'<ol class="buoc">{"".join(_buoc(b, goc) for b in v["buoc"])}</ol></section>'
        for v in VAI)
    import icon_hang
    hd = [(tu, icon_hang.gan_logo(tl.replace("{goc}", goc), css=False), v) for _, tu, tl, v in HOI_DAP]
    # bản không JS: hỏi-đáp thành danh sách đọc được (JS ẩn đi, dùng khung chat)
    tinh = "".join(f'<dt>{_e(c)}</dt><dd>{tl.replace("{goc}", goc)}</dd>' for c, _, tl, _ in HOI_DAP)
    js = (JS.replace("__VAI__", json.dumps([v["id"] for v in VAI]))
            .replace("__HD__", json.dumps(hd, ensure_ascii=False).replace("</", "<\\/"))
            .replace("__KHONG__", json.dumps(icon_hang.gan_logo(CHU_KHONG_KHOP, css=False), ensure_ascii=False).replace("</", "<\\/")))
    goi_y = "".join(f'<button type="button">{_e(c)}</button>' for c in GOI_Y_HOI)
    return (
        '<!doctype html><html lang="vi"><head><meta charset="utf-8">'
        '<meta name="viewport" content="width=device-width,initial-scale=1"><meta name="color-scheme" content="light dark">'
        '<meta name="description" content="Hướng dẫn từng bước dùng AiiRob cho phụ huynh, giáo viên và quản trị.">'
        f'{t.ICON_HEAD}<title>Hướng dẫn — AiiRob</title>{gd.FONT}<style>{CSS}</style></head>'
        f'<body class="rong"><header class="tren"><a href="/" aria-label="AiiRob — trang chủ">{t.LOGO}</a><a class="ten-sp" href="/">AiiRob</a>'
        '<span class="phai"><span class="tay">hướng dẫn 4 vai</span></span></header><main>'
        '<h1>Bắt đầu với AiiRob</h1>'
        '<p class="phu">Chọn vai của bạn và làm lần lượt từng bước. Con học ngay trong app AiiRob (ChatGPT, Claude là tuỳ chọn thêm); tiến độ '
        'đếm theo <b>ngày học</b>. Bí ở đâu thì bấm <b>Cần giúp?</b> ở góc dưới.</p>'
        f'<ul class="tab" aria-label="Chọn vai">{tab}</ul>{vai}'
        f'<section class="hd" id="hd-tinh"><h2>Câu hỏi thường gặp</h2><dl>{tinh}</dl>'
        f'<p class="phu" style="margin-top:12px">{_e(CHU_KHONG_KHOP)}</p></section>'
        '</main>'
        f'<footer>AiiLab · Hotline {HOTLINE} · <a href="/quyen-rieng-tu">Quyền riêng tư</a> · <a href="/dieu-khoan">Điều khoản</a></footer>'
        '<button id="mo-hoi" type="button" hidden>Cần giúp?</button>'
        '<div id="hoi" role="dialog" aria-label="Hỏi về cách dùng AiiRob" hidden>'
        '<header><b>Hỏi về cách dùng AiiRob</b><span class="pill" style="margin-left:auto">trả lời soạn sẵn</span><button type="button" id="dong-hoi" aria-label="Đóng">×</button></header>'
        '<div id="log" aria-live="polite"></div>'
        f'<div class="goi-y">{goi_y}</div>'
        '<form id="f-hoi"><label for="o-hoi" class="an">Câu hỏi</label>'
        '<input id="o-hoi" autocomplete="off" maxlength="200" placeholder="Gõ câu hỏi, vd: quên mật khẩu">'
        '<button type="submit">Gửi</button></form></div>'
        f'<script>{js}</script></body></html>')
