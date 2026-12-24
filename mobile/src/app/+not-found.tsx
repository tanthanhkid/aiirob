// Đường dẫn không có trong app (#335): liên kết cũ / gõ thiếu chữ. Thay màn lỗi tiếng Anh mặc định của Expo Router.
import { View } from "react-native";
import { router } from "expo-router";
import { NutTo } from "@/lib/bai-tap";
import { usePhien } from "@/lib/phien";
import { Chu, M, Man, Rob } from "@/lib/ui";

export default function KhongThayTrang() {
  const { ph } = usePhien();
  // Bỏ chính màn này: bấm quay lại không rơi vào nó lần nữa. App đang mở sẵn bên dưới (chạm liên kết sai trên điện thoại) thì lùi về đó
  // thay vì dựng thêm một bản app thứ hai bằng `replace`.
  const ve = (duong: "/" | "/dang-nhap") => (router.canDismiss() ? router.dismissTo(duong) : router.replace(duong));
  return (
    <Man day={
      <>
        <NutTo chu={ph ? "Về Các con" : "Về trang đăng nhập"} ic="phai" bam={() => ve(ph ? "/" : "/dang-nhap")} />
        {router.canGoBack() ? <NutTo loai="vienTim" chu="Quay lại" bam={() => router.back()} /> : null}
      </>
    }>
      <View style={{ alignItems: "center", gap: 8, paddingTop: 24 }}>
        <Rob ten="sao" co={128} />
        <Chu kieu="b" co={24} style={{ textAlign: "center" }}>Không tìm thấy trang này</Chu>
        <Chu co={16} mau={M.chu2} style={{ textAlign: "center" }}>Đường dẫn có thể đã cũ hoặc gõ thiếu chữ.</Chu>
      </View>
    </Man>
  );
}
