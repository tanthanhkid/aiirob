"""Khuôn buổi học 8 giai đoạn cho bài LUYỆN NÓI (góp ý của Khang 05/10, Sprint 1).

Vấn đề: giáo trình phẳng (EN-DL 10 nút, EN-BE 8 nút…) được học HẾT trong một buổi — không gợi
nhớ, không ôn sau chủ đề, không đọc lại từ mẫu, và khoá «kết thúc quá nhanh trong một package».

Cách sửa: KHÔNG sửa giáo trình đã xuất bản (bản ghim, cache audio khoá theo chữ). Mỗi lần mở buổi,
dựng một «giáo trình buổi» từ giáo trình gốc + vị trí đang học + câu đến hạn ôn:

  S1 chào → S2 gợi nhớ câu buổi trước → S3 câu đến hạn ôn → S4 đọc lại từ mẫu →
  S5 tối đa SO_MOI câu MỚI → S6 tình huống mở → S7 ôn lại chủ đề vừa học → S8 tổng kết.

Giáo trình buổi có cùng schema với giáo trình gốc (mỗi nút có bot/muc_tieu/chap_nhan/…), cộng
khoá `buoi` và ba trường riêng ở mỗi nút — nên `engine.Phien` + `giai_doan.DieuPhoi` chạy nó y như
một giáo trình có khai giai đoạn, cơ chế sinh sẵn nhánh không đổi một dòng:

  `_vai`     chao | goi_nho | on | tu_moi | moi | mo | kiem | tong_ket
  `_goc`     chỉ số nút trong giáo trình gốc (nút mới và bản sao ôn), None với nút tổng hợp
  `_id_goc`  id nút gốc (ghi lượt / Leitner theo id này), None với nút tổng hợp

Id: nút mới giữ id gốc; bản sao ôn là `<id gốc>~<vai>`; nút tổng hợp là `chao`, `tu-moi`, `tong-ket`.

Giáo trình ĐÃ khai `giai_doan` (soạn sẵn theo khuôn, ví dụ khoá B1–B2) là một buổi trọn vẹn: giữ
nguyên, chỉ gắn `_goc`/`_id_goc`/`buoi`.

Mọi hàm ở đây THUẦN (không đọc kho, không gọi mạng): server, engine và MCP gọi cùng một chỗ.
"""
import copy

SO_MOI = 4              # số câu MỚI tối đa mỗi buổi (chưa kể câu ôn) — buổi 10–15 phút
SO_ON = 2               # S3: tối đa số câu đến hạn ôn đưa vào một buổi
SO_KIEM = 2             # S7: số câu ôn lại chủ đề cuối buổi
ID_TONG_HOP = ("chao", "tu-moi", "tong-ket")

TEN_GD = {"S1": "Chào và xác nhận", "S2": "Khởi động, gợi nhớ", "S3": "Ôn tập giãn cách",
          "S4": "Giới thiệu từ mới", "S5": "Luyện tập có hướng dẫn", "S6": "Giao tiếp tự do",
          "S7": "Ôn lại chủ đề", "S8": "Tổng kết"}


def co_khuon_san(gt: dict) -> bool:
    """Giáo trình đã soạn theo khuôn 8 giai đoạn (có ít nhất một nút khai `giai_doan`)."""
    return any((n.get("giai_doan") or "").strip() for n in gt.get("nut") or [])


def chia_buoi(gt: dict) -> list[tuple[int, int]]:
    """Khoảng [tu, den) các câu MỚI của từng buổi. Nút có khai `chu_de` thì không cắt ngang chủ đề
    khi còn chỗ (chủ đề dài hơn SO_MOI thì vẫn cắt theo SO_MOI). Khuôn có sẵn → một buổi."""
    nut = gt.get("nut") or []
    n = len(nut)
    if not n:
        return []
    if co_khuon_san(gt):
        return [(0, n)]
    out, a = [], 0
    while a < n:
        b = min(a + SO_MOI, n)
        cd = nut[a].get("chu_de")
        if cd:
            # chủ đề kết thúc trước b → dừng ở đó cho trọn chủ đề
            for j in range(a + 1, b):
                if nut[j].get("chu_de") != cd:
                    b = j
                    break
        out.append((a, b))
        a = b
    return out


def buoi_cua(gt: dict, nut_i: int) -> int:
    """Chỉ số buổi (0-based) chứa câu `nut_i`. Quá cuối → buổi cuối."""
    ds = chia_buoi(gt)
    for k, (a, b) in enumerate(ds):
        if a <= nut_i < b:
            return k
    return max(0, len(ds) - 1)


def buoi_dang_do(td: dict, ban: int = 0) -> dict | None:
    """Buổi luyện từng câu đang dở trong app (`td["buoi_dang"]`) nếu còn dùng được: đúng bản giáo trình `ban`, vị trí học chưa bị đường khác
    đổi, chưa hết câu. Không thì None ⇒ người gọi tính theo `nut_i` / dựng buổi mới. CHỈ ĐỌC (#326)."""
    b = td.get("buoi_dang")
    if (isinstance(b, dict) and b.get("app") and (b.get("ban") or 0) == (ban or 0) and b.get("nut_i") == td.get("nut_i", 0)
            and isinstance(b.get("gt"), dict) and b["gt"].get("nut") and 0 <= int(b.get("i") or 0) < len(b["gt"]["nut"])):
        return b
    return None


def so_buoi_dang(gt: dict, td: dict, ban: int, nut_i: int) -> int:
    """Buổi (1-based) con đang học trong app: theo buổi đang dở, không có thì theo vị trí `nut_i`. Qua hết câu mới thì `nut_i` đã là câu đầu
    buổi sau trong khi buổi còn câu ôn (S6–S8), nên không suy từ `nut_i` khi còn buổi dở (#326)."""
    b = buoi_dang_do(td, ban)
    so = int((b["gt"].get("buoi") or {}).get("so") or 0) if b else 0
    return so if 1 <= so <= len(chia_buoi(gt)) else buoi_cua(gt, max(0, nut_i)) + 1


def buoi_hien_tai(gt: dict, td: dict, ban: int = 0) -> int:
    """Buổi (1-based) học viên sẽ học / đang học theo tiến độ `td`; 0 = chưa học. MỘT chỗ cho web (`ds_hoc`)
    và chat (`list_lessons`) để hai nơi đọc ra cùng số. `ban` = bản giáo trình học viên sẽ nhận.

    «Đã học» = có lượt nói (mở phiên mà chưa nói gì chưa tính). Xong khoá → buổi cuối. Tiến độ ghim bản khác
    bản sẽ nhận → học lại từ đầu → buổi 1 (cùng luật `server._dung_buoi`).
    Cố ý KHÔNG xem buổi đang dở trong app (`so_buoi_dang`): học tiếp trong chat dựng buổi theo `nut_i`, không mở lại `buoi_dang`."""
    tong = len(chia_buoi(gt))
    if not tong or not td.get("luot"):
        return 0
    if td.get("xong"):
        return tong
    if (td.get("ban") or 0) != (ban or 0):
        return 1
    return buoi_cua(gt, int(td.get("nut_i") or 0)) + 1


def _cau(s: str | None) -> str:
    """Tình huống làm thành một câu có dấu kết (ghép giữa lời bot), rỗng thì rỗng."""
    s = (s or "").strip()
    return "" if not s else (s if s[-1] in ".!?…" else s + ".")


def _ban_sao(nut: dict, i: int, vai: str, gd: str, bot: str) -> dict:
    x = copy.deepcopy(nut)
    x.update({"id": f"{nut['id']}~{vai}", "giai_doan": gd, "bot": bot,
              "_vai": vai, "_goc": i, "_id_goc": nut["id"]})
    return x


def _tong_hop(id_: str, vai: str, gd: str, tinh_huong: str, bot: str, muc_tieu: str,
              chap_nhan: list[str], loi: list[str], ngu_lieu=None) -> dict:
    return {"id": id_, "giai_doan": gd, "tinh_huong": tinh_huong, "bot": bot, "muc_tieu": muc_tieu,
            "chap_nhan": chap_nhan, "loi_thuong_gap": loi, "ngu_lieu": ngu_lieu or [],
            "_vai": vai, "_goc": None, "_id_goc": None}


def _chao(xh: dict, tre_em: bool, so: int, tong: int, ten: str = "") -> dict:
    """`ten` = tên gọi của học viên (góp ý Khang: chào bằng tên tài khoản); thiếu thì chào bằng xưng hô."""
    hv = xh["hoc_vien"]
    goi = ten or hv
    if tre_em:
        # lời cố định cho người mới: ≤ 12 từ tiếng Việt (không kể câu mẫu tiếng Anh)
        return _tong_hop("chao", "chao", "S1", "Chào đầu buổi",
                         f"Chào {goi}! Mình học nhé. {hv.capitalize()} nói: Hello!",
                         "Hello!", ["Hi!", "Hello teacher!", "Hi teacher!"], ["Nói thiếu âm h đầu"])
    buoi = f"Buổi {so}/{tong}. " if tong > 1 else ""
    return _tong_hop("chao", "chao", "S1", "Chào đầu buổi, xác nhận sẵn sàng",
                     f"Chào {goi}! {buoi}Sẵn sàng thì {hv} nói: I'm ready!",
                     "I'm ready!", ["I am ready.", "Ready!", "I'm ready to start."],
                     ["Nói thành I ready, thiếu 'm", "Nuốt âm d cuối trong ready"])


def chao_lai(gb: dict, xh: dict, tre_em: bool, ten: str) -> None:
    """Dựng lại lời chào của buổi đang dở theo tên hiện tại (buổi dựng từ khuôn; giáo trình khuôn sẵn không có nút tổng hợp này)."""
    x = gb["nut"][0]
    if x["id"] == "chao" and x.get("_vai") == "chao" and gb.get("buoi"):
        gb["nut"][0] = _chao(xh, tre_em, gb["buoi"]["so"], gb["buoi"]["tong"], ten)


def _tu_moi(moi: list[dict], xh: dict, tre_em: bool) -> dict | None:
    """S4: đọc từ mẫu rồi YÊU CẦU ĐỌC LẠI (góp ý b). Lấy từ `ngu_lieu` của các câu mới; giáo trình
    cũ không có ngữ liệu thì đọc lại câu mới đầu tiên."""
    hv = xh["hoc_vien"]
    tu = []
    for n in moi:
        for m in n.get("ngu_lieu") or []:
            nd = (m.get("noi_dung") or "").strip()
            if nd and nd.lower() not in {t[0].lower() for t in tu}:
                tu.append((nd, (m.get("nghia") or "").strip()))
    tu = tu[:3]
    if tu:
        cum = ", ".join(t[0] for t in tu) + "."
        giai = "; ".join(f"{a} là {b}" if b else a for a, b in tu)
        bot = (f"Từ mới: {giai}. {hv.capitalize()} đọc lại: {cum}" if tre_em
               else f"Trước khi vào bài, mình làm quen từ mới: {giai}. {hv.capitalize()} đọc lại theo mình: {cum}")
        return _tong_hop("tu-moi", "tu_moi", "S4", "Đọc lại từ mẫu của buổi", bot, cum,
                         [", ".join(t[0] for t in tu), " ".join(t[0] for t in tu)],
                         ["Đọc lướt, nuốt âm cuối của từ", "Đặt trọng âm sai"],
                         [{"noi_dung": a, "nghia": b} for a, b in tu])
    if not moi:
        return None
    c = moi[0]["muc_tieu"]
    bot = (f"Câu mới: {c} {hv.capitalize()} đọc lại: {c}" if tre_em
           else f"Câu mới hôm nay là: {c} {hv.capitalize()} đọc lại theo mình: {c}")
    return _tong_hop("tu-moi", "tu_moi", "S4", "Đọc lại câu mẫu của buổi", bot, c,
                     list(moi[0].get("chap_nhan") or []), list(moi[0].get("loi_thuong_gap") or []),
                     list(moi[0].get("ngu_lieu") or []))


def _tong_ket(xh: dict, tre_em: bool, so_moi: int, so: int, tong: int, het_khoa: bool) -> dict:
    hv = xh["hoc_vien"]
    if tre_em:
        return _tong_hop("tong-ket", "tong_ket", "S8", "Tổng kết buổi",
                         f"Giỏi lắm! Hôm nay học {so_moi} câu. Chào tạm biệt nào: Goodbye!",
                         "Goodbye!", ["Bye!", "Bye bye!", "Goodbye teacher!"], ["Nói thiếu âm d giữa"])
    sau = ("Đây là buổi cuối của khoá." if het_khoa else f"Còn {tong - so} buổi nữa là xong khoá.") if tong > 1 else ""
    return _tong_hop("tong-ket", "tong_ket", "S8", "Tổng kết buổi, hẹn buổi sau",
                     f"Hôm nay {hv} đã học {so_moi} câu mới. {sau} Để kết buổi, {hv} nói: See you next time!".replace("  ", " "),
                     "See you next time!", ["See you next time.", "See you soon!", "See you later!"],
                     ["Nói thiếu next", "Nuốt âm t cuối trong next"])


def dung_buoi(gt: dict, nut_i: int, den_han: list[str] | None = None, xh: dict | None = None,
              tre_em: bool = False, ten: str = "") -> dict:
    """Giáo trình gốc + vị trí đang học + id câu đến hạn ôn → giáo trình của BUỔI này.

    `nut_i` là chỉ số câu đang học trong giáo trình gốc (tiến độ). `den_han` là id nút đến hạn ôn
    (kho.den_han_on); id lạ hoặc câu chưa học thì bỏ qua."""
    xh = xh or {"bot": "mình", "hoc_vien": "bạn"}
    nut = gt.get("nut") or []
    ds = chia_buoi(gt)
    if not ds:
        return {**gt, "nut": [], "buoi": {"so": 0, "tong": 0, "tu": 0, "den": 0, "het_khoa": True}}
    k = buoi_cua(gt, max(0, nut_i))
    a, b = ds[k]
    info = {"so": k + 1, "tong": len(ds), "tu": a, "den": b, "het_khoa": b >= len(nut)}
    if co_khuon_san(gt):
        out = copy.deepcopy(gt)
        for i, x in enumerate(out["nut"]):
            x.update({"_vai": "moi", "_goc": i, "_id_goc": x["id"]})
        out["buoi"] = info
        return out

    moi = [copy.deepcopy(x) for x in nut[a:b]]
    for j, x in enumerate(moi):
        x.update({"giai_doan": "S5", "_vai": "moi", "_goc": a + j, "_id_goc": x["id"]})
    ds_nut = [_chao(xh, tre_em, info["so"], info["tong"], ten)]
    hv = xh["hoc_vien"]
    if a > 0:                                           # S2: gợi nhớ câu cuối của buổi trước
        i = a - 1
        p = nut[i]
        ds_nut.append(_ban_sao(p, i, "goi_nho", "S2",
                               f"Nhớ lại buổi trước nhé. {_cau(p.get('tinh_huong'))} {hv.capitalize()} nói lại: {p['muc_tieu']}".replace("  ", " ")))
    chi_so = {x["id"]: i for i, x in enumerate(nut)}
    on = []
    for nid in den_han or []:                           # S3: câu đến hạn ôn, chỉ câu đã học
        i = chi_so.get(nid)
        if i is None or i >= a or (a > 0 and i == a - 1) or i in on:
            continue
        on.append(i)
        if len(on) >= SO_ON:
            break
    for i in on:
        p = nut[i]
        ds_nut.append(_ban_sao(p, i, "on", "S3", f"Ôn lại câu đã học: {p['muc_tieu']} {hv.capitalize()} nói lại nhé."))
    tm = _tu_moi(moi, xh, tre_em)
    if tm:
        ds_nut.append(tm)
    ds_nut += moi
    if moi and not tre_em:                              # S6: tình huống mở hơn (người lớn)
        p = nut[b - 1]
        ds_nut.append(_ban_sao(p, b - 1, "mo", "S6",
                               f"Giờ {hv} thử nói như ngoài đời: {_cau(p.get('tinh_huong'))} Gợi ý: {p['muc_tieu']}".replace("  ", " ")))
    chon = [a] if b - a == 1 else [a, b - 1]            # S7: ôn lại chủ đề vừa học
    for i in chon[:SO_KIEM]:
        p = nut[i]
        ds_nut.append(_ban_sao(p, i, "kiem", "S7",
                               f"Ôn lại phần vừa học. {_cau(p.get('tinh_huong'))} {hv.capitalize()} nói lại câu: {p['muc_tieu']}".replace("  ", " ")))
    ds_nut.append(_tong_ket(xh, tre_em, len(moi), info["so"], info["tong"], info["het_khoa"]))
    ket = gt.get("ket", "") if info["het_khoa"] else f"Xong buổi {info['so']}/{info['tong']}! Buổi sau mình học tiếp nhé."
    return {**{k_: v for k_, v in gt.items() if k_ != "nut"}, "nut": ds_nut, "ket": ket, "buoi": info}


def tim_nut(gt: dict, node_id: str, nut_i: int, xh: dict | None = None, tre_em: bool = False
            ) -> tuple[int, dict | None]:
    """Tìm nút theo id kể cả id của giáo trình buổi (MCP chấm câu không giữ giáo trình buổi).
    → (chỉ số GỐC hoặc -1 với nút tổng hợp, nút). Bản sao `<id>~<vai>` chấm như nút gốc."""
    goc = node_id.split("~", 1)[0]
    for i, x in enumerate(gt.get("nut") or []):
        if x["id"] == goc:
            return i, x
    if node_id in ID_TONG_HOP:
        b = dung_buoi(gt, nut_i, [], xh, tre_em)
        for x in b["nut"]:
            if x["id"] == node_id:
                return -1, x
    return -1, None


def vi_tri_goc(gt_buoi: dict, da_qua: set[int]) -> int:
    """`nut_i` để ghi tiến độ: câu MỚI đầu tiên của buổi chưa qua; qua hết → `buoi.den`.
    `da_qua` là tập `_goc` của các nút MỚI (S5) đã qua trong buổi."""
    info = gt_buoi.get("buoi") or {}
    for x in gt_buoi.get("nut") or []:
        if x.get("_vai") == "moi" and x.get("_goc") is not None and x["_goc"] not in da_qua:
            return x["_goc"]
    return info.get("den", 0)


def id_ghi(nut: dict) -> str:
    """Id ghi vào lượt / Leitner: id gốc với bản sao, id riêng với nút tổng hợp."""
    return nut.get("_id_goc") or nut["id"]


# ---------------------------------------------------------------- #245: mục tiêu của buổi cho chế độ NÓI CHUYỆN VỚI ROB

def chon_on(gt: dict, k: int, den_han: list[str] | None = None) -> int | None:
    """Chỉ số GỐC của câu ôn cho buổi `k` (0-based); buổi đầu (k = 0) hoặc giáo trình soạn sẵn khuôn → None.

    Thứ tự: (1) `on_tu` khai ở một câu mới của buổi (người soạn chọn ở /admin) và trỏ vào câu của buổi TRƯỚC đó;
    (2) câu đến hạn ôn theo Leitner (`kho.den_han_on`) trong buổi liền trước; (3) đến hạn trong các buổi trước nữa;
    (4) câu đầu của buổi liền trước. Luôn đúng MỘT câu cho mọi buổi ≥ 2."""
    ds = chia_buoi(gt)
    if k <= 0 or k >= len(ds) or co_khuon_san(gt):
        return None
    nut = gt.get("nut") or []
    a, b = ds[k]
    chi_so = {x["id"]: i for i, x in enumerate(nut)}
    for x in nut[a:b]:
        i = chi_so.get((x.get("on_tu") or "").strip()) if isinstance(x.get("on_tu"), str) else None
        if i is not None and i < a:
            return i
    pa, pb = ds[k - 1]
    han = [chi_so[h] for h in den_han or [] if h in chi_so]
    for i in han:
        if pa <= i < pb:
            return i
    for i in han:
        if i < pa:
            return i
    return pa


def muc_tieu_buoi(gt: dict, nut_i: int, den_han: list[str] | None = None, i_on: int | None = None) -> dict:
    """Giáo trình gốc + vị trí đang học → {buoi, muc_tieu}: danh sách mục tiêu của buổi cho chế độ nói chuyện.

    Buổi ≥ 2: câu ôn (`chon_on`) đứng ĐẦU, id `<id gốc>~on`, `_vai` «on», `_on_buoi` = số buổi (1-based) của câu gốc; rồi các
    câu mới của buổi (`chia_buoi`, id gốc, `_vai` «moi»). Ghi lượt/Leitner theo `id_ghi` như khuôn 8 giai đoạn — cùng schema nút,
    nên `mcp_hoc.cham` chấm được thẳng. KHÔNG thay `dung_buoi` (đường MCP/ChatGPT và trang học cũ vẫn dùng nó).
    `i_on`: chỉ số câu ôn đã ghim khi dựng buổi (-1 = không có câu ôn); None = chọn theo `chon_on`."""
    nut = gt.get("nut") or []
    ds = chia_buoi(gt)
    if not ds:
        return {"buoi": {"so": 0, "tong": 0, "tu": 0, "den": 0, "het_khoa": True}, "muc_tieu": []}
    k = buoi_cua(gt, max(0, nut_i))
    a, b = ds[k]
    info = {"so": k + 1, "tong": len(ds), "tu": a, "den": b, "het_khoa": b >= len(nut)}
    out = []
    if i_on is None:
        i_on = chon_on(gt, k, den_han)
    elif not 0 <= i_on < a:                      # ghim lệch (giáo trình đổi, -1) ⇒ không câu ôn
        i_on = None
    if i_on is not None:
        p = nut[i_on]
        x = _ban_sao(p, i_on, "on", "S3", p.get("bot") or "")
        x["_on_buoi"] = buoi_cua(gt, i_on) + 1
        out.append(x)
    for j, p in enumerate(nut[a:b]):
        x = copy.deepcopy(p)
        x.update({"_vai": "moi", "_goc": a + j, "_id_goc": p["id"]})
        out.append(x)
    return {"buoi": info, "muc_tieu": out}
