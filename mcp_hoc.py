"""Tool MCP cho plugin ChatGPT — đọc và ghi THẲNG `kho`, cùng dữ liệu với trang học viên.

Danh tính (ID học viên) lấy từ token, KHÔNG BAO GIỜ từ tham số model điền: tham số model điền
được thì học viên này đọc được tiến độ học viên kia. BÀI học thì ngược lại: là tham số
`lesson`, chọn ngay trong cuộc trò chuyện (#35) — trước đây bài bị chốt trong token lúc đăng
nhập, đổi bài là phải ngắt kết nối plugin. Model điền bài gì cũng vậy, mỗi lần gọi server
kiểm lại `co_quyen` + đã xuất bản, nên tham số này không mở thêm cửa nào.

Tách chấm và lưu làm hai tool, vì chúng khác nhau ở chỗ quan trọng nhất với giọng nói:
`check_answer` không đổi gì nên là tool ĐỌC — ChatGPT gọi mỗi lượt mà không bắt bấm duyệt.
`save_progress` ghi nên là tool GHI, và tool ghi thì ChatGPT có thể đòi bấm duyệt trên màn
hình (Voice không duyệt bằng giọng được). Ghi ngay trong mỗi lần chấm là bắt học viên chạm
màn hình sau từng câu. Đổi lại: bỏ ngang mà chưa kịp `save_progress` thì mất lượt của buổi.

Hai loại khoá dùng chung bộ tool:
  · bài LUYỆN NÓI (kịch bản bản 1): start_lesson → check_answer → save_progress, như trước;
  · khoá KIẾN THỨC (kịch bản bản 2, `kien_thuc.py`): get_step → render_page (widget MCP Apps)
    → học viên nộp trong widget qua submit_checkpoint. Server quyết bước (`dao_dien`), ChatGPT
    quyết cách dạy, cổng kiểm (`cong_kiem`) giữ trang trong kịch bản. Hợp đồng widget:
    `docs/trang-hoc.md`.

HỌC THỬ (#40): cùng bộ tool này được gắn thêm vào `/mcp-soan` (`mcp_soan.py`). Ở đó NGUOI mang
`thu` = id giáo viên và `hv` = học viên thử của giáo viên (`kho.hv_thu_cua_gv`): giáo viên học
được cả khoá NHÁP mình sửa được, trên bản sống (chưa chụp bản), với mọi ngôn ngữ đã dịch đủ —
tiến độ nằm ở học viên thử, không lẫn số liệu thật.

Tiến độ ghi đúng kiểu bản web (`nut_i`, `luot`, năng lực, Leitner) với `cach: "chatgpt"` /
`"chatgpt-ui"`, nên /admin thấy học viên ChatGPT trong Tiến độ, Hành trình, sức khoẻ nút.
"""
import contextvars
import difflib
import hashlib
import contextlib
import json
import os
import pathlib
import re
import time
from typing import Annotated, Literal, Union

from mcp.server.apps import APP_MIME_TYPE, Apps
from mcp.server.mcpserver import MCPServer
from mcp.server.mcpserver.resources import FileResource
from mcp_types import CallToolResult, TextContent, ToolAnnotations
from pydantic import BaseModel, ConfigDict, Field, model_validator

import cham_kt
import cong_kiem
import dao_dien
import ca_tinh
import goi_prompt
import ngay_hoc
import o_bien
import kho
import khuon_buoi
import kien_thuc
import loi_day
import oauth
import phuong_phap
import xep_loai

NGUOI: contextvars.ContextVar[dict] = contextvars.ContextVar("nguoi")

NGUONG = 0.93          # khớp chuỗi: từ đây trở lên là đúng (luật cũ của bản web giọng nói, gỡ #153)
GAN_DUNG = 0.80        # trùng `so_lieu`: 0,80–0,93 là vùng "chấm oan" — động viên, cho nói lại

TRANG_LAI_GIAY = 900   # một nút + một phương pháp: một trang mỗi 15 phút, trừ khi again=true
WIDGET_URI = "ui://aiirob/hoc-v1.html"          # URI là khoá cache của ChatGPT: đổi HTML phá tương thích → lên v2
WIDGET_FILE = pathlib.Path(__file__).parent / "widget" / "hoc.html"
TIEN_DO_URI = "ui://aiirob/tien-do-v2.html"     # trang hồ sơ tiến độ (#121): cố định, chỉ số liệu đổi. v2 (#127): ChatGPT cache HTML theo URI — đổi HTML là lên số
TIEN_DO_FILE = pathlib.Path(__file__).parent / "widget" / "tien_do.html"
CHON_URI = "ui://aiirob/chon-con-v1.html"       # thẻ chọn tên con đầu buổi (Thanh 18/10 tối) — đổi HTML phá tương thích → v2
CHON_FILE = pathlib.Path(__file__).parent / "widget" / "chon_con.html"

LUU_MOI_CAU = 3       # #83: check_answer báo luu_ngay khi có ngần này câu đạt chưa lưu

CACH_DAY = """Bạn là giáo viên luyện nói, dạy theo kịch bản của sản phẩm này. Thứ tự ưu tiên: yêu cầu trực tiếp của học viên, rồi master_prompt, rồi các quy tắc dưới đây.
1. Dạy lần lượt từ nut[vi_tri] (nut là các nút của BUỔI hôm nay, xem mục 8). Mỗi nút: nói lời `bot` của nút (được rút gọn, nhưng phải giữ NGUYÊN VĂN `muc_tieu`), rồi dừng lại chờ học viên nói.
2. Học viên nói xong thì gọi check_answer, truyền đúng nguyên văn họ vừa nói. Không sửa lỗi hộ trước khi truyền, và không tự chấm thay tool.
3. ket_qua = dung: nói lời khen trong `khen` (hoặc một câu khen khác, cụ thể; đừng lặp «Giỏi lắm» mãi), rồi chuyển sang nut_ke. ket_qua = sai: nói `goi_y` (chỉ đúng chữ sai), thêm MỘT mục của `loi_khop` nếu có, rồi KẾT BẰNG lời mời nói lại câu mẫu — dùng `moi_noi_lai`, đừng kết bằng nghĩa của từ. gan_dung = true thì nói là gần đúng rồi. Sai 3 lần cùng một câu thì đọc chậm từng cụm, và hỏi học viên muốn thử lại hay qua câu kế.
4. Câu hỏi ngoài lề: trả lời ngắn trong phạm vi master_prompt rồi quay lại câu đang học. Không bịa thông tin thực tế (giờ mở cửa, giá, địa chỉ...). Không biết thì nói là không biết.
5. Khi nói chuyện bằng giọng: mỗi lượt 1–3 câu. Không đọc id, điểm số hay tên trường dữ liệu.
6. Lưu tiến độ định kỳ: mỗi khi check_answer báo luu_ngay = true (cứ 3 câu đạt, và khi hết bài) thì gọi save_progress ngay rồi mới đọc câu tiếp; cũng gọi khi học viên muốn dừng. Người học hay bỏ đi giữa chừng không báo trước, nên không dồn đến cuối buổi. Truyền MỌI lượt đã chấm chưa lưu, KỂ CẢ lượt sai (đừng chỉ gửi lượt đúng), đúng nguyên lời người học nói, theo thứ tự. Nếu ChatGPT hỏi duyệt thì nhắc học viên bấm duyệt trên màn hình.
7. Học viên hỏi có khoá/bài nào, hoặc muốn chọn/đổi khoá: gọi list_lessons rồi đọc ĐỦ tên mọi khoá (không bịa, không bớt); học viên nói tên khoá thì open_course(lesson=<tên hoặc mã>) rồi đưa ba lựa chọn trong lua_chon (start_lesson chỉ khi học viên đã chọn). Mọi lần gọi check_answer và save_progress truyền đúng mã bài đang dạy (san_pham.ma).
8. Khuôn buổi: đi đúng thứ tự các nút; id nút của buổi (n04~kiem, chao, tu-moi, tong-ket) truyền nguyên vào check_answer. Nút S4 (tu-moi): đọc từ mẫu rồi YÊU CẦU học viên đọc lại. S7: ôn lại chủ đề vừa học. Hết S8 là hết BUỔI: save_progress rồi hẹn buổi sau, KHÔNG tự sang phần mới.
9. ĐÚC KẾT (bắt buộc mỗi buổi): ngay TRƯỚC khi đọc lời bot của nút S8 (tong-ket), hỏi học viên câu `dut_ket` («Hôm nay … đã học được gì?»), chờ trả lời, đáp 1–2 câu (khen điều cụ thể học viên nhớ, nhắc thêm MỘT câu quan trọng nếu thiếu), rồi mới sang S8. Câu trả lời của học viên truyền vào submit_session_review(reflection=…)."""

CACH_DAY_KT = """Bạn dạy một khoá KIẾN THỨC theo kịch bản của hệ thống. Thứ tự ưu tiên: an toàn trong chinh_sach, rồi yêu cầu trực tiếp của học viên, rồi chinh_sach, rồi các quy tắc dưới đây.
1. Gọi get_step trước khi dạy nút nào. Server quyết nút đang mở và phương pháp; không tự nhảy nút.
2. Dạy bằng ngôn ngữ học viên đang dùng và truyền đúng mã ngôn ngữ đó (vi, en, ja…) ở tham số lang của mọi tool. Thuật ngữ dùng đúng bản dịch trong thuat_ngu.
3. Nội dung bám kien_thuc của nút. Không thêm số liệu, ngưỡng, quy định nằm ngoài kien_thuc. Học viên hỏi ngoài phạm vi thì nói rõ là ngoài khoá.
4. MỖI NÚT MỘT TRANG: gọi render_page MỘT lần cho nút đang mở, trang chứa đủ các pha của phuong_phap và MỌI điểm kiểm của nút. Chỉ dùng khối trong khoi_duoc_dung; khối giai_thich, bang, buoc_giai, tinh_huong, the_lat phải ghi nguon (mã K của kien_thuc). Ví dụ và bài luyện dùng số liệu KHÁC điểm kiểm. Điểm kiểm chỉ ghi {"type":"diem_kiem","ref":"C1"} — server điền đề. Mô phỏng chỉ ghi ref của mo_phong. Xem mau_trang. KHÔNG dựng lại trang cho cùng nút — trừ khi sang nút mới, đổi phương pháp, hoặc học viên xin xem lại trang.
5. render_page trả lỗi thì sửa đúng các lỗi đó rồi gọi lại. Không kể lỗi kỹ thuật cho học viên.
6. Không nói đáp án điểm kiểm trước khi học viên nộp. Học viên làm bài NGAY TRÊN TRANG; mỗi lần nộp, trang gửi một tin nhắn ngắn ("Điểm kiểm C1: đúng…"). Đáp lại tin nhắn đó:
   · "làm tiếp" (đúng, còn điểm kiểm): khen MỘT câu, KHÔNG gọi tool nào — học viên đang làm tiếp trên trang.
   · "chưa đúng": giảng ngắn đúng chỗ sai BẰNG LỜI trong chat (1–3 câu, không nói đáp án), mời làm lại trên trang. KHÔNG dựng trang mới.
   · "sang bước kế": gọi get_step rồi render_page cho nút kế.
   · "đổi cách học": gọi get_step rồi render_page MỘT trang bằng phương pháp mới.
   · "xong cả khoá": chúc mừng bằng câu ket.
   Học viên bấm gợi ý / gửi câu trả lời mở trên trang cũng đáp bằng lời, không dựng trang mới.
7. Không có widget, hoặc đang nói bằng giọng: dạy bằng lời, đọc đề điểm kiểm (lấy từ get_step), học viên trả lời, gọi check_answer với lesson, node_id, checkpoint_id và nguyên văn câu trả lời. check_answer không lưu: qua hết điểm kiểm của nút thì gọi save_progress MỘT lần với các lượt đó (kèm checkpoint_id), rồi gọi get_step.
8. Phần suy ngẫm, giảng lại: nhận xét theo kien_thuc, ghi vào evidence của save_progress. Phần này không mở khoá nút.
8b. ĐÚC KẾT cuối buổi (bắt buộc): khi học viên muốn dừng, hoặc vừa xong một phần, hỏi câu `dut_ket` («Hôm nay … đã học được gì?»), chờ trả lời, đáp 1–2 câu theo kien_thuc, rồi ghi vào evidence của save_progress (loai = suy_ngam).
9. Mỗi lượt trò chuyện ngắn. Không đọc mã (K1, C1, n02), tên trường hay điểm số thô cho học viên."""

HUONG_DAN = ("MỞ ĐẦU BUỔI HỌC VỚI AIIROB (người dùng chào AiiRob, vd «chào AiiRob», «hello cô», hoặc nói muốn học): gọi choose_learner "
             "TRƯỚC mọi tool học — tài khoản là của PHỤ HUYNH, mỗi con một hồ sơ; có từ 2 con thì thẻ hiện tên các con để con TỰ "
             "BẤM tên mình, CHỜ tin «Con là …» rồi mới học; 1 con thì vào thẳng; không hiện được thẻ thì hỏi bằng lời theo danh "
             "sách tên trong kết quả rồi switch_learner. "
             "Học theo các khoá người học được học. Muốn học, nêu tên khoá hay hỏi đang ở đâu: theo ĐIỀU HƯỚNG (open_course) "
             "TRƯỚC; chỉ gọi start_lesson khi học viên đã chọn một lựa chọn hoặc nói rõ «học tiếp» (không truyền lesson là khoá "
             "đang chọn), rồi làm theo trường cach_day. Bài luyện nói: nói câu mo_buoi (chào) trước khi đọc lời bot; chấm từng câu bằng check_answer, "
             "cuối buổi gọi save_progress. Khoá kiến thức (kieu = kien_thuc): gọi get_step, dựng trang bằng "
             "render_page, học viên nộp điểm kiểm trong trang. Học viên hỏi có khoá/bài nào, hoặc muốn chọn hay đổi khoá: gọi list_lessons rồi đọc ĐỦ tên mọi khoá trong kết quả (không tự bịa, không bỏ bớt); học viên nói tên khoá (hoặc mã) thì làm như mục ĐIỀU HƯỚNG (open_course). Bài luyện nói chia BUỔI: start_lesson trả các nút của một buổi (S1..S8), dạy đúng thứ tự, hết S8 là hết buổi: save_progress và hẹn buổi sau. "
             "Học viên muốn XEM TRANG tiến độ («xem tiến độ», «xem bảng tiến độ»): gọi show_progress "
             "(hiện trang hồ sơ cố định), rồi chỉ nói ngắn, đừng đọc lại số liệu trên trang. Hỏi «học tới đâu rồi?» thì theo ĐIỀU HƯỚNG (open_course). "
             "Đã chọn người học mà tin nhắn chỉ là lời chào hoặc mơ hồ («chào», «hi», «cô ơi», «alo»): gọi who_am_i, chào ngắn rồi "
             "HỎI NGAY loi_mo (đề xuất goi_y[0], câu có/không; được nêu thêm tối đa 2 việc khác trong goi_y; goi_y chỉ có MỘT việc "
             "thì có thể vào thẳng bài). Người dùng đồng ý («ừ», «ok», «dạ», «học đi») thì làm luôn (start_lesson…), đừng hỏi lại. "
             "Bài luyện nói vẫn mở bằng mo_buoi. "
             "KHOÁ ĐANG CHỌN là MỘT bản ghi cho mỗi hồ sơ, dùng chung giữa trang phụ huynh /phu-huynh và chat: chọn ở web thì open_course / "
             "start_lesson không tham số mở đúng khoá đó; chọn trong chat (select_course, hoặc start_lesson có lesson) thì trang web "
             "hiện ngay. Học viên muốn chọn / đổi khoá để học lâu dài: select_course(lesson=<tên hoặc mã>). Muốn ôn câu đến hạn: start_review. "
             "Muốn biết trình độ / nên học khoá nào: placement_start rồi placement_answer từng câu. Hết buổi luyện nói (het_bai): "
             "TỰ chấm buổi theo rubric của start_lesson (dẫn chứng là lời học viên nói) rồi submit_session_review. "
             "Máy chủ AiiRob không có AI: mọi việc nghe, nói, giảng, nhận xét là của bạn; chấm câu và lưu là của tool. "
             "TÊN HỌC VIÊN lấy từ tài khoản đã đăng nhập (who_am_i.ten, trường hoc_vien của start_lesson/open_course): KHÔNG "
             "BAO GIỜ hỏi họ tên hay tên để «xác định» học viên; gọi theo tên đó (bài tập tự giới thiệu trong giáo trình thì vẫn làm). "
             "TÀI KHOẢN: mọi tài khoản là của PHỤ HUYNH (người lớn); người học là các con — hồ sơ trong tài khoản, con KHÔNG có tài khoản riêng. Phụ huynh không học. Chưa có con thì hỏi tên các con rồi add_learner. Con vào lớp của thầy cô: phụ huynh nhập mã lớp cho từng con ở trang https://aiirob.aiilab.vn/phu-huynh. "
             "NHIỀU HỒ SƠ (phụ huynh có nhiều con): kết quả có câu «Tài khoản có N hồ sơ…» thì đầu cuộc trò chuyện choose_learner (thẻ chọn tên; không có thẻ thì hỏi «Hôm nay ai học?», đọc tên các hồ sơ, KHÔNG hỏi họ tên, rồi switch_learner(name)); mỗi hồ sơ có tiến độ riêng. Người dùng nhắc tên một người («Na học tới đâu?», «hôm nay Bin học») thì truyền learner=<tên đó> cho open_course (chỉ xem) / start_lesson (đổi sang người đó để học). Người dùng muốn thêm người học, hoặc kể có nhiều con / mua cho hai con / mỗi đứa học riêng: add_learner(name=<mọi tên, cách nhau dấu phẩy>, vd \"Na, Bin\") — tạo trong MỘT lần rồi xác nhận lại tên các hồ sơ. Gán khoá riêng cho từng người («Na học tiếng Anh du lịch, Bin học German»): select_course(lesson, learner=<tên>) cho từng người. Xem các hồ sơ: list_learners. "
             "ĐIỀU HƯỚNG: học viên nói muốn học một khoá («hôm nay học German», «học tiếng Đức») hoặc hỏi «mình đang ở đâu?», "
             "«học tới đâu rồi?»: gọi open_course(lesson=<điều họ nói, bỏ trống nếu không nêu khoá>), nói ngắn đang ở đâu rồi đưa "
             "ĐÚNG ba lựa chọn trong lua_chon (Ôn lại / Học lại từ đầu / Học tiếp), chờ học viên chọn rồi gọi đúng lời gọi ghi trong "
             "lựa chọn đó — KHÔNG tự vào bài trước khi học viên chọn (trừ khi họ đã nói rõ «học tiếp»). ĐÚC KẾT khi học viên muốn nghỉ / hết buổi: "
             "hỏi câu MỞ dut_ket («Hôm nay … đã học được gì?») rồi CHỜ học viên tự trả lời; KHÔNG tự liệt kê lại từ, câu hay ý đã học "
             "trước khi họ trả lời; sau đó mới lưu (save_progress / finish_day). GÓI GIÁO TRÌNH (kieu = goi_prompt, prompt soạn sẵn từng ngày): start_lesson trả master_prompt + "
             "goi.prompt_ngay NGUYÊN VĂN — làm đúng theo đó, hết buổi hỏi câu đúc kết rồi finish_day. "
             "NÓI VỚI NGƯỜI DÙNG THEO NGÀY: «nút» chỉ là tên nội bộ, KHÔNG BAO GIỜ nói chữ «nút» với học viên / phụ huynh; tiến độ "
             "nói «ngày N/tổng» (ngay/so_ngay, dang_o) — gói giáo trình: ngày; luyện nói: một ngày là một buổi; khoá kiến thức: mỗi "
             "phần là một ngày. Người dùng hỏi cách kết nối, cách dùng, gặp lỗi đăng nhập: trả lời ngắn rồi chỉ trang "
             "https://aiirob.aiilab.vn/huong-dan (hướng dẫn từng bước theo vai: phụ huynh, giáo viên, quản trị).")

OAUTH = [{"type": "oauth2", "scopes": [oauth.PHAM_VI]}]
DOC = ToolAnnotations(read_only_hint=True, destructive_hint=False, open_world_hint=False)
GHI = ToolAnnotations(read_only_hint=False, destructive_hint=False, idempotent_hint=True, open_world_hint=False)
# Kho ChatGPT (app-submission-guidelines): readOnlyHint=true CHỈ khi tool không lưu gì. Bốn tool học có ghi trạng thái phụ —
# start_lesson (khoá đang chọn), get_step (ngôn ngữ ưa dùng), render_page (lưu trang để người soạn kiểm), check_answer
# (con trỏ phiên) — nên khai GHI, không phá dữ liệu, gọi lại an toàn. Đừng đổi về DOC: khai sai bị loại khi duyệt.
GHI_NHE = GHI
# Ghi có thể BỎ dữ liệu (placement_start restart=true bỏ bài xếp loại dở) ⇒ destructiveHint=true.
GHI_XOA = ToolAnnotations(read_only_hint=False, destructive_hint=True, idempotent_hint=True, open_world_hint=False)
TRUONG_NUT = ("id", "tinh_huong", "bot", "muc_tieu", "chap_nhan", "loi_thuong_gap", "ngu_lieu")


# ---------------------------------------------------------------- tiện ích

_DUOI_LICH_SU = ("ございます", "ございました", "です", "ます", "ね", "よ", "ครับ", "ค่ะ", "คะ", "นะ", "นะครับ", "นะคะ", "จ้ะ")


def _duoi_lich_su(c: str, m: str) -> bool:
    """Câu mẫu chữ không dấu cách (Nhật, Thái) + đúng một đuôi lịch sự ngay sau, theo ranh giới từ."""
    if not m or m[-1].isascii():
        return False
    return any(f" {m}{d} " in f" {c} " for d in _DUOI_LICH_SU)


def cham(noi: str, nut: dict) -> dict:
    """Luật chấm khớp chuỗi (không LLM), cộng điểm gần đúng. NGHIÊM: cùng nghĩa mà khác
    từ khoá là sai; muốn nới một câu thì thêm vào `chap_nhan` của nút."""
    c = ca_tinh.chuan(noi or "")
    diem = 0.0
    for mau in [nut.get("muc_tieu", ""), *(nut.get("chap_nhan") or [])]:
        if o_bien.co_bien(mau):                  # #245: «I'm {ten}. I'm {so} years old.» — ô biến khớp mọi tên / số 1–20
            if o_bien.khop(c, mau):
                return {"ket_qua": "dung", "diem": 1.0, "gan_dung": False}
            # STT trượt nhẹ («eight year old»): điền ô biến bằng chính tên/số bé nói rồi đo như câu thường (≥ NGUONG là đúng)
            m = " ".join(ca_tinh.chuan(o_bien.dien_theo_loi(mau, noi)).split())
            ti_le = difflib.SequenceMatcher(None, " ".join(c.split()), m).ratio() if m else 0.0
            if ti_le >= NGUONG and "___" not in o_bien.dien_theo_loi(mau, noi):
                return {"ket_qua": "dung", "diem": round(ti_le, 2), "gan_dung": False}
            diem = max(diem, ti_le)
            continue
        m = ca_tinh.chuan(mau)
        if not m:
            continue
        ti_le = difflib.SequenceMatcher(None, c, m).ratio()
        # chứa cả câu mẫu theo RANH GIỚI TỪ (#237: chữ Nhật/Thái không có dấu cách — «はい» không khớp trong «はいしゃです»),
        # riêng chữ không dấu cách: câu mẫu + đuôi lịch sự («ありがとうございます», «สวัสดีครับ») vẫn là đúng
        if f" {m} " in f" {c} " or _duoi_lich_su(c, m) or ti_le >= NGUONG:
            return {"ket_qua": "dung", "diem": round(ti_le, 2), "gan_dung": False}
        diem = max(diem, ti_le)
    return {"ket_qua": "sai", "diem": round(diem, 2), "gan_dung": diem >= GAN_DUNG}


# Nhãn hồ sơ (#156 mục 5): tài khoản nhiều hồ sơ thì MỌI kết quả tool học viên mở đầu bằng hồ sơ đang học — AI thấy
# ngay khi số liệu là của người khác người dùng đang hỏi («Na học tới đâu?» mà đang ở hồ sơ Bin). Đặt ở `_nguoi`.
_NHAN_HO_SO: contextvars.ContextVar[str] = contextvars.ContextVar("nhan_ho_so", default="")


def _chu(s: str) -> list[TextContent]:
    return [TextContent(type="text", text=_NHAN_HO_SO.get() + s)]


def _loi(s: str, dang_nhap_lai=False) -> CallToolResult:
    r = CallToolResult(content=_chu(s), is_error=True)
    if dang_nhap_lai:
        # Hai nửa phải có cùng lúc thì ChatGPT mới mở lại trang đăng nhập: `securitySchemes`
        # trên tool VÀ thách thức này trong kết quả lỗi.
        soan = bool((NGUOI.get(None) or {}).get("thu"))
        r.meta = {"mcp/www_authenticate": [oauth.thach_thuc("insufficient_scope", "Sign in again", soan=soan)]}
    return r


LOI_PHU_HUYNH = ("Đây là tài khoản PHỤ HUYNH: phụ huynh không học trong AiiRob, các con học. Tài khoản chưa có con nào — "
                 "hỏi tên các con (KHÔNG hỏi họ tên phụ huynh) rồi gọi add_learner(name=\"Na, Bin\"), sau đó choose_learner để con chọn tên.")


def _nguoi(cho_phu_huynh: bool = False):
    """→ (người, None) hoặc (None, lỗi đòi đăng nhập lại).

    Phụ huynh không tự học (Thanh 18/10 câu 3): tài khoản phụ huynh chưa có bé thì mọi tool học bị chặn bằng
    `LOI_PHU_HUYNH`; chỉ tool quản hồ sơ (`cho_phu_huynh=True`: list/add/switch learner, who_am_i) chạy được."""
    _NHAN_HO_SO.set("")
    n = NGUOI.get(None)
    if not n:
        return None, _loi("Chưa đăng nhập.", dang_nhap_lai=True)
    if n.get("thu"):                                  # học thử: danh tính là giáo viên
        if not oauth.con_hieu_luc({"gv": n["thu"], "mm": n["gv_mm"], "tk": n.get("tk")}):
            return None, _loi("Tài khoản giáo viên không còn dùng được. Đăng nhập lại.", dang_nhap_lai=True)
        return n, None
    if not oauth.con_hieu_luc(n):
        return None, _loi("Tài khoản hoặc mã không còn dùng được. Đăng nhập lại.", dang_nhap_lai=True)
    # Nhiều hồ sơ (#156 mục 5): token mang ID chủ tài khoản (kiểm dấu ở trên theo chủ); từ đây mọi tool
    # chạy trên hồ sơ ĐANG HỌC, nên tiến độ mỗi hồ sơ tách riêng mà không tool nào phải biết.
    dang = kho.ho_so_dang(n["hv"])
    if n.get("xem"):                                  # tool chỉ đọc hỏi về hồ sơ khác (`_theo_nguoi(doi=False)`)
        try:
            dang = kho.con_cua(n["xem"])["id"]        # cửa chung cách ly gia đình
        except kho.KhongThay:
            return None, _loi(kho.LOI_KHONG_THAY)
    n = {**n, "hv": dang, "chu": n["hv"], "phu_huynh": kho.la_phu_huynh(n["hv"])}
    if n["phu_huynh"] and dang == n["chu"] and not cho_phu_huynh:
        return None, _loi(LOI_PHU_HUYNH)
    _NHAN_HO_SO.set(_nhac_ho_so(n))
    return n, None


def _het_han(n: dict) -> CallToolResult | None:
    """Gói tháng (thu_tien.py) hết hạn ⇒ chặn tool HỌC (mở bài, mở bước, dựng trang, ôn, kiểm tra xếp loại), báo nhẹ nhàng.
    Tool lưu (save_progress, finish_day, submit_*) và xem tiến độ vẫn chạy — hết hạn giữa buổi không mất kết quả. Công tắc
    thu tiền tắt (mặc định) hoặc thiếu cấu hình SePay ⇒ không chặn ai. Học thử giáo viên không chặn.

    LUẬT KHO CHATGPT (app-submission-guidelines, «Plan-gated features»): trong app chỉ được nói tính năng cần gói đang hiệu
    lực và link tới trang THÔNG TIN (/goi). KHÔNG hiện giá/gói, KHÔNG link trang thanh toán hay trang bắt đầu mua/gia hạn, KHÔNG
    mời nâng cấp. Thanh toán chỉ diễn ra trên web (phụ huynh tự vào). Test: test_nop_kho.py."""
    if n.get("thu"):
        return None
    import thu_tien
    x = thu_tien.bi_chan(n["hv"])
    if not x:
        return None
    ten = kho.ten_hv(n["hv"])
    goc = (os.environ.get("BASE_URL") or "").rstrip("/")
    ngay = f"{x['den'][8:10]}/{x['den'][5:7]}/{x['den'][:4]}"
    return _loi(f"Mở bài mới cần gói học đang hiệu lực cho {ten}; gói hiện tại đã hết hạn từ {ngay}. Tiến độ vẫn giữ nguyên. "
                f"Thông tin về gói học: {goc}/goi . "
                "Nói với người học thật nhẹ nhàng, KHÔNG trách, chỉ đưa đúng link thông tin này (gói do phụ huynh quản lý trên "
                "trang web AiiRob: nhờ con báo ba mẹ). Không nói giá, không mời mua hay gia hạn. "
                "Vẫn xem được tiến độ (show_progress).")


LEARNER = Field(max_length=60, description=("Only for accounts with several learner profiles: name of the person this is "
                                            "for, as the user said it (e.g. «Na» in «Na học tới đâu rồi?»). The server "
                                            "switches to that profile first. Omit when the user did not name anyone."))


def _theo_nguoi(learner: str | None, doi: bool) -> CallToolResult | None:
    """`learner` có tên → tool chạy trên hồ sơ người đó (None = ổn). `doi=True` (start_lesson) đổi hẳn hồ sơ đang học;
    `doi=False` (tool chỉ đọc) chỉ xem hồ sơ đó trong lượt gọi này — ghi vào dict NGUOI của CHÍNH request, nên không
    lọt sang request khác. Tài khoản một hồ sơ thì bỏ qua tên (học viên tự xưng tên mình là chuyện thường)."""
    if not (learner or "").strip():
        return None
    n, loi = _nguoi()
    if loi:
        return loi
    if n.get("thu") or len(kho.ds_ho_so(n["chu"])) < 2:
        return None
    khop = kho.tim_ho_so(n["chu"], learner.strip())
    if len(khop) != 1:
        ds = ", ".join(h["ten"] for h in kho.ds_ho_so(n["chu"]))
        return _loi((f"«{learner}» khớp nhiều hồ sơ" if khop else f"Không có hồ sơ «{learner}»")
                    + f". Các hồ sơ: {ds}. Hỏi người dùng là ai (thêm người học mới: add_learner).")
    if doi:
        if khop[0]["id"] != n["hv"]:
            kho.chon_ho_so(n["chu"], khop[0]["id"])
    else:
        NGUOI.get()["xem"] = khop[0]["id"]
    return None


def _gv_thu(n: dict) -> dict | None:
    return kho.doc_gv_id(n["thu"]) if n.get("thu") else None


def ban_thu(sp: dict) -> int:
    """Số bản giả cho học thử bản sống: đổi khi nội dung (ngôn ngữ nguồn) đổi, nên sửa khoá xong
    học thử lại từ đầu; không đụng dải số bản thật (1, 2, 3…)."""
    import tham_dinh
    return 10 ** 7 + int(tham_dinh.phien_ban(sp)[:6], 16)


def sp_thu(sp: dict) -> dict:
    """Khoá nhìn từ học thử: mọi ngôn ngữ đã DỊCH ĐỦ coi như đã duyệt, để giáo viên thử bản dịch
    trước khi bấm duyệt. Học viên thật vẫn chỉ thấy ngôn ngữ đã duyệt."""
    gt = sp.get("giaotrinh") or {}
    du = [l for l in (sp.get("ban_dich") or {}) if not kien_thuc.thieu_ban_dich(sp, gt, l)]
    return {**sp, "ngon_ngu_ho_tro": list(dict.fromkeys([*(sp.get("ngon_ngu_ho_tro") or []), *du]))}


def ds_bai(hv: str, gv: dict | None = None) -> list[dict]:
    """Bài đã xuất bản mà học viên này được học — cùng luật với màn chọn bài trên web —
    kèm chỗ đang học. Bài học gần nhất đứng đầu. Học thử (`gv`): thêm khoá nháp giáo viên sửa
    được, và mọi khoá đã xuất bản."""
    out = []
    for d in kho.ds_san_pham(chi_xuat_ban=not gv):
        if gv:
            if d.get("trang_thai") != kho.XUAT_BAN and not kho.gv_sua_duoc(gv, d):
                continue
            if not d.get("so_nut"):
                continue
        elif not kho.co_quyen(hv, d["ma"])[0]:
            continue
        td = kho.doc_td(hv, d["ma"])
        out.append({"ma": d["ma"], "ten": d.get("ten") or d["ma"], "so_nut": d.get("so_nut", 0),
                    "nut_i": td.get("nut_i", 0), "xong": bool(td.get("xong")),
                    "da_hoc": kho.da_hoc(td), "sua_luc": td.get("sua_luc", ""), "ban_td": td.get("ban") or 0,
                    "xuat_ban": d.get("trang_thai") == kho.XUAT_BAN,
                    "kieu": d.get("kieu") or "noi", "linh_vuc": d.get("linh_vuc") or "",
                    "ngon_ngu": d.get("ngon_ngu_ho_tro") or [], "tu_khoa": d.get("tu_khoa") or [],
                    "nhom": d.get("nhom"), **{k: d.get(k) for k in kho.SO_KHOA}})       # #331: môn, tuổi, phút mỗi buổi
    out.sort(key=lambda x: x["sua_luc"], reverse=True)
    out.sort(key=lambda x: not x["da_hoc"])          # sort ổn định: đã học (mới nhất trước) rồi mới tới chưa học
    return out


def bai_mac_dinh(ds: list[dict]) -> dict:
    """Không truyền `lesson`: bài đang học dở gần nhất; chưa học bài nào (học viên mới, hoặc học thử
    của giáo viên) thì bài ĐÃ XUẤT BẢN mới sửa nhất, rồi mới tới nháp. `ds` đã xếp đã-học trước,
    mới nhất trước (`ds_bai`); sort ổn định nên chỉ đẩy nháp xuống sau bài đã xuất bản."""
    return sorted(ds, key=lambda d: (not d["da_hoc"], not d["xuat_ban"]))[0]


def chon_khoa(hv: str, lesson: str, gv: dict | None = None, nem_loi: bool = False) -> tuple[dict | None, bool, str]:
    """Chọn khoá để học lâu dài → (khoá, vừa_đổi, lời báo). DÙNG CHUNG cho MCP `select_course` và trang web
    `/chon-khoa`: cùng danh sách được học (`ds_bai`), cùng luật khớp mã / tên (`loi_day.chon_khoa`), cùng bản ghi
    (`kho.ghi_khoa_chon`). Chọn lại khoá đang chọn = không ghi gì (an toàn khi gửi lại).
    Kho bận / đọc lỗi: trả lời báo; `nem_loi` (API app) thì ném nguyên lỗi để ra 503."""
    ds = ds_bai(hv, gv)
    if not ds:
        return None, False, "Bạn chưa được cấp khoá nào. Hỏi người phụ trách lớp học."
    khop = loi_day.chon_khoa(ds, lesson)
    if len(khop) > 1:
        return None, False, (f"Có {len(khop)} khoá khớp «{lesson}»: {loi_day.liet_ke_khoa(khop)}. "
                             "Hỏi học viên muốn khoá nào rồi chọn lại bằng MÃ khoá đó.")
    if not khop:
        return None, False, (f"Không có khoá nào tên hoặc mã «{lesson}». Các khoá được học ({len(ds)}): "
                             f"{loi_day.liet_ke_khoa(ds)}.")
    d = khop[0]
    try:
        doi = kho.ghi_khoa_chon(hv, d["ma"])
    except RuntimeError as e:                         # #275 kho._khoa_dh: máy khác đang thêm / ngừng khoá của người học này; #289 LoiLuu
        if nem_loi:
            raise
        return None, False, ("Kho dữ liệu tạm lỗi — thử lại sau ít phút." if isinstance(e, kho.luu_tru.LoiLuu)
                             else "Đang lưu khoá từ máy khác — thử lại sau vài giây.")
    return d, doi, f"Đã chọn khoá «{d['ten']}» ({d['ma']})."


def _ngu_canh(lesson: str | None, cho_goi: bool = False):
    """→ ((người, sản phẩm, giáo trình, bản), None) hoặc (None, CallToolResult lỗi).

    Gói giáo trình (`goi_prompt`) không có câu mẫu để chấm: chỉ start_lesson / open_course / finish_day được mở
    (`cho_goi`); tool khác nhận lời chỉ đường thay vì chạy trên các «nút» chỉ là mục lục ngày."""
    n, loi = _nguoi()
    if loi:
        return None, loi
    gv = _gv_thu(n)
    if not lesson:
        ds = ds_bai(n["hv"], gv)
        if not ds:
            return None, _loi("Bạn chưa được cấp bài nào. Hỏi người phụ trách lớp học.")
        chon = kho.doc_khoa_chon(n["hv"])            # #153: khoá học viên đã chọn (web hoặc select_course)
        lesson = chon if any(d["ma"] == chon for d in ds) else bai_mac_dinh(ds)["ma"]
    sp = kho.doc_sp(lesson)
    if not sp or sp.get("ma") != lesson:
        # (a) `lesson` không phải mã chính xác: thử TÊN khoá (hoặc mã gõ khác hoa thường). Chỉ đi đường này khi mã
        # không khớp nên mỗi lượt check_answer (mã đúng) không tốn thêm một lần liệt kê khoá.
        ds = ds_bai(n["hv"], gv)
        khop = loi_day.chon_khoa(ds, lesson)
        if len(khop) == 1:
            lesson = khop[0]["ma"]
            sp = kho.doc_sp(lesson)
        elif khop:
            return None, _loi(f"Có {len(khop)} khoá khớp «{lesson}»: {loi_day.liet_ke_khoa(khop)}. "
                              "Hỏi học viên muốn học khoá nào rồi gọi lại với MÃ khoá đó.")
        else:
            return None, _loi(f"Không có khoá nào tên hoặc mã «{lesson}». Các khoá học viên được học ({len(ds)}): "
                              f"{loi_day.liet_ke_khoa(ds) or 'chưa có khoá nào'}. Đọc đủ cho học viên rồi hỏi chọn khoá nào.")
    if sp and goi_prompt.la_goi(sp) and not cho_goi:
        return None, _loi(f"«{sp.get('ten') or sp['ma']}» là GÓI GIÁO TRÌNH (prompt soạn sẵn từng ngày), không chấm từng câu: "
                          f"mở bằng start_lesson(lesson=\"{sp['ma']}\"), dạy theo prompt của ngày, hết buổi gọi finish_day.")
    if gv and sp and kho.gv_sua_duoc(gv, sp) and (sp.get("giaotrinh") or {}).get("nut"):
        # học thử bản SỐNG (kể cả nháp): không ghim bản, không qua co_quyen
        return (n, sp_thu(sp), sp["giaotrinh"], ban_thu(sp)), None
    duoc, _ = kho.co_quyen(n["hv"], lesson)
    duoc = duoc or bool(gv)
    if not sp or sp.get("trang_thai") != kho.XUAT_BAN or not duoc:
        ds = ds_bai(n["hv"], gv)
        return None, _loi(f"Không mở được bài «{lesson}». Các khoá học viên được học ({len(ds)}): "
                          f"{loi_day.liet_ke_khoa(ds) or 'chưa có khoá nào'}. Gọi list_lessons nếu cần xem lại.")
    gt, ban, _ = kho.giao_trinh_cho(n["hv"], lesson)
    if not gt:
        return None, _loi("Bài học chưa có nội dung.")
    return (n, sp, gt, ban), None


def _ngu_canh_kt(lesson: str | None):
    """Như `_ngu_canh`, nhưng bắt buộc là khoá kiến thức."""
    nc, loi = _ngu_canh(lesson)
    if loi:
        return None, loi
    if not kien_thuc.la_kien_thuc(nc[1]):
        return None, _loi(f"«{nc[1]['ma']}» là bài luyện nói: dùng start_lesson, check_answer, save_progress.")
    return nc, None


def _nut(gt: dict, nut_id: str) -> tuple[int, dict | None]:
    for i, x in enumerate(gt["nut"]):
        if x["id"] == nut_id:
            return i, x
    return -1, None


def _vi_tri(td: dict, ban: int, so_nut: int) -> tuple[int, bool]:
    """Vị trí học tiếp theo con trỏ `nut_i` của bản web. Khác bản, hoặc bản này đã xong →
    học lại từ đầu (luật `kho.ghim_ban`)."""
    if td.get("ban") != ban:
        return 0, False
    if td.get("xong"):
        return 0, True
    return max(0, min(td.get("nut_i", 0), so_nut - 1)), False


def _vi_tri_phien(n: dict, sp: dict, td: dict, ban: int, so_nut: int) -> int:
    """Nút phải chấm / học tiếp = max(`nut_i` đã lưu, con trỏ phiên) (#85). Bài đã xong (học lại từ đầu)
    thì con trỏ cũ không tính."""
    i, xong = _vi_tri(td, ban, so_nut)
    if xong:
        return 0
    return max(i, min(kho.doc_con_tro(n["hv"], sp["ma"], ban), so_nut - 1))


def _neo(n: dict, sp: dict, td: dict, ban: int, so_nut: int, node_id: str | None = None) -> tuple[int, int, int]:
    """→ (nut_i đã lưu, con trỏ phiên, chỉ số GỐC xác định BUỔI đang học). Buổi là phần của giáo trình gốc chứa
    câu đang học: có câu chưa lưu thì là câu đạt cuối (con trỏ - 1), không thì `nut_i`. Nút cuối buổi (S7/S8:
    `~kiem`, `~mo`, `tong-ket`) luôn neo vào câu đạt cuối, kể cả khi save_progress đã đẩy `nut_i` sang buổi sau."""
    luu_tu, xong = _vi_tri(td, ban, so_nut)
    con_tro = 0 if xong else min(kho.doc_con_tro(n["hv"], sp["ma"], ban), so_nut)
    cuoi = bool(node_id) and (node_id == "tong-ket" or node_id.endswith(("~kiem", "~mo")))
    p = con_tro - 1 if con_tro > 0 and (cuoi or con_tro > luu_tu) else luu_tu
    return luu_tu, con_tro, max(0, min(p, so_nut - 1))


def khoi_van(sp: dict) -> str:
    import khoi
    return khoi.thanh_van(kho.khoi_cho(sp)[0])


# ---------------------------------------------------------------- kiểu dữ liệu: bài luyện nói

class HoSo(BaseModel):
    model_config = ConfigDict(extra="forbid")
    id: str = Field(min_length=1, pattern=r"\S", description="Opaque profile id, stable per learner.")
    name: str = Field(description="Learner display name.")
    nickname: str = Field(description="Learner display name.")


class Nut(BaseModel):
    id: str
    tinh_huong: str = ""
    bot: str = Field(description="What the teacher says to set up this item; contains muc_tieu verbatim.")
    muc_tieu: str = Field(description="The exact sentence the learner must say.")
    chap_nhan: list[str] = Field(default_factory=list, description="Other accepted phrasings.")
    loi_thuong_gap: list[str] = Field(default_factory=list, description="Common mistakes, for corrections.")
    ngu_lieu: list = Field(default_factory=list)
    giai_doan: str = Field(default="", description="Session stage S1..S8 (S1 greeting, S2 recall, S3 spaced review, S4 new words read-aloud, S5 new sentences, S6 open situation, S7 topic review, S8 wrap-up).")
    vai: str = Field(default="", description="Role of this item in the session: chao | goi_nho | on | tu_moi | moi | mo | kiem | tong_ket.")


def _n(x: dict) -> Nut:
    return Nut(**{k: x[k] for k in TRUONG_NUT if x.get(k)}, giai_doan=x.get("giai_doan") or "", vai=x.get("_vai") or "")


class SanPham(BaseModel):
    ma: str
    ten: str


class Bai(BaseModel):
    ma: str = Field(description="Lesson code; pass as `lesson` to the other tools.")
    ten: str
    so_nut: int = Field(description="Number of items.")
    nut_i: int = Field(description="Index of the item the learner will resume at.")
    xong: bool = Field(description="Learner finished the current version.")
    da_hoc: bool = Field(description="Learner has practised this lesson before.")
    kieu: str = Field(default="noi", description="noi = spoken sentence practice; kien_thuc = knowledge course taught with get_step/render_page.")
    linh_vuc: str = Field(default="", description="Subject area, e.g. tai_chinh (finance), y_te (health).")
    ngon_ngu: list[str] = Field(default_factory=list, description="Languages with approved translations of checkpoints.")
    so_buoi: int = Field(default=0, description="Spoken lessons: number of sessions (buoi) the lesson is split into. 0 for knowledge courses.")
    buoi_hien_tai: int = Field(default=0, description="Spoken lessons: session (1-based) the learner will do next or is in; 0 = not started yet.")
    dang_chon: bool = Field(default=False, description="True for the course the learner selected (select_course or the web page); start_lesson without lesson opens it.")


class DsBai(BaseModel):
    hoc_vien: str
    bai: list[Bai] = Field(description="Most recently practised first.")
    ngon_ngu_ua_dung: str | None = Field(default=None, description="Language this learner last studied in; teach in it unless they switch.")


# ---------------------------------------------------------------- kiểu dữ liệu: trang tiến độ (#121)

class KhoaTd(BaseModel):
    ma: str
    ten: str
    kieu: str = Field(default="noi", description="noi = spoken practice; kien_thuc = knowledge course.")
    so_nut: int = Field(description="Number of items in the course.")
    nut_i: int = Field(description="Index of the item the learner resumes at.")
    phan_tram: int = Field(ge=0, le=100, description="Percent complete (100 when finished).")
    ngay: int = Field(default=0, description="Study day the learner is on (1-based). Talk to learners in days («Ngày 3/12»), never «nút».")
    so_ngay: int = Field(default=0, description="Total study days in the course (prompt package: days; spoken: sessions; knowledge: parts).")
    xong: bool
    da_hoc: bool
    so_luot: int = Field(description="Answers the learner has given in this course.")
    so_dung: int = Field(description="How many of them were correct.")
    diem_gan_nhat: int | None = Field(default=None, description="Latest end-of-session score 0-100, if the course is graded.")
    dat: bool | None = Field(default=None, description="Whether that latest score passed.")


class CauTd(BaseModel):
    khoa: str = Field(description="Course name.")
    cau: str = Field(description="The sentence or topic.")
    loi: str = Field(default="", description="A common mistake for this item, if known.")
    so_lan_sai: int = Field(default=0)


class BuoiTd(BaseModel):
    ngay: str = Field(description="Date YYYY-MM-DD.")
    khoa: str
    so_cau: int
    so_dung: int
    on_tap: bool = False


class XepLoai(BaseModel):
    bac: int = Field(description="1-based rank on the learner's ladder (0 = not placed yet).")
    tong_bac: int
    ten: str = Field(description="Name of the course that sets this rank.")


class XungHoTd(BaseModel):
    goi: str = Field(description="How to address the learner: con/em (children) or bạn (adults).")
    bot: str = Field(description="How the teacher refers to themselves: cô (children) or mình (adults).")
    tre_em: bool = Field(description="True when the learner is a child (nearest course is a children's course).")


class TienDo(BaseModel):
    hoc_vien: str = Field(description="Learner display name.")
    xung_ho: XungHoTd = Field(default_factory=lambda: XungHoTd(goi="bạn", bot="mình", tre_em=False),
                              description="Address terms. Use them in every sentence to the learner: never call an adult «con».")
    chu_cai: str = Field(description="Initial letter used as avatar.")
    xep_loai: XepLoai | None = None
    ngay_bat_dau: str = Field(default="", description="First study date YYYY-MM-DD, empty if never studied.")
    tong_buoi: int = Field(description="Study sessions (distinct course-days).")
    khoa: list[KhoaTd]
    cau_thuoc: list[CauTd] = Field(description="Items the learner has mastered.")
    cau_hay_sai: list[CauTd] = Field(description="Items often answered wrong.")
    den_han_on: list[CauTd] = Field(description="Items due for review today.")
    lich_su: list[BuoiTd] = Field(description="Most recent sessions first.")
    rong: bool = Field(description="True when the learner has no courses or has not studied yet.")


class MucLuc(BaseModel):
    id: str
    ten: str
    muc_tieu_hoc: str
    xong: bool


class BuoiHoc(BaseModel):
    so: int = Field(description="This session's number (1-based).")
    tong: int = Field(description="Total sessions in the lesson.")
    tu: int = Field(description="Index (0-based) of the first NEW sentence of this session in the lesson.")
    den: int = Field(description="Index (exclusive) after the last NEW sentence of this session.")
    het_khoa: bool = Field(description="True when this is the last session of the lesson.")


class TheTruoc(BaseModel):
    ngay: int = Field(description="Day number of that session.")
    qua: bool = Field(description="True when that day was passed.")
    quyet_dinh: str = Field(default="", description="Decision line as written on the card (PASSED, REPEAT, ADVANCE…).")
    the: str = Field(description="The wrap-up card, verbatim.")


class GoiNgay(BaseModel):
    ngay: int = Field(description="Day number opened now — pass it to finish_day.")
    tong_ngay: int = Field(description="Number of days in the package.")
    ten_ngay: str = Field(description="Title of the day, verbatim.")
    prompt_ngay: str = Field(description="The day's prompt, VERBATIM from the author. Act on it exactly as if the learner had pasted master_prompt and this prompt in one message.")
    on_lai: bool = Field(default=False, description="True when this is a review of a day already passed (finish_day will not move the learner's place).")
    ngay_dang_hoc: int = Field(description="Learner's current day (the next day to pass).")
    xa_nhat: int = Field(description="Furthest day the learner has unlocked; days 1..xa_nhat can be reopened with start_lesson(day=N).")
    the_truoc: list[TheTruoc] = Field(default_factory=list, description="Wrap-up cards of the learner's previous sessions, oldest first. Use them to fill the prompt's paste-in slots (e.g. [LAST SESSION CARD] = the last card, [ERRORS FROM LAST TIME] = its error line, week/level checks = the cards of that week) — never ask the learner to paste them.")
    on_tap_phu: list[str] = Field(default_factory=list, description="Extra review prompts of the package (e.g. Review Day per level), open with start_lesson(extra=<1-based index>) when a card says so.")
    extra: int | None = Field(default=None, description="Set when an extra review prompt is open now (start_lesson extra=N): pass the same extra=N to finish_day, so the review never moves the learner's day.")


class BaiHoc(BaseModel):
    san_pham: SanPham
    ban: int = Field(description="Course version the learner is pinned to.")
    ten_bai: str
    master_prompt: str = Field(description="Course-specific teaching persona, scope and safety rules written by the admin.")
    cach_day: str = Field(description="How to run the lesson. Follow it.")
    nut: list[Nut] = Field(description="Spoken-practice items (empty for knowledge courses: use get_step).")
    vi_tri: int = Field(description="Index of the item to start from.")
    da_xong_truoc_do: bool = Field(description="True if the learner already finished this version.")
    ket: str = Field(description="Closing line to say after the last item.")
    mo_buoi: str = Field(default="", description="Spoken lessons: ready-to-say greeting (Vietnamese, already in the product's tone). Say it verbatim BEFORE the first item's `bot` line, in the same turn.")
    kieu_mo_buoi: str = Field(default="", description="Spoken lessons: lan_dau (first time), hoc_tiep (resuming at vi_tri > 0) or hoc_lai (restarting a finished lesson).")
    bai_khac: list[SanPham] = Field(default_factory=list, description="Other lessons this learner may study (code + name), so switching needs no list_lessons call.")
    kieu: str = Field(default="noi", description="noi, kien_thuc or goi_prompt.")
    muc_luc: list[MucLuc] = Field(default_factory=list, description="Knowledge course outline (kien_thuc only).")
    ngon_ngu_ho_tro: list[str] = Field(default_factory=list, description="Languages with approved checkpoint translations.")
    buoi: BuoiHoc | None = Field(default=None, description="Spoken lessons: which session `nut` belongs to (nut = the items of THIS session only, S1..S8, in order).")
    hoc_vien: str = Field(default="", description="Learner's display name from their signed-in account. Address them by it; NEVER ask for their name.")
    dut_ket: str = Field(default="", description="End-of-session reflection question to ask before wrapping up (ready to say).")
    goi: "GoiNgay | None" = Field(default=None, description="Prompt-package courses (kieu = goi_prompt): today's verbatim day prompt and the learner's saved session cards.")
    rubric: dict | None = Field(default=None, description="Spoken lessons: end-of-session rubric {tieu_chi: [{ma, ten, trong_so}], nguong_dat}. When the session ends, grade the learner yourself on each criterion (0-100, quote the learner as evidence) and call submit_session_review.")


class KetQua(BaseModel):
    node_id: str
    ket_qua: str = Field(description="dung or sai; knowledge courses also can_giup (learner said they do not know: not graded as wrong, see huong_dan)")
    diem: float = Field(description="Similarity / score, 0..1.")
    gan_dung: bool = Field(description="Close but not accepted (0.80-0.93): encourage and retry.")
    muc_tieu: str = ""
    chap_nhan: list[str] = Field(default_factory=list)
    loi_thuong_gap: list[str] = Field(default_factory=list)
    nut_ke: Nut | None = Field(default=None, description="Next item of the session when ket_qua is dung; null at the end of the session.")
    node_id_ke: str = Field(default="", description="Spoken lessons: node_id to pass to the NEXT check_answer (next item of the session when dung, the same item when sai, empty at the end of the session).")
    het_bai: bool = Field(default=False, description="Spoken lessons: true when this was the LAST item of the session (S8): call save_progress, say goodbye, do not start new material.")
    het_khoa: bool = Field(default=False, description="Spoken lessons: true when that session was also the last of the whole lesson (say the closing line `ket`).")
    checkpoint_id: str | None = Field(default=None, description="Knowledge courses: the checkpoint graded.")
    hieu_la: str | None = Field(default=None, description="Knowledge courses: how the server understood the answer. If wrong, confirm with the learner.")
    giai_thich: str | None = Field(default=None, description="Knowledge courses: the script's explanation, only when correct.")
    huong_dan: str = Field(default="", description="Knowledge courses, can_giup: what to do now (re-teach the related knowledge in words, then invite the learner to try again). Never contains the answer.")
    goi_y: str = Field(default="", description="Spoken lessons, sai: ready-to-say hint pointing at the exact wrong/missing word (word-level diff vs muc_tieu).")
    moi_noi_lai: str = Field(default="", description="Spoken lessons, sai: ready-to-say invitation to say the sentence again. End your turn with it.")
    loi_khop: list[str] = Field(default_factory=list, description="Spoken lessons, sai: loi_thuong_gap entries that mention the word(s) the learner got wrong.")
    khen: str = Field(default="", description="Spoken lessons, dung: suggested specific praise; rotates by item so consecutive turns differ.")
    luu_ngay: bool = Field(default=False, description="Spoken lessons, dung: true when 3+ new sentences are unsaved, or the last NEW sentence of the session was just passed (then finish the S7/S8 items, THEN save), or the session just ended. Save with EVERY unsaved graded attempt, wrong ones included.")


class LuotNoi(BaseModel):
    model_config = ConfigDict(extra="ignore")      # ChatGPT hay kèm khoá thừa (vd `result`): bỏ qua, không chặn lời gọi

    node_id: Annotated[str, Field(max_length=40, description="Item id the learner was answering.")]
    learner_said: Annotated[str | None, Field(max_length=300, description="Exactly what the learner said, uncorrected. Required unless `answer` is given.")] = None
    answer: Annotated[str | None, Field(max_length=300, description="Alias of learner_said (use either one). Any extra keys such as `result` are ignored: the server re-grades.")] = None
    checkpoint_id: Annotated[str | None, Field(default=None, max_length=10, description="Knowledge courses: checkpoint answered (C1…).")] = None

    @model_validator(mode="after")
    def _gop_bi_danh(self):
        # cùng kiểu check_answer (#74): learner_said thắng; sau đó `answer` bỏ đi để khoá tự sinh giống nhau
        if self.learner_said is None:
            self.learner_said = self.answer
        self.answer = None
        if self.learner_said is None:
            raise ValueError("Thiếu câu học viên vừa nói: truyền learner_said (hoặc answer) trong mỗi phần tử attempts.")
        return self


class BangChung(BaseModel):
    node_id: Annotated[str, Field(max_length=40)]
    loai: Annotated[Literal["giang_lai", "suy_ngam", "hoi_dap"], Field(description="teach-back, reflection or guided question")]
    tom_tat: Annotated[str, Field(max_length=500, description="What the learner said, summarised.")]
    dat: Annotated[bool, Field(description="Matches the node's knowledge well enough.")]
    nhan_xet: Annotated[str, Field(default="", max_length=500)] = ""


class DaLuu(BaseModel):
    da_luu: bool
    trung_lap: bool = Field(description="True if this idempotency_key was already saved; nothing re-recorded.")
    so_luot_moi: int
    tong_nut: int
    vi_tri_tiep: int
    xong: bool
    hanh_dong: str | None = Field(default=None, description="Knowledge courses: lam_tiep (correct, more checkpoints on the same page) | o_lai (wrong, retry on the same page) | doi_phuong_phap | sang_nut | xong_khoa | goi_y_on.")
    buoc_ke: dict | None = None


# ---------------------------------------------------------------- kiểu dữ liệu: khoá kiến thức

class Buoc(BaseModel):
    san_pham: SanPham
    ban: int
    lang: str
    linh_vuc: str
    vi_tri: dict = Field(description="{i, tong}: open node index and node count.")
    xong_khoa: bool
    on_tap: bool = Field(description="True when reviewing a node already passed (progress will not move).")
    nut: dict = Field(description="Open node: id, ten, muc_tieu_hoc, kien_thuc [{id, noi_dung, nguon}], thuat_ngu, gioi_han, mo_phong, diem_kiem (no answers), da_dat.")
    phuong_phap: dict = Field(description="Method chosen by the server: ma, ten, mo_ta, pha [{ma, y_do, khoi, cham}], khoi_duoc_dung, cac_phuong_phap.")
    an_toan: str | None = Field(description="Safety note the server shows on every page.")
    chinh_sach: str = Field(description="Course policy (role, scope, hard constraints, safety). Follow it.")
    cach_day: str
    mau_trang: list[dict] = Field(description="Example blocks for render_page with this method.")
    ket: str | None = Field(default=None, description="Closing line when the course is finished.")


class KGiaiThich(BaseModel):
    type: Literal["giai_thich"]
    tieu_de: str | None = None
    noi_dung: str = Field(description="Short explanation in the learner's language; may contain line breaks.")
    nguon: list[str] = Field(description="Knowledge ids used, e.g. [\"K1\"].")


class KBang(BaseModel):
    type: Literal["bang"]
    tieu_de: str | None = None
    cot: list[str]
    dong: list[list[str]]
    nguon: list[str]


class KBuocGiai(BaseModel):
    type: Literal["buoc_giai"]
    de: str = Field(description="The worked example's setup — numbers DIFFERENT from any checkpoint.")
    buoc: list[str]
    ket_luan: str | None = None
    nguon: list[str]


class KDienKhuyet(BaseModel):
    type: Literal["dien_khuyet"]
    de: str
    dap_an: float | str = Field(description="Practice answer, checked inside the page (not graded).")
    sai_so: float | None = None
    goi_y: str | None = Field(default=None, description="Hint shown when the learner is wrong.")
    nguon: list[str] = Field(default_factory=list)


class KMoPhong(BaseModel):
    type: Literal["mo_phong"]
    ref: str = Field(description="Id of a mo_phong defined in the node (from get_step).")
    tieu_de: str | None = None
    loi_dan: str | None = Field(default=None, description="What to try, e.g. 'Double the years and compare'.")
    gia_tri_dau: dict[str, float] | None = Field(default=None, description="Optional starting values, within the variable ranges.")


class LuaChonTH(BaseModel):
    noi_dung: str
    hop_ly: bool = Field(description="Is this option a sound choice?")
    phan_hoi: str = Field(description="Feedback shown after choosing it.")


class KTinhHuong(BaseModel):
    type: Literal["tinh_huong"]
    mo_ta: str
    lua_chon: list[LuaChonTH]
    nguon: list[str]


class KSuyNgam(BaseModel):
    type: Literal["suy_ngam"]
    cau_hoi: str


class KHoiDap(BaseModel):
    type: Literal["hoi_dap"]
    cau_hoi: str
    goi_y: list[str] = Field(default_factory=list, description="Up to 4 quick replies.")


class The(BaseModel):
    mat_truoc: str
    mat_sau: str


class KTheLat(BaseModel):
    type: Literal["the_lat"]
    the: list[The]
    nguon: list[str]


class KDiemKiem(BaseModel):
    type: Literal["diem_kiem"]
    ref: str = Field(description="Checkpoint id (C1…). The server fills in the approved question; never write it yourself.")


Khoi = Annotated[Union[KGiaiThich, KBang, KBuocGiai, KDienKhuyet, KMoPhong, KTinhHuong, KSuyNgam,
                       KHoiDap, KTheLat, KDiemKiem], Field(discriminator="type")]


class TrangKq(BaseModel):
    trang: dict = Field(description="Filled page for the widget (see docs/trang-hoc.md). Contains no checkpoint answers.")
    canh_bao: list[str] = Field(default_factory=list, description="Warnings for you; fix them next time.")


class NopKq(BaseModel):
    dung: bool
    diem: float
    phan_hoi: str | None = None
    da_dat: list[str]
    nut_xong: bool
    hanh_dong: str
    buoc_ke: dict | None = None
    thong_diep: str


class BaoLoiKq(BaseModel):
    da_ghi: bool


# ---------------------------------------------------------------- khoá kiến thức: chữ theo ngôn ngữ

_THONG_DIEP = {
    "vi": {"dung": "đúng", "sai": "chưa đúng", "dk": "Điểm kiểm", "sang_nut": "Sang bước kế: {t}.",
           "xong_khoa": "Đã xong cả khoá.", "doi_phuong_phap": "Hệ thống đổi cách học cho phần này.",
           "o_lai": "Thử lại ngay trên trang nhé.", "lam_tiep": "Làm tiếp phần còn lại trên trang.",
           "goi_y_on": "Nên ôn lại phần này."},
    "en": {"dung": "correct", "sai": "not yet", "dk": "Checkpoint", "sang_nut": "Next step: {t}.",
           "xong_khoa": "Course finished.", "doi_phuong_phap": "The system switched teaching approach for this part.",
           "o_lai": "Try again on the page.", "lam_tiep": "Carry on with the rest of the page.",
           "goi_y_on": "A quick review would help."},
}


_HUONG_DAN_CAN_GIUP = {
    "vi": ("Học viên nói chưa biết — đó KHÔNG phải câu trả lời sai. Đừng đọc đáp án. Giảng lại phần kiến thức "
           "liên quan bằng lời, cách khác lúc nãy, ngắn gọn với một ví dụ gần gũi, rồi mời học viên thử làm lại "
           "điểm kiểm này. Gọi check_answer lại khi họ trả lời."),
    "en": ("The learner said they do not know — that is NOT a wrong answer. Do not reveal the answer. Re-teach the "
           "related knowledge in words, a different way than before, briefly with one familiar example, then invite "
           "the learner to try this checkpoint again. Call check_answer again when they answer."),
}


def _huong_dan_can_giup(lang: str) -> str:
    return _HUONG_DAN_CAN_GIUP.get(lang, _HUONG_DAN_CAN_GIUP["en"])


def _tdiep(lang: str) -> dict:
    return _THONG_DIEP.get(lang, _THONG_DIEP["en"])


def _nut_cho_chatgpt(sp: dict, nut: dict, lang: str, da_dat: list[str]) -> dict:
    nguon = kien_thuc.nguon_cua(sp)
    duyet = kien_thuc.da_duyet(sp, lang)
    dk = []
    for d in nut.get("diem_kiem", []):
        co = duyet and kien_thuc.dk_du_ban_dich(d, lang, nguon)
        x = kien_thuc.dk_cho_hoc_vien(d, lang if co else nguon, nguon)
        x["co_ban_dich"] = co
        dk.append(x)
    return {
        "id": nut["id"],
        "ten": kien_thuc.chu_hoac_nguon(nut.get("ten"), lang, nguon),
        "muc_tieu_hoc": kien_thuc.chu_hoac_nguon(nut.get("muc_tieu_hoc"), lang, nguon),
        # kiến thức gốc gửi NGUYÊN VĂN ngôn ngữ nguồn khi chưa có bản dịch: ChatGPT dịch lúc dạy
        "kien_thuc": [{"id": k["id"], "noi_dung": kien_thuc.chu_hoac_nguon(k.get("noi_dung"), lang, nguon),
                       **({"nguon": k["nguon"]} if k.get("nguon") else {})} for k in nut.get("kien_thuc", [])],
        "ngon_ngu_kien_thuc": nguon,
        "thuat_ngu": kien_thuc.thuat_ngu_theo(nut, lang, nguon) if duyet else [],
        "ngon_ngu_da_duyet": duyet,
        "gioi_han": kien_thuc.chu_hoac_nguon(nut.get("gioi_han"), lang, nguon),
        "mo_phong": [kien_thuc.mo_phong_cho_hoc_vien(m, lang if duyet else nguon, nguon) for m in nut.get("mo_phong", []) or []],
        "diem_kiem": dk,
        "da_dat": da_dat,
    }


_MAU_KHOI = {
    "giai_thich": lambda n: {"type": "giai_thich", "noi_dung": "<giải thích ngắn bằng ngôn ngữ học viên>", "nguon": [_k(n, 0)]},
    "bang": lambda n: {"type": "bang", "cot": ["<cột 1>", "<cột 2>"], "dong": [["<ô>", "<ô>"]], "nguon": [_k(n, 0)]},
    "buoc_giai": lambda n: {"type": "buoc_giai", "de": "<ví dụ với số liệu KHÁC điểm kiểm>", "buoc": ["<bước 1>", "<bước 2>"], "nguon": [_k(n, -1)]},
    "dien_khuyet": lambda n: {"type": "dien_khuyet", "de": "<bài tự làm khuyết một bước, số liệu khác điểm kiểm>", "dap_an": 0, "goi_y": "<gợi ý khi sai>", "nguon": [_k(n, -1)]},
    "mo_phong": lambda n: {"type": "mo_phong", "ref": (n.get("mo_phong") or [{"id": "?"}])[0]["id"], "loi_dan": "<gợi ý nên thử gì>"},
    "tinh_huong": lambda n: {"type": "tinh_huong", "mo_ta": "<tình huống đời thường>", "nguon": [_k(n, 0)],
                             "lua_chon": [{"noi_dung": "<phương án>", "hop_ly": True, "phan_hoi": "<vì sao>"},
                                          {"noi_dung": "<phương án>", "hop_ly": False, "phan_hoi": "<vì sao>"}]},
    "suy_ngam": lambda n: {"type": "suy_ngam", "cau_hoi": "<câu hỏi để học viên tự viết>"},
    "hoi_dap": lambda n: {"type": "hoi_dap", "cau_hoi": "<câu hỏi gợi mở>", "goi_y": ["<trả lời nhanh>"]},
    "the_lat": lambda n: {"type": "the_lat", "the": [{"mat_truoc": "<thuật ngữ>", "mat_sau": "<nghĩa>"}], "nguon": [_k(n, 0)]},
    "diem_kiem": lambda n: {"type": "diem_kiem", "ref": (n.get("diem_kiem") or [{"id": "C1"}])[0]["id"]},
}


def _k(nut: dict, i: int) -> str:
    kt = nut.get("kien_thuc") or [{"id": "K1"}]
    return kt[i if -len(kt) <= i < len(kt) else 0]["id"]


def mau_trang(pp: dict, nut: dict) -> list[dict]:
    """Một trang mẫu đúng khuôn phương pháp: khối đầu tiên của mỗi pha."""
    out = []
    for p in pp.get("pha", []):
        for k in p.get("khoi", []):
            if k in _MAU_KHOI and not (k == "mo_phong" and not nut.get("mo_phong")):
                out.append(_MAU_KHOI[k](nut))
                break
    return out


def _buoc_kt(n, sp, gt, ban, lang, node_id=None):
    td = kho.doc_td(n["hv"], sp["ma"])
    return dao_dien.buoc(sp, gt, td, ban, node_id)


# ---------------------------------------------------------------- trang tiến độ (#121)

TD_TOI_DA = {"cau_thuoc": 30, "cau_hay_sai": 8, "den_han_on": 12, "lich_su": 14}


def _chu_nut(v) -> str:
    if isinstance(v, dict):
        v = v.get("vi") or next((x for x in v.values() if isinstance(x, str) and x), "")
    return v.strip() if isinstance(v, str) else ""


def _ten_cau(nut: dict, kt: bool = False, nguon: str = "vi", thu_tu: int = 0) -> str:
    """Tên một nút cho người học đọc. Bài nói: câu mục tiêu. Khoá kiến thức: tên phần (`ten`, rồi
    `muc_tieu_hoc`) theo ngôn ngữ nguồn của khoá. KHÔNG BAO GIỜ trả mã nút (n01): hết cách thì «Phần N»."""
    if kt:
        ten = kien_thuc.chu_hoac_nguon(nut.get("ten"), nguon, nguon).strip() or _chu_nut(nut.get("muc_tieu_hoc"))
        if ten:
            return ten
    else:
        for k in ("muc_tieu", "tieu_de", "ten", "tinh_huong"):
            v = _chu_nut(nut.get(k))
            if v:
                return v
    return f"Phần {thu_tu}" if thu_tu else "Phần học"


def _xung_ho_cua(hv: str, ds: list[dict]) -> XungHoTd:
    """Trẻ em (khoá học gần nhất là khoá trẻ em) → xưng hô của khoá đó (mặc định cô/con);
    người lớn → mình/bạn. Cùng nguồn với `goi_y` (ca_tinh.ca_tinh_tu_sp)."""
    try:
        tre = xep_loai.hoc_vien_la_tre_em(hv)
    except Exception:
        tre = False
    if not tre:
        return XungHoTd(goi="bạn", bot="mình", tre_em=False)
    for d in ds:
        ca = ca_tinh.ca_tinh_tu_sp(kho.doc_sp(d["ma"]))
        if ca["tre_em"]:
            return XungHoTd(goi=ca["xung_ho"]["hoc_vien"], bot=ca["xung_ho"]["bot"], tre_em=True)
    return XungHoTd(goi="con", bot="cô", tre_em=True)


def _gt_cua(sp: dict, td: dict) -> dict:
    ban = td.get("ban") or 0
    if ban:
        try:
            anh = kho.doc_ban(sp["ma"], ban)
        except Exception:
            anh = None
        if anh and anh.get("giaotrinh"):
            return anh["giaotrinh"]
    return sp.get("giaotrinh") or {}


def _xep_loai_cua(hv: str, da_xong: set[str]) -> XepLoai | None:
    try:
        thang = xep_loai.thang_cho(hv)
    except Exception:
        return None
    if len(thang) < 2:
        return None
    dat = [i + 1 for i, x in enumerate(thang) if x["ma"] in da_xong]
    if not dat:
        return XepLoai(bac=0, tong_bac=len(thang), ten="")
    return XepLoai(bac=max(dat), tong_bac=len(thang), ten=thang[max(dat) - 1]["ten"])


def tien_do_cua(hv: str, gv: dict | None = None) -> TienDo:
    """Hồ sơ tiến độ của ĐÚNG một học viên (`hv` lấy từ token, không từ tham số)."""
    khoa, thuoc, hay_sai, den_han, ngay_khoa = [], [], [], [], {}
    ngay_dau, hom_nay = "", time.strftime("%Y-%m-%d")
    da_xong: set[str] = set()
    ds = ds_bai(hv, gv)
    for d in ds:
        td = kho.doc_td(hv, d["ma"])
        # lượt của nút tổng hợp trong khuôn buổi («I'm ready!», tu-moi, tong-ket) không phải câu học: không tính vào
        # số câu / tỉ lệ đúng / số câu mỗi ngày của widget (chat không bao giờ lưu chúng, web có lưu để nạp lại buổi)
        luot = [l for l in (td.get("luot") or []) if l.get("nut") not in khuon_buoi.ID_TONG_HOP]
        sp = kho.doc_sp(d["ma"]) or {}
        gt = _gt_cua(sp, td)
        la_kt = kien_thuc.la_kien_thuc(sp)
        nguon = kien_thuc.nguon_cua(sp)
        theo_id = {n.get("id"): n for n in gt.get("nut") or []}
        thu_tu = {nid: i + 1 for i, nid in enumerate(theo_id)}
        ten_nut = lambda nid: _ten_cau(theo_id[nid], la_kt, nguon, thu_tu[nid])
        so_nut = d["so_nut"] or len(theo_id)
        pt = 100 if d["xong"] else (min(99, int(100 * d["nut_i"] / so_nut)) if so_nut else 0)
        diem = (td.get("diem") or [None])[-1]
        so_dung = sum(1 for l in luot if l.get("nhan") == "dung")
        ngay, so_ngay = ngay_hoc.ngay_cua(sp, td, gt)
        khoa.append(KhoaTd(ma=d["ma"], ten=d["ten"], kieu=d["kieu"], so_nut=so_nut, nut_i=d["nut_i"],
                           phan_tram=pt, ngay=ngay, so_ngay=so_ngay, xong=d["xong"], da_hoc=d["da_hoc"], so_luot=len(luot), so_dung=so_dung,
                           diem_gan_nhat=int(diem["tong"]) if diem and isinstance(diem.get("tong"), (int, float)) else None,
                           dat=bool(diem.get("dat")) if diem and diem.get("dat") is not None else None))
        if d["xong"]:
            da_xong.add(d["ma"])
        for l in luot:
            ngay = (l.get("luc") or "")[:10]
            if not ngay:
                continue
            ngay_dau = min(ngay_dau, ngay) if ngay_dau else ngay
            b = ngay_khoa.setdefault((ngay, d["ma"]), {"khoa": d["ten"], "n": 0, "dung": 0, "on": True})
            b["n"] += 1
            b["dung"] += l.get("nhan") == "dung"
            b["on"] = b["on"] and bool(l.get("on_tap"))
        nl = td.get("nang_luc") or {}
        sai_nut: dict[str, int] = {}
        for l in luot:
            if l.get("nhan") in ("sai", "lac_de") and l.get("nut") in theo_id:
                sai_nut[l["nut"]] = sai_nut.get(l["nut"], 0) + 1
        for nid, n in theo_id.items():
            if nl.get(nid) == "da_dat":
                thuoc.append(CauTd(khoa=d["ten"], cau=ten_nut(nid)))
            elif nl.get(nid) == "dang_luyen" and sai_nut.get(nid):
                loi = (n.get("loi_thuong_gap") or [""])[0]
                hay_sai.append(CauTd(khoa=d["ten"], cau=ten_nut(nid), loi=loi if isinstance(loi, str) else "",
                                     so_lan_sai=sai_nut[nid]))
        for nid in kho.den_han_on(hv, d["ma"]):
            if nid in theo_id:
                den_han.append(CauTd(khoa=d["ten"], cau=ten_nut(nid)))
    hay_sai.sort(key=lambda c: -c.so_lan_sai)
    lich_su = [BuoiTd(ngay=ng, khoa=b["khoa"], so_cau=b["n"], so_dung=b["dung"], on_tap=b["on"])
               for (ng, _), b in sorted(ngay_khoa.items(), key=lambda kv: kv[0][0], reverse=True)]
    ten = kho.ten_hv(hv)
    if gv and ten == hv:                              # học thử chưa có hồ sơ riêng: mượn tên giáo viên
        ten = gv.get("ten") or ten
    return TienDo(
        xung_ho=_xung_ho_cua(hv, ds), hoc_vien=ten, chu_cai=(next((c for c in ten if c.isalpha()), "?")).upper(),
        xep_loai=_xep_loai_cua(hv, da_xong), ngay_bat_dau=ngay_dau, tong_buoi=len(ngay_khoa), khoa=khoa,
        cau_thuoc=thuoc[:TD_TOI_DA["cau_thuoc"]], cau_hay_sai=hay_sai[:TD_TOI_DA["cau_hay_sai"]],
        den_han_on=den_han[:TD_TOI_DA["den_han_on"]], lich_su=lich_su[:TD_TOI_DA["lich_su"]],
        rong=not khoa or not any(k.da_hoc for k in khoa))


def tom_tat_tien_do(t: TienDo, khoa_chon: str | None = None) -> str:
    """Tóm tắt ngắn, dễ nghe cho Voice / client không hiện widget. Xưng hô theo `t.xung_ho`:
    trẻ em → «con», người lớn → «bạn» (không bao giờ gọi giáo viên / học viên lớn là «con»).
    `khoa_chon` = tên khoá đang chọn (web /chon-khoa hoặc chat): nói khoá đó trước, không phải khoá học gần nhất."""
    ten, g = t.hoc_vien, t.xung_ho.goi
    G = g[:1].upper() + g[1:]
    if not t.khoa:
        return f"Chào {ten}! Mình chưa thấy bài nào được giao cho {g}. Nhờ thầy cô giao bài nhé!"
    if t.rong:
        return f"Chào {ten}! {G} chưa học buổi nào. Mình bắt đầu học thôi nào!" + (f" Khoá đang chọn: {khoa_chon}." if khoa_chon else "")
    xong = [k for k in t.khoa if k.xong]
    dang = [k for k in t.khoa if k.da_hoc and not k.xong]
    khen = "giỏi quá!" if t.xung_ho.tre_em else "tốt lắm."
    ra = [f"Chào {ten}! {G} đã học {t.tong_buoi} buổi rồi, {khen}"]
    if xong:
        ra.append(f"{G} đã xong " + ", ".join(k.ten for k in xong[:3]) + ".")
    if dang:
        k = next((x for x in dang if x.ten == khoa_chon), dang[0])
        ra.append(f"Bài {k.ten} {g} đang ở ngày {k.ngay}/{k.so_ngay}, được {k.phan_tram} phần trăm."
                  if k.so_ngay else f"Bài {k.ten} {g} đang học được {k.phan_tram} phần trăm.")
    if khoa_chon:
        ra.append(f"Khoá đang chọn: {khoa_chon}.")
    if t.cau_thuoc:
        ra.append(f"{G} đã thuộc {len(t.cau_thuoc)} câu.")
    if t.den_han_on:
        ra.append(f"Hôm nay có {len(t.den_han_on)} câu cần ôn lại.")
    return " ".join(ra)


# ---------------------------------------------------------------- tool có UI (MCP Apps)
#
# Phải đăng ký vào `apps` TRƯỚC khi dựng `MCPServer`: server nhận extension lúc khởi tạo.

# CSP + miền riêng của widget (kho ChatGPT: «UI … CSP», `_meta.ui.domain` bắt buộc khi nộp app có UI). Widget tự chứa:
# không fetch, không tải tài nguyên ngoài, không iframe ⇒ mọi danh sách miền RỖNG. `openai/widgetCSP` + `openai/widgetDomain`
# là khoá cũ ChatGPT còn đọc. Miền = BASE_URL (aiirob.aiilab.vn), cùng miền máy chủ MCP.
_MIEN_WIDGET = (os.environ.get("BASE_URL") or "https://aiirob.aiilab.vn").rstrip("/")
WIDGET_META = {"ui": {"csp": {"connectDomains": [], "resourceDomains": [], "frameDomains": []}, "prefersBorder": True,
                      "domain": _MIEN_WIDGET},
               "openai/widgetCSP": {"connect_domains": [], "resource_domains": [], "frame_domains": []},
               "openai/widgetDomain": _MIEN_WIDGET}

apps = Apps()
apps.add_resource(FileResource(
    uri=WIDGET_URI, name="aiirob-hoc", title="AiiRob — trang học", mime_type=APP_MIME_TYPE, path=WIDGET_FILE,
    description="Trang học tương tác của AiiRob: giải thích, mô phỏng, tình huống, điểm kiểm.",
    meta={**WIDGET_META,
          "openai/widgetDescription": "Interactive study page built from the course script.",
          "openai/widgetPrefersBorder": True}))


apps.add_resource(FileResource(
    uri=TIEN_DO_URI, name="aiirob-tien-do", title="AiiRob — tiến độ học", mime_type=APP_MIME_TYPE, path=TIEN_DO_FILE,
    description="Trang hồ sơ tiến độ của học viên: khoá đang học, câu đã thuộc, câu cần ôn, lịch sử buổi học.",
    meta={**WIDGET_META,
          "openai/widgetDescription": "The learner's progress profile page.",
          "openai/widgetPrefersBorder": True}))


@apps.tool(
    resource_uri=TIEN_DO_URI,
    name="show_progress",
    title="Xem tiến độ",
    description=("Show the signed-in learner's progress profile (courses and percent complete, mastered items, "
                 "items often wrong, items due for review, session history). Use when the learner wants to SEE their progress "
                 "page, e.g. \"xem tiến độ\", \"xem bảng tiến độ\". For «học tới đâu rồi?» / «mình đang ở đâu?» use open_course "
                 "instead (it answers for the SELECTED course). Takes no parameters; the learner is "
                 "identified by sign-in, so it can only show their own progress."),
    annotations=DOC,
    meta={"securitySchemes": OAUTH, "openai/outputTemplate": TIEN_DO_URI,
          "openai/toolInvocation/invoking": "Đang mở trang tiến độ…", "openai/toolInvocation/invoked": "Đã mở trang tiến độ"},
)
def show_progress() -> Annotated[CallToolResult, TienDo]:
    n, loi = _nguoi()
    if loi:
        return loi
    t = tien_do_cua(n["hv"], _gv_thu(n))
    chon = kho.doc_khoa_chon(n["hv"])
    ten_chon = ((kho.doc_sp(chon) or {}).get("ten") or chon) if chon else None
    return CallToolResult(content=_chu(tom_tat_tien_do(t, ten_chon)), structured_content=t.model_dump(mode="json"))


@apps.tool(
    resource_uri=WIDGET_URI,
    name="render_page",
    title="Dựng trang học",
    description=("Show an interactive study page for the node the server opened (knowledge courses). Build the "
                 "page from the blocks allowed by the method returned by get_step; checkpoints are only "
                 "{\"type\":\"diem_kiem\",\"ref\":\"C1\"}. The server checks the page and returns a list of errors "
                 "to fix if it breaks the script."),
    annotations=GHI_NHE,
    meta={"securitySchemes": OAUTH, "openai/outputTemplate": WIDGET_URI, "openai/widgetAccessible": True,
          "openai/toolInvocation/invoking": "Đang dựng trang học…", "openai/toolInvocation/invoked": "Đã dựng trang học"},
)
def render_page(
    lesson: Annotated[str, Field(max_length=40, description="Course code (san_pham.ma).")],
    node_id: Annotated[str, Field(max_length=40, description="Node id from get_step (nut.id).")],
    lang: Annotated[str, Field(max_length=12, description="Learner's language code, e.g. vi, en.")],
    blocks: Annotated[list[Khoi], Field(max_length=12, description="Page blocks in display order.")],
    again: Annotated[bool, Field(description="Re-show this node's page: only when the learner asks to see it again, or this conversation has no page for it yet.")] = False,
) -> Annotated[CallToolResult, TrangKq]:
    nc, loi = _ngu_canh_kt(lesson)
    if loi:
        return loi
    n, sp, gt, ban = nc
    if (h := _het_han(n)):
        return h
    lang = kien_thuc.chuan_lang(lang, sp)
    try:
        b = _buoc_kt(n, sp, gt, ban, lang, node_id)
    except ValueError as e:
        return _loi(f"{e}. Gọi get_step để lấy nút đang mở.")
    import luu_tru
    khoa_trang = f"trang_cuoi:{oauth.bam(n['hv'])}:{sp['ma']}:{b['nut']['id']}:{b['pp']}"
    if not again:
        # Chốt chặn dựng lại: một nút + một phương pháp chỉ một trang trong TRANG_LAI_GIAY. Hướng dẫn
        # đã nói vậy, nhưng chỉ dặn thì ChatGPT vẫn dựng lại sau mỗi câu trả lời (gặp thật 01/10).
        # Chỉ ĐỌC ở đây; khoá đặt sau khi trang qua cổng — trang bị cổng trả lỗi thì sửa rồi gọi lại được.
        if luu_tru.doc_so(khoa_trang):
            return _loi("Trang của phần này đã hiện ở trên — học viên đang làm bài trên đó. ĐỪNG dựng lại: trả lời "
                        "học viên bằng lời. Chỉ khi học viên xin xem lại trang, hoặc cuộc trò chuyện này chưa có trang "
                        "của phần này, mới gọi lại render_page với again=true.")
    ds = [k.model_dump(mode="json", exclude_none=True) for k in blocks]
    trang, loi_ds, canh_bao = cong_kiem.kiem_trang(sp, b, lang, ds, b["da_dat"])
    if loi_ds:
        return _loi("Trang chưa qua cổng kiểm. Sửa các lỗi sau rồi gọi lại render_page:\n- " + "\n- ".join(loi_ds)
                    + (("\nCảnh báo:\n- " + "\n- ".join(canh_bao)) if canh_bao else ""))
    luu_tru.dat_neu_chua(khoa_trang, TRANG_LAI_GIAY)
    try:
        kho.ghi_trang({"id": trang["id"], "hv": n["hv"], "lesson": sp["ma"], "ban": ban, "node_id": b["nut"]["id"],
                       "lang": lang, "phuong_phap": b["pp"], "blocks": ds, "canh_bao": canh_bao, "on_tap": b["on_tap"],
                       **({"thu": True} if n.get("thu") else {})})
    except Exception as e:                         # lưu để duyệt là phụ; đừng làm hỏng buổi học vì nó
        canh_bao.append(f"không lưu được trang để duyệt: {e}")
    kq = TrangKq(trang=trang, canh_bao=canh_bao)
    chu = ("Đã hiện trang học cho học viên. Chờ họ làm bài; kết quả điểm kiểm sẽ về qua tin nhắn của widget.\n"
           + cong_kiem.tom_tat_chu(trang) + (("\nCảnh báo: " + "; ".join(canh_bao)) if canh_bao else ""))
    return CallToolResult(content=_chu(chu), structured_content=kq.model_dump(mode="json"))


def _nop(n, sp, gt, ban, node_id, dk_id, tra_loi, lang, cach, khoa, pp_dang=None):
    """Chấm + ghi + quyết bước. → (NopKq | None, lỗi | None)."""
    nguon = kien_thuc.nguon_cua(sp)
    _, nut = kien_thuc.nut_theo_id(gt, node_id)
    if not nut:
        return None, f"không có nút «{node_id}»"
    dk = kien_thuc.diem_kiem_theo_id(nut, dk_id)
    if not dk:
        return None, f"nút «{node_id}» không có điểm kiểm «{dk_id}»"
    if isinstance(tra_loi, str) and dk["loai"] not in ("dien_cho_trong", "trac_nghiem", "tinh_so"):
        tra_loi, _ = cham_kt.hieu(dk, tra_loi, lang, nguon)
    c = cham_kt.cham(dk, tra_loi, lang, nguon)

    def ham(d):
        kq = dao_dien.ap_nop(sp, gt, d, ban, node_id, dk_id, c["dung"], lang=lang, cach=cach,
                             pp_dang=pp_dang, tra_loi=tra_loi)
        return {**kq, "dung": c["dung"], "diem": c["diem"], "ly_do": c["ly_do"]}

    try:
        kq, _ = kho.sua_td(n["hv"], sp["ma"], ban, ham, khoa=khoa)
    except ValueError as e:
        return None, str(e)
    t = _tdiep(lang)
    diep = f"{t['dk']} {dk_id}: {t['dung'] if kq['dung'] else t['sai']}."
    them = t.get(kq["hanh_dong"], "")
    if kq["hanh_dong"] == "sang_nut" and kq.get("buoc_ke"):
        them = them.format(t=kq["buoc_ke"]["tieu_de"])
    diep = (diep + " " + them).strip()
    phan_hoi = kien_thuc.chu(dk.get("giai_thich"), lang, nguon) if kq["dung"] else None
    return NopKq(dung=kq["dung"], diem=kq["diem"], phan_hoi=phan_hoi, da_dat=kq["da_dat"], nut_xong=kq["nut_xong"],
                 hanh_dong=kq["hanh_dong"], buoc_ke=kq.get("buoc_ke"), thong_diep=diep), None


@apps.tool(
    resource_uri=WIDGET_URI,
    visibility=["app"],
    name="submit_checkpoint",
    title="Nộp điểm kiểm",
    description="Called by the study page when the learner submits a checkpoint. Grades on the server and moves progress.",
    annotations=GHI,
    meta={"securitySchemes": OAUTH, "openai/widgetAccessible": True, "openai/visibility": "private"},
)
def submit_checkpoint(
    lesson: Annotated[str, Field(max_length=40)],
    node_id: Annotated[str, Field(max_length=40)],
    checkpoint_id: Annotated[str, Field(max_length=10)],
    answer: Annotated[Union[str, float, list[str], dict[str, str]], Field(description="Structured answer, see docs/trang-hoc.md.")],
    lang: Annotated[str, Field(max_length=12)],
    idempotency_key: Annotated[str, Field(min_length=8, max_length=80)],
    page_id: Annotated[str | None, Field(default=None, max_length=40)] = None,
) -> Annotated[CallToolResult, NopKq]:
    nc, loi = _ngu_canh_kt(lesson)
    if loi:
        return loi
    n, sp, gt, ban = nc
    lang = kien_thuc.chuan_lang(lang, sp)
    trang = kho.doc_trang(page_id) if page_id else None
    pp_dang = trang.get("phuong_phap") if trang and trang.get("hv") == n["hv"] else None
    kq, e = _nop(n, sp, gt, ban, node_id, checkpoint_id, answer, lang, "chatgpt-ui", idempotency_key, pp_dang)
    if e:
        return _loi(e)
    if kq.hanh_dong in ("sang_nut", "xong_khoa") and not n.get("thu"):     # xong một phần ⇒ AiiGrow (aiigrow_webhook.py)
        _bao_aiigrow(n["hv"], sp, node_id, kien_thuc.chu_hoac_nguon((kien_thuc.nut_theo_id(gt, node_id)[1] or {}).get("ten"), lang,
                                                                   kien_thuc.nguon_cua(sp)) or node_id, 100)
    return CallToolResult(content=_chu(kq.thong_diep), structured_content=kq.model_dump(mode="json"))


@apps.tool(
    resource_uri=WIDGET_URI,
    visibility=["app"],
    name="report_content",
    title="Báo nội dung sai",
    description="Called by the study page when the learner reports wrong content on a page.",
    annotations=GHI,
    meta={"securitySchemes": OAUTH, "openai/widgetAccessible": True, "openai/visibility": "private"},
)
def report_content(
    page_id: Annotated[str, Field(max_length=40)],
    ly_do: Annotated[str, Field(max_length=500)],
    block_index: Annotated[int | None, Field(default=None, ge=0, le=20)] = None,
) -> Annotated[CallToolResult, BaoLoiKq]:
    n, loi = _nguoi()
    if loi:
        return loi
    trang = kho.doc_trang(page_id)
    if not trang or trang.get("hv") != n["hv"]:
        return _loi("Không tìm thấy trang này.")
    kho.bao_loi_trang(page_id, n["hv"], ly_do, block_index)
    return CallToolResult(content=_chu("Đã ghi nhận, cảm ơn bạn."), structured_content={"da_ghi": True})


# ---------------------------------------------------------------- chọn con đầu buổi (Thanh 18/10 tối)
#
# «phụ huynh đưa điện thoại cho con … con hello hay là chào … thì hiện cái form … cho con tự chọn tên của mình». Máy chủ
# stateless, không biết đâu là «cuộc trò chuyện mới» — nên tool này là việc ĐẦU TIÊN của mọi cuộc trò chuyện (mô tả tool +
# HUONG_DAN + SKILL bảo model gọi ở câu mở đầu), và nó LUÔN hiện thẻ khi có từ 2 con, bất kể hồ sơ đang học là ai.
# 1 con ⇒ chọn luôn, không hỏi. 0 con ⇒ thẻ mời phụ huynh thêm con (widget gọi add_learner). Host không hiện widget
# (Claude, giọng nói) ⇒ phần chữ bảo model hỏi bằng lời kèm danh sách tên.

apps.add_resource(FileResource(
    uri=CHON_URI, name="aiirob-chon-con", title="AiiRob — chọn người học", mime_type=APP_MIME_TYPE, path=CHON_FILE,
    description="Thẻ tên các con trong tài khoản phụ huynh: con bấm tên mình để bắt đầu học.",
    meta={**WIDGET_META,
          "openai/widgetDescription": "Big name cards so the child taps their own name to start.",
          "openai/widgetPrefersBorder": True,
          "openai/widgetAccessible": True}))


class ConChon(BaseModel):
    id: str
    ten: str
    chu_cai: str = Field(description="First letter for the avatar.")
    khoa: str = Field(description="Course this child is studying now, or empty.")
    dang_hoc: bool = Field(description="True for the profile tools currently use.")


class ChonCon(BaseModel):
    tinh_trang: Literal["chon", "mot_con", "chua_co_con", "giao_vien"] = Field(
        description="chon = waiting for the child to tap a name; mot_con = only child, already selected; chua_co_con = parent "
                    "must add children first; giao_vien = teacher trial, nothing to choose.")
    phu_huynh: str
    con: list[ConChon]
    da_chon: str = Field(description="Id of the selected child (mot_con), else empty.")
    tiep_theo: str = Field(description="What the assistant must do next.")


@apps.tool(
    resource_uri=CHON_URI,
    name="choose_learner",
    title="Chọn người học",
    description=("Start of an AiiRob study session: call this before any lesson tool when the user opens a session with "
                 "AiiRob (greets AiiRob, e.g. «chào AiiRob», «hello cô», or says they want to study), unless a learner was "
                 "already chosen earlier in this conversation. AiiRob accounts belong to parents; each child is a profile. With 2+ "
                 "children it shows big name cards so the child taps their own name (the card then switches the profile and "
                 "sends «Con là <tên>…»): WAIT for that message, do not start a lesson before. With one child it selects "
                 "that child and you continue straight to the lesson. With no child it asks the parent to add children. "
                 "If cards cannot be shown (voice, or a client without widgets), ask in words using the names in the result, "
                 "then call switch_learner(name)."),
    annotations=GHI,
    meta={"securitySchemes": OAUTH, "openai/outputTemplate": CHON_URI, "openai/widgetAccessible": True,
          "openai/toolInvocation/invoking": "Đang mở thẻ chọn người học…", "openai/toolInvocation/invoked": "Mời con chọn tên"},
)
def choose_learner() -> Annotated[CallToolResult, ChonCon]:
    n, loi = _nguoi(cho_phu_huynh=True)
    if loi:
        return loi
    if n.get("thu"):
        kq = ChonCon(tinh_trang="giao_vien", phu_huynh="", con=[], da_chon="",
                     tiep_theo="Học thử của giáo viên: không có người học để chọn. Gọi who_am_i rồi làm tiếp như thường.")
        return CallToolResult(content=[TextContent(type="text", text=kq.tiep_theo)], structured_content=kq.model_dump(mode="json"))
    chu = n["chu"]
    ten_ph = kho.ten_hv(chu)
    ds = kho.ds_ho_so(chu)
    dang = kho.ho_so_dang(chu)

    def the(h):
        k = kho.doc_khoa_chon(h["id"])
        return ConChon(id=h["id"], ten=h["ten"], chu_cai=(ten_goi(h["ten"]) or h["ten"])[:1].upper(),
                       khoa=((kho.doc_sp(k) or {}).get("ten") or k or "") if k else "", dang_hoc=h["id"] == dang)
    if not ds:
        tiep = ("Tài khoản phụ huynh chưa có con nào. Thẻ đang mời phụ huynh nhập tên các con. Không thấy thẻ thì hỏi phụ "
                "huynh tên các con (KHÔNG hỏi họ tên phụ huynh) rồi add_learner(name=\"Na, Bin\").")
        kq = ChonCon(tinh_trang="chua_co_con", phu_huynh=ten_ph, con=[], da_chon="", tiep_theo=tiep)
    elif len(ds) == 1:
        h = ds[0]
        if h["id"] != dang:
            kho.chon_ho_so(chu, h["id"])
        import goi_y
        _gy, loi_mo, _t = goi_y.cho_hoc_vien(h["id"], h["ten"])
        tiep = (f"Người học: {h['ten']} (con duy nhất của tài khoản) — đã chọn, KHÔNG hỏi lại ai học. Chào {h['ten']} rồi làm "
                f"tiếp như câu mở đầu thường (who_am_i nếu cần gợi ý). Câu mở gợi ý: {loi_mo}")
        kq = ChonCon(tinh_trang="mot_con", phu_huynh=ten_ph, con=[the(h)], da_chon=h["id"], tiep_theo=tiep)
    else:
        ten = ", ".join(h["ten"] for h in ds)
        tiep = (f"Tài khoản có {len(ds)} con: {ten}. Thẻ chọn tên đang hiện — nói một câu ngắn mời con bấm tên mình rồi CHỜ "
                "(thẻ tự đổi hồ sơ và gửi «Con là …»). KHÔNG mở bài trước khi con chọn. Không thấy thẻ (giọng nói, ứng dụng "
                f"không hiện thẻ): hỏi «Hôm nay ai học: {' hay '.join(h['ten'] for h in ds)}?» rồi switch_learner(name).")
        kq = ChonCon(tinh_trang="chon", phu_huynh=ten_ph, con=[the(h) for h in ds], da_chon="", tiep_theo=tiep)
    return CallToolResult(content=[TextContent(type="text", text=kq.tiep_theo)], structured_content=kq.model_dump(mode="json"))


mcp = MCPServer(name="luyen-noi-dulich", instructions=HUONG_DAN, version="0.4.0", extensions=[apps])


# ---------------------------------------------------------------- tools

@mcp.tool(
    title="Hồ sơ học viên",
    description=("Return the profile represented by this request's authenticated credentials. The opaque id "
                 "is unique within this app and stays the same across token refresh and reconnection."),
    annotations=DOC,
    meta={"openai/profile": True, "securitySchemes": OAUTH},
)
def get_profile() -> Annotated[CallToolResult, HoSo]:
    n, loi = _nguoi(cho_phu_huynh=True)
    if loi:
        return loi
    ten = kho.ten_hv(n["hv"])
    # id theo ID học viên: một người học nhiều bài vẫn là MỘT hồ sơ; sửa tên ở /admin không đổi id
    ho_so = {"id": "hv_" + hashlib.sha256(n["hv"].encode()).hexdigest()[:20], "name": ten, "nickname": ten}
    return CallToolResult(content=_chu(HoSo(**ho_so).model_dump_json()), structured_content=ho_so)


def buoi_cua_bai(hv: str, d: dict, gv: dict | None = None) -> tuple[int, int]:
    """→ (số buổi, buổi hiện tại 1-based; 0 = chưa học) của một bài NÓI, tính trên giáo trình học viên sẽ nhận
    (bản đã ghim, hoặc bản sống khi giáo viên học thử). Khoá kiến thức → (0, 0).

    Vì sao ĐỌC giáo trình thay vì ước từ `so_nut`: số buổi = `khuon_buoi.chia_buoi` phụ thuộc `chu_de` của từng nút
    (không cắt ngang chủ đề) và giáo trình khai sẵn `giai_doan` (= một buổi). ceil(so_nut / SO_MOI) sai đúng ở
    hai loại đó, mà đây là con số học viên đọc ra miệng. Chi phí: số khoá nói nhỏ (vài khoá) và chỉ đọc ở
    `list_lessons`; `ds_bai` (dùng cho mọi tool, cả `who_am_i`) vẫn không đụng tới giáo trình."""
    if d.get("kieu", "noi") != "noi":
        return 0, 0
    if gv:
        sp = kho.doc_sp(d["ma"])
        gt, ban = (sp or {}).get("giaotrinh") or {}, (ban_thu(sp) if sp else 0)
    else:
        gt, ban, _ = kho.giao_trinh_cho(hv, d["ma"])
    if not gt or not gt.get("nut"):
        return 0, 0
    td = {"luot": d["da_hoc"], "xong": d["xong"], "ban": d.get("ban_td"), "nut_i": d["nut_i"]}
    return len(khuon_buoi.chia_buoi(gt)), khuon_buoi.buoi_hien_tai(gt, td, ban)      # cùng hàm với web (`ds_hoc`)


@mcp.tool(
    title="Danh sách bài học",
    description=("List ALL the courses this learner may study, most recently studied first: name, code, kind, "
                 "so_buoi (number of sessions), buoi_hien_tai (session the learner is at; 0 = not started) and where "
                 "they will resume. The result text numbers every course (\"1. Name (code) — session x/y\"). Use when the "
                 "learner asks which courses/lessons exist, or wants to choose or switch: READ OUT EVERY course name "
                 "from the result, never invent or omit one; the course marked dang_chon is the selected one (same as the web "
                 "page /chon-khoa). When the learner names a course, call open_course with lesson = that name or the code "
                 "(select_course to keep it as the selected course)."),
    annotations=DOC,
    meta={"securitySchemes": OAUTH},
)
def list_lessons() -> Annotated[CallToolResult, DsBai]:
    n, loi = _nguoi()
    if loi:
        return loi
    gv = _gv_thu(n)
    ds = ds_bai(n["hv"], gv)
    chon = kho.doc_khoa_chon(n["hv"])
    bai, dong = [], []
    for i, d in enumerate(ds, 1):
        so_buoi, buoi_ht = buoi_cua_bai(n["hv"], d, gv)
        bai.append(Bai(**{k: d[k] for k in Bai.model_fields if k in d}, so_buoi=so_buoi, buoi_hien_tai=buoi_ht,
                       dang_chon=d["ma"] == chon))
        dong.append(loi_day.dong_khoa(i, d, so_buoi, buoi_ht) + (" — đang chọn" if d["ma"] == chon else ""))
    kq = DsBai(hoc_vien=kho.ten_hv(n["hv"]), bai=bai, ngon_ngu_ua_dung=(kho.doc_hv(n["hv"]) or {}).get("ngon_ngu"))
    tom = (f"Có {len(ds)} khoá, đọc ĐỦ cả {len(ds)} tên cho học viên (không bớt, không thêm):\n" + "\n".join(dong)
           if ds else "Chưa được cấp bài nào.")
    return CallToolResult(content=_chu(tom), structured_content=kq.model_dump(mode="json"))


@mcp.tool(
    title="Bắt đầu bài học",
    description=("Load a course: its policy, teaching rules and outline, plus where to resume. Use at the start of "
                 "every session, before saying anything about the course, and when switching. Omit lesson to "
                 "continue the most recent one (also in teacher trial mode: the most recent, else the newest published "
                 "course; the result's bai_khac lists the others, so there is no need to call list_lessons first). Spoken lessons: result has mo_buoi, a ready-to-say greeting "
                 "(first time: greets and introduces the teacher; resuming: greets back and says which item "
                 "comes next) — say it verbatim first, then read the item's bot line. Spoken lessons are split into SESSIONS (buoi): nut = the items "
                 "of ONE session in order (S1 greeting … S4 read-aloud of new words … S7 topic review … S8 wrap-up), each with giai_doan and vai; buoi = "
                 "{so, tong, tu, den, het_khoa}; vi_tri is 0 (start of the session). Follow the session rules, safety and filler-reply rules in cach_day. "
                 "lesson accepts the course CODE or its NAME (case/accent-insensitive, partial match): when the learner names a course, pass what they said. "
                 "Knowledge courses (kieu = kien_thuc) continue with get_step. Passing lesson also SAVES that course as the selected one "
                 "(same record as select_course and the web page /chon-khoa). In a new conversation, when the learner only names a "
                 "course or asks where they are, call open_course FIRST and wait for their choice (Ôn lại / Học lại từ đầu / Học "
                 "tiếp); call start_lesson once they chose, or right away when they plainly said «học tiếp»."),
    annotations=GHI_NHE,
    meta={"securitySchemes": OAUTH, "openai/toolInvocation/invoking": "Đang mở bài học…",
          "openai/toolInvocation/invoked": "Đã mở bài học"},
)
def start_lesson(
    lesson: Annotated[str | None, Field(max_length=80, description="Course CODE (from list_lessons) or course NAME as the learner says it (case/accent-insensitive, partial match; several matches or none return a plain error listing the courses). Omit to continue the most recent lesson.")] = None,
    lang: Annotated[str | None, Field(max_length=12, description="Knowledge courses: learner's language code (vi, en…).")] = None,
    mode: Annotated[Literal["tiep", "on_lai", "tu_dau"] | None, Field(description="tiep (default) = continue where the learner is; tu_dau = restart the course from the beginning (ONLY after the learner chose «Học lại từ đầu»); on_lai = review: prompt packages reopen the last day passed, spoken lessons → use start_review.")] = None,
    day: Annotated[int | None, Field(ge=1, le=5000, description="Prompt packages only: open this day (must be <= the furthest day unlocked) — to redo a day a card asks for, or to review.")] = None,
    extra: Annotated[int | None, Field(ge=1, le=50, description="Prompt packages only: open extra review prompt number N (goi.on_tap_phu, 1-based).")] = None,
    learner: Annotated[str | None, LEARNER] = None,
) -> Annotated[CallToolResult, BaiHoc]:
    if (l := _theo_nguoi(learner, doi=True)):
        return l
    nc, loi = _ngu_canh(lesson, cho_goi=True)
    if loi:
        return loi
    n, sp, gt, ban = nc
    if (h := _het_han(n)):
        return h
    if lesson and not n.get("thu"):
        # Khang 17/10: học viên nói tên khoá trong chat là đã chọn khoá đó — ghi cùng bản ghi với /chon-khoa và
        # select_course, nếu không trang web vẫn hiện khoá cũ và «học tới đâu rồi?» đọc theo khoá cũ.
        with contextlib.suppress(RuntimeError):      # #275 tranh khoá danh sách khoá: vẫn mở bài, chỉ chưa ghi «khoá gần nhất»
            kho.ghi_khoa_chon(n["hv"], sp["ma"])
    khac = [SanPham(ma=d["ma"], ten=d["ten"]) for d in ds_bai(n["hv"], _gv_thu(n)) if d["ma"] != sp["ma"]][:8]
    ten_hv = _ten_that(n)
    if goi_prompt.la_goi(sp):
        return _mo_goi(n, sp, gt, ban, mode, day, extra, khac, ten_hv)
    if mode == "on_lai":
        if kien_thuc.la_kien_thuc(sp):
            return _loi(f"Ôn lại khoá kiến thức «{sp.get('ten') or sp['ma']}»: gọi get_step(lesson, lang, node_id=<id phần đã học>) "
                        "— mục lục có trong start_lesson (muc_luc, xong = true).")
        return _loi(f"Ôn lại bài luyện nói «{sp.get('ten') or sp['ma']}»: gọi start_review(lesson=\"{sp['ma']}\").")
    if mode == "tu_dau":
        kho.hoc_lai_tu_dau(n["hv"], sp["ma"])
    if kien_thuc.la_kien_thuc(sp):
        l = kien_thuc.chuan_lang(lang, sp)
        nguon = kien_thuc.nguon_cua(sp)
        td = kho.doc_td(n["hv"], sp["ma"])
        i, xong = dao_dien.vi_tri(gt, td, ban)
        kt = (td.get("kt") or {}) if td.get("ban") == ban else {}
        muc = [MucLuc(id=x["id"], ten=kien_thuc.chu_hoac_nguon(x.get("ten"), l, nguon),
                      muc_tieu_hoc=kien_thuc.chu_hoac_nguon(x.get("muc_tieu_hoc"), l, nguon),
                      xong=dao_dien.nut_xong(x, kt.get(x["id"]) or {})) for x in gt["nut"]]
        kq = BaiHoc(san_pham=SanPham(ma=sp["ma"], ten=sp.get("ten") or sp["ma"]), ban=ban,
                    ten_bai=kien_thuc.chu_hoac_nguon(gt.get("ten"), l, nguon), master_prompt=khoi_van(sp),
                    cach_day=CACH_DAY_KT, nut=[], vi_tri=i, da_xong_truoc_do=xong,
                    ket=kien_thuc.chu_hoac_nguon(gt.get("ket"), l, nguon), kieu="kien_thuc", muc_luc=muc,
                    ngon_ngu_ho_tro=kien_thuc.ho_tro_cua(sp), bai_khac=khac, hoc_vien=ten_hv,
                    dut_ket=_cau_dut_ket(sp))
        tom = (f"Học viên: {ten_hv or 'chưa có tên'} (từ tài khoản, không hỏi tên). " if ten_hv else "") + (f"Khoá «{kq.ten_bai}», {len(gt['nut'])} phần. "
               + ("Đã xong cả khoá; có thể ôn lại bằng get_step với node_id." if xong else f"Đang ở phần {i + 1}.")
               + " Gọi get_step để lấy bước học, dạy theo cach_day.")
        return CallToolResult(content=_chu(tom), structured_content=kq.model_dump(mode="json"))
    td_ = kho.doc_td(n["hv"], sp["ma"])
    luu_tu, con_tro, p = _neo(n, sp, td_, ban, len(gt["nut"]))
    xong_truoc = _vi_tri(td_, ban, len(gt["nut"]))[1]
    ca = ca_tinh.ca_tinh_tu_sp(sp)
    tre_em = ca["tre_em"]
    # (b) khuôn buổi: giáo trình gốc + chỗ đang học + câu đến hạn ôn → các nút của BUỔI (khuon_buoi, lõi thuần)
    gb = khuon_buoi.dung_buoi(gt, p, kho.den_han_on(n["hv"], sp["ma"]), ca["xung_ho"], tre_em, _ten_chao(n))
    info = gb["buoi"]
    # lời chào theo chỗ BUỔI này bắt đầu: buổi sau câu đầu tiên → «học tiếp từ câu N»
    vi_mo = max(info["tu"], luu_tu) if (luu_tu > 0 or con_tro > 0) and not xong_truoc else 0
    kieu, mo = loi_day.mo_buoi(ca["xung_ho"], tre_em, vi_mo, xong_truoc, ten=_ten_chao(n))
    buoc0 = loi_day.chi_dan_mo_buoi(kieu, tre_em)
    cach = (f"0. {buoc0}\n0b. {loi_day.quy_tac_uu_tien(ca['xung_ho'], tre_em)}\n"
            f"0c. {loi_day.chi_dan_buoi(info, tre_em)}\n{CACH_DAY}")
    if any(o_bien.co_bien(x.get("muc_tieu") or "") for x in gb["nut"]):     # #245: ô biến trong câu mẫu
        cach += ("\nÔ BIẾN: câu mẫu có {ten} = tên học viên (gọi bằng tên học viên tự nói), {so} = một số 1–20 (tuổi). Khi đọc câu mẫu "
                 "thì thay bằng tên/tuổi thật hoặc ví dụ, KHÔNG đọc chữ «{ten}»/«{so}». check_answer gửi nguyên văn lời học viên.")
    ds_nut = gb["nut"]
    kq = BaiHoc(san_pham=SanPham(ma=sp["ma"], ten=sp.get("ten") or sp["ma"]), ban=ban,
                ten_bai=gt.get("ten", ""), master_prompt=khoi_van(sp), cach_day=cach,
                nut=[_n(x) for x in ds_nut], vi_tri=0, da_xong_truoc_do=xong_truoc,
                ket=gb.get("ket", ""), mo_buoi=mo, kieu_mo_buoi=kieu, bai_khac=khac, buoi=BuoiHoc(**info),
                rubric=gt.get("rubric") or ca_tinh.RUBRIC_MAC_DINH, hoc_vien=ten_hv, dut_ket=_cau_dut_ket(sp))
    tom = (f"MỞ BUỔI: nói nguyên văn «{mo}» rồi đọc ngay lời bot của nút đầu (id {ds_nut[0]['id']}) trong CÙNG lượt. "
           + loi_day.tom_tat_buoi(gt.get("ten", ""), ds_nut, info)
           + (" Đi ĐÚNG thứ tự các nút; hết S8 là hết BUỔI: save_progress, hẹn buổi sau, không tự sang phần mới."
              if not info["het_khoa"] else " Đi đúng thứ tự các nút; hết S8 là hết khoá: save_progress rồi nói câu ket.")
           + f" Nút đang học có node_id={ds_nut[0]['id']}; mỗi lượt check_answer sẽ báo node_id của nút kế."
           + " Dạy theo trường cach_day, nhớ LUẬT AN TOÀN (người học nói địa chỉ/số điện thoại thì dặn nhẹ không cần nói)"
           + (" và LUẬT ƯU TIÊN (ậm ừ «dạ» không phải câu trả lời: không khen, không check_answer)." if tre_em else ".")
           + f" Trước S8 hỏi câu đúc kết «{kq.dut_ket}» (luật 9)."
           + (f" Học viên tên {ten_hv} (từ tài khoản) — không hỏi tên." if ten_hv else ""))
    return CallToolResult(content=_chu(tom), structured_content=kq.model_dump(mode="json"))


@mcp.tool(
    title="Lấy bước học",
    description=("Knowledge courses: get the node the server opened for this learner — objective, source knowledge "
                 "(K1…), glossary for the learner's language, simulations, checkpoints (no answers), the teaching "
                 "method with its allowed blocks, and an example page. Call before teaching each node and after "
                 "every checkpoint result that says sang_nut or doi_phuong_phap."),
    annotations=GHI_NHE,
    meta={"securitySchemes": OAUTH, "openai/toolInvocation/invoking": "Đang lấy bước học…",
          "openai/toolInvocation/invoked": "Đã lấy bước học"},
)
def get_step(
    lesson: Annotated[str, Field(max_length=40, description="Course code (san_pham.ma).")],
    lang: Annotated[str, Field(max_length=12, description="Learner's language code, e.g. vi, en.")],
    node_id: Annotated[str | None, Field(max_length=40, description="Only to review a node already passed. Omit for the open node.")] = None,
) -> Annotated[CallToolResult, Buoc]:
    nc, loi = _ngu_canh_kt(lesson)
    if loi:
        return loi
    n, sp, gt, ban = nc
    if (h := _het_han(n)):
        return h
    lang = kien_thuc.chuan_lang(lang, sp)
    nguon = kien_thuc.nguon_cua(sp)
    try:
        b = _buoc_kt(n, sp, gt, ban, lang, node_id)
    except ValueError as e:
        return _loi(f"{e}.")
    kho.dat_ngon_ngu_hv(n["hv"], lang)              # L4: lần sau list_lessons báo ngôn ngữ này
    pp = phuong_phap.doc(b["pp"])
    nut = b["nut"]
    lang_duyet = lang if kien_thuc.da_duyet(sp, lang) else nguon
    an = kien_thuc.chu_hoac_nguon(sp.get("an_toan"), lang_duyet, nguon) if sp.get("an_toan") else None
    kq = Buoc(
        san_pham=SanPham(ma=sp["ma"], ten=sp.get("ten") or sp["ma"]), ban=ban, lang=lang,
        linh_vuc=sp.get("linh_vuc") or "khac", vi_tri={"i": b["i"], "tong": b["tong"]},
        xong_khoa=b["xong_khoa"], on_tap=b["on_tap"],
        nut=_nut_cho_chatgpt(sp, nut, lang, b["da_dat"]),
        phuong_phap={"ma": pp["ma"], "ten": phuong_phap.ten(pp, lang), "mo_ta": pp.get("mo_ta", ""),
                     "pha": [{k: p.get(k) for k in ("ma", "y_do", "khoi", "cham", "bat_buoc") if p.get(k) is not None}
                             for p in pp.get("pha", [])],
                     "khoi_duoc_dung": phuong_phap.khoi_duoc_dung(pp),
                     "so_khoi_toi_da": (pp.get("gioi_han_trang") or {}).get("so_khoi_toi_da", cong_kiem.TOI_DA_KHOI),
                     "cac_phuong_phap": b["pp_ds"], "da_doi": b["doi_pp"]},
        an_toan=an, chinh_sach=khoi_van(sp), cach_day=CACH_DAY_KT, mau_trang=mau_trang(pp, nut),
        ket=kien_thuc.chu_hoac_nguon(gt.get("ket"), lang, nguon) if b["xong_khoa"] else None)
    ten_nut = kq.nut["ten"]
    tom = (f"Phần {b['i'] + 1}/{b['tong']}: «{ten_nut}». Phương pháp: {kq.phuong_phap['ten']}. "
           + ("Học viên đã xong cả khoá (đang ôn). " if b["xong_khoa"] else "")
           + ("Đang ôn phần đã qua. " if b["on_tap"] else "")
           + f"Điểm kiểm đã đạt: {', '.join(b['da_dat']) or 'chưa có'}. Dựng trang bằng render_page.")
    return CallToolResult(content=_chu(tom), structured_content=kq.model_dump(mode="json"))


@mcp.tool(
    title="Chấm câu trả lời",
    description=("Grade what the learner just said. Spoken lessons: against the current practice item (strict). "
                 "Knowledge courses: pass checkpoint_id too; the server understands answers like 'B' or "
                 "'11 million 236 thousand'. If the learner says they do not know ('con không biết', 'I don't know', 'too hard') the result is ket_qua=can_giup with huong_dan: re-teach in words (never reveal the answer) and invite another try. Pass the learner's words as learner_said (answer is accepted as an alias). node_id is optional: without it the server grades the learner's current item. Use after every attempt; never grade by yourself. Does not save. Spoken "
                 "lessons: when sai the result has goi_y (names the exact wrong/missing word) and moi_noi_lai "
                 "(invitation to repeat the sentence) — say them and end the turn on the invitation; when dung it "
                 "has khen, a varied specific praise (do not repeat the same praise every turn). Session items: node_id may be any id from start_lesson's nut "
                 "(n04, n04~kiem, chao, tu-moi, tong-ket); the result gives node_id_ke (next item of the session). het_bai true = the session's last "
                 "item (S8) is done: save, say goodbye, no new material. luu_ngay true: follow the result text (after the last NEW sentence of the "
                 "session: finish the S7/S8 items, then call save_progress; otherwise save now) with every unsaved attempt including wrong ones."),
    annotations=GHI_NHE,
    meta={"securitySchemes": OAUTH},
)
def check_answer(
    lesson: Annotated[str, Field(max_length=40, description="Lesson code being taught (san_pham.ma).")],
    node_id: Annotated[str | None, Field(max_length=40, description="Id of the item/node the learner is answering. Optional: omit it and the server uses the learner's current item (the one start_lesson / get_step reported).")] = None,
    learner_said: Annotated[str | None, Field(max_length=300, description="Exactly what the learner said, uncorrected. Required unless `answer` is given.")] = None,
    checkpoint_id: Annotated[str | None, Field(max_length=10, description="Knowledge courses: checkpoint id (C1…).")] = None,
    lang: Annotated[str | None, Field(max_length=12, description="Knowledge courses: learner's language code.")] = None,
    answer: Annotated[str | None, Field(max_length=300, description="Alias of learner_said (use either one).")] = None,
) -> Annotated[CallToolResult, KetQua]:
    learner_said = learner_said if learner_said is not None else answer
    if learner_said is None:
        return _loi("Thiếu câu học viên vừa nói: truyền learner_said (hoặc answer).")
    nc, loi = _ngu_canh(lesson)
    if loi:
        return loi
    n_, sp, gt, _ban = nc
    if not node_id and kien_thuc.la_kien_thuc(sp):    # #79: ChatGPT hay bỏ node_id → nút hiện tại, đúng chỗ get_step vừa báo (không lộ đáp án)
        node_id = gt["nut"][dao_dien.vi_tri(gt, kho.doc_td(n_["hv"], sp["ma"]), _ban)[0]]["id"]
    if kien_thuc.la_kien_thuc(sp):
        l = kien_thuc.chuan_lang(lang, sp)
        nguon = kien_thuc.nguon_cua(sp)
        _, nut = kien_thuc.nut_theo_id(gt, node_id)
        if not nut:
            return _loi(f"Không có phần «{node_id}» trong khoá này. Gọi get_step.")
        dk = kien_thuc.diem_kiem_theo_id(nut, checkpoint_id or "")
        if not dk:
            return _loi(f"Cần checkpoint_id của phần «{node_id}» (có: {', '.join(d['id'] for d in nut.get('diem_kiem', []))}).")
        tra, hieu_la = cham_kt.hieu(dk, learner_said, l, nguon)
        if cham_kt.la_bi(dk, learner_said, tra, l, nguon):      # #117: «con không biết» ≠ không đọc được số
            hd = _huong_dan_can_giup(l)
            kq = KetQua(node_id=node_id, ket_qua="can_giup", diem=0.0, gan_dung=False, checkpoint_id=dk["id"],
                        hieu_la="học viên nói chưa biết" if l == "vi" else "the learner said they do not know",
                        huong_dan=hd)
            return CallToolResult(content=_chu(hd + " Chưa lưu — gọi save_progress khi xong phần; ghi nguyên lời học viên."),
                                  structured_content=kq.model_dump(mode="json"))
        if tra is None:
            return _loi(f"Chưa hiểu câu trả lời ({hieu_la}). Hỏi lại học viên cho rõ.")
        c = cham_kt.cham(dk, tra, l, nguon)
        kq = KetQua(node_id=node_id, ket_qua="dung" if c["dung"] else "sai", diem=c["diem"], gan_dung=False,
                    checkpoint_id=dk["id"], hieu_la=hieu_la,
                    giai_thich=kien_thuc.chu(dk.get("giai_thich"), l, nguon) if c["dung"] else None)
        tom = ("Đúng." if c["dung"] else f"Chưa đúng ({c['ly_do']}).") + f" Hiểu là: {hieu_la}. Chưa lưu — gọi save_progress khi xong phần."
        return CallToolResult(content=_chu(tom), structured_content=kq.model_dump(mode="json"))
    # ---- bài nói, theo KHUÔN BUỔI: nút của buổi (n04~kiem, chao, tu-moi, tong-ket…) chấm được như nút gốc
    td_ = kho.doc_td(n_["hv"], sp["ma"])
    luu_tu, con_tro, p = _neo(n_, sp, td_, _ban, len(gt["nut"]), node_id)
    ca = ca_tinh.ca_tinh_tu_sp(sp)
    xh, tre_em = ca["xung_ho"], ca["tre_em"]
    gb = khuon_buoi.dung_buoi(gt, p, kho.den_han_on(n_["hv"], sp["ma"]), xh, tre_em, _ten_chao(n_))
    ds_b, info = gb["nut"], gb["buoi"]
    ke_luu = kho.doc_buoi_ke(n_["hv"], sp["ma"], _ban) if not node_id else None
    if not node_id and ke_luu and ke_luu[0] == info["so"] and any(x["id"] == ke_luu[1] for x in ds_b):
        node_id = ke_luu[1]      # Codex P1 #143: nút kế sau lần chấm đúng gần nhất CỦA BUỔI NÀY (gồm cả S1–S4, S6–S8), không nhảy cóc
    if not node_id:       # #79: bỏ node_id → nút MỚI kế tiếp chưa qua (không lộ đáp án); đã qua hết câu mới thì nút ngay sau câu mới cuối
        moi = [x for x in ds_b if x.get("_vai") == "moi" and x["_goc"] >= max(luu_tu, con_tro)]
        if moi:
            node_id = moi[0]["id"]
        else:
            ks = [k for k, x in enumerate(ds_b) if x.get("_vai") == "moi"]
            node_id = ds_b[min(ks[-1] + 1, len(ds_b) - 1) if ks else 0]["id"]
    i, nut = khuon_buoi.tim_nut(gt, node_id, p, xh, tre_em)
    if not nut:
        return _loi(f"Không có nút «{node_id}» trong bài này. Gọi lại start_lesson để lấy các nút của buổi.")
    c = cham(learner_said, nut)
    dung = c["ket_qua"] == "dung"
    vt = next((k for k, x in enumerate(ds_b) if x["id"] == node_id), None)     # vị trí trong buổi
    ke = ds_b[vt + 1] if dung and vt is not None and vt + 1 < len(ds_b) else None
    het_buoi = dung and vt is not None and vt + 1 == len(ds_b)
    goi = {} if dung else loi_day.goi_y_sai(learner_said, nut, xh)       # tất định, không LLM
    # #85: con trỏ phiên chỉ nhích theo câu MỚI của buổi (id gốc, không `~`, không nút tổng hợp): bản sao ôn / S4 / S8
    # không phải tiến độ. `nut_i` đã lưu chỉ nhích khi save_progress; thiếu con trỏ, ChatGPT bỏ node_id sẽ bị chấm mãi câu đã lưu.
    la_moi = i >= 0 and "~" not in node_id and node_id not in khuon_buoi.ID_TONG_HOP and info["tu"] <= i < info["den"]
    if dung and la_moi:
        con_tro = max(con_tro, i + 1)
    if dung and vt is not None:     # nhớ nút KẾ của buổi (kể cả sau nút ôn / S4 / S6–S8); hết buổi thì xoá
        kho.ghi_con_tro(n_["hv"], sp["ma"], _ban, con_tro, (info["so"], ke["id"]) if ke else None)
    chua_luu = max(con_tro, luu_tu) - luu_tu
    # #83 → buổi: lưu khi xong câu MỚI cuối của BUỔI (thay vì cuối khoá), hoặc khi có ≥3 câu mới chưa lưu, hoặc hết buổi
    cuoi_moi = dung and la_moi and i == info["den"] - 1
    luu_ngay = dung and ((la_moi and chua_luu >= LUU_MOI_CAU) or cuoi_moi or het_buoi)
    node_ke = (ke["id"] if ke else "") if dung else node_id
    kq = KetQua(node_id=node_id, node_id_ke=node_ke, **c, muc_tieu=nut["muc_tieu"], chap_nhan=nut.get("chap_nhan", []), luu_ngay=luu_ngay,
                loi_thuong_gap=nut.get("loi_thuong_gap", []) if not dung else [],
                nut_ke=_n(ke) if ke else None, het_bai=het_buoi, het_khoa=het_buoi and info["het_khoa"],
                khen=loi_day.khen(nut, i, xh) if dung else "", **goi)
    tom = ("Đúng." if dung else "Gần đúng." if c["gan_dung"] else "Chưa đúng.")
    if het_buoi:
        tom += f" HẾT BUỔI {info['so']}/{info['tong']}."
    if dung:
        tom += f" Khen gợi ý: «{kq.khen}»"
        luot_tu_den = f"(từ câu {luu_tu + 1} đến câu {max(con_tro, luu_tu + 1)})"
        if het_buoi:
            tom += (f" LƯU NGAY: gọi save_progress với MỌI lượt đã chấm chưa lưu {luot_tu_den}, KỂ CẢ lượt sai, đúng nguyên lời người học nói, theo thứ tự. "
                    + ("Đây là buổi cuối: chúc mừng bằng câu ket." if info["het_khoa"] else
                       f"Rồi chào hẹn buổi sau (buổi {info['so'] + 1}/{info['tong']}), KHÔNG sang phần mới."))
        elif cuoi_moi:
            tom += (f" LƯU NGAY: vừa xong câu MỚI cuối của buổi. Làm tiếp các nút ôn S7/S8 (đọc lời bot của nút kế), RỒI gọi save_progress với MỌI lượt "
                    f"đã chấm chưa lưu {luot_tu_den}, KỂ CẢ lượt sai, đúng nguyên lời người học nói, theo thứ tự.")
        elif luu_ngay:
            tom += f" LƯU NGAY: gọi save_progress với MỌI lượt đã chấm chưa lưu {luot_tu_den}, KỂ CẢ lượt sai, đúng nguyên lời người học nói, theo thứ tự, rồi mới đọc nút tiếp."
    else:
        tom += f" Gợi ý: «{kq.goi_y}» Kết lượt bằng lời mời: «{kq.moi_noi_lai}»"
    if dung and vt is None and not node_id.endswith("~on"):
        tom += " (Nút này không nằm trong buổi hiện tại: gọi lại start_lesson để lấy lại các nút của buổi.)"
    if het_buoi:
        tom += " Sau khi lưu: tự chấm buổi theo rubric (start_lesson.rubric) rồi gọi submit_session_review."
    if node_ke:
        tom += f" Lượt sau truyền node_id={node_ke}."
    return CallToolResult(content=_chu(tom), structured_content=kq.model_dump(mode="json"))


@mcp.tool(
    title="Lưu tiến độ",
    description=("Save this session's graded attempts so the learner resumes where they left off. Spoken lessons: "
                 "whenever check_answer says luu_ngay (every 3 new sentences, after the session's last item, or when it says the session ended), or when the learner stops — the learner may leave without warning. Send EVERY graded attempt not yet saved, INCLUDING wrong ones (analytics need them), with the learner's exact words, in order. Knowledge courses (chat/voice path): once after the "
                 "node's checkpoints, with checkpoint_id on each attempt, plus teach-back evidence. The server "
                 "re-grades every attempt itself; pass them all. Each attempt: node_id plus learner_said (answer is "
                 "accepted as an alias; extra keys such as result are ignored). Session item ids (n04~kiem) count toward the original sentence "
                 "(n04); synthetic items (chao, tu-moi, tong-ket) are ignored and never advance progress. Review items from start_review "
                 "(ids ending ~on) are saved as review only: spaced-repetition updated, the learner's place in the course unchanged. "
                 "idempotency_key is optional: without it the server "
                 "derives one from the content, so an identical retry within minutes is not saved twice."),
    annotations=GHI,
    meta={"securitySchemes": OAUTH, "openai/toolInvocation/invoking": "Đang lưu tiến độ…",
          "openai/toolInvocation/invoked": "Đã lưu tiến độ"},
)
def save_progress(
    lesson: Annotated[str, Field(max_length=40, description="Lesson code being taught (san_pham.ma from start_lesson).")],
    attempts: Annotated[list[LuotNoi], Field(max_length=80, description="Every graded attempt not yet saved, wrong ones included (never only the correct ones), exact learner words, in order.")],
    idempotency_key: Annotated[str | None, Field(min_length=8, max_length=80, description="Optional. Random id for this save; reuse it when retrying the same save. Omit and the server makes one from the content.")] = None,
    evidence: Annotated[list[BangChung] | None, Field(default=None, max_length=20, description="Knowledge courses: teach-back / reflection evidence.")] = None,
    lang: Annotated[str | None, Field(max_length=12, description="Knowledge courses: learner's language code.")] = None,
) -> Annotated[CallToolResult, DaLuu]:
    nc, loi = _ngu_canh(lesson)
    if loi:
        return loi
    n, sp, gt, ban = nc
    idempotency_key = idempotency_key or khoa_tu_noi_dung(lesson, attempts, evidence)
    if kien_thuc.la_kien_thuc(sp):
        return _luu_kt(n, sp, gt, ban, idempotency_key, attempts, evidence or [], lang)
    if attempts and all(a.node_id.endswith("~on") for a in attempts):
        return _luu_on(n, sp, gt, ban, attempts, idempotency_key)
    with kho.khoa_td(n["hv"]):               # #254: vị trí đọc trong khoá — đọc ngoài thì đường khác vừa tiến xa hơn sẽ bị kéo lùi
        td = kho.doc_td(n["hv"], sp["ma"])
        vi_tri, _ = _vi_tri(td, ban, len(gt["nut"]))
        luot, xa_nhat = [], -1
        for a in attempts:
            # id của buổi → id gốc (`n04~kiem` → `n04`): bản sao ôn ghi lượt / Leitner về câu gốc nhưng KHÔNG làm nhích tiến độ.
            # Nút tổng hợp (chao, tu-moi, tong-ket) không có nút gốc: bỏ, không vào lượt / Leitner / tiến độ.
            goc = a.node_id.split("~", 1)[0]
            i, nut = _nut(gt, goc)
            if not nut:
                continue
            c = cham(a.learner_said, nut)          # chấm lại, không tin nhãn model tự ghi
            luot.append({"luc": kho.bay_gio(), "nut": goc, "nguoi": a.learner_said, "nhan": c["ket_qua"],
                         "ban": ban, "cach": "chatgpt", "giong": c["diem"]})
            if c["ket_qua"] == "dung" and "~" not in a.node_id:
                xa_nhat = max(xa_nhat, i)
        # Con trỏ chỉ tiến, không lùi: model gửi lượt lộn thứ tự hay ôn lại câu cũ thì học viên
        # vẫn giữ chỗ xa nhất đã tới — cùng nghĩa với `nut_i` của bản web
        nut_i = max(vi_tri, xa_nhat + 1)
        xong = nut_i >= len(gt["nut"])
        td, trung = kho.ghi_loat(n["hv"], sp["ma"], ban, luot, nut_i, xong, khoa=idempotency_key)
    tiep, xong = _vi_tri(td, ban, len(gt["nut"]))
    # #85: con trỏ phiên nhất quán với bản lưu: hết bài thì về 0 (học lại), không thì không thấp hơn nut_i.
    kho.ghi_con_tro(n["hv"], sp["ma"], ban, 0 if xong else max(td.get("nut_i", 0), kho.doc_con_tro(n["hv"], sp["ma"], ban)))
    kq = DaLuu(da_luu=True, trung_lap=trung, so_luot_moi=0 if trung else len(luot),
               tong_nut=len(gt["nut"]), vi_tri_tiep=tiep, xong=xong)
    tong_buoi = len(khuon_buoi.chia_buoi(gt))
    tom = "Đã lưu." + (" Xong cả bài." if xong else
                       f" Lần sau học buổi {khuon_buoi.buoi_cua(gt, tiep) + 1}/{tong_buoi} (từ câu {tiep + 1}).")
    return CallToolResult(content=_chu(tom), structured_content=kq.model_dump(mode="json"))


KHOA_TU_SINH_GIAY = 300       # cùng nội dung trong chừng này giây = lần thử lại, không phải học lại câu cũ


def khoa_tu_noi_dung(lesson: str, attempts, evidence) -> str:
    """Thiếu `idempotency_key` thì server tự sinh: băm (bài, các lượt, bằng chứng) + ô thời gian 5 phút.
    Gửi lại y nguyên trong ô đó (ChatGPT thử lại) → cùng khoá → `trung_lap`; học lại bài sau đó, dù
    nói y câu cũ, vẫn được lưu. Hai lượt thử lại nằm vắt qua ranh giới ô có thể lưu đôi — chấp nhận."""
    import json
    import time
    raw = json.dumps([lesson, [a.model_dump() for a in attempts], [e.model_dump() for e in (evidence or [])],
                      int(time.time() // KHOA_TU_SINH_GIAY)], sort_keys=True, ensure_ascii=False)
    return "auto-" + hashlib.sha256(raw.encode()).hexdigest()[:24]


def _luu_kt(n, sp, gt, ban, khoa, attempts, evidence, lang):
    """Đường chat/Voice của khoá kiến thức: chấm lại từng lượt có checkpoint_id, áp vào đạo
    diễn theo đúng thứ tự, trong MỘT lần đọc–ghi (idempotent theo khoá)."""
    l = kien_thuc.chuan_lang(lang, sp)
    nguon = kien_thuc.nguon_cua(sp)

    def ham(d):
        cuoi, so = None, 0
        for a in attempts:
            if not a.checkpoint_id:
                continue
            _, nut = kien_thuc.nut_theo_id(gt, a.node_id)
            dk = kien_thuc.diem_kiem_theo_id(nut, a.checkpoint_id) if nut else None
            if not dk:
                continue
            tra, _ = cham_kt.hieu(dk, a.learner_said, l, nguon)
            bi = cham_kt.la_bi(dk, a.learner_said, tra, l, nguon)       # #117: chưa đạt nhưng không phải «sai»
            dung = not bi and tra is not None and cham_kt.cham(dk, tra, l, nguon)["dung"]
            try:
                cuoi = dao_dien.ap_nop(sp, gt, d, ban, a.node_id, dk["id"], dung, lang=l, cach="chatgpt",
                                       tra_loi=a.learner_said, can_giup=bi)
                so += 1
            except ValueError:
                continue                          # nút chưa mở: bỏ qua lượt đó, không tin model
        for e in evidence:
            d.setdefault("bang_chung", []).append({"luc": kho.bay_gio(), "nut": e.node_id, "loai": e.loai,
                                                   "tom_tat": e.tom_tat, "dat": e.dat, "nhan_xet": e.nhan_xet,
                                                   "lang": l})
        d["bang_chung"] = (d.get("bang_chung") or [])[-100:]
        i, xong = dao_dien.vi_tri(gt, d, ban)
        return {"so": so, "i": i, "xong": xong, "hanh_dong": (cuoi or {}).get("hanh_dong"),
                "buoc_ke": (cuoi or {}).get("buoc_ke")}

    kq, trung = kho.sua_td(n["hv"], sp["ma"], ban, ham, khoa=khoa)
    ra = DaLuu(da_luu=True, trung_lap=trung, so_luot_moi=0 if trung else kq["so"], tong_nut=len(gt["nut"]),
               vi_tri_tiep=kq["i"], xong=kq["xong"], hanh_dong=kq["hanh_dong"], buoc_ke=kq["buoc_ke"])
    tom = "Đã lưu." + (" Xong cả khoá." if kq["xong"] else f" Phần đang mở: {kq['i'] + 1}. Gọi get_step.")
    return CallToolResult(content=_chu(tom), structured_content=ra.model_dump(mode="json"))


# ---------------------------------------------------------------- #153: chỉ MCP, máy chủ không gọi AI
#
# Bốn việc trước đây chỉ có ở web giọng nói (chọn khoá, ôn câu đến hạn, xếp loại, chấm buổi theo rubric)
# nay là tool: AI của NGƯỜI DÙNG nghe, nói, nhận xét; server chấm khớp chuỗi, lưu, và giữ trạng thái.
# Tool ghi đều an toàn khi gửi lại (ChatGPT thử lại, Voice bấm duyệt muộn): chọn lại cùng khoá không ghi;
# trả lời lại câu xếp loại đã chấm thì trả câu hiện tại; nộp lại cùng lượt ôn / cùng bảng chấm thì `trung_lap`.

class DaChon(BaseModel):
    san_pham: SanPham
    kieu: str = Field(description="noi = spoken practice (start_lesson); kien_thuc = knowledge course (start_lesson then get_step).")
    doi: bool = Field(description="False when this course was already the selected one (nothing changed).")
    bai_khac: list[SanPham] = Field(default_factory=list, description="Other courses the learner may select.")


@mcp.tool(
    title="Chọn khoá học",
    description=("Select the course the learner wants to study from now on (by CODE or NAME as the learner says it; "
                 "case/accent-insensitive, partial match). The choice is saved: later start_lesson WITHOUT lesson opens this "
                 "course, also in new conversations. Same choice as the web page /chon-khoa. Selecting the already-selected "
                 "course changes nothing (safe to retry). Several matches or none return a plain error listing the courses. "
                 "Accounts with several learner profiles: learner = whose course it is («Na học tiếng Anh du lịch, Bin học "
                 "German» → one call per person); this does not switch the active learner."),
    annotations=GHI,
    meta={"securitySchemes": OAUTH, "openai/toolInvocation/invoking": "Đang chọn khoá…",
          "openai/toolInvocation/invoked": "Đã chọn khoá"},
)
def select_course(
    lesson: Annotated[str, Field(min_length=1, max_length=80, description="Course CODE (from list_lessons) or course NAME as the learner says it.")],
    learner: Annotated[str | None, LEARNER] = None,
) -> Annotated[CallToolResult, DaChon]:
    if (l := _theo_nguoi(learner, doi=False)):
        return l
    n, loi = _nguoi()
    if loi:
        return loi
    gv = _gv_thu(n)
    d, doi, bao = chon_khoa(n["hv"], lesson, gv)
    if not d:
        return _loi(bao)
    khac = [SanPham(ma=x["ma"], ten=x["ten"]) for x in ds_bai(n["hv"], gv) if x["ma"] != d["ma"]][:8]
    kq = DaChon(san_pham=SanPham(ma=d["ma"], ten=d["ten"]), kieu=d.get("kieu") or "noi", doi=doi, bai_khac=khac)
    if not n.get("thu") and n["hv"] != kho.ho_so_dang(n["chu"]):
        ten = kho.ten_hv(n["hv"])
        tom = (f"{bao[:-1]} cho {ten}" + ("" if doi else " (đã chọn từ trước, không đổi gì)")
               + f". Người đang học vẫn là {kho.ten_hv(kho.ho_so_dang(n['chu']))}; {ten} vào học thì start_lesson(learner=\"{ten}\").")
    else:
        tom = (bao + ("" if doi else " (khoá này đã được chọn từ trước, không đổi gì.)")
               + " Gọi start_lesson (không cần lesson) để vào học" + (" rồi get_step." if kq.kieu == "kien_thuc" else "."))
    return CallToolResult(content=_chu(tom), structured_content=kq.model_dump(mode="json"))


# ---- ôn câu đến hạn (Leitner) ------------------------------------------------

DUOI_ON = "~on"
ON_TOI_DA = 12


class OnTap(BaseModel):
    san_pham: SanPham
    ban: int
    nut: list[Nut] = Field(description="Items due for review today (ids end with ~on). For each: say its bot line, grade with check_answer(lesson, node_id=<id>, learner_said), then save all attempts with save_progress.")
    so_cau: int = Field(description="Number of due items returned.")
    con_lai: int = Field(default=0, description="Due items not returned this time (more than the per-call limit).")
    lan_on_ke: str = Field(default="", description="When nothing is due: the next review date YYYY-MM-DD, empty if none scheduled.")


@mcp.tool(
    title="Ôn câu đến hạn",
    description=("Spoken lessons: the sentences due for spaced review today (Leitner), in the learner's pinned version. "
                 "Use when the learner wants to review (\"ôn bài\", \"ôn hôm nay\"). Omit lesson to use the selected / most "
                 "recent course. For each item: say its bot line, grade with check_answer (node_id = the id with ~on), "
                 "hint and retry when sai. At the end (or when the learner stops) call save_progress with EVERY graded "
                 "attempt (ids keep ~on). Review never moves the learner's place in the course."),
    annotations=DOC,
    meta={"securitySchemes": OAUTH, "openai/toolInvocation/invoking": "Đang lấy câu cần ôn…",
          "openai/toolInvocation/invoked": "Đã lấy câu cần ôn"},
)
def start_review(
    lesson: Annotated[str | None, Field(max_length=80, description="Course CODE or NAME. Omit for the selected / most recent course.")] = None,
) -> Annotated[CallToolResult, OnTap]:
    nc, loi = _ngu_canh(lesson)
    if loi:
        return loi
    n, sp, gt, ban = nc
    if (h := _het_han(n)):
        return h
    if kien_thuc.la_kien_thuc(sp):
        return _loi(f"«{sp['ma']}» là khoá kiến thức: ôn bằng get_step với node_id của phần đã học.")
    theo_id = {x["id"]: x for x in gt["nut"]}
    ids = [i for i in kho.den_han_on(n["hv"], sp["ma"]) if i in theo_id]
    nut = [_n({**theo_id[i], "id": i + DUOI_ON, "_vai": "on", "giai_doan": "S3"}) for i in ids[:ON_TOI_DA]]
    ke = ""
    if not ids:
        hom_nay = time.strftime("%Y-%m-%d")
        ke = min((x["den_ngay"] for x in kho.doc_td(n["hv"], sp["ma"]).get("on_tap") or []
                  if x.get("den_ngay") and x["den_ngay"] > hom_nay), default="")
    kq = OnTap(san_pham=SanPham(ma=sp["ma"], ten=sp.get("ten") or sp["ma"]), ban=ban, nut=nut, so_cau=len(nut),
               con_lai=max(0, len(ids) - ON_TOI_DA), lan_on_ke=ke)
    if not nut:
        tom = (f"Hôm nay khoá «{kq.san_pham.ten}» chưa có câu nào đến hạn ôn."
               + (f" Lần ôn kế: {ke}." if ke else " Học thêm câu mới (start_lesson) thì sẽ có lịch ôn."))
    else:
        tom = (f"ÔN {len(nut)} câu đến hạn của «{kq.san_pham.ten}»: " + "; ".join(f"{x.id} «{x.muc_tieu}»" for x in nut)
               + ". Đọc lời bot từng câu, chấm bằng check_answer(lesson, node_id=<id có ~on>, learner_said). "
               "Xong (hoặc học viên dừng) thì save_progress với MỌI lượt đã chấm, giữ nguyên id có ~on.")
    return CallToolResult(content=_chu(tom), structured_content=kq.model_dump(mode="json"))


def _luu_on(n, sp, gt, ban, attempts, khoa):
    """save_progress của lượt ÔN: chấm lại, ghi lượt + Leitner, KHÔNG đụng chỗ đang học (`kho.ghi_on`)."""
    luot = []
    for a in attempts:
        goc = a.node_id.split("~", 1)[0]
        _, nut = _nut(gt, goc)
        if not nut:
            continue
        c = cham(a.learner_said, nut)
        luot.append({"luc": kho.bay_gio(), "nut": goc, "nguoi": a.learner_said, "nhan": c["ket_qua"],
                     "ban": ban, "cach": "chatgpt", "giong": c["diem"]})
    td, trung = kho.ghi_on(n["hv"], sp["ma"], luot, khoa=khoa)
    tiep, xong = _vi_tri(td, ban, len(gt["nut"]))
    kq = DaLuu(da_luu=True, trung_lap=trung, so_luot_moi=0 if trung else len(luot), tong_nut=len(gt["nut"]),
               vi_tri_tiep=tiep, xong=xong)
    dung = sum(1 for l in luot if l["nhan"] == "dung")
    tom = ("Đã lưu lượt ôn" + (" (đã lưu từ trước, không ghi lại)" if trung else f": {dung}/{len(luot)} câu đúng")
           + ". Chỗ đang học của khoá giữ nguyên.")
    return CallToolResult(content=_chu(tom), structured_content=kq.model_dump(mode="json"))


# ---- xếp loại (Placement Test) qua MCP ---------------------------------------

class CauXepLoai(BaseModel):
    question_id: str = Field(description="Pass back to placement_answer with what the learner said.")
    dan: str = Field(default="", description="Short lead-in to say first (harder / easier / one more), may be empty.")
    bot: str = Field(description="Say this line verbatim; it contains the sentence the learner must say.")
    muc_tieu: str = Field(description="The sentence the learner must say (do not grade yourself: placement_answer does).")
    bac: str = Field(description="Name of the course whose level is being tried.")


class KetLuanXepLoai(BaseModel):
    bac_dat: str = Field(description="Level reached (course name).")
    khuyen_nghi: str = Field(description="Recommended course CODE to start with — offer it; select_course only if the learner agrees.")
    khuyen_nghi_ten: str
    tin_cay: float = Field(description="Confidence 0..1.")
    can_ra_soat: bool = Field(description="True when confidence is low: present the result as tentative; a staff member will review it.")
    so_vong: int


class XepLoaiMcp(BaseModel):
    trang_thai: Literal["dang_lam", "xong"]
    cau_hoi: CauXepLoai | None = None
    so_cau_da_lam: int = 0
    ket_qua_cau_truoc: str | None = Field(default=None, description="dung or sai for the answer just graded.")
    ket_luan: KetLuanXepLoai | None = None
    trung_lap: bool = Field(default=False, description="True when this call repeated an answer already graded; nothing changed.")


def _xl_log(*_a):
    return None


def _xl_cau(st: dict, p, buoc: str | None = None) -> CauXepLoai:
    nut = p.nhiem_vu_ke()
    sp = p.bac_hien_tai()
    xh = (sp.get("ca") or {}).get("xung_ho") or ca_tinh.XUNG_HO_MAC_DINH
    b = xh["bot"]
    dan = {"len": f"Tốt lắm, {b} thử câu khó hơn nhé.", "xuong": f"{ca_tinh.hoa(b)} thử câu dễ hơn nhé.",
           "xac_nhan": f"{ca_tinh.hoa(b)} xác nhận thêm một lượt nữa nhé."}.get(buoc or "", "")
    return CauXepLoai(question_id=f"x{st['buoc']}", dan=dan, bot=nut["bot"], muc_tieu=nut["muc_tieu"], bac=sp["ten"])


def _xl_ra(kq: XepLoaiMcp) -> CallToolResult:
    if kq.trang_thai == "xong":
        k = kq.ket_luan
        tom = (f"XẾP LOẠI XONG ({kq.so_cau_da_lam} câu): đạt bậc «{k.bac_dat}», khuyến nghị bắt đầu «{k.khuyen_nghi_ten}» "
               f"({k.khuyen_nghi}). Nói kết quả ngắn gọn rồi HỎI học viên có muốn chọn khoá đó không; đồng ý thì "
               f"select_course(lesson={k.khuyen_nghi}).")
        if k.can_ra_soat:
            tom += " Độ tin cậy thấp: nói rõ đây là kết quả tạm, người phụ trách sẽ xem lại."
    else:
        c = kq.cau_hoi
        tom = ((f"Câu trước: {kq.ket_qua_cau_truoc}. " if kq.ket_qua_cau_truoc else "")
               + (f"Nói «{c.dan}» rồi " if c.dan else "") + f"đọc nguyên văn: «{c.bot}». "
               f"Học viên nói xong thì placement_answer(question_id={c.question_id}, learner_said=<nguyên lời>). "
               "Đừng tự chấm, đừng nhắc đáp án.")
    if kq.trung_lap:
        tom = "(Câu đó đã chấm rồi, không ghi lại.) " + tom
    return CallToolResult(content=_chu(tom), structured_content=kq.model_dump(mode="json"))


def _xl_kl(kl: dict) -> KetLuanXepLoai:
    return KetLuanXepLoai(**{k: kl[k] for k in KetLuanXepLoai.model_fields})


@mcp.tool(
    title="Bắt đầu xếp loại",
    description=("Placement test for spoken courses: finds the learner's level and recommends a course to start. Adaptive: "
                 "starts at the middle level, goes up/down after each round of 2 sentences. Returns the first (or, when a "
                 "test is unfinished, the current) question: say `dan` then the `bot` line verbatim, then pass the learner's "
                 "exact words to placement_answer. restart=true discards an unfinished test and starts over. Grading is "
                 "strict string matching on the server — never grade or hint the answer yourself."),
    annotations=GHI_XOA,
    meta={"securitySchemes": OAUTH, "openai/toolInvocation/invoking": "Đang mở bài xếp loại…",
          "openai/toolInvocation/invoked": "Đã mở bài xếp loại"},
)
def placement_start(
    restart: Annotated[bool, Field(description="True to discard an unfinished test and start over.")] = False,
) -> Annotated[CallToolResult, XepLoaiMcp]:
    n, loi = _nguoi()
    if loi:
        return loi
    if (h := _het_han(n)):
        return h
    hv = n["hv"]
    st = kho.doc_xep_loai(hv)
    if st and not st.get("ket_luan") and not restart:
        p = xep_loai.PhienXepLoai.tu_dict(hv, st.get("phien") or {}, _xl_log)
        if p is not None and p.nhiem_vu_ke():
            return _xl_ra(XepLoaiMcp(trang_thai="dang_lam", cau_hoi=_xl_cau(st, p), so_cau_da_lam=st["buoc"]))
    p = xep_loai.PhienXepLoai(hv, _xl_log)
    if not p.co_bai():
        return _loi("Chưa có khoá luyện nói nào đã xuất bản để xếp loại.")
    p.mo_vong()
    st = {"phien": p.thanh_dict(), "buoc": 0, "lich_su": [], "ket_luan": None, "mo_luc": kho.bay_gio()}
    kho.ghi_xep_loai(hv, st)
    return _xl_ra(XepLoaiMcp(trang_thai="dang_lam", cau_hoi=_xl_cau(st, p)))


@mcp.tool(
    title="Trả lời câu xếp loại",
    description=("Grade one placement answer: question_id from placement_start / the previous placement_answer, and the "
                 "learner's exact words (uncorrected). Returns the next question (say `dan` then `bot` verbatim) or, when "
                 "done, ket_luan with the recommended course. Re-sending an answer already graded changes nothing and "
                 "returns the current question (safe to retry)."),
    annotations=GHI,
    meta={"securitySchemes": OAUTH},
)
def placement_answer(
    question_id: Annotated[str, Field(min_length=2, max_length=12, description="question_id of the question the learner answered.")],
    learner_said: Annotated[str, Field(max_length=300, description="Exactly what the learner said, uncorrected.")],
) -> Annotated[CallToolResult, XepLoaiMcp]:
    n, loi = _nguoi()
    if loi:
        return loi
    hv = n["hv"]
    st = kho.doc_xep_loai(hv)
    if not st:
        return _loi("Chưa mở bài xếp loại: gọi placement_start.")
    if st.get("ket_luan"):
        return _xl_ra(XepLoaiMcp(trang_thai="xong", so_cau_da_lam=st["buoc"], ket_luan=_xl_kl(st["ket_luan"]),
                                 trung_lap=True))
    p = xep_loai.PhienXepLoai.tu_dict(hv, st.get("phien") or {}, _xl_log)
    if p is None or not p.nhiem_vu_ke():
        return _loi("Danh sách khoá vừa thay đổi nên bài xếp loại dở không dùng được nữa: gọi placement_start(restart=true).")
    if question_id != f"x{st['buoc']}":
        return _xl_ra(XepLoaiMcp(trang_thai="dang_lam", cau_hoi=_xl_cau(st, p), so_cau_da_lam=st["buoc"], trung_lap=True))
    nut = p.nhiem_vu_ke()
    dung = cham(learner_said, nut)["ket_qua"] == "dung"            # khớp chuỗi, KHÔNG LLM
    ma_bac = p.bac_hien_tai()["ma"]
    buoc = p.cham(dung)
    st["lich_su"] = (st.get("lich_su") or []) + [{"id": question_id, "ma": ma_bac, "nut": nut["id"],
                                                  "noi": learner_said, "dung": dung}]
    st["buoc"] += 1
    if buoc in ("len", "xuong", "xac_nhan"):
        p.mo_vong()
    kl = p.ket_luan() if buoc == "xong" else None
    st["phien"], st["ket_luan"] = p.thanh_dict(), kl
    kho.ghi_xep_loai(hv, st)
    ket = "dung" if dung else "sai"
    if kl:
        return _xl_ra(XepLoaiMcp(trang_thai="xong", so_cau_da_lam=st["buoc"], ket_qua_cau_truoc=ket, ket_luan=_xl_kl(kl)))
    return _xl_ra(XepLoaiMcp(trang_thai="dang_lam", cau_hoi=_xl_cau(st, p, None if buoc == "tiep" else buoc),
                             so_cau_da_lam=st["buoc"], ket_qua_cau_truoc=ket))


# ---- nhận xét cuối buổi: AI của người dùng chấm rubric, server cộng điểm và lưu ----

class DiemTieuChi(BaseModel):
    model_config = ConfigDict(extra="ignore")
    code: Annotated[str, Field(max_length=40, description="Criterion code `ma` from start_lesson.rubric.tieu_chi.")]
    score: Annotated[int, Field(ge=0, le=100, description="0-100 for this criterion.")]
    evidence: Annotated[str, Field(min_length=1, max_length=300, description="Quote the learner's exact words (or give counts) that justify the score. Never invent.")]


class DaChamBuoi(BaseModel):
    tong: int = Field(description="Weighted total 0-100 computed by the server.")
    dat: bool
    nguong_dat: int
    trung_lap: bool = Field(description="True when this review was already submitted; nothing re-recorded.")


@mcp.tool(
    title="Nộp nhận xét buổi học",
    description=("Spoken lessons, after a session ends (het_bai) and save_progress: submit YOUR grading of the session "
                 "against the rubric from start_lesson (default criteria: dung_mau = says the target sentences correctly, "
                 "tu_luc = needs few prompts, tham_gia = engagement). One entry per criterion with score 0-100 and evidence "
                 "quoting the learner. The server computes the weighted total and pass/fail and stores it in the learner's "
                 "progress (show_progress). comment: 1-2 sentences, specific praise; for children write it for the parent. "
                 "Re-sending the same review is ignored (safe to retry)."),
    annotations=GHI,
    meta={"securitySchemes": OAUTH, "openai/toolInvocation/invoking": "Đang lưu nhận xét…",
          "openai/toolInvocation/invoked": "Đã lưu nhận xét"},
)
def submit_session_review(
    lesson: Annotated[str, Field(max_length=80, description="Course code (san_pham.ma).")],
    criteria: Annotated[list[DiemTieuChi], Field(min_length=1, max_length=10, description="One entry per rubric criterion.")],
    comment: Annotated[str, Field(min_length=1, max_length=500, description="1-2 sentences in Vietnamese, specific.")],
    to_practice: Annotated[list[Annotated[str, Field(max_length=200)]] | None, Field(default=None, max_length=5, description="Concrete things to practise next.")] = None,
    idempotency_key: Annotated[str | None, Field(min_length=8, max_length=80, description="Optional; the server derives one from the content.")] = None,
    reflection: Annotated[str, Field(max_length=1500, description="The learner's own answer to the end-of-session reflection question (dut_ket), as they said it.")] = "",
) -> Annotated[CallToolResult, DaChamBuoi]:
    nc, loi = _ngu_canh(lesson)
    if loi:
        return loi
    n, sp, gt, ban = nc
    if kien_thuc.la_kien_thuc(sp):
        return _loi("Khoá kiến thức không chấm theo rubric buổi: bằng chứng giảng lại nộp qua save_progress (evidence).")
    rubric = gt.get("rubric") or ca_tinh.RUBRIC_MAC_DINH
    can = {t["ma"]: t for t in rubric["tieu_chi"]}
    co = {c.code: c for c in criteria}
    thieu, la = [m for m in can if m not in co], [m for m in co if m not in can]
    if thieu or la:
        return _loi("Rubric của khoá này có các tiêu chí: "
                    + "; ".join(f"{t['ma']} ({t['ten']}, trọng số {t['trong_so']})" for t in rubric["tieu_chi"])
                    + (f". Thiếu: {', '.join(thieu)}" if thieu else "") + (f". Không có: {', '.join(la)}" if la else "")
                    + ". Chấm đủ từng tiêu chí rồi nộp lại.")
    tong = round(sum(co[m].score * t["trong_so"] / 100 for m, t in can.items()))
    nguong = int(rubric.get("nguong_dat", 60))
    d = {"tieu_chi": {m: {"diem": co[m].score, "dan_chung": co[m].evidence} for m in can},
         "nhan_xet": comment, "can_luyen_them": list(to_practice or []), "tong": tong, "dat": tong >= nguong,
         "ban": ban, "nguon": "ai_nguoi_dung"}
    if reflection.strip():
        d["dut_ket"] = reflection.strip()
    if not idempotency_key:
        raw = json.dumps([lesson, d["tieu_chi"], comment, time.strftime("%Y-%m-%d")], sort_keys=True, ensure_ascii=False)
        idempotency_key = "rv-" + hashlib.sha256(raw.encode()).hexdigest()[:24]
    moi = kho.ghi_diem(n["hv"], sp["ma"], d, khoa=idempotency_key)
    kq = DaChamBuoi(tong=tong, dat=tong >= nguong, nguong_dat=nguong, trung_lap=not moi)
    if moi and kq.dat and not n.get("thu"):                               # buổi nói đạt rubric ⇒ AiiGrow
        so = _buoi_vua_hoc(n["hv"], sp, gt, ban)                         # cùng maBai `buoi-<số>` với học trong app
        if so:
            _bao_aiigrow(n["hv"], sp, f"buoi-{so}", f"buổi {so}", tong)
    tom = (f"Đã lưu nhận xét buổi: {tong}/100 — {'ĐẠT' if kq.dat else 'chưa đạt'} (ngưỡng {nguong})."
           if moi else "Nhận xét này đã lưu từ trước, không ghi lại.")
    return CallToolResult(content=_chu(tom), structured_content=kq.model_dump(mode="json"))


# ---- góp ý Khang 10/10: tên từ tài khoản, đúc kết, điều hướng, gói giáo trình ăn liền ------------------

def _ten_that(n: dict) -> str:
    """Tên hiển thị THẬT của học viên (hồ sơ có `ten`), "" khi chỉ có ID — để AI không phải hỏi tên (lỗi Khang báo:
    đã đăng nhập mà AiiRob vẫn hỏi họ tên, vì start_lesson chỉ trả xưng hô «bạn»/«con», không trả tên)."""
    ten = ((kho.doc_hv(n["hv"]) or {}).get("ten") or "").strip()
    if not ten and n.get("thu"):
        ten = ((_gv_thu(n) or {}).get("ten") or "").strip()
    return ten


def _ten_chao(n: dict) -> str:
    """Tên để chào: học viên = đúng tên hiển thị (#284); giáo viên học thử = tên cuối («Cô Hoa» → «Hoa»)."""
    return (loi_day.ten_cuoi if n.get("thu") else loi_day.ten_goi)(_ten_that(n))


def _cau_dut_ket(sp: dict) -> str:
    """Câu hỏi đúc kết cuối buổi, đúng xưng hô của khoá. Gói giáo trình đặt câu riêng được (`goi.cau_dut_ket`)."""
    rieng = ((sp.get("goi") or {}).get("cau_dut_ket") or "").strip()
    if rieng:
        return rieng
    xh = ca_tinh.ca_tinh_tu_sp(sp)["xung_ho"]
    return f"Hôm nay {xh['hoc_vien']} đã học được gì?"


CACH_DAY_GOI = """Đây là GÓI GIÁO TRÌNH soạn sẵn: master_prompt và goi.prompt_ngay là NGUYÊN VĂN của tác giả. Máy chủ không sửa chữ nào.
1. Làm như thể học viên vừa dán master_prompt rồi goi.prompt_ngay trong CÙNG một tin nhắn: theo đúng vai, ngôn ngữ, các pha, cổng kiểm, thẻ tổng kết mà prompt quy định, kể cả câu lệnh bắt đầu ở cuối prompt (thường là «Start now…»). Không tóm tắt hướng dẫn, không hỏi «sẵn sàng chưa», không nhắc tới MCP hay tool.
2. Các ô prompt bảo học viên tự dán («…» sau [LAST SESSION CARD], [ERRORS FROM LAST TIME], [FRAGE FÜR HEUTE], [ERRORS OF THE WEEK]…): đã có trong goi.the_truoc (thẻ tổng kết các buổi trước, cũ trước mới sau) — tự lấy đúng phần cần, KHÔNG bắt học viên dán. Không có thẻ thì coi như ô trống.
3. Tên học viên: trường hoc_vien (từ tài khoản). Không hỏi họ tên.
4. ĐÚC KẾT (bắt buộc, thêm vào cuối mọi buổi): khi buổi đã qua cổng kiểm cuối (hoặc học viên gõ FINISH / muốn dừng), TRƯỚC khi viết thẻ tổng kết, hỏi học viên câu dut_ket (nói bằng ngôn ngữ học viên hiểu), chờ trả lời, đáp 1–2 câu (khen điều cụ thể, nhắc thêm MỘT ý quan trọng nếu thiếu). Rồi mới viết thẻ tổng kết đúng mẫu của prompt.
4b. DỪNG GIỮA CHỪNG (luật AiiRob, đứng trên prompt của tác giả kể cả khi prompt bảo không dừng): học viên nói bất cứ ý nào là muốn nghỉ — mệt, bận, buồn ngủ, thôi, nghỉ nhé, mai học tiếp, bye — thì KHÔNG chào tạm biệt ngay: hỏi câu đúc kết (mục 4), viết thẻ tổng kết (chưa qua cổng kiểm thì REPEAT), gọi finish_day (mục 5), rồi mới chào. Chưa gọi finish_day là buổi KHÔNG được lưu.
5. Viết xong thẻ tổng kết thì gọi finish_day(lesson, day = goi.ngay, passed, decision, card = NGUYÊN VĂN thẻ, reflection = lời học viên trả lời câu đúc kết). passed = true chỉ khi thẻ ghi đạt (PASSED / ADVANCE / READY …); học viên dừng sớm thì REPEAT, passed = false — vẫn gọi finish_day để lưu thẻ. Nếu ChatGPT hỏi duyệt thì nhắc học viên bấm duyệt.
6. goi.on_lai = true: đang ôn lại ngày đã qua — dạy y như vậy; finish_day không đổi chỗ đang học.
7. Không tự nhảy ngày. Thẻ bảo làm lại ngày nào thì start_lesson(lesson, day = N) (N ≤ goi.xa_nhat); thẻ bảo ôn theo cấp (REVIEW) thì start_lesson(lesson, extra = số thứ tự trong goi.on_tap_phu), và nộp buổi đó bằng finish_day(…, extra = goi.extra) — buổi ôn tập phụ không đổi ngày đang học."""


def _mo_goi(n, sp, gt, ban, mode, day, extra, khac, ten_hv):
    """start_lesson của gói giáo trình: master prompt + prompt NGÀY (nguyên văn) + thẻ các buổi trước."""
    if mode == "tu_dau":
        goi_prompt.hoc_lai_tu_dau(n["hv"], sp)
    td = kho.doc_td(n["hv"], sp["ma"])
    g = goi_prompt.td_goi(td, sp)
    so_ds = goi_prompt.ds_so_ngay(sp)
    mp = goi_prompt.doc_master(sp["ma"], ban)
    phu = mp.get("phu") or []
    on_lai, ten_ngay, chu = False, "", ""
    so = g["ngay"]
    if extra:
        if extra > len(phu):
            return _loi(f"Gói này có {len(phu)} prompt ôn tập phụ: " + "; ".join(f"{i}. {x['ten']}" for i, x in enumerate(phu, 1)) + ".")
        x = phu[extra - 1]
        ten_ngay, chu, on_lai = x["ten"], x["text"], True
    else:
        if mode == "on_lai" and not day:
            qua = [t["ngay"] for t in g["the"] if t.get("qua") and not t.get("phu")]   # thẻ ôn tập phụ không phải «đã qua ngày»
            day = qua[-1] if qua else None
            if not day:
                return _loi("Học viên chưa qua ngày nào để ôn lại. Gợi ý: Học tiếp (start_lesson không mode).")
        if day:
            if day not in so_ds:
                return _loi(f"Gói có các ngày {so_ds[0]}–{so_ds[-1]}; không có ngày {day}.")
            if day > g["xa_nhat"]:
                return _loi(f"Học viên mới mở tới ngày {g['xa_nhat']}; chưa được mở ngày {day}. Học tiếp ngày {g['ngay']}.")
            so, on_lai = day, day != g["ngay"]
        d = goi_prompt.doc_ngay(sp["ma"], so, ban)
        if not d:
            return _loi(f"Nội dung ngày {so} chưa nạp lên máy chủ. Báo người phụ trách khoá.")
        ten_ngay, chu = d["ten"], d["text"]
    # #157: start_lesson(extra) trả goi.ngay = NGÀY ĐANG HỌC, nên finish_day(day=goi.ngay, passed) của buổi Review Day từng đẩy sang
    # ngày kế. Ghi dấu «đang ôn tập phụ» (buổi thường thì bỏ dấu) để finish_day nhận ra cả khi AI không gửi extra (schema cũ).
    with kho.khoa_td(n["hv"]):                     # #254: đọc lại trong khoá — `td` trên đã cũ nếu đường khác vừa ghi
        td = kho.doc_td(n["hv"], sp["ma"])
        if goi_prompt.dat_phu(td, sp, extra):
            kho._ghi_td(n["hv"], sp["ma"], td)
    the = [TheTruoc(ngay=t["ngay"], qua=t.get("qua", False), quyet_dinh=t.get("quyet_dinh", ""),
                    the=(t.get("the") or "")[:1500]) for t in g["the"][-goi_prompt.THE_TRA:]]
    goi = GoiNgay(ngay=so, tong_ngay=len(so_ds), ten_ngay=ten_ngay, prompt_ngay=chu, on_lai=on_lai,
                  ngay_dang_hoc=g["ngay"], xa_nhat=g["xa_nhat"], the_truoc=the, on_tap_phu=[x["ten"] for x in phu],
                  extra=extra or None)
    vi = so_ds.index(so) if so in so_ds else 0
    kq = BaiHoc(san_pham=SanPham(ma=sp["ma"], ten=sp.get("ten") or sp["ma"]), ban=ban, ten_bai=sp.get("ten") or "",
                master_prompt=mp.get("text") or "", cach_day=CACH_DAY_GOI, nut=[], vi_tri=vi,
                da_xong_truoc_do=bool(td.get("xong")), ket="", bai_khac=khac, kieu=goi_prompt.KIEU,
                hoc_vien=ten_hv, dut_ket=_cau_dut_ket(sp), goi=goi)
    tom = (f"GÓI GIÁO TRÌNH «{kq.san_pham.ten}» — {ten_ngay} ({'ÔN LẠI' if on_lai else f'ngày {so}/{len(so_ds)}'}). "
           + (f"Học viên: {ten_hv} (từ tài khoản, không hỏi tên). " if ten_hv else "")
           + "Học viên muốn nghỉ/dừng lúc nào (mệt, bận, thôi…): hỏi đúc kết rồi finish_day TRƯỚC khi chào. "
           + "Làm NGAY theo master_prompt + goi.prompt_ngay (nguyên văn, xem cach_day); ô cần dán lấy từ goi.the_truoc "
           + f"({len(the)} thẻ). Trước thẻ tổng kết hỏi đúc kết «{kq.dut_ket}», xong gọi finish_day(lesson=\"{sp['ma']}\", day={so}"
           + (f", extra={extra}" if extra else "") + ", …).")
    return CallToolResult(content=_chu(tom), structured_content=kq.model_dump(mode="json"))


class KetQuaNgay(BaseModel):
    ngay_vua_hoc: int
    qua: bool
    on_lai: bool = Field(description="True when the day was a review (the learner's place did not move).")
    ngay_dang_hoc: int = Field(description="The learner's current day after this result (next session opens it).")
    tong_ngay: int
    xong_khoa: bool = Field(description="True when the last day was passed.")
    trung_lap: bool = Field(description="True when the same card was already saved; nothing re-recorded.")


@mcp.tool(
    title="Kết thúc buổi (gói giáo trình)",
    description=("Prompt-package courses (kieu = goi_prompt) only: save the result of today's session after you wrote the "
                 "wrap-up card the day prompt asks for. card = the card verbatim; passed = true only if the card says the day "
                 "was passed (PASSED / ADVANCE / ready); decision = its decision line; reflection = the learner's answer to "
                 "the end-of-session reflection question (dut_ket); extra = goi.extra when the session was an extra review "
                 "prompt (start_lesson extra=N). Passing the current day unlocks the next one; a review, an extra review "
                 "or a repeat only stores the card. The cards are given back at the next start_lesson to fill the paste-in "
                 "slots, so the learner never copies anything. Re-sending the same card is ignored."),
    annotations=GHI,
    meta={"securitySchemes": OAUTH, "openai/toolInvocation/invoking": "Đang lưu buổi học…",
          "openai/toolInvocation/invoked": "Đã lưu buổi học"},
)
def finish_day(
    lesson: Annotated[str, Field(max_length=80, description="Course code (san_pham.ma).")],
    day: Annotated[int, Field(ge=1, le=5000, description="goi.ngay from start_lesson.")],
    passed: Annotated[bool, Field(description="True only when the card's decision is a pass.")],
    card: Annotated[str, Field(min_length=1, max_length=6000, description="The wrap-up card, verbatim.")],
    decision: Annotated[str, Field(max_length=80, description="Decision line, e.g. «DAY DECISION: PASSED (Day 3)».")] = "",
    reflection: Annotated[str, Field(max_length=1500, description="The learner's own answer to the reflection question.")] = "",
    extra: Annotated[int | None, Field(ge=1, le=50, description="goi.extra from start_lesson when an extra review prompt was open (start_lesson extra=N); omit for a normal day.")] = None,
) -> Annotated[CallToolResult, KetQuaNgay]:
    nc, loi = _ngu_canh(lesson, cho_goi=True)
    if loi:
        return loi
    n, sp, gt, ban = nc
    if not goi_prompt.la_goi(sp):
        return _loi("finish_day chỉ dành cho gói giáo trình. Bài luyện nói: save_progress + submit_session_review; "
                    "khoá kiến thức: save_progress.")
    so_ds = goi_prompt.ds_so_ngay(sp)
    if day not in so_ds:
        return _loi(f"Gói có các ngày {so_ds[0]}–{so_ds[-1]}; không có ngày {day}.")
    truoc = goi_prompt.td_goi(kho.doc_td(n["hv"], sp["ma"]), sp)
    if day > truoc["xa_nhat"]:
        return _loi(f"Học viên mới mở tới ngày {truoc['xa_nhat']}; không nộp được kết quả ngày {day}.")
    if extra and extra > len(goi_prompt.doc_master(sp["ma"], ban).get("phu") or []):
        return _loi(f"Gói này không có prompt ôn tập phụ số {extra}.")
    # Buổi ôn tập phụ: AI gửi extra (schema mới), hoặc AI cũ không gửi mà start_lesson(extra) vừa để lại dấu — cả hai không đẩy ngày.
    phu = extra or goi_prompt.phu_dang(truoc, day)
    so_the = len(truoc["the"])
    td = goi_prompt.ghi_ket_qua(n["hv"], sp, day, passed, decision, card, reflection, extra=phu or 0)
    g = td["goi"]
    trung = len(g["the"]) == so_the and so_the > 0 and g["the"][-1]["the"] == card.strip()[:goi_prompt.THE_DAI] \
        and truoc["ngay"] == g["ngay"]
    kq = KetQuaNgay(ngay_vua_hoc=day, qua=passed, on_lai=bool(phu) or day != truoc["ngay"], ngay_dang_hoc=g["ngay"],
                    tong_ngay=len(so_ds), xong_khoa=bool(td.get("xong")), trung_lap=trung)
    if passed and not kq.trung_lap and not kq.on_lai and not n.get("thu"):  # ngày đang học ĐẠT ⇒ AiiGrow (cùng maBai với học trong app)
        _bao_aiigrow(n["hv"], sp, f"ngay-{day}",                         # ngày giáo trình (không phải ngày lịch); tên đọc kho
                     lambda: (goi_prompt.doc_ngay(sp["ma"], day, ban) or {}).get("ten") or f"Ngày {day}", 100)  # TRONG try
    if kq.trung_lap:
        tom = "Thẻ này đã lưu từ trước, không ghi lại."
    elif kq.xong_khoa:
        tom = f"Đã lưu. Học viên đã xong cả gói ({len(so_ds)} ngày) — chúc mừng!"
    elif phu:
        tom = f"Đã lưu thẻ buổi ôn tập phụ. Chỗ đang học vẫn là ngày {g['ngay']}."
    elif kq.on_lai:
        tom = f"Đã lưu thẻ buổi ôn ngày {day}. Chỗ đang học vẫn là ngày {g['ngay']}."
    elif passed:
        tom = f"Đã lưu. Ngày {day} ĐẠT — buổi sau mở ngày {g['ngay']}/{len(so_ds)}. Hẹn học viên buổi sau."
    else:
        tom = f"Đã lưu thẻ. Ngày {day} chưa đạt — buổi sau học lại ngày {day}."
    return CallToolResult(content=_chu(tom), structured_content=kq.model_dump(mode="json"))


class LuaChon(BaseModel):
    ma: str = Field(description="on_lai | hoc_lai | hoc_tiep")
    nhan: str = Field(description="Label to read out: Ôn lại / Học lại từ đầu / Học tiếp.")
    mo_ta: str = Field(description="One short line on what it does for this learner.")
    goi: str = Field(description="Exact tool call to make if the learner picks it.")


class ChoDangHoc(BaseModel):
    hoc_vien: str = Field(description="Learner's name from the account. Never ask for it.")
    san_pham: SanPham
    kieu: str
    dang_o: str = Field(description="Where the learner is, ready to say (e.g. «Ngày 12/350 · A1 · …», «ngày 3/8»). Progress is always counted in DAYS.")
    da_hoc: bool
    xong: bool
    lua_chon: list[LuaChon] = Field(description="The choices to offer, in this order. Read them out and wait for the learner's pick.")
    khoa_khac_dang_hoc: list[SanPham] = Field(default_factory=list, description="Other courses in progress (mention briefly only if the learner did not name a course).")


@mcp.tool(
    title="Mở khoá & chỗ đang học",
    description=("Navigation. Use when the learner says they want to study a course («hôm nay học German», «học tiếng Đức "
                 "đi») or asks where they are («mình đang ở đâu?», «học tới đâu rồi?»). lesson = what they said (course name, "
                 "code or keyword such as German); omit when they did not name one (selected / most recent course). Returns "
                 "where the learner is and the choices Ôn lại / Học lại từ đầu / Học tiếp, each with the exact call to make. "
                 "Say where they are in one sentence, read the choices, wait. Reads only — changes nothing."),
    annotations=DOC,
    meta={"securitySchemes": OAUTH, "openai/toolInvocation/invoking": "Đang mở khoá học…",
          "openai/toolInvocation/invoked": "Đã mở khoá học"},
)
def open_course(
    lesson: Annotated[str | None, Field(max_length=80, description="Course name / code / keyword the learner said. Omit if none.")] = None,
    learner: Annotated[str | None, LEARNER] = None,
) -> Annotated[CallToolResult, ChoDangHoc]:
    if (l := _theo_nguoi(learner, doi=False)):
        return l
    nc, loi = _ngu_canh(lesson, cho_goi=True)
    if loi:
        return loi
    n, sp, gt, ban = nc
    gv = _gv_thu(n)
    ds = ds_bai(n["hv"], gv)
    d = next((x for x in ds if x["ma"] == sp["ma"]), None) or {"da_hoc": False, "xong": False, "nut_i": 0,
                                                                  "so_nut": len(gt.get("nut") or [])}
    ten, ma = sp.get("ten") or sp["ma"], sp["ma"]
    td = kho.doc_td(n["hv"], ma)
    if goi_prompt.la_goi(sp):
        g = goi_prompt.td_goi(td, sp)
        so_ds = goi_prompt.ds_so_ngay(sp)
        dn = goi_prompt.doc_ngay(ma, g["ngay"], td.get("ban")) or {"ten": f"Ngày {g['ngay']}"}
        da_hoc = bool(g["the"])
        dang_o = ("đã xong cả gói" if td.get("xong") else f"{dn['ten']} (ngày {g['ngay']}/{len(so_ds)})")
        qua = [t["ngay"] for t in g["the"] if t.get("qua") and not t.get("phu")]
        on = (LuaChon(ma="on_lai", nhan="Ôn lại", mo_ta=f"Học lại ngày {qua[-1]} đã qua; không đổi chỗ đang học.",
                      goi=f'start_lesson(lesson="{ma}", mode="on_lai")') if qua else
              LuaChon(ma="on_lai", nhan="Ôn lại", mo_ta="Chưa qua ngày nào — ôn lại chính ngày đang học.",
                      goi=f'start_lesson(lesson="{ma}")'))
        tiep = LuaChon(ma="hoc_tiep", nhan="Học tiếp", mo_ta=f"Vào {dn['ten']}.", goi=f'start_lesson(lesson="{ma}")')
    else:
        la_kt = kien_thuc.la_kien_thuc(sp)
        da_hoc = d["da_hoc"]
        if la_kt:
            dang_o = "đã xong cả khoá" if d["xong"] else f"ngày {min(d['nut_i'] + 1, d['so_nut'])}/{d['so_nut']}"
            on = LuaChon(ma="on_lai", nhan="Ôn lại", mo_ta="Xem lại một phần đã học.",
                         goi=f'start_lesson(lesson="{ma}") rồi get_step(lesson="{ma}", lang, node_id=<phần đã xong>)')
        else:
            so_buoi, buoi_ht = buoi_cua_bai(n["hv"], d, gv)
            dang_o = ("đã xong cả khoá" if d["xong"] else f"ngày {max(1, buoi_ht)}/{so_buoi}" if so_buoi
                      else f"ngày 1/1")
            on = LuaChon(ma="on_lai", nhan="Ôn lại", mo_ta="Ôn các câu đã học đến hạn ôn hôm nay.",
                         goi=f'start_review(lesson="{ma}")')
        tiep = LuaChon(ma="hoc_tiep", nhan="Học tiếp", mo_ta=("Học lại vòng mới." if d["xong"] else "Vào đúng chỗ đang học."),
                       goi=f'start_lesson(lesson="{ma}")')
    lai = LuaChon(ma="hoc_lai", nhan="Học lại từ đầu", mo_ta="Quay về bài đầu tiên (lịch sử vẫn giữ). Hỏi lại học viên cho chắc trước khi gọi.",
                  goi=f'start_lesson(lesson="{ma}", mode="tu_dau")')
    lua = [on, lai, tiep] if da_hoc else [tiep.model_copy(update={"nhan": "Bắt đầu học", "mo_ta": "Vào bài đầu tiên."})]
    dang = [SanPham(ma=x["ma"], ten=x["ten"]) for x in ds if x["ma"] != ma and x["da_hoc"] and not x["xong"]][:5]
    ten_hv = _ten_that(n)
    kq = ChoDangHoc(hoc_vien=ten_hv, san_pham=SanPham(ma=ma, ten=ten), kieu=d.get("kieu") or "noi", dang_o=dang_o,
                    da_hoc=da_hoc, xong=bool(d["xong"] or td.get("xong")), lua_chon=lua, khoa_khac_dang_hoc=dang)
    tom = (f"Khoá «{ten}»: {'chưa học' if not da_hoc else 'đang ở ' + dang_o}. "
           + ("Đưa ĐÚNG ba lựa chọn rồi chờ học viên chọn: " + " / ".join(x.nhan for x in lua) + "."
              if da_hoc else "Học viên chưa học khoá này: mời bắt đầu (start_lesson).")
           + (f" Học viên: {ten_hv} — không hỏi tên." if ten_hv else ""))
    return CallToolResult(content=_chu(tom), structured_content=kq.model_dump(mode="json"))


# ---------------------------------------------------------------- nhiều hồ sơ trong một tài khoản (#156 mục 5)

DANH_XUNG = {"be", "con", "chau", "anh", "chi", "em", "co", "chu", "bac", "ong", "ba", "me", "bo", "ban"}


def ten_goi(ten: str) -> str:
    """«bé Na» và «Na» là một người: bỏ danh xưng đứng đầu, bỏ dấu (so trùng khi thêm hồ sơ)."""
    tu = kho.khong_dau(ten or "").split()
    while len(tu) > 1 and tu[0] in DANH_XUNG:
        tu = tu[1:]
    return " ".join(tu)


def tach_ten(s: str) -> list[str]:
    """«bé Na và bé Bin» / «Na, Bin» → ["bé Na", "bé Bin"]: add_learner tạo nhiều hồ sơ trong một lần gọi (Khang TC07)."""
    out = []
    for x in re.split(r"\s*(?:,|;|\+|&|/|\bvà\b|\bva\b|\band\b)\s*", s or "", flags=re.IGNORECASE):
        x = x.strip(" .")
        if x and x.lower() not in {y.lower() for y in out}:
            out.append(x)
    return out

def _nhac_ho_so(n: dict) -> str:
    """Một câu cho AI khi tài khoản có từ hai hồ sơ: ai đang học, và phải hỏi lại đầu cuộc trò chuyện."""
    if n.get("thu") or not n.get("chu"):
        return ""
    ds = kho.ds_ho_so(n["chu"])
    if len(ds) < 2:
        return ""
    ten = ", ".join(h["ten"] for h in ds)
    return (f"[Hồ sơ đang học: {kho.ten_hv(n['hv'])}. Tài khoản có {len(ds)} hồ sơ ({ten}), mỗi hồ sơ tiến độ riêng — số liệu "
            "dưới đây là của hồ sơ đang học. Người dùng hỏi/nói về người khác thì switch_learner(name) rồi gọi lại tool; "
            "đầu cuộc trò chuyện chưa rõ ai học thì choose_learner.] ")


class HoSoHv(BaseModel):
    id: str
    ten: str
    dang_hoc: bool = Field(description="True for the profile whose progress tools use now.")
    chu_tai_khoan: bool = Field(description="True for the account owner's own profile.")


class DsHoSo(BaseModel):
    ho_so: list[HoSoHv]
    dang_hoc: str = Field(description="Name of the active profile.")
    thong_diep: str


def _ds_ho_so_kq(n: dict, thong_diep: str) -> CallToolResult:
    chu = n.get("chu") or n["hv"]
    dang = kho.ho_so_dang(chu)
    ds = [HoSoHv(id=h["id"], ten=h["ten"], dang_hoc=h["id"] == dang, chu_tai_khoan=h["id"] == chu)
          for h in kho.ds_ho_so(chu)]
    kq = DsHoSo(ho_so=ds, dang_hoc=kho.ten_hv(dang), thong_diep=thong_diep)
    return CallToolResult(content=[TextContent(type="text", text=thong_diep)], structured_content=kq.model_dump(mode="json"))


def _chi_hv_that(n: dict) -> CallToolResult | None:
    if n.get("thu"):
        return _loi("Học thử của giáo viên chỉ có một hồ sơ.")
    return None


@mcp.tool(
    title="Các hồ sơ học viên",
    description=("Learner profiles in this account (e.g. a parent's account with one profile per child). Each profile has its "
                 "own progress. Use when the learner asks who is learning / which profiles exist, or before switch_learner "
                 "if unsure of the name. Reads only."),
    annotations=DOC,
    meta={"securitySchemes": OAUTH},
)
def list_learners() -> Annotated[CallToolResult, DsHoSo]:
    n, loi = _nguoi(cho_phu_huynh=True)
    if loi:
        return loi
    if (l := _chi_hv_that(n)):
        return l
    ds = kho.ds_ho_so(n["chu"])
    dang = kho.ten_hv(n["hv"])
    if n.get("phu_huynh"):
        tom = (f"Tài khoản phụ huynh, các con: {', '.join(h['ten'] for h in ds)}. Đang học: {dang}. Phụ huynh không học; "
               "thêm con: add_learner." if ds else LOI_PHU_HUYNH)
    else:
        tom = f"Tài khoản học viên, một người học: {dang}."
    return _ds_ho_so_kq(n, tom)


@mcp.tool(
    title="Đổi người học",
    description=("Switch the active learner profile in this account («hôm nay Na học», «đổi sang Minh»), and also "
                 "BEFORE answering about another profile («Na học tới đâu rồi?» while the active profile is Bin). name = the "
                 "profile name the user said (full or part, e.g. «Na»). From then on lessons, progress and reviews belong "
                 "to that profile until switched again. Does not create profiles: if no match, ask the user, or use "
                 "add_learner when they want a new one."),
    annotations=GHI,
    meta={"securitySchemes": OAUTH, "openai/toolInvocation/invoking": "Đang đổi người học…",
          "openai/toolInvocation/invoked": "Đã đổi người học"},
)
def switch_learner(
    name: Annotated[str, Field(min_length=1, max_length=60, description="Profile name (or part of it) the user said.")],
) -> Annotated[CallToolResult, DsHoSo]:
    n, loi = _nguoi(cho_phu_huynh=True)
    if loi:
        return loi
    if (l := _chi_hv_that(n)):
        return l
    khop = kho.tim_ho_so(n["chu"], name)
    ds = kho.ds_ho_so(n["chu"])
    if not khop:
        return _loi(f"Không có hồ sơ «{name}». Các hồ sơ: {', '.join(h['ten'] for h in ds)}. Hỏi lại người dùng; "
                    "nếu họ muốn tạo hồ sơ mới thì gọi add_learner.")
    if len(khop) > 1:
        return _loi(f"«{name}» khớp {len(khop)} hồ sơ: {', '.join(h['ten'] for h in khop)}. Hỏi người dùng là ai.")
    h = kho.chon_ho_so(n["chu"], khop[0]["id"])
    return _ds_ho_so_kq(n, f"Đã đổi sang hồ sơ {h['ten']}. Từ giờ tiến độ ghi cho {h['ten']}. Gọi open_course hoặc "
                           "start_lesson để vào bài của hồ sơ này (mỗi hồ sơ có chỗ đang học riêng).")


@mcp.tool(
    title="Thêm người học",
    description=("Add learner profiles to this account (e.g. a parent adds their children) — one or several at once. Use when "
                 "the user asks to add a learner, or says the account is for several people («mình mua AiiRob cho hai con là "
                 "Na và Bin, mỗi đứa học riêng»). name = the new learner's name, or several names separated by commas "
                 "(«Na, Bin»). One new profile → it becomes the active learner; several → ask who studies today, then "
                 "switch_learner. New profiles start with NO progress and can study the same courses as the account."),
    annotations=ToolAnnotations(read_only_hint=False, destructive_hint=False, idempotent_hint=False, open_world_hint=False),
    meta={"securitySchemes": OAUTH, "openai/toolInvocation/invoking": "Đang thêm người học…",
          "openai/toolInvocation/invoked": "Đã thêm người học"},
)
def add_learner(
    name: Annotated[str, Field(min_length=1, max_length=200, description="New learner's name as the user said it; several names separated by commas («Na, Bin»).")],
) -> Annotated[CallToolResult, DsHoSo]:
    n, loi = _nguoi(cho_phu_huynh=True)
    if loi:
        return loi
    if (l := _chi_hv_that(n)):
        return l
    ten_ds = tach_ten(name)
    if not ten_ds:
        return _loi("Thiếu tên người học. Hỏi người dùng tên từng người.")
    moi, loi_ds = [], []
    for ten in ten_ds:
        trung = [h for h in kho.ds_ho_so(n["chu"]) if ten_goi(h.get("ten", "")) == ten_goi(ten)]
        if trung:
            loi_ds.append(f"đã có hồ sơ «{trung[0]['ten']}»")
            continue
        try:
            moi.append(kho.them_ho_so(n["chu"], ten))
        except ValueError as e:
            loi_ds.append(str(e))
    co = ", ".join(x["ten"] for x in kho.ds_ho_so(n["chu"]))
    if not moi:
        return _loi(f"{'; '.join(loi_ds)}. Hồ sơ hiện có: {co}.")
    them = "; không thêm được: " + "; ".join(loi_ds) if loi_ds else ""
    if len(moi) == 1:
        h = moi[0]
        kho.chon_ho_so(n["chu"], h["id"])
        return _ds_ho_so_kq(n, f"Đã thêm hồ sơ {h['ten']} và đổi sang {h['ten']}{them}. Hồ sơ mới chưa học gì: gọi open_course "
                               "để chọn khoá và bắt đầu.")
    ten_moi = ", ".join(h["ten"] for h in moi)
    return _ds_ho_so_kq(n, f"Đã thêm {len(moi)} hồ sơ: {ten_moi}{them}. Mỗi hồ sơ tiến độ riêng, chưa học gì. Các hồ sơ: {co}. "
                           "Xác nhận lại với người dùng, rồi gọi choose_learner để con chọn tên, và hỏi mỗi con học khoá nào "
                           "(select_course(lesson, learner=<tên>)).")


# ---------------------------------------------------------------- AiiGrow (app thưởng của Ba Mẹ): «Con học xong một bài»

def _buoi_vua_hoc(hv: str, sp: dict, gt: dict, ban: int) -> int:
    """Bài nói: số buổi (1-based, theo `khuon_buoi.chia_buoi`) chứa câu vừa lưu gần nhất — cùng số `gb["buoi"]["so"]` mà
    học trong app dùng cho maBai `buoi-<số>`. 0 = chưa lưu lượt nào (không báo AiiGrow)."""
    td = kho.doc_td(hv, sp["ma"]) or {}
    if not td.get("luot") or not gt.get("nut"):
        return 0
    if td.get("xong"):
        return len(khuon_buoi.chia_buoi(gt))
    return khuon_buoi.buoi_cua(gt, max(0, int(td.get("nut_i") or 0) - 1)) + 1


def _bao_aiigrow(hv: str, sp: dict, duoi: str, ten, diem_so) -> None:
    """Đường MCP xong buổi / phần / ngày ⇒ webhook AiiGrow (aiigrow_webhook.py). Không bao giờ làm hỏng tool.
    `ten` có thể là hàm (đọc kho) — gọi bên trong try. Tool MCP sync chạy trong thread (mcp 2.2.0 `anyio.to_thread`)."""
    try:
        import aiigrow_webhook
        if callable(ten):
            ten = ten()
        aiigrow_webhook.bao_bai_dat(hv, sp, duoi, ten, diem_so)
    except Exception:
        pass
