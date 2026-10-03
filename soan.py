"""Master Prompt → giáo trình (schema `giaotrinh.json`), bằng một lệnh LLM qua OpenRouter.

Đây là mắt xích mà POC dựng lên để chứng minh: người soạn nội dung chỉ viết Master Prompt,
hệ thống sinh ra bài. Không ai phải gõ JSON bằng tay nữa.

`kiem()` là cổng chặn, không phải thủ tục cho có: concept suy đoán trước sống được LÀ NHỜ
biết trước câu đúng của từng nút. Giáo trình mà `muc_tieu` không xác định, hoặc `bot` không
đọc ra câu mẫu, thì bot vẫn chạy nhưng cả cơ chế sinh sẵn 3 nhánh trở thành vô nghĩa —
hỏng theo kiểu im lặng, chỉ thấy chậm chứ không thấy lỗi. Nên chặn ngay ở đây.
"""
import json

import giai_doan
import khoi
import models


def prompt_soan(master, so_nut: int, loi_lan_truoc: list[str] | None = None, xung_ho: dict | None = None) -> str:
    """`master` là bộ khối đã hợp nhất (danh sách) hoặc chuỗi cũ — nhận cả hai.

    Nhận cả hai vì sản phẩm sinh trước 23/09 giữ master prompt dạng chuỗi, và bắt chúng đổi
    dạng trước khi sinh được bài là biến một việc tuỳ chọn thành một cuộc di cư.
    """
    if isinstance(master, list):
        master = khoi.thanh_van(master)
    # Xưng hô của sản phẩm (#64): không nói ra thì `bot` luôn «Bạn tới quầy…», kể cả bài cho bé 6 tuổi.
    xh = ""
    if xung_ho and xung_ho.get("bot") and xung_ho.get("hoc_vien"):
        xh = f'\n   Xưng hô trong `bot`: bot tự xưng "{xung_ho["bot"]}", gọi học viên là "{xung_ho["hoc_vien"]}".'
    vet = ""
    if loi_lan_truoc:
        vet = ("\n\nBẢN TRƯỚC BẠN TRẢ VỀ BỊ TỪ CHỐI vì các lỗi sau. Sửa hết rồi trả lại bản đầy đủ:\n"
               + "\n".join(f"- {e}" for e in loi_lan_truoc))
    return f"""Bạn là người soạn giáo trình luyện NÓI cho người Việt mới học ngoại ngữ, dạy qua giọng nói.

MASTER PROMPT của sản phẩm (nguồn chân lý, bám sát tuyệt đối):
\"\"\"
{master}
\"\"\"

Soạn một giáo trình gồm ĐÚNG {so_nut} nút học, mỗi nút luyện MỘT câu nói.
Trả về JSON đúng cấu trúc này, không thêm khoá nào khác:

{{
 "ten": "tên bài học ngắn, tiếng Việt",
 "ket": "lời bot chúc mừng khi học viên hoàn thành hết các nút, tiếng Việt, 1-2 câu",
 "nut": [
  {{
   "id": "n01",
   "giai_doan": "S2|S4|S5|S6|S7",
   "tinh_huong": "bối cảnh ngắn gọn của nút, tiếng Việt",
   "bot": "lời bot NÓI ra: dựng tình huống bằng tiếng Việt rồi mời học viên nói câu mẫu",
   "muc_tieu": "câu mẫu học viên phải nói",
   "chap_nhan": ["cách nói khác vẫn tính là đúng", "..."],
   "loi_thuong_gap": ["lỗi người Việt hay mắc ở câu này", "..."],
   "ngu_lieu": [{{"noi_dung": "từ hoặc cụm trong câu mẫu", "nghia": "nghĩa tiếng Việt", "phien_am": "/fəˈnetɪk/"}}]
  }}
 ]
}}

RÀNG BUỘC BẮT BUỘC — sai một điều là cả giáo trình bị từ chối:
1. `id` đánh liên tiếp n01, n02, ... không trùng nhau.
2. `muc_tieu` là MỘT câu duy nhất, xác định, học viên nói ra được. Không phải chủ đề, không
   phải mô tả, không dùng dấu ngoặc vuông hay chỗ trống để điền.
3. `bot` phải CHỨA NGUYÊN VĂN chuỗi trong `muc_tieu` — chép lại y hệt từng ký tự, kể cả dấu
   câu. Học viên nghe bot mới biết phải nói gì.
4. `bot` nói bằng tiếng Việt (câu mẫu ngoại ngữ nằm trong đó), giọng thân thiện, 2-4 câu.{xh}
5. `chap_nhan`: 2-4 cách nói khác vẫn tính đúng. Không lặp lại y hệt `muc_tieu`.
6. `loi_thuong_gap`: 2-3 lỗi phát âm hoặc ngữ pháp người Việt hay mắc Ở ĐÚNG CÂU NÀY.
7. Các nút xếp theo một mạch tình huống có thật, độ khó tăng dần.
8. Chỉ chữ thuần để đưa vào máy đọc: không markdown, không emoji, không xuống dòng trong
   một giá trị chuỗi.
9. `ngu_lieu`: 3-6 từ hoặc cụm CÓ THẬT trong `muc_tieu` của nút này, mỗi mục có `noi_dung`,
   `nghia` (tiếng Việt) và `phien_am` (IPA). Đây là từ vựng của nút, KHÔNG phải câu mẫu —
   không chép nguyên `muc_tieu` vào đây, và không dùng dấu ba chấm.
10. `giai_doan` gán theo khuôn mẫu buổi học, ĐÚNG THỨ TỰ này và không được đảo:
   S2 (gợi nhớ, 0-1 nút đầu) → S4 (giới thiệu ngữ liệu mới, 1 nút) →
   S5 (luyện có hướng dẫn, phần lớn các nút) → S6 (tình huống mở hơn, 0-1 nút) →
   S7 (kiểm tra nắm bài, ĐÚNG 1 nút CUỐI CÙNG, bắt buộc phải có).
   Nút S7 phải kiểm lại đúng năng lực của các nút S5 trước đó.{vet}"""


def kiem(gt) -> list[str]:
    """Danh sách lỗi của một giáo trình. Rỗng = dùng được."""
    loi = []
    if not isinstance(gt, dict):
        return ["giáo trình không phải object JSON"]
    for k in ("ten", "ket"):
        if not isinstance(gt.get(k), str) or not gt.get(k, "").strip():
            loi.append(f"thiếu hoặc rỗng khoá `{k}`")
    nut = gt.get("nut")
    if not isinstance(nut, list) or not nut:
        return loi + ["`nut` phải là danh sách không rỗng"]

    ids = set()
    for i, n in enumerate(nut, 1):
        v = f"nút thứ {i}"
        if not isinstance(n, dict):
            loi.append(f"{v}: không phải object")
            continue
        nid = n.get("id")
        if not isinstance(nid, str) or not nid.strip():
            loi.append(f"{v}: thiếu `id`")
        elif nid in ids:
            loi.append(f"{v}: `id` trùng «{nid}»")
        else:
            ids.add(nid)
            v = f"nút {nid}"
        for k in ("tinh_huong", "bot", "muc_tieu"):
            if not isinstance(n.get(k), str) or not n.get(k, "").strip():
                loi.append(f"{v}: thiếu hoặc rỗng `{k}`")
        mt, bot = (n.get("muc_tieu") or "").strip(), (n.get("bot") or "")
        # Ràng buộc sống còn của concept: bot phải đọc ra câu mẫu, nếu không thì audio nhánh
        # `dung` sinh sẵn chẳng dẫn đi đâu và người học không biết phải nói gì.
        if mt and bot and mt not in bot:
            loi.append(f"{v}: `bot` không chứa nguyên văn `muc_tieu` («{mt[:40]}»)")
        if mt and ("[" in mt or "..." in mt or "…" in mt):
            loi.append(f"{v}: `muc_tieu` còn chỗ trống hoặc dấu lửng, không phải câu xác định")
        for k in ("chap_nhan", "loi_thuong_gap"):
            v_ = n.get(k)
            if not isinstance(v_, list) or not all(isinstance(x, str) for x in v_):
                loi.append(f"{v}: `{k}` phải là danh sách chuỗi")
        # Ngữ liệu là TUỲ CHỌN (bài sinh trước 23/09 không có) — khai rồi thì phải đúng kiểu.
        nl = n.get("ngu_lieu")
        if nl is not None:
            if not isinstance(nl, list):
                loi.append(f"{v}: `ngu_lieu` phải là danh sách")
            else:
                for m_ in nl:
                    if not isinstance(m_, dict) or not (m_.get("noi_dung") or "").strip():
                        loi.append(f"{v}: mỗi mục `ngu_lieu` phải là object có `noi_dung` không rỗng")
                        break
        gd = (n.get("giai_doan") or "").strip().upper()
        if gd and gd not in giai_doan.THU_TU:
            loi.append(f"{v}: `giai_doan` «{gd}» không thuộc {'/'.join(giai_doan.THU_TU)}")

    # Giai đoạn là TUỲ CHỌN (giáo trình cũ không có) — nhưng khai rồi thì phải đúng.
    gds = [(n.get("giai_doan") or "").strip().upper() for n in nut if isinstance(n, dict)]
    if any(g in giai_doan.THU_TU for g in gds):
        thu_tu = [giai_doan.THU_TU.index(g) for g in gds if g in giai_doan.THU_TU]
        if thu_tu != sorted(thu_tu):
            loi.append("`giai_doan` không theo thứ tự S1→S8; bộ điều phối đi tuần tự nên đảo là kẹt")
        if "S7" not in gds:
            loi.append("thiếu nút giai đoạn S7 (Kiểm tra nắm bài) — BR-12: buổi không qua S7 là không hợp lệ")
    return loi


async def sinh(master, so_nut: int, log=print, bao=None, xung_ho: dict | None = None) -> dict:
    """Master prompt → giáo trình đã qua kiểm. Hỏng thì raise, KHÔNG trả bản lỗi.

    Thử lại đúng một lần, kèm danh sách lỗi vào prompt — LLM sửa được lỗi schema rất tốt
    khi biết mình sai chỗ nào, nhưng thử vòng ba thì chỉ tốn tiền chứ không đổi kết quả.
    """
    loi = None
    for lan in (1, 2):
        log("SOAN", f"lần {lan}", models.SOAN_MODEL, f"{so_nut} nút")
        if lan == 2 and bao:
            await bao(f"Bản đầu không đạt ({len(loi)} lỗi schema) — đang sinh lại lần hai…")
        raw = await models.llm_soan(prompt_soan(master, so_nut, loi, xung_ho))
        try:
            gt = json.loads(raw)
        except Exception as e:
            loi = [f"JSON không parse được: {e}"]
            log("SOAN", f"lần {lan} hỏng", loi[0])
            continue
        loi = kiem(gt)
        if not loi:
            n = len(gt.get("nut", []))
            log("SOAN", "ĐẠT", f"{n} nút", f"«{gt.get('ten', '')}»")
            if n != so_nut:      # không phải lỗi chặn: bài vẫn học được, chỉ lệch số lượng
                log("SOAN", f"lưu ý: xin {so_nut} nút, nhận {n} nút")
            return gt
        log("SOAN", f"lần {lan} bị từ chối", f"{len(loi)} lỗi", "; ".join(loi[:4]))
    raise ValueError("Giáo trình sinh ra không đạt:\n" + "\n".join(f"• {e}" for e in loi))
