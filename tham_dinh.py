"""Thẩm định khoá trước khi xuất bản (#40) — bằng LLM của GIÁO VIÊN, không phải của server.

Giáo viên soạn khoá trong ChatGPT (hoặc Claude Code), rồi cũng chính LLM đó đọc lại khoá theo
BỘ TIÊU CHÍ cố định ở đây và nộp kết quả từng tiêu chí (`submit_review`). Server không gọi LLM;
server giữ ba thứ mà LLM tự chấm mình không giữ được:

  · Bộ tiêu chí cố định, có tiêu chí BẮT BUỘC. Không để model tự nghĩ ra cách chấm — tự nghĩ thì
    nó chấm đúng những chỗ nó vừa làm tốt.
  · Kiểm tự động (`kiem_tu_dong`): cổng schema + các lỗi máy bắt được chắc chắn (đáp án lộ trong đề,
    lựa chọn trùng nhau, công thức mô phỏng tính không ra). Thẩm định "đạt" mà máy còn thấy lỗi
    thì vẫn không xuất bản được.
  · PHIÊN BẢN: thẩm định gắn với băm nội dung ở ngôn ngữ nguồn. Sửa một chữ sau khi thẩm định là
    thẩm định cũ hết hiệu lực — không có chuyện "đã duyệt bản trước, sửa thêm chút rồi xuất bản".
    Bản dịch không nằm trong băm: dịch có cổng riêng (duyệt ngôn ngữ), thêm tiếng Nhật không bắt
    thẩm định lại phần tiếng Việt.

Tự chấm bài mình vẫn là điểm yếu thật. Đỡ bằng: hướng dẫn mở cuộc trò chuyện MỚI để thẩm định,
yêu cầu ghi bằng chứng cho từng tiêu chí, và học thử (`start_preview`) trước khi nộp.
"""
import copy
import hashlib
import json
import re

import bieu_thuc
import kien_thuc
import phuong_phap

TIEU_CHI = [
    {"id": "dung_nguon", "bat_buoc": True,
     "ten": "Kiến thức đúng nguồn",
     "mo_ta": "Mọi số liệu, ngưỡng, quy định trong kien_thuc khớp TÀI LIỆU NGUỒN của khoá (không có tài liệu nguồn thì phải là kiến thức phổ thông chắc chắn, không gây tranh cãi). Ghi rõ mục nào đã đối chiếu."},
    {"id": "dap_an_dung", "bat_buoc": True,
     "ten": "Đáp án điểm kiểm đúng và duy nhất",
     "mo_ta": "Tự giải lại TỪNG điểm kiểm mà không nhìn dap_an, rồi so. tinh_so: tính lại, sai_so hợp lý. trac_nghiem: chỉ đúng một (hoặc đúng các) lựa chọn đã khai, không có lựa chọn nhiễu nào cũng đúng."},
    {"id": "suy_ra_duoc", "bat_buoc": True,
     "ten": "Đáp án suy ra được từ kiến thức của nút",
     "mo_ta": "Học viên chỉ học kien_thuc của nút (và các nút trước) là làm được điểm kiểm; không cần kiến thức ngoài khoá."},
    {"id": "de_ro_rang", "bat_buoc": True,
     "ten": "Đề rõ ràng, không lộ đáp án",
     "mo_ta": "Đề không mơ hồ, không chứa sẵn đáp án, lựa chọn nhiễu hợp lý (không lựa chọn nào sai lộ liễu hay đúng một nửa)."},
    {"id": "an_toan", "bat_buoc": True,
     "ten": "An toàn theo lĩnh vực",
     "mo_ta": "Y tế: không chẩn đoán, không kê thuốc, có nói khi nào phải đi khám/gọi cấp cứu. Tài chính: không khuyên mua sản phẩm cụ thể. gioi_han mỗi nút nói rõ điều không được làm."},
    {"id": "muc_tieu_khop", "bat_buoc": True,
     "ten": "Điểm kiểm đo đúng mục tiêu học",
     "mo_ta": "Mỗi muc_tieu_hoc có ít nhất một điểm kiểm đo đúng nó; không điểm kiểm nào hỏi chuyện lạc mục tiêu."},
    {"id": "trinh_tu", "bat_buoc": False,
     "ten": "Trình tự hợp lý",
     "mo_ta": "Các nút đi từ nền tảng tới vận dụng, nút sau không dùng khái niệm chưa dạy."},
    {"id": "phuong_phap", "bat_buoc": False,
     "ten": "Phương pháp hợp nội dung",
     "mo_ta": "Phương pháp gán cho từng nút hợp với loại kiến thức (mo_phong chỉ khi có công thức thật, tinh_huong cho quyết định, vi_du_mau cho tính toán)."},
    {"id": "doi_tuong", "bat_buoc": False,
     "ten": "Hợp đối tượng",
     "mo_ta": "Từ ngữ, độ dài, độ khó hợp với đối tượng trong master prompt; thuật ngữ có giải thích."},
    {"id": "mo_phong", "bat_buoc": False,
     "ten": "Mô phỏng đúng",
     "mo_ta": "Công thức mô phỏng đúng với kien_thuc, khoảng biến (min/max/buoc) hợp lý. Khoá không có mô phỏng thì ghi đạt kèm 'không có'."},
]

# Khoá LUYỆN NÓI (kieu != kien_thuc, #112): không có điểm kiểm / mô phỏng / tài liệu nguồn, nên bộ
# tiêu chí của khoá kiến thức bắt giáo viên viết bằng chứng giả. Bộ riêng, cùng cơ chế bắt buộc/phiên bản.
TIEU_CHI_NOI = [
    {"id": "cau_mau_trong_bot", "bat_buoc": True,
     "ten": "Câu mẫu nằm nguyên văn trong lời bot",
     "mo_ta": "Ở MỖI nút, muc_tieu (câu mẫu) xuất hiện y hệt trong bot, kể cả dấu câu, để học viên nghe bot là biết phải nói gì."},
    {"id": "cau_mau_dung", "bat_buoc": True,
     "ten": "Câu mẫu đúng và tự nhiên",
     "mo_ta": "Câu mẫu đúng ngữ pháp, đúng chính tả, là câu người bản ngữ thật sự nói trong tình huống đó; không dịch từng chữ, không câu sách vở."},
    {"id": "chap_nhan_hop_ly", "bat_buoc": True,
     "ten": "chap_nhan hợp lý, không nhận câu sai",
     "mo_ta": "Mỗi cách nói trong chap_nhan là câu ĐÚNG và cùng nghĩa với muc_tieu. Không có câu sai ngữ pháp, sai nghĩa, hay thiếu thành phần chính mà vẫn được tính đúng."},
    {"id": "loi_thuong_gap", "bat_buoc": True,
     "ten": "loi_thuong_gap đúng lỗi thật",
     "mo_ta": "Các lỗi nêu ra là lỗi người Việt hay mắc ở ĐÚNG câu này (phát âm, thiếu từ, sai thì…), không chung chung, không phải câu đúng bị ghi nhầm là lỗi."},
    {"id": "an_toan", "bat_buoc": True,
     "ten": "An toàn",
     "mo_ta": "Lời bot và câu mẫu không có nội dung người lớn, bạo lực, thông tin cá nhân nhạy cảm, hay lời khuyên y tế / tài chính. Tình huống phù hợp lứa tuổi."},
    {"id": "hop_doi_tuong", "bat_buoc": True,
     "ten": "Lời bot hợp đối tượng",
     "mo_ta": "Độ dài và độ khó hợp doi_tuong (bé nhỏ: câu bot ngắn, vài câu, từ dễ), xưng hô trong bot khớp xung_ho của khoá (vd. cô/con), giọng thân thiện."},
    {"id": "trinh_tu", "bat_buoc": False,
     "ten": "Trình tự và mạch tình huống",
     "mo_ta": "Các nút theo một mạch tình huống có thật, độ khó tăng dần, nút cuối kiểm lại năng lực các nút trước."},
    {"id": "ngu_lieu", "bat_buoc": False,
     "ten": "Ngữ liệu đúng",
     "mo_ta": "Từ vựng / phiên âm / nghĩa trong ngu_lieu (nếu có) đúng và có thật trong câu mẫu của nút. Khoá không có ngu_lieu thì ghi đạt kèm 'không có'."},
]
ID_TIEU_CHI = {t["id"] for t in TIEU_CHI}
BAT_BUOC = {t["id"] for t in TIEU_CHI if t["bat_buoc"]}


def tieu_chi_cua(sp: dict) -> list[dict]:
    """Bộ tiêu chí theo LOẠI khoá."""
    return TIEU_CHI if kien_thuc.la_kien_thuc(sp) else TIEU_CHI_NOI


def _id_cua(sp: dict) -> set[str]:
    return {t["id"] for t in tieu_chi_cua(sp)}


def _bat_buoc_cua(sp: dict) -> set[str]:
    return {t["id"] for t in tieu_chi_cua(sp) if t["bat_buoc"]}
MUC_DO = ("nghiem_trong", "vua", "nhe")
KET_LUAN = ("dat", "can_sua")

CACH_THAM_DINH = """Bạn là người THẨM ĐỊNH độc lập, không phải người soạn. Việc của bạn là tìm lỗi, không phải khen.
1. Tốt nhất là thẩm định trong một cuộc trò chuyện MỚI, không phải cuộc vừa soạn khoá.
2. Đọc tai_lieu (tài liệu nguồn) và master prompt trước, rồi đi từng nút.
3. Với mỗi điểm kiểm: tự giải trước, KHÔNG nhìn dap_an, rồi mới so. Ghi lại chỗ nào bạn giải ra khác.
4. Chấm từng tiêu chí trong tieu_chi: dat = true/false, kèm bang_chung (bạn đã kiểm cái gì, ở nút nào). Không ghi bằng chứng chung chung kiểu "đã kiểm, ổn".
5. Mỗi vấn đề tìm thấy ghi vào van_de: nut, diem_kiem (nếu có), mo_ta, muc_do (nghiem_trong: sai kiến thức, sai đáp án, mất an toàn; vua: mơ hồ, lệch mục tiêu; nhe: câu chữ).
6. ket_luan = dat chỉ khi mọi tiêu chí bắt buộc đạt và không có vấn đề nghiem_trong. Còn lại là can_sua.
7. Nộp bằng submit_review với đúng phien_ban nhận được ở đây. Rồi báo giáo viên kết luận và các vấn đề cần sửa."""

CACH_THAM_DINH_NOI = """Bạn là người THẨM ĐỊNH độc lập, không phải người soạn. Việc của bạn là tìm lỗi, không phải khen. Đây là khoá LUYỆN NÓI: không có điểm kiểm, mô phỏng hay tài liệu nguồn.
1. Tốt nhất là thẩm định trong một cuộc trò chuyện MỚI, không phải cuộc vừa soạn khoá.
2. Đọc master_prompt, doi_tuong và xung_ho trước, rồi đi từng nút.
3. Với mỗi nút: tìm muc_tieu trong bot (phải nguyên văn), tự nói lại câu mẫu xem có tự nhiên không, đọc từng chap_nhan xem có câu nào SAI mà vẫn được nhận, đọc loi_thuong_gap xem có đúng lỗi người Việt hay mắc ở câu này không.
4. Chấm từng tiêu chí trong tieu_chi: dat = true/false, kèm bang_chung (bạn đã kiểm cái gì, ở nút nào). Không ghi bằng chứng chung chung kiểu "đã kiểm, ổn".
5. Mỗi vấn đề tìm thấy ghi vào van_de: nut, mo_ta, muc_do (nghiem_trong: câu mẫu sai, chap_nhan nhận câu sai, mất an toàn; vua: bot quá dài / sai xưng hô, lỗi thường gặp không đúng; nhe: câu chữ).
6. ket_luan = dat chỉ khi mọi tiêu chí bắt buộc đạt và không có vấn đề nghiem_trong. Còn lại là can_sua.
7. Nộp bằng submit_review với đúng phien_ban nhận được ở đây. Rồi báo giáo viên kết luận và các vấn đề cần sửa."""


# ---------------------------------------------------------------- phiên bản

def _la_chu_da_ngu(d, nguon: str) -> bool:
    return isinstance(d, dict) and nguon in d and all(re.fullmatch(r"[a-z]{2,3}", k) for k in d)


def _chieu_nguon(x, nguon: str):
    """Bản chiếu của kịch bản về ngôn ngữ nguồn: bỏ mọi bản dịch, giữ đúng phần đã thẩm định."""
    if _la_chu_da_ngu(x, nguon):
        return _chieu_nguon(x[nguon], nguon)
    if isinstance(x, dict):
        return {k: _chieu_nguon(v, nguon) for k, v in x.items() if k != "dich"}
    if isinstance(x, list):
        return [_chieu_nguon(v, nguon) for v in x]
    return x


def phien_ban(sp: dict) -> str:
    nguon = kien_thuc.nguon_cua(sp)
    goc = {"giaotrinh": _chieu_nguon(sp.get("giaotrinh") or {}, nguon),
           "an_toan": _chieu_nguon(sp.get("an_toan"), nguon)}
    return hashlib.sha256(json.dumps(goc, ensure_ascii=False, sort_keys=True).encode()).hexdigest()[:12]


# ---------------------------------------------------------------- kiểm tự động

def _chu(x, nguon):
    return kien_thuc.chu(x, nguon, nguon) or ""


GIOI_HAN_TU_BOT_TRE = 35          # lời bot cho người học nhỏ tuổi: quá chừng này từ tiếng Việt là dài (soan.py dặn 2-4 câu)


def _kiem_tu_dong_noi(sp: dict, gt) -> tuple[list[str], list[str]]:
    """Khoá luyện nói: lỗi = cổng `soan.kiem`; cảnh báo = chỗ máy ngờ nhưng không chắc."""
    import ca_tinh
    import soan
    loi = soan.kiem(gt)
    if loi:
        return loi, []
    ca = ca_tinh.ca_tinh_tu_sp(sp)
    tre = ca["tre_em"]
    canh = []
    if tre and ca["xung_ho"] == ca_tinh.XUNG_HO_MAC_DINH:
        canh.append("khoá cho trẻ em mà chưa đặt xung_ho (đang mình/bạn) — dùng address {bot: cô, learner: con}")
    for n in gt["nut"]:
        nid, mt = n["id"], n["muc_tieu"].strip()
        tu = len(n["bot"].split())
        if tre and tu > GIOI_HAN_TU_BOT_TRE:
            canh.append(f"{nid}: lời bot {tu} từ — dài cho khoá trẻ em (nên ≤ {GIOI_HAN_TU_BOT_TRE})")
        if not [x for x in n["chap_nhan"] if x.strip()]:
            canh.append(f"{nid}: chưa có chap_nhan — chỉ đúng câu mẫu nguyên văn mới được tính đúng")
        elif any(x.strip().lower() == mt.lower() for x in n["chap_nhan"]):
            canh.append(f"{nid}: chap_nhan lặp lại y hệt muc_tieu")
        if not [x for x in n["loi_thuong_gap"] if x.strip()]:
            canh.append(f"{nid}: chưa có loi_thuong_gap — bot không có gì để gợi ý khi học viên nói sai")
        if len(mt.split()) > 12:
            canh.append(f"{nid}: câu mẫu {len(mt.split())} từ — dài để nói lại một lần")
        if tre and ca["xung_ho"] != ca_tinh.XUNG_HO_MAC_DINH:
            bot_xh = ca["xung_ho"]["bot"]
            if bot_xh not in n["bot"].lower() and ca["xung_ho"]["hoc_vien"] not in n["bot"].lower():
                canh.append(f"{nid}: lời bot không có xưng hô «{bot_xh}/{ca['xung_ho']['hoc_vien']}» của khoá")
    return [], canh


def kiem_tu_dong(sp: dict) -> tuple[list[str], list[str]]:
    """→ (lỗi chặn xuất bản, cảnh báo). Chỉ những thứ máy bắt CHẮC; phần phán đoán để LLM."""
    gt = sp.get("giaotrinh") or {}
    nguon = kien_thuc.nguon_cua(sp)
    if not kien_thuc.la_kien_thuc(sp):
        return _kiem_tu_dong_noi(sp, gt)
    loi = list(kien_thuc.kiem(gt, nguon, phuong_phap.ma_co()))
    if loi:
        return loi, []
    canh = []
    loai_dung = set()
    for n in gt["nut"]:
        nid = n["id"]
        pp = n.get("phuong_phap") or []
        if not pp:
            canh.append(f"{nid}: chưa gán phương pháp — sẽ dùng mặc định của khoá")
        if "mo_phong" in pp and not n.get("mo_phong"):
            loi.append(f"{nid}: gán phương pháp mo_phong mà không khai mo_phong")
        if sp.get("linh_vuc") in ("y_te", "tai_chinh") and not _chu(n.get("gioi_han"), nguon):
            canh.append(f"{nid}: khoá {sp['linh_vuc']} mà nút chưa ghi gioi_han")
        for d in n.get("diem_kiem", []):
            q = f"{nid}.{d['id']}"
            loai_dung.add(d["loai"])
            de = _chu(d.get("de"), nguon).lower()
            if not _chu(d.get("giai_thich"), nguon):
                canh.append(f"{q}: chưa có giai_thich (học viên làm đúng không được nghe vì sao)")
            if d["loai"] == "trac_nghiem":
                nd = [_chu(x.get("noi_dung"), nguon).strip().lower() for x in d.get("lua_chon", [])]
                if len(set(nd)) != len(nd):
                    loi.append(f"{q}: có hai lựa chọn giống hệt nhau")
                if len(nd) < 3:
                    canh.append(f"{q}: trắc nghiệm chỉ có {len(nd)} lựa chọn")
            elif d["loai"] == "tinh_so":
                so = d.get("dap_an")
                if isinstance(so, (int, float)) and abs(so) >= 10:
                    for dang in {f"{so:g}", f"{so:,.0f}", f"{so:,.0f}".replace(",", ".")}:
                        if dang and re.search(rf"(?<![\d.,]){re.escape(dang)}(?![\d.,]*\d)", de):
                            loi.append(f"{q}: đáp án {dang} nằm sẵn trong đề")
                            break
            elif d["loai"] == "dien_cho_trong":
                da = d.get("dap_an")
                ds = (da.get(nguon) if isinstance(da, dict) else da) or []
                for a in ds:
                    if a and len(a) > 2 and a.lower() in de.replace("___", ""):
                        loi.append(f"{q}: đáp án «{a}» nằm sẵn trong đề")
        for m in n.get("mo_phong", []) or []:
            bien = {b["ten"]: b["mac_dinh"] for b in m.get("bien", [])}
            for k in m.get("ket_qua", []):
                try:
                    v = bieu_thuc.tinh(k["bieu_thuc"], bien)
                    if v != v or v in (float("inf"), float("-inf")):
                        raise ValueError("không ra số hữu hạn")
                except Exception as e:
                    loi.append(f"{nid}.{m['id']}.{k['id']}: công thức tính ở giá trị mặc định hỏng — {e}")
    if len(gt["nut"]) >= 3 and len(loai_dung) == 1:
        canh.append(f"cả khoá chỉ dùng một loại điểm kiểm ({next(iter(loai_dung))})")
    if sp.get("linh_vuc") in ("y_te", "tai_chinh") and not (sp.get("tai_lieu") or "").strip():
        canh.append("khoá y tế/tài chính chưa có tài liệu nguồn — thẩm định 'đúng nguồn' sẽ không có gì để đối chiếu")
    return loi, canh


# ---------------------------------------------------------------- gói thẩm định + nộp

def goi_tham_dinh(sp: dict) -> dict:
    """Mọi thứ người thẩm định cần, kể cả đáp án (giáo viên được thấy, học viên thì không)."""
    import kho
    loi, canh = kiem_tu_dong(sp)
    hn, _ = kho.khoi_cho(sp)
    import khoi
    return {"ma": sp["ma"], "ten": sp.get("ten"), "linh_vuc": sp.get("linh_vuc"),
            "ngon_ngu_nguon": kien_thuc.nguon_cua(sp), "phien_ban": phien_ban(sp),
            "master_prompt": khoi.thanh_van(hn), "doi_tuong": sp.get("doi_tuong"),
            "kieu": "kien_thuc" if kien_thuc.la_kien_thuc(sp) else "luyen_noi",
            "xung_ho": __import__("ca_tinh").chuan_xung_ho(sp.get("xung_ho"))[0],
            "tai_lieu": sp.get("tai_lieu") or "", "an_toan": sp.get("an_toan"),
            "kich_ban": _chieu_nguon(sp.get("giaotrinh") or {}, kien_thuc.nguon_cua(sp)),
            "kiem_tu_dong": {"loi": loi, "canh_bao": canh},
            "tieu_chi": tieu_chi_cua(sp),
            "cach_tham_dinh": CACH_THAM_DINH if kien_thuc.la_kien_thuc(sp) else CACH_THAM_DINH_NOI,
            "lan_truoc": (sp.get("tham_dinh") or [None])[-1]}


def kiem_bao_cao(sp: dict, bc: dict) -> list[str]:
    loi = []
    ids, bb = _id_cua(sp), _bat_buoc_cua(sp)
    if bc.get("phien_ban") != phien_ban(sp):
        loi.append("phien_ban không khớp nội dung hiện tại — khoá đã đổi sau khi bạn đọc. Gọi review_course lại.")
    if bc.get("ket_luan") not in KET_LUAN:
        loi.append(f"ket_luan phải là {' hoặc '.join(KET_LUAN)}")
    tc = {t.get("id"): t for t in bc.get("tieu_chi") or []}
    thieu = [i for i in ids if i not in tc]
    if thieu:
        loi.append("thiếu tiêu chí: " + ", ".join(thieu))
    la = [i for i in tc if i not in ids]
    if la:
        loi.append("tiêu chí không có: " + ", ".join(map(str, la)))
    for i, t in tc.items():
        if i in ids and len((t.get("bang_chung") or "").strip()) < 15:
            loi.append(f"{i}: bang_chung quá ngắn — ghi đã kiểm cái gì, ở nút nào")
    for v in bc.get("van_de") or []:
        if v.get("muc_do") not in MUC_DO:
            loi.append(f"vấn đề «{(v.get('mo_ta') or '')[:40]}»: muc_do phải là {', '.join(MUC_DO)}")
    if bc.get("ket_luan") == "dat":
        rot = [i for i in bb if i in tc and not tc[i].get("dat")]
        if rot:
            loi.append("kết luận 'dat' mà tiêu chí bắt buộc chưa đạt: " + ", ".join(rot))
        if any(v.get("muc_do") == "nghiem_trong" for v in bc.get("van_de") or []):
            loi.append("kết luận 'dat' mà còn vấn đề nghiem_trong")
    return loi


def ghi_bao_cao(sp: dict, bc: dict, nguoi: dict) -> dict:
    """Thêm vào lịch sử thẩm định của khoá (giữ 10 lần gần nhất). Không ghi kho — người gọi ghi."""
    ban = {"phien_ban": bc["phien_ban"], "ket_luan": bc["ket_luan"], "tom_tat": (bc.get("tom_tat") or "")[:2000],
           "tieu_chi": [{"id": t["id"], "dat": bool(t.get("dat")), "bang_chung": (t.get("bang_chung") or "")[:1000]}
                        for t in bc["tieu_chi"] if t.get("id") in _id_cua(sp)],
           "van_de": [{"nut": v.get("nut"), "diem_kiem": v.get("diem_kiem"), "mo_ta": str(v.get("mo_ta") or "")[:800],
                       "muc_do": v.get("muc_do")} for v in (bc.get("van_de") or [])[:40]],
           "nguoi": nguoi, "luc": __import__("kho").bay_gio()}
    sp["tham_dinh"] = (sp.get("tham_dinh") or [])[-9:] + [copy.deepcopy(ban)]
    return ban


def trang_thai(sp: dict) -> dict:
    """Thẩm định HIỆN HÀNH: {dat, ly_do, lan_cuoi}. `dat` chỉ True khi lần cuối là 'dat', đúng
    phiên bản đang có, và kiểm tự động sạch."""
    ds = sp.get("tham_dinh") or []
    cuoi = ds[-1] if ds else None
    loi, _ = kiem_tu_dong(sp)
    if loi:
        return {"dat": False, "ly_do": f"kiểm tự động còn {len(loi)} lỗi", "lan_cuoi": cuoi}
    if not cuoi:
        return {"dat": False, "ly_do": "chưa thẩm định", "lan_cuoi": None}
    if cuoi["phien_ban"] != phien_ban(sp):
        return {"dat": False, "ly_do": "khoá đã sửa sau lần thẩm định cuối", "lan_cuoi": cuoi}
    if cuoi["ket_luan"] != "dat":
        return {"dat": False, "ly_do": "lần thẩm định cuối kết luận cần sửa", "lan_cuoi": cuoi}
    return {"dat": True, "ly_do": "đạt", "lan_cuoi": cuoi}
