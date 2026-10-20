// Xoá tài khoản ngay trong app (Apple 5.1.1(v)) — xoá phụ huynh, hồ sơ các con, tiến độ học.
import { useState } from "react";
import { Pressable, View } from "react-native";
import { goi } from "@/lib/api";
import { usePhien } from "@/lib/phien";
import { BaoLoi, Chu, Icon, M, Man, Nut, The, useLam } from "@/lib/ui";

export default function XoaTaiKhoan() {
  const { xoaKhoiMay } = usePhien();
  const [dongY, setDongY] = useState(false);
  const { lam, loi, dangChay } = useLam();
  return (
    <Man
      tieu="Xoá tài khoản" lv="trong-loi"
      day={<Nut loai="nguy" chu="Xoá vĩnh viễn" tat={!dongY} dangChay={dangChay} bam={() => lam(async () => { await goi("xoa-tai-khoan", { dongY: true }); await xoaKhoiMay(); })} />}
    >
      <The style={{ paddingVertical: 16, gap: 8 }}>
        <Chu kieu="sb">Sẽ bị xoá ngay và không khôi phục được:</Chu>
        {["Tài khoản phụ huynh và mọi cách đăng nhập", "Hồ sơ các con, khoá đang học và tiến độ", "Kết nối AiiRob trong ChatGPT/Claude — AI không còn đọc được giáo trình", "Lớp các con đã vào"].map((x) => (
          <View key={x} style={{ flexDirection: "row", gap: 8 }}><Chu mau={M.chu3}>•</Chu><Chu mau={M.chu2} style={{ flex: 1 }}>{x}</Chu></View>
        ))}
      </The>
      <Pressable onPress={() => setDongY(!dongY)} accessibilityRole="checkbox" accessibilityState={{ checked: dongY }} style={{ flexDirection: "row", gap: 12, alignItems: "center", paddingVertical: 8 }}>
        <View style={{ width: 24, height: 24, borderRadius: 8, borderWidth: 2, borderColor: dongY ? M.loi : M.vienO, backgroundColor: dongY ? M.loi : M.the, alignItems: "center", justifyContent: "center" }}>
          {dongY ? <Icon ten="tick" mau={M.tren} co={16} /> : null}
        </View>
        <Chu style={{ flex: 1 }}>Tôi hiểu và muốn xoá tài khoản.</Chu>
      </Pressable>
      <BaoLoi loi={loi} />
    </Man>
  );
}
