// Đường dẫn không có trong app (#335): liên kết cũ / gõ thiếu chữ. Thay màn lỗi tiếng Anh mặc định của Expo Router.
import { View } from "react-native";
import { router } from "expo-router";
import { useNavigationState } from "expo-router/react-navigation";
import { NutTo } from "@/lib/bai-tap";
import { usePhien } from "@/lib/phien";
import { Chu, M, Man, Rob } from "@/lib/ui";

export default function KhongThayTrang() {
  const { ph } = usePhien();
  // Có màn trước đó? Đọc từ trạng thái ngăn xếp: `router.canGoBack()` gọi lúc vẽ lần đầu còn trả giá trị của màn trước ⇒ mất nút «Quay lại».
  const coTruoc = useNavigationState((s) => s.index > 0);
  // Bỏ chính màn này: bấm quay lại không rơi vào nó lần nữa. App đang mở sẵn bên dưới (chạm liên kết sai trên điện thoại) thì đóng màn này,
  // về gốc ngăn xếp rồi mới tới `duong`. Không dùng `dismissTo`: đang ở màn sâu (Trang học…) thì nó đặt thêm một bộ tab nữa lên trên màn đó.
  const ve = (duong: "/" | "/dang-nhap") => {
    if (!router.canDismiss()) return router.replace(duong);
    router.back();
    router.dismissAll();
    router.navigate(duong);
  };
  return (
    <Man day={
      <>
        <NutTo chu={ph ? "Về Các con" : "Về trang đăng nhập"} ic="phai" bam={() => ve(ph ? "/" : "/dang-nhap")} />
        {coTruoc ? <NutTo loai="vienTim" chu="Quay lại" bam={() => router.back()} /> : null}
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
