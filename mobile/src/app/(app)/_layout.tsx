import { Stack } from "expo-router";
import { F, M } from "@/lib/ui";

export default function App() {
  return (
    <Stack screenOptions={{ headerTintColor: M.chinh, headerTitleStyle: { fontFamily: F.sb, color: M.chu }, headerShadowVisible: false, headerStyle: { backgroundColor: M.nen }, contentStyle: { backgroundColor: M.nen }, headerBackButtonDisplayMode: "minimal" }}>
      <Stack.Screen name="(tab)" options={{ headerShown: false }} />
      <Stack.Screen name="them-con" options={{ title: "", presentation: "modal" }} />
      <Stack.Screen name="con/[id]/index" options={{ title: "" }} />
      <Stack.Screen name="con/[id]/khoa" options={{ title: "" }} />
      <Stack.Screen name="con/[id]/hoc" options={{ title: "" }} />
      <Stack.Screen name="con/[id]/gia-su" options={{ title: "Hỏi Rob" }} />
      <Stack.Screen name="ket-noi" options={{ title: "" }} />
      <Stack.Screen name="goi" options={{ title: "Gói học AiiRob" }} />
      <Stack.Screen name="ho-tro" options={{ title: "Hỗ trợ" }} />
      <Stack.Screen name="xoa-tai-khoan" options={{ title: "" }} />
    </Stack>
  );
}
