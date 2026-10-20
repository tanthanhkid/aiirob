// Gốc app: font Nunito (như web AiiRob), phiên đăng nhập, hai nhánh màn — khách (chào/đăng nhập) và phụ huynh đã đăng nhập.
import { Stack } from "expo-router";
import { StatusBar } from "expo-status-bar";
import { useFonts, Nunito_400Regular, Nunito_600SemiBold, Nunito_700Bold, Nunito_800ExtraBold } from "@expo-google-fonts/nunito";
import { SafeAreaProvider } from "react-native-safe-area-context";
import { PhienProvider, usePhien } from "@/lib/phien";
import { DangTai, F, M } from "@/lib/ui";

function Nhanh() {
  const { san, ph } = usePhien();
  if (!san) return <DangTai />;
  return (
    <Stack
      screenOptions={{
        headerTintColor: M.chinh, headerTitleStyle: { fontFamily: F.sb, color: M.chu }, headerShadowVisible: false,
        headerStyle: { backgroundColor: M.nen }, contentStyle: { backgroundColor: M.nen }, headerBackButtonDisplayMode: "minimal",
      }}
    >
      <Stack.Protected guard={!ph}>
        <Stack.Screen name="(khach)" options={{ headerShown: false }} />
      </Stack.Protected>
      <Stack.Protected guard={!!ph}>
        <Stack.Screen name="(app)" options={{ headerShown: false }} />
      </Stack.Protected>
      <Stack.Screen name="oauth" options={{ headerShown: false }} />
    </Stack>
  );
}

export default function Goc() {
  const [xong] = useFonts({ Nunito_400Regular, Nunito_600SemiBold, Nunito_700Bold, Nunito_800ExtraBold });
  if (!xong) return null;
  return (
    <SafeAreaProvider>
      <PhienProvider>
        <StatusBar style="dark" />
        <Nhanh />
      </PhienProvider>
    </SafeAreaProvider>
  );
}
