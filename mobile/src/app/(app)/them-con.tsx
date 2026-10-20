// Thêm một hoặc nhiều con một lần ("Na, Bin") — không đổi con đang học.
import { useState } from "react";
import { router } from "expo-router";
import { goi } from "@/lib/api";
import { khiVui } from "@/lib/ho-tro";
import { BaoLoi, Chu, M, Man, Nut, ONhap, useLam } from "@/lib/ui";

export default function ThemCon() {
  const [ten, setTen] = useState("");
  const { lam, loi, dangChay, setLoi } = useLam();
  const gui = () => ten.trim() && lam(async () => {
    const r = await goi<{ moi: { id: string }[]; loi: string[] }>("con", { ten });
    if (r.loi.length) { setLoi(r.loi.join("; ")); return; }
    khiVui();
    if (router.canGoBack()) router.back(); else router.replace("/");
  });
  return (
    <Man tieu="Thêm con" phu="Mỗi con một hồ sơ, khoá và tiến độ riêng." lv="chi" day={<Nut chu="Thêm" tat={!ten.trim()} dangChay={dangChay} bam={gui} />}>
      <ONhap nhan="Tên các con (cách nhau dấu phẩy)" value={ten} onChangeText={setTen} placeholder="VD: Na, Bin" maxLength={200} autoFocus onSubmitEditing={gui} />
      <BaoLoi loi={loi} />
      <Chu co={14} mau={M.chu3}>Con không cần tài khoản: chạm tên con ở tab Học là con vào đúng bài của mình.</Chu>
    </Man>
  );
}
