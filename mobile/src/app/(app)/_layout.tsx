import type { ComponentType } from "react";
import { Platform } from "react-native";
import { Stack } from "expo-router";
import { F, M } from "@/lib/ui";

// Bộ nghe giao dịch App Store dở cho cả vòng đời app (lib/mua-ios.tsx) — chỉ iOS (expo-iap cần native, không có trên web / Expo Go).
const BoNgheIap: ComponentType | null = (() => {
  if (Platform.OS !== "ios") return null;
  // eslint-disable-next-line @typescript-eslint/no-require-imports
  try { return require("@/lib/mua-ios").BoNgheIap; } catch { return null; }
})();

export default function App() {
  return (
    <>
    {BoNgheIap ? <BoNgheIap /> : null}
    <Stack screenOptions={{ headerTintColor: M.chinh, headerTitleStyle: { fontFamily: F.sb, color: M.chu }, headerShadowVisible: false, headerStyle: { backgroundColor: M.nen }, contentStyle: { backgroundColor: M.nen }, headerBackButtonDisplayMode: "minimal" }}>
      <Stack.Screen name="(tab)" options={{ headerShown: false }} />
      <Stack.Screen name="them-con" options={{ title: "", headerBackTitle: "Quay lại", headerBackButtonDisplayMode: "default" }} />
      <Stack.Screen name="ho-so-cac-con" options={{ title: "", headerBackTitle: "Cài đặt", headerBackButtonDisplayMode: "default" }} />
      <Stack.Screen name="tre/[id]/index" options={{ title: "" }} />
      <Stack.Screen name="tre/[id]/bao-cao" options={{ title: "", headerBackTitle: "Hồ sơ con", headerBackButtonDisplayMode: "default" }} />
      <Stack.Screen name="tre/[id]/sua" options={{ title: "", headerBackTitle: "Hồ sơ con", headerBackButtonDisplayMode: "default" }} />
      <Stack.Screen name="tre/[id]/khoa" options={{ title: "" }} />
      <Stack.Screen name="tre/[id]/da-them" options={{ title: "", headerBackVisible: false, gestureEnabled: false }} />
      <Stack.Screen name="tre/[id]/hoc" options={{ title: "" }} />
      <Stack.Screen name="tre/[id]/on-cau" options={{ title: "Ôn câu", headerBackTitle: "Báo cáo", headerBackButtonDisplayMode: "default" }} />
      <Stack.Screen name="tre/[id]/gia-su" options={{ title: "Hỏi Rob" }} />
      <Stack.Screen name="ket-noi" options={{ title: "" }} />
      <Stack.Screen name="goi" options={{ title: "Gói học AiiRob", headerBackTitle: "Cài đặt", headerBackButtonDisplayMode: "default" }} />
      <Stack.Screen name="ho-tro" options={{ title: "Hỗ trợ" }} />
      <Stack.Screen name="xoa-tai-khoan" options={{ title: "" }} />
    </Stack>
    </>
  );
}
