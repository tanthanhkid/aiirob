// Hồ sơ của con (#282, Bàn ph-them-con): mỗi lần thêm MỘT con — không đổi con đang học. Đã chốt KHÔNG lưu ảnh
// thật của trẻ (hình đại diện là chữ cái đầu, đổi sang hình vui ở Sửa hồ sơ). Năm sinh trên Bàn chưa làm: chờ chốt việc thu dữ liệu của trẻ.
import { useState } from "react";
import { KeyboardAvoidingView, Platform, View } from "react-native";
import { router } from "expo-router";
import { goi } from "@/lib/api";
import { khiVui } from "@/lib/ho-tro";
import { Avt, BaoLoi, Chu, M, Man, Nut, ONhap, The, TinhTrang, useLam } from "@/lib/ui";

/** Máy chủ tách «Na, Bin» / «Na và Bin» thành nhiều hồ sơ (cho app cũ) — nhận ra trước để báo, không gửi. Cùng luật `mcp_hoc.tach_ten`. */
const nhieuTen = (s: string) => s.normalize("NFC").split(/[,;+&/]|\s(?:và|va|and)\s/i).filter((x) => x.replace(/[\s.]/g, "")).length > 1;

export default function ThemCon() {
  const [ten, setTen] = useState("");
  const [nangBac, setNangBac] = useState<{ ten: string; bac: number | null } | null>(null);   // vừa thêm mà vượt bậc gói App Store
  const { lam, loi, matMang, dangChay, setLoi } = useLam();
  const ve = () => { if (router.canGoBack()) router.back(); else router.replace("/"); };
  const goiTen = ten.trim().replace(/\s+/g, " ");
  const nhieu = nhieuTen(ten);
  const gui = () => goiTen && !nhieu && !dangChay && lam(async () => {
    const r = await goi<{ moi: { id: string; ten: string }[]; loi: string[]; canNangBac?: boolean; bacApple?: number | null }>("con", { ten: goiTen });
    if (r.loi.length) { setLoi(r.loi.join("; ")); return; }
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
    <KeyboardAvoidingView style={{ flex: 1 }} behavior={Platform.OS === "ios" ? "padding" : undefined} keyboardVerticalOffset={Platform.OS === "ios" ? 100 : 0}>
      <Man tieu="Hồ sơ của con" day={<Nut chu={goiTen && !nhieu && goiTen.length <= 20 ? `Lưu hồ sơ của ${goiTen}` : "Lưu hồ sơ"} tat={!goiTen || nhieu} dangChay={dangChay} bam={gui} />}>
        <View style={{ alignItems: "center", paddingVertical: 8 }}><Avt ten={goiTen || "?"} mau={M.chinh} co={96} /></View>
        <ONhap nhan="Tên con" value={ten} onChangeText={(t) => { setTen(t); setLoi(null); }} placeholder="VD: Na" maxLength={60} autoFocus onSubmitEditing={gui} />
        {nhieu ? <BaoLoi loi="Mỗi lần thêm một con — lưu xong rồi thêm con tiếp theo nhé." />
          : <Chu co={14} mau={M.chu3}>Rob sẽ gọi con bằng tên này khi học.</Chu>}
        <BaoLoi loi={loi} matMang={matMang} />
        <The style={{ paddingVertical: 16, gap: 4, backgroundColor: M.chinhSoft }}>
          <Chu kieu="sb">Chưa cần chọn lớp</Chu>
          <Chu co={14} mau={M.chu2}>Phụ huynh chọn khoá học cho {nhieu ? "con" : goiTen || "con"} ở bước sau.</Chu>
        </The>
      </Man>
    </KeyboardAvoidingView>
  );
}
