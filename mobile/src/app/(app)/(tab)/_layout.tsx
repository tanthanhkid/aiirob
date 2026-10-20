import { Tabs } from "expo-router";
import { View } from "react-native";
import { useSafeAreaInsets } from "react-native-safe-area-context";
import { NutHoTro } from "@/lib/nut-ho-tro";
import { F, Icon, M, type TenIcon } from "@/lib/ui";

const TAB: [string, string, TenIcon][] = [["index", "Các con", "nha"], ["ket-noi", "Kết nối AI", "lap_lanh"], ["cai-dat", "Cài đặt", "banhrang"]];

export default function Tab() {
  const tren = useSafeAreaInsets();
  return (
    <View style={{ flex: 1 }}>
    <Tabs
      screenOptions={{
        tabBarActiveTintColor: M.chinh, tabBarInactiveTintColor: M.chu3, tabBarLabelStyle: { fontFamily: F.m, fontSize: 11 },
        headerShown: false, sceneStyle: { backgroundColor: M.nen }, tabBarStyle: { backgroundColor: M.the, borderTopColor: M.vien },
      }}
    >
      {TAB.map(([ten, chu, ic]) => (
        <Tabs.Screen key={ten} name={ten} options={{ title: chu, tabBarIcon: ({ color }) => <Icon ten={ic} mau={String(color)} co={24} /> }} />
      ))}
    </Tabs>
    <NutHoTro duoi={tren.bottom + 49 + 16} />
    </View>
  );
}
