// Nút "Tiếp tục với Apple/Google/Facebook". Google/Facebook chỉ hiện bên nào máy chủ đã bật (cùng luật với web).
// Apple chỉ trên iOS (Guideline 4.8 — có Google/Facebook thì phải có Sign in with Apple), đứng đầu, nổi bật ngang các nút kia.
import { useState, type ComponentType } from "react";
import { Platform, View } from "react-native";
import { LoiApi } from "./api";
import { usePhien } from "./phien";
import { BaoLoi, Nut } from "./ui";

// expo-apple-authentication là native iOS — chỉ nạp trên iOS.
const NutApple: ComponentType<{ onLoi: (loi: string | null) => void }> | null = (() => {
  if (Platform.OS !== "ios") return null;
  // eslint-disable-next-line @typescript-eslint/no-require-imports
  try { return require("./dang-nhap-apple").NutApple; } catch { return null; }
})();

export function MXH() {
  const { cauHinh, mxh } = usePhien();
  const [dang, setDang] = useState<string | null>(null);
  const [loi, setLoi] = useState<string | null>(null);
  const ds = cauHinh?.oauth ?? [];
  const coApple = !!NutApple && cauHinh?.apple === true;
  if (!ds.length && !coApple) return null;
  return (
    <View style={{ gap: 8 }}>
      <BaoLoi loi={loi} />
      {coApple && NutApple ? <NutApple onLoi={setLoi} /> : null}
      {ds.map((n) => (
        <Nut
          key={n} loai="vien" dangChay={dang === n} chu={`Tiếp tục với ${n === "google" ? "Google" : "Facebook"}`}
          bam={async () => {
            setDang(n);
            setLoi(null);
            try {
              await mxh(n);
            } catch (e) {
              setLoi(e instanceof LoiApi ? e.message : "Đăng nhập chưa xong — thử lại");
            } finally {
              setDang(null);
            }
          }}
        />
      ))}
    </View>
  );
}
