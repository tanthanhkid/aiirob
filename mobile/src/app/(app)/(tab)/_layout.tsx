import { Tabs } from "expo-router";
import { Platform, useWindowDimensions, View } from "react-native";
import { useSafeAreaInsets } from "react-native-safe-area-context";
import { NutHoTro } from "@/lib/nut-ho-tro";
import { F, Icon, M, type TenIcon } from "@/lib/ui";

const TAB: [string, string, TenIcon][] = [["index", "Các con", "nha"], ["hoc", "Học", "sach"], ["cai-dat", "Cài đặt", "banhrang"]];

export default function Tab() {
  const tren = useSafeAreaInsets();
  // Màn hẹp hơn 390: nút chat vào hẳn thanh tab, không đè hàng/nút nào ở mọi vị trí cuộn (#308).
  const { width, fontScale } = useWindowDimensions();
  const hep = width < 390;
  // Thanh mặc định cao 49 chỉ chừa 10 cho dòng chữ cao 16 ⇒ chữ bị cắt. Cao = lề 10 + icon 28 + dòng chữ + viền 1. Chữ lớn theo máy tới 1,5×
  // (hơn nữa thì không vừa ba tab ở 320); iOS giữ cỡ chữ, nhấn giữ tab để xem nhãn lớn như thanh tab của hệ thống.
  const co = Platform.OS === "ios" ? 1 : Math.min(Math.max(fontScale, 1), 1.5);
  const dong = Math.ceil(17 * co), cao = 39 + dong;
  return (
    <View style={{ flex: 1 }}>
    <Tabs
      screenOptions={{
        tabBarActiveTintColor: M.chinh, tabBarInactiveTintColor: M.chu3, tabBarAllowFontScaling: false,
        tabBarLabelStyle: { fontFamily: F.m, fontSize: 12 * co, lineHeight: dong },
        headerShown: false, sceneStyle: { backgroundColor: M.nen }, tabBarStyle: { backgroundColor: M.the, borderTopColor: M.vien, height: cao + tren.bottom, ...(hep ? { paddingRight: 64 } : null) },
      }}
    >
      {TAB.map(([ten, chu, ic]) => (
        <Tabs.Screen key={ten} name={ten} options={{ title: chu, tabBarIcon: ({ color }) => <Icon ten={ic} mau={String(color)} co={24} /> }} />
      ))}
    </Tabs>
    <NutHoTro nho={hep} duoi={tren.bottom + (hep ? (cao - 44) / 2 : cao + 16)} />
    </View>
  );
}
