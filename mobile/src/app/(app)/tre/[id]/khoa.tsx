// Chọn khoá cho ĐÚNG một con — con đang học trong AI giữ nguyên (máy chủ không đổi người học).
import { router, useLocalSearchParams } from "expo-router";
import { ActivityIndicator, Pressable, View } from "react-native";
import { goi, tienDo, type Con } from "@/lib/api";
import { khiVui } from "@/lib/ho-tro";
import { useState } from "react";
import { BaoLoi, Chu, DangTai, Icon, LoiThuLai, M, Man, Nut, The, useHoanTac, useLam, useTai } from "@/lib/ui";

export default function ChonKhoa() {
  const { id } = useLocalSearchParams<{ id: string }>();
  const { d, loi, matMang, tai } = useTai(() => goi<{ con: Con[] }>("gia-dinh"));
  const { lam, loi: loiChon, dangChay } = useLam();
  const [dangGhi, setDangGhi] = useState<string | null>(null);   // khoá đang lưu — hiện vòng quay ở đúng dòng đó
  const { bao, noi } = useHoanTac();
  if (!d) return <Man>{loi ? <LoiThuLai loi={loi} tai={tai} matMang={matMang} /> : <DangTai />}</Man>;
  const c = d.con.find((x) => x.id === id);
  if (!c) return <Man><BaoLoi loi="Không thấy hồ sơ này." /></Man>;
  // Lần đầu chọn khoá: chọn xong quay lại. Đổi khoá: ở lại màn, toast «Đã đổi…» + Hoàn tác (chọn lại khoá cũ — máy chủ giữ tiến độ khoá cũ).
  const chon = async (ma: string, ten: string, hoanTac = false) => {
    const truoc = c.chon, tenTruoc = c.khoa.find((k) => k.ma === truoc)?.ten ?? "";
    setDangGhi(ma);
    const ok = await lam(async () => { await goi(`con/${id}/khoa`, { ma }); }, { hangDoi: true });
    if (!ok) return;
    if (!truoc) { void khiVui(); if (router.canGoBack()) router.back(); else router.replace(`/tre/${id}`); return; }
    await tai();
    if (!hoanTac && truoc !== ma) bao(`Đã đổi khoá của ${c.ten} sang «${ten}». Tiến độ khoá cũ vẫn giữ.`, () => { void chon(truoc, tenTruoc, true); });
  };
  return (
    <Man noi={noi} tieu={`Khoá cho ${c.ten}`} phu="Mỗi con một khoá đang học. Đổi khoá không mất tiến độ khoá cũ." lv="hoc">
      {!c.khoa.length ? (
        <The style={{ gap: 12 }}>
          <Chu mau={M.chu2}>{c.ten} chưa có khoá nào để chọn. Nhập mã lớp thầy cô đưa ở hồ sơ con, hoặc nhắn AiiLab mở khoá.</Chu>
          <Nut loai="vien" chu="Nhập mã lớp" bam={() => router.replace(`/tre/${id}`)} />
        </The>
      ) : null}
      {c.khoa.map((k, i) => {
        const dang = k.ma === c.chon;
        return (
          <Pressable key={k.ma} disabled={dangChay} accessibilityRole="button" accessibilityState={{ selected: dang }}
            onPress={() => chon(k.ma, k.ten)}
            style={({ pressed }) => pressed && { opacity: 0.7 }}>
            <The thu={i} style={{ paddingVertical: 16, flexDirection: "row", alignItems: "center", gap: 12, borderColor: dang ? M.chinh : M.vien, borderWidth: dang ? 2 : 1 }}>
              <View style={{ width: 40, height: 40, borderRadius: 12, backgroundColor: dang ? M.chinh : M.chinhSoft, alignItems: "center", justifyContent: "center" }}>
                {dangChay && dangGhi === k.ma ? <ActivityIndicator color={dang ? M.tren : M.chinh} />
                  : dang ? <Icon ten="tick" mau={M.tren} /> : <Chu kieu="b" mau={M.chinhDam}>{k.ten.charAt(0).toUpperCase()}</Chu>}
              </View>
              <View style={{ flex: 1 }}>
                <Chu kieu="sb">{k.ten}</Chu>
                <Chu co={14} mau={dang ? M.chinhDam : M.chu3} style={{ fontVariant: ["tabular-nums"] }}>{dang ? "Đang học · " : ""}{tienDo(k)}</Chu>
              </View>
            </The>
          </Pressable>
        );
      })}
      <BaoLoi loi={loiChon} />
    </Man>
  );
}
