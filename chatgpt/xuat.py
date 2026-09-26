"""Chụp các sản phẩm ĐÃ XUẤT BẢN thành `chatgpt/du_lieu/san_pham.json` để gói lên Vercel.

Chạy trên máy có `du_lieu/` (máy admin), trước mỗi lần deploy:

    .venv/bin/python chatgpt/xuat.py

Vì sao là ảnh chụp chứ không đọc thẳng `du_lieu/`: Vercel chỉ đọc được file, không ghi, và
chỉ nhận thư mục `chatgpt/`. Nên admin xuất bản bài mới thì phải chạy lại script này rồi
deploy lại — học viên ChatGPT KHÔNG tự thấy bài mới như học viên trang web.

Gói MỌI bản đã chụp của mỗi sản phẩm, không chỉ bản mới nhất: người đang học dở bản 1 phải
học tiếp bản 1 (luật ghim bản của `kho.giao_trinh_cho`), dù admin đã xuất bản bản 2.
"""
import json
import pathlib
import sys
import time

GOC = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(GOC))

import kho   # noqa: E402
import khoi  # noqa: E402

RA = pathlib.Path(__file__).resolve().parent / "du_lieu" / "san_pham.json"

# Chỉ những trường ChatGPT cần để dạy. Bỏ `tinh_huong` "ĐÃ SỬA TAY — …" thì không được:
# đó là nhãn admin tự ghi, nhưng nó vẫn là tình huống của nút.
TRUONG_NUT = ("id", "tinh_huong", "bot", "muc_tieu", "chap_nhan", "loi_thuong_gap", "ngu_lieu")


def gon(gt: dict) -> dict:
    return {"ten": gt.get("ten", ""), "ket": gt.get("ket", ""),
            "nut": [{k: n[k] for k in TRUONG_NUT if n.get(k)} for n in gt.get("nut") or []]}


def chup() -> dict:
    ds = []
    for tom in kho.ds_san_pham(chi_xuat_ban=True):
        sp = kho.doc_sp(tom["ma"])
        if not sp or not (sp.get("giaotrinh") or {}).get("nut"):
            continue
        moi = kho.bao_dam_ban(sp)
        ban = {}
        for n in range(1, moi + 1):
            anh = kho.doc_ban(sp["ma"], n)
            if anh:
                ban[str(n)] = gon(anh["giaotrinh"])
        ban[str(moi)] = gon(sp["giaotrinh"])   # bản sống = bản mới nhất đã xuất bản
        bo, _ = kho.khoi_cho(sp)
        ds.append({"ma": sp["ma"], "ten": sp.get("ten") or sp["ma"], "ban_moi": moi,
                   "master_prompt": khoi.thanh_van(bo), "ban": ban})
    return {"xuat_luc": time.strftime("%Y-%m-%d %H:%M:%S"), "san_pham": ds}


if __name__ == "__main__":
    d = chup()
    RA.parent.mkdir(parents=True, exist_ok=True)
    RA.write_text(json.dumps(d, ensure_ascii=False, indent=1))
    for sp in d["san_pham"]:
        print(f"{sp['ma']:<12} bản {sp['ban_moi']} | {len(sp['ban'][str(sp['ban_moi'])]['nut'])} nút | {sp['ten']}")
    print(f"→ {RA.relative_to(GOC)} ({len(d['san_pham'])} sản phẩm)")
