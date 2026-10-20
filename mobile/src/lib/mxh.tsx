// Nút "Tiếp tục với Google/Facebook" — chỉ hiện bên nào máy chủ đã bật (cùng luật với web).
import { useState } from "react";
import { View } from "react-native";
import { LoiApi } from "./api";
import { usePhien } from "./phien";
import { BaoLoi, Nut } from "./ui";

export function MXH() {
  const { cauHinh, mxh } = usePhien();
  const [dang, setDang] = useState<string | null>(null);
  const [loi, setLoi] = useState<string | null>(null);
  const ds = cauHinh?.oauth ?? [];
  if (!ds.length) return null;
  return (
    <View style={{ gap: 8 }}>
      <BaoLoi loi={loi} />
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
