"""In gọn kết quả từ bench/kq-*.json để soạn KET-QUA.md."""
import json, pathlib, sys

H = pathlib.Path(__file__).resolve().parent


def load(n):
    p = H / f"kq-{n}.json"
    return json.loads(p.read_text()) if p.exists() else {}


if __name__ == "__main__":
    for w in (sys.argv[1:] or ["stt", "cls", "gen", "tts"]):
        d = load(w)
        print(f"\n===== {w} =====")
        for k, v in d.items():
            if v.get("loi"):
                print(f"{k}\n    LOI {v['loi'][:150]}")
                continue
            if w == "stt":
                print(f"{k}\n    {v['ms_med']} ms | WER_en {v['wer_en']} | WER_vi {v['wer_vi']}")
                for f, r in v["file"].items():
                    print(f"      {f:9s} {r['ms']:5d} w={r['wer']:.2f}  {r['txt'][:70]}")
            elif w == "cls":
                print(f"{k}\n    {v['ms_med']} ms | {v['dung']}/12 | định dạng {v.get('dinh_dang','?')}/12"
                      f" | {[c['hv'][:20]+'→'+c['doan']+'(≠'+c['that']+')' for c in v['ca'] if c['doan']!=c['that']]}")
            elif w == "gen":
                print(f"{k}\n    {v['ms_med']} ms | json_ok={v['hop_le']}")
                for kk, vv in v["json"].items():
                    print(f"      {kk}: {vv}")
            else:
                print(f"{k}\n    TTFB {v['ttfb']} | tổng {v['tong']}")
