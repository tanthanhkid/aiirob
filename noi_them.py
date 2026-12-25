"""#350 — trò chuyện thêm sau khi nói xong mục tiêu của buổi: máy chủ giữ tiến trình, mỗi lượt giao L1 đúng một việc."""
import json
import logging
import re

import httpx

import giong_noi
import hoi_thoai

log = logging.getLogger("noi_them")
HAN = 18.0                           # m?t l?n g?i; h?t gi? th? k?t bu?i (app ch? t?i ?a 20 gi?y)
SCHEMA = {"type": "object", "additionalProperties": False, "required": ["noi", "nghia"],
          "properties": {"noi": {"type": "string"}, "nghia": {"type": "string"}}}
LUAT = """Bạn là Rob, bạn trò chuyện luyện {tieng} trong ứng dụng học. Người học từ 13 tuổi; khi nói tiếng Việt, bạn tự xưng «{bot}» và gọi người học là «{hv}».
Đây là phần trò chuyện thêm sau bài, chủ đề: {chu_de}.

Tài liệu của khoá:
{mp}

Câu người học đã tập hôm nay:
{cau}

Cách đáp: phản ứng đúng điều người học vừa nói, rồi làm đúng việc trong "viec". Tối đa 2 câu, dưới 200 ký tự, từ dễ ngang trình độ khoá, không biểu tượng.
Không hỏi lại điều người học đã trả lời. Người học bí hoặc nói tiếng Việt thì giúp bằng một câu tiếng Việt ngắn rồi hỏi tiếp bằng {tieng}.
Không hỏi thông tin riêng tư (địa chỉ, số điện thoại, tên trường). Chuyện nguy hiểm thì khuyên nói với người lớn.
Trả JSON: "noi" là lời Rob, "nghia" là nghĩa tiếng Việt của lời đó."""


def _viec(dem: int, muc: list[dict], can_on: list[str], cuoi: bool) -> str:
    if cuoi:
        return "Đây là lượt cuối: nhận lời người học rồi chào tạm biệt, không hỏi thêm."
    yeu = [m for m in muc if m["id_goc"] in can_on] or muc
    viec = ("Hỏi tiếp một câu về chi tiết người học vừa kể.",
            "Hỏi tiếp một câu về chi tiết người học vừa kể.",
            f"Hỏi một câu khiến người học phải dùng lại mẫu «{yeu[(dem // 4) % len(yeu)]['muc_tieu']}».",
            "Đổi vai: kể một câu ngắn về bạn rồi mời người học hỏi lại bạn.")
    return viec[dem % len(viec)]


def dap(sp: dict, st: dict, xh: dict, chu_de: str, ten: str, chu_gd: str, cuoi: bool) -> tuple[str, str] | None:
    """→ (lời Rob, nghĩa); None khi L1 hỏng hoặc hết lượt ⇒ người gọi kết buổi."""
    muc = st["muc"]
    an = lambda s: hoi_thoai.che(s, ten, "{ten}")  # noqa: E731
    ng = giong_noi.ngon_ngu_cau(sp.get("ten") or "", muc[0]["muc_tieu"], sp["ma"]) or "en"
    he = LUAT.format(tieng=hoi_thoai.TEN_TIENG.get(ng, "ngoại ngữ"), bot=xh["bot"], hv=xh["hoc_vien"], chu_de=chu_de or "bài hôm nay",
                     mp=(sp.get("master_prompt") or "")[:3000], cau="\n".join(f"- {m['muc_tieu']}" for m in muc))
    tin = json.dumps({"viec": _viec(st["them"]["dem"], muc, st["them"]["can_on"], cuoi),
                      "hoi_thoai": [{"ai": t["vai"], "loi": an(t["noi_dung"])} for t in st["tin"][-24:]]}, ensure_ascii=False)
    try:
        giu = hoi_thoai._giu_luot(chu_gd or st["them"]["hv"])
    except hoi_thoai.LoiHoiThoai:
        return None
    try:
        chu = hoi_thoai._goi_l1(he, tin, schema=SCHEMA, ten_schema="tro_chuyen", han=HAN, nghi=False)
        d = json.loads(chu[chu.find("{"):chu.rfind("}") + 1])
        noi = re.sub(r"\s+", " ", hoi_thoai._cat(d["noi"], 250))
        if not noi or hoi_thoai._co_lien_he(noi):
            raise ValueError("lời không dùng được")
        return noi.replace("{ten}", ten or "bạn"), hoi_thoai._cat(d.get("nghia"), 250).replace("{ten}", ten or "bạn")
    except (httpx.HTTPError, hoi_thoai._SaiDang, ValueError, KeyError, TypeError) as e:
        log.warning("L1 trò chuyện thêm hỏng: %s", type(e).__name__)
        hoi_thoai._tra_luot(giu)
        return None
