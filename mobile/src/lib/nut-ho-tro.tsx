// Nút nổi nhỏ mở chat hỗ trợ ở các tab chính, chấm đỏ khi AiiLab đã trả lời mà phụ huynh chưa xem (hỏi máy chủ 30 giây/lần).
import { useCallback, useState } from "react";
import { Pressable, View } from "react-native";
import Animated, { ZoomIn } from "react-native-reanimated";
import { useFocusEffect } from "expo-router";
import { moChat, soChuaDoc, T } from "./ho-tro";
import { Chu, M, Rob } from "./ui";

export function NutHoTro({ duoi }: { duoi: number }) {
  const [n, setN] = useState(0);
  useFocusEffect(useCallback(() => {
    const doc = () => soChuaDoc().then(setN, () => {});
    doc();
    const h = setInterval(doc, 30000);
    return () => clearInterval(h);
  }, []));
  return (
    <Animated.View entering={ZoomIn.delay(400).duration(260)} style={{ position: "absolute", right: 16, bottom: duoi }} pointerEvents="box-none">
      <Pressable
        onPress={() => moChat("nut_noi")} accessibilityRole="button" accessibilityLabel={T.tieu}
        style={({ pressed }) => [{
          width: 56, height: 56, borderRadius: 28, backgroundColor: M.the, borderWidth: 2, borderColor: M.chinhSang, alignItems: "center", justifyContent: "center",
          shadowColor: "#000", shadowOpacity: 0.12, shadowRadius: 10, shadowOffset: { width: 0, height: 4 }, elevation: 5,
        }, pressed && { transform: [{ scale: 0.94 }] }]}
      >
        <Rob ten="chi" co={44} />
      </Pressable>
      {n ? (
        <View style={{ position: "absolute", top: -2, right: -2, minWidth: 20, height: 20, borderRadius: 10, backgroundColor: M.loi, alignItems: "center", justifyContent: "center", paddingHorizontal: 5 }}>
          <Chu kieu="b" co={11} mau="#fff" style={{ lineHeight: 14 }}>{n}</Chu>
        </View>
      ) : null}
    </Animated.View>
  );
}

/** Dòng "Cần giúp cài đặt? Chat với AiiLab" ở bước cuối cài đặt (tab Kết nối AI). */
export function CanGiup() {
  return (
    <Pressable onPress={() => moChat("onboarding")} accessibilityRole="button"
      style={({ pressed }) => [{ flexDirection: "row", alignItems: "center", gap: 10, padding: 12, borderRadius: 16, backgroundColor: M.chinhSoft }, pressed && { opacity: 0.7 }]}>
      <Rob ten="chi" co={40} />
      <Chu kieu="sb" mau={M.chinhDam} style={{ flex: 1 }}>{T.canGiup}</Chu>
    </Pressable>
  );
}
