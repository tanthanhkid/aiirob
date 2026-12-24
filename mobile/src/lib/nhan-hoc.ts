// #302 Nhãn nút vào học của MỘT khoá — nơi duy nhất quyết định chữ: Trang học, Hồ sơ con (`nhanHoc`), thẻ con ở tab Các con (`nhanHocThe`).
// Kiểm: node --test src/lib/nhan-hoc.test.mjs
import type { Khoa } from "@/lib/api";

/** Chưa học buổi nào «Học» · đang học dở «Học tiếp» · đã xong khoá «Ôn». Xét `xong` trước: khoá xong thì cũng `daHoc`. */
export function nhanHoc(k: Pick<Khoa, "daHoc" | "xong">): "Học" | "Học tiếp" | "Ôn" {
  if (k.xong) return "Ôn";
  return k.daHoc ? "Học tiếp" : "Học";
}

/** Thẻ con ở tab Các con (#330): «Bắt đầu» · «Học tiếp» · «Ôn lại». */
export function nhanHocThe(k: Pick<Khoa, "daHoc" | "xong">): "Bắt đầu" | "Học tiếp" | "Ôn lại" {
  if (k.xong) return "Ôn lại";
  return k.daHoc ? "Học tiếp" : "Bắt đầu";
}

/** Nhãn cho trình đọc màn hình: chứa đúng chữ trên nút (WCAG 2.5.3) — «Na ôn Khách sạn». */
export const docNhanHoc = (ten: string, k: Pick<Khoa, "ten" | "daHoc" | "xong">) => `${ten} ${nhanHoc(k).toLowerCase()} ${k.ten}`;
export const docNhanHocThe = (ten: string, k: Pick<Khoa, "ten" | "daHoc" | "xong">) => `${ten} ${nhanHocThe(k).toLowerCase()} ${k.ten}`;
