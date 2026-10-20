#!/usr/bin/env python3
"""Tách nền #FF00FF của ảnh/clip Gemini (docs/ANH-GEMINI.md) → <thư mục>/ra/:
   <ten>.png → PNG nền trong, cắt sát nhân vật, cạnh dài 512px
   <ten>.mp4 → WebP động nền trong, khung vuông bao trọn chuyển động, 360px, 20 fps, lặp mãi
Chỉ cần ffmpeg + Pillow. Chạy: python3 scripts/tach_nen_gemini.py mobile/assets/gemini [--chi <ten>]
Bản gốc ở repo AiiControl: aiicontrol/scripts/tach-nen-gemini.py — sửa một bên thì chép sang bên kia."""
import glob, os, subprocess, sys, tempfile
from PIL import Image

# chromakey: độ giống màu khoá và độ mềm mép. Hồng má (#FDA4AF) và cam (#F97316) còn xa #FF00FF nên giữ nguyên.
KHOA = "chromakey=0xFF00FF:0.30:0.10"
# Khử viền hồng tím còn sót ở mép: kéo kênh đỏ/lam về gần kênh lục ở chỗ bán trong suốt (geq chạy theo điểm ảnh).
KHU_VIEN = "geq=r='if(lt(alpha(X,Y),250),min(r(X,Y),g(X,Y)+40),r(X,Y))':g='g(X,Y)':b='if(lt(alpha(X,Y),250),min(b(X,Y),g(X,Y)+40),b(X,Y))':a='alpha(X,Y)'"
LOC = f"format=rgba,{KHOA},{KHU_VIEN}"


def chay(*lenh):
    subprocess.run(["ffmpeg", "-v", "error", "-y", *lenh], check=True)


def xoa_dau_sao(vao, ra):
    """Gemini đóng dấu sao ✦ ở góc phải dưới — phủ góc đó (10% ngang × 12% dọc) bằng nền #FF00FF để chromakey ăn luôn.
    Brief ảnh để cụm nhân vật cách góc này, kiểm bằng cách đếm điểm không phải hồng trong vùng trước khi phủ."""
    im = Image.open(vao).convert("RGB")
    w, h = im.size
    hop = (int(w * 0.90), int(h * 0.88), w, h)
    la = sum(1 for r, g, b in im.crop(hop).getdata() if g > r - 40)
    if la > 50:
        print(f"  ! {os.path.basename(vao)}: góc phải dưới có {la} điểm không phải nền — không phủ, xem lại ảnh")
        return vao
    im.paste((255, 0, 255), hop)
    im.save(ra)
    return ra


def anh(vao, ra):
    with tempfile.TemporaryDirectory() as t:
        tam = f"{t}/a.png"
        la_canh = os.path.basename(vao).startswith("canh-")
        if la_canh:
            vao = xoa_dau_sao(vao, f"{t}/goc.png")
        chay("-i", vao, "-vf", LOC, tam)
        im = Image.open(tam).convert("RGBA")
        hop = im.split()[3].point(lambda v: 255 if v > 24 else 0).getbbox()
        if hop:
            le = 12
            im = im.crop((max(0, hop[0] - le), max(0, hop[1] - le), min(im.width, hop[2] + le), min(im.height, hop[3] + le)))
        co = 1024 if la_canh else 512   # ảnh cảnh màn (docs/MASCOT-STYLE.md) giữ nét hơn
        im.thumbnail((co, co), Image.LANCZOS)
        im.save(ra, optimize=True)
    return im.size


def clip(vao, ra, co=360, fps=20):
    with tempfile.TemporaryDirectory() as t:
        # Lấy mẫu 16 khung đã tách nền để tìm hộp bao chuyển động, rồi cắt vuông quanh hộp đó.
        chay("-i", vao, "-vf", f"fps=4,{LOC}", f"{t}/k%02d.png")
        hop = None
        for p in sorted(glob.glob(f"{t}/k*.png")):
            b = Image.open(p).split()[3].point(lambda v: 255 if v > 24 else 0).getbbox()
            if b:
                hop = b if not hop else (min(hop[0], b[0]), min(hop[1], b[1]), max(hop[2], b[2]), max(hop[3], b[3]))
        w, h = Image.open(sorted(glob.glob(f"{t}/k*.png"))[0]).size
        if not hop:
            hop = (0, 0, w, h)
        canh = min(max(hop[2] - hop[0], hop[3] - hop[1]) + 24, w, h)
        cx, cy = (hop[0] + hop[2]) // 2, (hop[1] + hop[3]) // 2
        x = min(max(0, cx - canh // 2), w - canh)
        y = min(max(0, cy - canh // 2), h - canh)
        # ffmpeg Homebrew không có libwebp → xuất khung PNG nền trong rồi để Pillow ghép WebP động.
        chay("-i", vao, "-vf", f"fps={fps},{LOC},crop={canh}:{canh}:{x}:{y},scale={co}:{co}:flags=lanczos", f"{t}/f%04d.png")
        khung = [Image.open(p).convert("RGBA") for p in sorted(glob.glob(f"{t}/f*.png"))]
        khung[0].save(ra, "WEBP", save_all=True, append_images=khung[1:], duration=1000 // fps, loop=0, quality=72, method=4)
    return os.path.getsize(ra)


def main():
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    goc = sys.argv[1].rstrip("/")
    chi = sys.argv[sys.argv.index("--chi") + 1] if "--chi" in sys.argv else None
    os.makedirs(f"{goc}/ra", exist_ok=True)
    so = 0
    for p in sorted(glob.glob(f"{goc}/*.png") + glob.glob(f"{goc}/*.mp4")):
        ten, duoi = os.path.splitext(os.path.basename(p))
        if chi and ten != chi:
            continue
        if duoi == ".png":
            print(f"✓ ảnh {ten}.png → ra/{ten}.png {anh(p, f'{goc}/ra/{ten}.png')}")
        else:
            print(f"✓ clip {ten}.mp4 → ra/{ten}.webp {clip(p, f'{goc}/ra/{ten}.webp') // 1024} KB")
        so += 1
    print(f"{so} file" if so else "Chưa có ảnh/clip nào trong " + goc)
    ghi_bang_app(goc)


def ghi_bang_app(goc):
    """Ghi <app>/src/lib/anh-gemini.ts liệt kê file đã tách — Metro cần require() tĩnh, ảnh chưa có thì không có dòng."""
    lib = os.path.normpath(f"{goc}/../../src/lib")
    if not os.path.isdir(lib):
        return
    dong = []
    for p in sorted(glob.glob(f"{goc}/ra/*.png") + glob.glob(f"{goc}/ra/*.webp")):
        ten = os.path.splitext(os.path.basename(p))[0]
        dong.append(f'  "{ten}": require("{os.path.relpath(p, lib)}"),')
    with open(f"{lib}/anh-gemini.ts", "w") as f:
        f.write("// Tự sinh bởi scripts/tach_nen_gemini.py — đừng sửa tay. Tên → ảnh/clip Gemini đã tách nền.\n")
        f.write("export const ANH: Record<string, number> = {\n" + "\n".join(dong) + ("\n" if dong else "") + "};\n")
    print(f"✓ {os.path.relpath(lib)}/anh-gemini.ts: {len(dong)} file")


if __name__ == "__main__":
    main()
