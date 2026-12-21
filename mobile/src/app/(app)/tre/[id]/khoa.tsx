// Khóa của <con> (#276, Bàn them-xxk2z464): một con học NHIỀU khoá cùng lúc. Hai phần — «<con> đang học · N khóa» (tiến độ + «Ngừng học»)
// và «Thêm khóa khác» (nút «+ Thêm»). Ngừng học hỏi lại một câu, tiến độ giữ nguyên (máy chủ #275). Danh sách chỉ đổi khi máy chủ trả OK.
import { useState } from "react";
import { ActivityIndicator, Alert, Platform, Pressable, View } from "react-native";
import { router, useLocalSearchParams } from "expo-router";
import { buoiCua, dangHocCua, goi, quenKhoaHoc, tienDo, type Con } from "@/lib/api";
import { khiVui } from "@/lib/ho-tro";
import { DongKhoa, ChuTat } from "@/lib/the-khoa";
import { BaoLoi, Chu, DangTai, LoiThuLai, M, Man, Nhom, Nut, The, useLam, useTai } from "@/lib/ui";

/** Hỏi lại trước khi ngừng — web không có Alert nhiều nút ⇒ window.confirm. */
function hoiNgung(ten: string, con: string, lam: () => void) {
  const tieu = `Ngừng khoá «${ten}» cho ${con}?`, loi = "Tiến độ vẫn giữ, thêm lại là học tiếp.";
  if (Platform.OS === "web") { if (globalThis.confirm?.(`${tieu}\n${loi}`)) lam(); return; }
  Alert.alert(tieu, loi, [{ text: "Thôi", style: "cancel" }, { text: "Ngừng", style: "destructive", onPress: lam }]);
}

export default function KhoaCuaCon() {
  const { id } = useLocalSearchParams<{ id: string }>();
  const { d, loi, matMang, tai } = useTai(() => goi<{ con: Con[] }>("gia-dinh"));
  const { lam, loi: loiGhi, matMang: mmGhi, dangChay } = useLam();
  const [dangGhi, setDangGhi] = useState<string | null>(null);   // khoá đang lưu — vòng quay ở đúng dòng đó
  if (!d) return <Man>{loi ? <LoiThuLai loi={loi} tai={tai} matMang={matMang} /> : <DangTai />}</Man>;
  const c = d.con.find((x) => x.id === id);
  if (!c) return <Man><BaoLoi loi="Không thấy hồ sơ này." /></Man>;
  const dang = dangHocCua(c);
  const khac = c.khoa.filter((k) => !dang.some((x) => x.ma === k.ma));
  const them = (ma: string) => {
    setDangGhi(ma);
    void lam(async () => {
      await goi(`con/${id}/khoa`, { ma, chiThem: true });
      void khiVui();
      router.push(`/tre/${id}/da-them?ma=${encodeURIComponent(ma)}`);
    }).finally(() => setDangGhi(null));
  };
  const ngung = (ma: string) => {
    setDangGhi(ma);
    void lam(async () => { await goi(`con/${id}/khoa/ngung`, { ma }); quenKhoaHoc(id, ma); await tai(); }).finally(() => setDangGhi(null));
  };
  const xong = () => (router.canGoBack() ? router.back() : router.replace(`/tre/${id}`));
  return (
    <Man tieu={`Khóa của ${c.ten}`} lv="hoc" day={<Nut chu="Xong" bam={xong} />}>
      {!c.khoa.length ? (
        <The style={{ gap: 12 }}>
          <Chu mau={M.chu2}>{c.ten} chưa có khoá nào để chọn. Nhập mã lớp thầy cô đưa ở hồ sơ con, hoặc nhắn AiiLab mở khoá.</Chu>
          <Nut loai="vien" chu="Nhập mã lớp" bam={() => router.replace(`/tre/${id}`)} />
        </The>
      ) : null}
      {dang.length ? (
        <>
          <Nhom tieu={`${c.ten} đang học · ${dang.length} khóa`} />
          {dang.map((k, i) => (
            <The key={k.ma} thu={i} style={{ paddingVertical: 16 }}>
              <DongKhoa k={k} phu={`${buoiCua(k)} · ${k.daHoc ? `${k.diem} điểm` : "mới thêm"}`} phai={
                dangChay && dangGhi === k.ma ? <ActivityIndicator color={M.chinh} /> : (
                  <Pressable onPress={() => hoiNgung(k.ten, c.ten, () => ngung(k.ma))} disabled={dangChay} accessibilityRole="button"
                    accessibilityLabel={`Ngừng học ${k.ten}`} hitSlop={8} style={{ minHeight: 44, justifyContent: "center" }}>
                    <Chu kieu="sb" co={13} mau={M.chu3}>Ngừng học</Chu>
                  </Pressable>
                )} />
            </The>
          ))}
        </>
      ) : null}
      {khac.length ? (
        <>
          <Nhom tieu="Thêm khóa khác" />
          {khac.map((k, i) => (
            <The key={k.ma} thu={dang.length + i} style={{ paddingVertical: 16, flexDirection: "row", alignItems: "center", gap: 12 }}>
              <ChuTat k={k} />
              <View style={{ flex: 1, gap: 2, minWidth: 0 }}>
                <Chu kieu="b" co={16} dong={1}>{k.ten}</Chu>
                <Chu co={13} mau={M.chu3} style={{ fontVariant: ["tabular-nums"] }}>{tienDo(k)}</Chu>
              </View>
              {dangChay && dangGhi === k.ma ? <ActivityIndicator color={M.chinh} />
                : <Nut loai="vien" chu="+ Thêm" nhanDoc={`Thêm khoá ${k.ten} cho ${c.ten}`} tat={dangChay} bam={() => them(k.ma)} />}
            </The>
          ))}
        </>
      ) : null}
      <BaoLoi loi={loiGhi} matMang={mmGhi} />
    </Man>
  );
}
