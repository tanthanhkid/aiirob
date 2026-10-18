"""Nạp ảnh minh hoạ onboarding: scripts/nap_minh_hoa.py <thư mục ảnh gốc>

Mỗi tệp <mã>.png|jpg|webp (mã như trong minh_hoa.py: cg-1, cl-2, ob-xong…) → cắt 4:3 giữa ảnh, thu về 1200×900,
nén webp tới khi < 150 KB → lp/mh-<mã>.webp; rồi ghi lại tập `CO` trong minh_hoa.py."""
import pathlib
import re
import sys

from PIL import Image

GOC = pathlib.Path(__file__).resolve().parent.parent
TRAN = 150 * 1024
MA = re.compile(r"^(cg|cl|cc|cx|oc|kh)-\d$|^(ob-ai-hoc|ob-cho|ob-chon-khoa|ob-xong|gv-khoa-nhap|qt-gui)$")


def nen(src: pathlib.Path, dst: pathlib.Path) -> int:
    im = Image.open(src).convert("RGB")
    w, h = im.size
    if w / h > 4 / 3:
        nw = int(h * 4 / 3); im = im.crop(((w - nw) // 2, 0, (w - nw) // 2 + nw, h))
    else:
        nh = int(w * 3 / 4); im = im.crop((0, (h - nh) // 2, w, (h - nh) // 2 + nh))
    im = im.resize((1200, 900), Image.LANCZOS)
    for q in (82, 76, 70, 64, 58, 50, 42):
        im.save(dst, "WEBP", quality=q, method=6)
        if dst.stat().st_size < TRAN:
            break
    else:
        im.resize((960, 720), Image.LANCZOS).save(dst, "WEBP", quality=60, method=6)
    return dst.stat().st_size


def main(thu_muc: str):
    co = set()
    for p in sorted(pathlib.Path(thu_muc).iterdir()):
        if p.suffix.lower() not in (".png", ".jpg", ".jpeg", ".webp") or not MA.match(p.stem):
            continue
        n = nen(p, GOC / "lp" / f"mh-{p.stem}.webp")
        co.add(p.stem)
        print(f"{p.stem}: {n // 1024} KB")
    co |= {f.stem[3:] for f in (GOC / "lp").glob("mh-*.webp")}
    mh = GOC / "minh_hoa.py"
    s = mh.read_text()
    s = re.sub(r"^CO: set\[str\] = .*$", "CO: set[str] = {" + ", ".join(f'"{m}"' for m in sorted(co)) + "}",
               s, count=1, flags=re.M)
    mh.write_text(s)
    print("CO =", sorted(co))


if __name__ == "__main__":
    main(sys.argv[1])
