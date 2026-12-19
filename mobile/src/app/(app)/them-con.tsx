// Thêm một hoặc nhiều con một lần ("Na, Bin") — không đổi con đang học.
import { useState } from "react";
import { router } from "expo-router";
import { goi } from "@/lib/api";
import { khiVui } from "@/lib/ho-tro";
import { BaoLoi, Chu, M, Man, Nut, ONhap, TinhTrang, useLam } from "@/lib/ui";

export default function ThemCon() {
  const [ten, setTen] = useState("");
  const [nangBac, setNangBac] = useState<{ ten: string; bac: number | null } | null>(null);   // vừa thêm mà vượt bậc gói App Store
  const { lam, loi, dangChay, setLoi } = useLam();
  const ve = () => { if (router.canGoBack()) router.back(); else router.replace("/"); };
  const gui = () => ten.trim() && lam(async () => {
    const r = await goi<{ moi: { id: string; ten: string }[]; loi: string[]; canNangBac?: boolean; bacApple?: number | null }>("con", { ten });
    // Thêm được một phần: nói rõ ai đã thêm, ai chưa và vì sao — để ô chỉ còn tên chưa thêm được.
    if (r.loi.length) {
      setLoi((r.moi.length ? `Đã thêm ${r.moi.map((x) => x.ten).join(", ")}. ` : "") + `Chưa thêm được: ${r.loi.join("; ")}`);
      if (r.moi.length) { void khiVui(); setTen(""); }
      return;
    }
    void khiVui();
    // Không chặn thêm con (master 21/10); vượt bậc gói App Store thì ở lại báo rõ trước khi về.
    if (r.canNangBac) { setNangBac({ ten: r.moi.map((x) => x.ten).join(", "), bac: r.bacApple ?? null }); setTen(""); return; }
    ve();
  });
  if (nangBac) {
    return (
      <Man tieu="Đã thêm con" lv="chi" day={<Nut chu="Xem gói" bam={() => router.replace("/goi")} />}>
        <TinhTrang lv="trong-loi" so={nangBac.bac ? `Gói cho ${nangBac.bac} con` : undefined}
          chu={`Đã thêm ${nangBac.ten}. Gói App Store của nhà mình chỉ cho tối đa ${nangBac.bac ?? "ít"} con nên con vượt bậc chưa có Premium — cần nâng bậc gói.`} />
        <Nut loai="nhat" chu="Để sau" bam={ve} />
      </Man>
    );
  }
  return (
    <Man tieu="Thêm con" phu="Mỗi con một hồ sơ, khoá và tiến độ riêng." lv="chi" day={<Nut chu="Thêm" tat={!ten.trim()} dangChay={dangChay} bam={gui} />}>
      <ONhap nhan="Tên các con (cách nhau dấu phẩy)" value={ten} onChangeText={setTen} placeholder="VD: Na, Bin" maxLength={200} autoFocus onSubmitEditing={gui} />
      <BaoLoi loi={loi} />
      <Chu co={14} mau={M.chu3}>Con không cần tài khoản: chạm tên con ở tab Học là con vào đúng bài của mình.</Chu>
    </Man>
  );
}
