import { Tabs } from "expo-router";
import { useWindowDimensions, View } from "react-native";
import { useSafeAreaInsets } from "react-native-safe-area-context";
import { NutHoTro } from "@/lib/nut-ho-tro";
import { F, Icon, M, type TenIcon } from "@/lib/ui";

const TAB: [string, string, TenIcon][] = [["index", "Các con", "nha"], ["hoc", "Học", "sach"], ["cai-dat", "Cài đặt", "banhrang"]];

export default function Tab() {
  const tren = useSafeAreaInsets();
  // Màn hẹp hơn 390: nút chat vào hẳn thanh tab, không đè hàng/nút nào ở mọi vị trí cuộn (#308).
  const hep = useWindowDimensions().width < 390;
  return (
    <View style={{ flex: 1 }}>
    <Tabs
      screenOptions={{
        tabBarActiveTintColor: M.chinh, tabBarInactiveTintColor: M.chu3, tabBarLabelStyle: { fontFamily: F.m, fontSize: 12 },
        headerShown: false, sceneStyle: { backgroundColor: M.nen }, tabBarStyle: { backgroundColor: M.the, borderTopColor: M.vien, ...(hep ? { paddingRight: 64 } : null) },
      }}
    >
      {TAB.map(([ten, chu, ic]) => (
        <Tabs.Screen key={ten} name={ten} options={{ title: chu, tabBarIcon: ({ color }) => <Icon ten={ic} mau={String(color)} co={24} /> }} />
      ))}
    </Tabs>
    <NutHoTro nho={hep} duoi={hep ? tren.bottom + 2 : tren.bottom + 49 + 16} />
    </View>
  );
}
