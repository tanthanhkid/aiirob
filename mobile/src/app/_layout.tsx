// Gốc app: font Nunito (như web AiiRob), phiên đăng nhập, hai nhánh màn — khách (chào/đăng nhập) và phụ huynh đã đăng nhập.
import { Stack } from "expo-router";
import { StatusBar } from "expo-status-bar";
import { useFonts, Nunito_400Regular, Nunito_600SemiBold, Nunito_700Bold, Nunito_800ExtraBold } from "@expo-google-fonts/nunito";
import { SafeAreaProvider } from "react-native-safe-area-context";
import { PhienProvider, usePhien } from "@/lib/phien";
import { View } from "react-native";
import { Chu, DangTai, F, M, Nut, Rob } from "@/lib/ui";

/** Mở app khi mất mạng (máy vẫn giữ phiên): Rob «đợi», nói rõ chuyện gì, tự thử lại mỗi 5 giây — không đá về màn đăng nhập. */
function ChoMang({ thuLai }: { thuLai: () => void }) {
  return (
    <View style={{ flex: 1, backgroundColor: M.nen, alignItems: "center", justifyContent: "center", padding: 24, gap: 16 }}>
      <Rob ten="cho" co={160} />
      <Chu kieu="b" co={20} style={{ textAlign: "center" }}>Chưa kết nối được mạng</Chu>
      <Chu co={16} mau={M.chu2} style={{ textAlign: "center" }}>
        Bạn vẫn đang đăng nhập — không cần đăng nhập lại. AiiRob sẽ tự mở khi có mạng. Kiểm tra Wi‑Fi hoặc 4G.
      </Chu>
      <Nut loai="vien" chu="Thử lại ngay" bam={thuLai} />
    </View>
  );
}

function Nhanh() {
  const { san, ph, matMangLucMo, thuLaiMo } = usePhien();
  if (!san) return <DangTai />;
  if (!ph && matMangLucMo) return <ChoMang thuLai={thuLaiMo} />;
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
      <Stack.Screen name="+not-found" options={{ title: "", headerBackVisible: false }} />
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
