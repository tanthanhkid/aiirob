// Mascot robot AiiRob: tên tư thế → ảnh/clip Gemini đã tách nền (docs/ANH-GEMINI.md).
// Luật Thanh 20/10: hình nhân vật chỉ lấy từ ảnh Gemini, code chỉ làm chuyển động nhẹ. Ảnh chưa có thì màn đó không hiện mascot.
import { ANH } from "./anh-gemini";

export type LinhVat = "chao" | "chi" | "hoc" | "nghi" | "cho" | "xong" | "sao" | "so-tay" | "qua" | "ngu" | "trong-loi" | "cung-rua";
export type ClipLinhVat = "tho" | "chao" | "xong" | "nghi";

const FILE: Partial<Record<LinhVat, string>> = { chao: "rob-goc" };

export const anhLinhVat = (ten?: LinhVat): number | undefined => (ten ? ANH[FILE[ten] ?? ten] : undefined);
export const clipLinhVat = (ten?: ClipLinhVat): number | undefined => (ten ? ANH[`clip-${ten}`] : undefined);
