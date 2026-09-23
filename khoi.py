"""Master Prompt tách 10 khối ngữ nghĩa, kế thừa hai tầng (ALP-SCHEMA-001 mục 3.6).

Vì sao không để master prompt là một chuỗi text: ba sản phẩm đang có chép lại giọng điệu,
phạm vi và ràng buộc an toàn ba lần. Sửa một điều chung phải sửa ba chỗ, và không gì bảo
đảm ba chỗ còn giống nhau. Tách khối cho phép viết một lần ở cấp NHÓM (L1) rồi từng sản
phẩm (L2) chỉ ghi đè đúng phần khác.

**BR-05 là lý do chính module này tồn tại.** `HARD_CONSTRAINTS` và `SAFETY` bắt buộc `LOCK`,
tức cấp sản phẩm không ghi đè được. Không có nó thì admin viết gì vào master prompt cũng
thành luật, kể cả thứ phá đúng ràng buộc an toàn — và hỏng theo kiểu không ai thấy, vì bài
sinh ra vẫn đúng schema.
"""

# Thứ tự này là thứ tự dựng prompt, không phải bảng chữ cái: vai trò trước, hợp đồng đầu ra
# sau cùng — LLM bám phần cuối prompt chặt hơn.
LOAI = ("ROLE", "OBJECTIVE", "SCOPE", "PEDAGOGY", "TONE",
        "LANGUAGE_POLICY", "HARD_CONSTRAINTS", "FALLBACK", "SAFETY", "OUTPUT_CONTRACT")

TEN = {
    "ROLE": "Vai trò", "OBJECTIVE": "Mục tiêu", "SCOPE": "Phạm vi",
    "PEDAGOGY": "Phương pháp sư phạm", "TONE": "Giọng điệu",
    "LANGUAGE_POLICY": "Chính sách ngôn ngữ", "HARD_CONSTRAINTS": "Ràng buộc cứng",
    "FALLBACK": "Xử lý khi bí", "SAFETY": "An toàn", "OUTPUT_CONTRACT": "Hợp đồng đầu ra",
}

KE_THUA = ("INHERIT", "OVERRIDE", "LOCK")
PHAI_KHOA = ("HARD_CONSTRAINTS", "SAFETY")       # BR-05


def khoi_rong(loai: str, noi_dung="", ke_thua=None) -> dict:
    return {"loai": loai, "noi_dung": noi_dung,
            "ke_thua": ke_thua or ("LOCK" if loai in PHAI_KHOA else "OVERRIDE")}


def kiem(ds, cap="L1") -> list[str]:
    """Danh sách lỗi của một bộ khối. Rỗng = dùng được."""
    loi = []
    if not isinstance(ds, list):
        return ["bộ khối phải là danh sách"]
    thay = set()
    for i, k in enumerate(ds, 1):
        if not isinstance(k, dict):
            loi.append(f"khối thứ {i}: không phải object")
            continue
        lo = (k.get("loai") or "").strip().upper()
        if lo not in LOAI:
            loi.append(f"khối thứ {i}: `loai` «{lo}» không thuộc {'/'.join(LOAI)}")
            continue
        if lo in thay:
            loi.append(f"khối `{lo}` khai hai lần")
        thay.add(lo)
        kt = (k.get("ke_thua") or "").strip().upper()
        if kt not in KE_THUA:
            loi.append(f"khối `{lo}`: `ke_thua` «{kt}» không thuộc {'/'.join(KE_THUA)}")
        elif lo in PHAI_KHOA and kt != "LOCK":
            loi.append(f"khối `{lo}` phải là LOCK (BR-05) — khối an toàn không được cấp dưới ghi đè")
        if kt != "INHERIT" and not (k.get("noi_dung") or "").strip():
            loi.append(f"khối `{lo}`: {kt} mà nội dung rỗng — không ghi đè bằng khoảng trắng được")
    if cap == "L1":
        thieu = [l for l in PHAI_KHOA if l not in thay]
        if thieu:
            loi.append(f"tầng nhóm thiếu khối bắt buộc {', '.join(thieu)}")
    return loi


def hop_nhat(l1, l2) -> tuple[list[dict], list[str]]:
    """Khối nhóm + khối sản phẩm → (bộ khối cuối, ghi chú vì sao mỗi khối ra như vậy).

    Luật: L1 `LOCK` thì L2 không đụng được, dù L2 khai gì. Ngoài ra L2 `OVERRIDE` thì thắng,
    `INHERIT` thì nhường. Ghi chú trả kèm để admin nhìn thấy khối nào đến từ đâu — không có
    nó thì kế thừa là hộp đen, và hộp đen thì không ai dám sửa.
    """
    m1 = {(k.get("loai") or "").upper(): k for k in (l1 or []) if isinstance(k, dict)}
    m2 = {(k.get("loai") or "").upper(): k for k in (l2 or []) if isinstance(k, dict)}
    ra, chu = [], []
    for lo in LOAI:
        a, b = m1.get(lo), m2.get(lo)
        if a and (a.get("ke_thua") or "").upper() == "LOCK":
            if b and (b.get("noi_dung") or "").strip() and (b.get("ke_thua") or "").upper() != "INHERIT":
                chu.append(f"{lo}: L2 bị BỎ QUA — nhóm đã khoá khối này (BR-05)")
            else:
                chu.append(f"{lo}: từ nhóm (khoá)")
            ra.append({**a, "tu": "L1", "khoa": True})
            continue
        if b and (b.get("ke_thua") or "").upper() != "INHERIT" and (b.get("noi_dung") or "").strip():
            ra.append({**b, "tu": "L2", "khoa": False})
            chu.append(f"{lo}: từ sản phẩm (ghi đè)")
        elif a and (a.get("noi_dung") or "").strip():
            ra.append({**a, "tu": "L1", "khoa": False})
            chu.append(f"{lo}: từ nhóm (kế thừa)")
    return ra, chu


def thanh_van(ds) -> str:
    """Bộ khối → đoạn văn đưa vào prompt sinh bài."""
    return "\n\n".join(f"[{TEN.get(k['loai'], k['loai'])}]\n{(k.get('noi_dung') or '').strip()}"
                       for k in ds if (k.get("noi_dung") or "").strip())


def tu_chuoi(s: str) -> list[dict]:
    """Master prompt dạng chuỗi cũ → một bộ khối tối thiểu.

    Tương thích ngược, và cố ý KHÔNG đoán: chuỗi cũ là văn xuôi tự do, cắt nó thành 10 khối
    bằng máy chỉ tạo ra những khối sai chỗ mà trông như thật. Nó vào đúng một khối `SCOPE`,
    phần còn lại kế thừa từ nhóm.
    """
    return [khoi_rong("SCOPE", (s or "").strip(), "OVERRIDE")] if (s or "").strip() else []
