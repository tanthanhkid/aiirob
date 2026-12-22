// #302 Nhãn nút vào học của MỘT khoá — nơi duy nhất quyết định chữ, dùng ở Trang học và Hồ sơ con (cùng trạng thái ⇒ cùng chữ).
// Kiểm: node --test src/lib/nhan-hoc.test.mjs
import type { Khoa } from "@/lib/api";

/** Chưa học buổi nào «Học» · đang học dở «Học tiếp» · đã xong khoá «Ôn». Xét `xong` trước: khoá xong thì cũng `daHoc`. */
export function nhanHoc(k: Pick<Khoa, "daHoc" | "xong">): "Học" | "Học tiếp" | "Ôn" {
  if (k.xong) return "Ôn";
  return k.daHoc ? "Học tiếp" : "Học";
}

/** Nhãn cho trình đọc màn hình: chứa đúng chữ trên nút (WCAG 2.5.3) — «Na ôn Khách sạn». */
export const docNhanHoc = (ten: string, k: Pick<Khoa, "ten" | "daHoc" | "xong">) => `${ten} ${nhanHoc(k).toLowerCase()} ${k.ten}`;
