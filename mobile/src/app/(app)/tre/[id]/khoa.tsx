// Chọn khoá cho ĐÚNG một con — con đang học trong AI giữ nguyên (máy chủ không đổi người học).
import { router, useLocalSearchParams } from "expo-router";
import { Pressable, View } from "react-native";
import { goi, tienDo, type Con } from "@/lib/api";
import { khiVui } from "@/lib/ho-tro";
import { BaoLoi, Chu, DangTai, Icon, M, Man, The, useLam, useTai } from "@/lib/ui";

export default function ChonKhoa() {
  const { id } = useLocalSearchParams<{ id: string }>();
  const { d, loi } = useTai(() => goi<{ con: Con[] }>("gia-dinh"));
  const { lam, loi: loiChon, dangChay } = useLam();
  if (!d) return <Man>{loi ? <BaoLoi loi={loi} /> : <DangTai />}</Man>;
  const c = d.con.find((x) => x.id === id);
  if (!c) return <Man><BaoLoi loi="Không thấy hồ sơ này." /></Man>;
  return (
    <Man tieu={`Khoá cho ${c.ten}`} phu="Mỗi con một khoá đang học. Đổi khoá không mất tiến độ khoá cũ." lv="hoc">
      {c.khoa.map((k, i) => {
        const dang = k.ma === c.chon;
        return (
          <Pressable key={k.ma} disabled={dangChay} accessibilityRole="button" accessibilityState={{ selected: dang }}
            onPress={() => lam(async () => { await goi(`con/${id}/khoa`, { ma: k.ma }); khiVui(); if (router.canGoBack()) router.back(); else router.replace(`/tre/${id}`); })}
            style={({ pressed }) => pressed && { opacity: 0.7 }}>
            <The thu={i} style={{ paddingVertical: 14, flexDirection: "row", alignItems: "center", gap: 12, borderColor: dang ? M.chinh : M.vien, borderWidth: dang ? 2 : 1 }}>
              <View style={{ width: 40, height: 40, borderRadius: 12, backgroundColor: dang ? M.chinh : M.chinhSoft, alignItems: "center", justifyContent: "center" }}>
                {dang ? <Icon ten="tick" mau="#fff" /> : <Chu kieu="b" mau={M.chinh}>{k.ten.charAt(0).toUpperCase()}</Chu>}
              </View>
              <View style={{ flex: 1 }}>
                <Chu kieu="sb">{k.ten}</Chu>
                <Chu co={13} mau={dang ? M.chinh : M.chu3}>{dang ? "Đang học · " : ""}{tienDo(k)}</Chu>
              </View>
            </The>
          </Pressable>
        );
      })}
      <BaoLoi loi={loiChon} />
    </Man>
  );
}
