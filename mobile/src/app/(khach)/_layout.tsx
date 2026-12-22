import { Stack } from "expo-router";
import { F, M } from "@/lib/ui";

export default function Khach() {
  return (
    <Stack screenOptions={{ headerTintColor: M.chinh, headerTitleStyle: { fontFamily: F.sb, color: M.chu }, headerShadowVisible: false, headerStyle: { backgroundColor: "#EEEAFE" }, contentStyle: { backgroundColor: M.nen }, headerBackButtonDisplayMode: "minimal" }}>
      <Stack.Screen name="index" options={{ headerShown: false }} />
      <Stack.Screen name="dang-nhap" options={{ title: "" }} />
      <Stack.Screen name="dang-ky" options={{ title: "" }} />
      <Stack.Screen name="xac-thuc" options={{ title: "" }} />
    </Stack>
  );
}
