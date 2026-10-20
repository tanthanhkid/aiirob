// Màn Chào kiểu Kree8 — robot AiiRob ở giữa (clip thở lặp), câu chào to, ba cách vào ở đáy.
import { View } from "react-native";
import { router } from "expo-router";
import Animated, { FadeInDown } from "react-native-reanimated";
import { Chu, M, Man, Nut, Rob } from "@/lib/ui";
import { MXH } from "@/lib/mxh";

export default function Chao() {
  return (
    <Man
      khongCuon nenMem tren
      day={
        <>
          <MXH />
          <Nut chu="Đăng ký phụ huynh" bam={() => router.push("/dang-ky")} />
          <Nut chu="Tôi đã có tài khoản" loai="vien" bam={() => router.push("/dang-nhap")} />
        </>
      }
    >
      <View style={{ flex: 1, alignItems: "center", justifyContent: "center", gap: 18 }}>
        <Rob ten="chao" clip="tho" co={220} />
        <Animated.View entering={FadeInDown.delay(120).duration(400)} style={{ alignItems: "center", gap: 12 }}>
          <Chu kieu="b" co={32} style={{ textAlign: "center", lineHeight: 40 }}>
            Con học cùng Rob{"\n"}<Chu kieu="b" co={32} mau={M.chinh}>ngay trong app</Chu>
          </Chu>
          <Chu mau={M.chu2} co={16} style={{ textAlign: "center", maxWidth: 310 }}>
            Chọn khoá cho từng con, con học ngay trên máy với gia sư Rob, bố mẹ xem con học tới đâu. Con không cần tài khoản riêng.
          </Chu>
        </Animated.View>
      </View>
    </Man>
  );
}
