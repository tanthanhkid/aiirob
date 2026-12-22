// Nút nổi nhỏ mở chat hỗ trợ ở các tab chính, chấm đỏ khi AiiLab đã trả lời mà phụ huynh chưa xem (hỏi máy chủ 30 giây/lần).
import { useCallback, useState } from "react";
import { Pressable, View } from "react-native";
import Animated, { ZoomIn } from "react-native-reanimated";
import { useFocusEffect } from "expo-router";
import { moChat, soChuaDoc, T } from "./ho-tro";
import { Chu, Icon, M, MatLinhVat } from "./ui";

/** `nho` = bản 44 px nằm trong thanh tab ở màn hẹp. */
export function NutHoTro({ duoi, nho }: { duoi: number; nho?: boolean }) {
  const co = nho ? 44 : 60;
  const [n, setN] = useState(0);
  useFocusEffect(useCallback(() => {
    const doc = () => soChuaDoc().then(setN, () => {});
    void doc();
    const h = setInterval(doc, 30000);
    return () => clearInterval(h);
  }, []));
  return (
    <Animated.View entering={ZoomIn.delay(400).duration(260)} style={{ position: "absolute", right: nho ? 12 : 16, bottom: duoi }} pointerEvents="box-none">
      <Pressable
        onPress={() => moChat("nut_noi")} accessibilityRole="button" accessibilityLabel={T.tieu}
        style={({ pressed }) => [{
          width: co, height: co, borderRadius: co / 2, backgroundColor: M.the, borderWidth: 2, overflow: "hidden", borderColor: M.chinhSang, alignItems: "center", justifyContent: "center",
          shadowColor: M.den, shadowOpacity: 0.12, shadowRadius: 10, shadowOffset: { width: 0, height: 4 }, elevation: 5,
        }, pressed && { transform: [{ scale: 0.94 }] }]}
      >
        <MatLinhVat co={co - 8} />
      </Pressable>
      {/* dấu chat nhỏ để rõ đây là nút nhắn AiiLab */}
      <View pointerEvents="none" style={{ position: "absolute", left: nho ? -8 : -4, bottom: -2, width: 24, height: 24, borderRadius: 12, backgroundColor: M.chinhSang, borderWidth: 2, borderColor: M.the, alignItems: "center", justifyContent: "center" }}>
        <Icon ten="chat" mau={M.tren} co={13} />
      </View>
      {n ? (
        <View style={{ position: "absolute", top: -2, right: -2, minWidth: 20, height: 20, borderRadius: 10, backgroundColor: M.loi, alignItems: "center", justifyContent: "center", paddingHorizontal: 5 }}>
          <Chu kieu="b" co={11} mau={M.tren} style={{ lineHeight: 14 }}>{n}</Chu>
        </View>
      ) : null}
    </Animated.View>
  );
}

/** Dòng "Cần giúp? Chat với AiiLab" ở cuối màn Học cùng ChatGPT/Claude. */
export function CanGiup() {
  return (
    <Pressable onPress={() => moChat("onboarding")} accessibilityRole="button"
      style={({ pressed }) => [{ flexDirection: "row", alignItems: "center", gap: 10, padding: 12, borderRadius: 16, backgroundColor: M.chinhSoft }, pressed && { opacity: 0.7 }]}>
      <MatLinhVat co={40} />
      <Chu kieu="sb" mau={M.chinhDam} style={{ flex: 1 }}>{T.canGiup}</Chu>
    </Pressable>
  );
}
