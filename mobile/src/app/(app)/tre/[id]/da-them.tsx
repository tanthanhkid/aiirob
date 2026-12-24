// «Đã thêm khoá cho <con>!» (#276, Bàn them-1pxin8eh) — sau khi bấm «+ Thêm» ở màn Khóa của con. «Học ngay» vào thẳng khoá vừa thêm (#333).
import { useRef } from "react";
import { Platform, View } from "react-native";
import { router, useLocalSearchParams, useNavigation } from "expo-router";
import { dangHocCua, goi, tienDo, type Con } from "@/lib/api";
import { NutTo } from "@/lib/bai-tap";
import { xepVeHoSo, type ManXep } from "@/lib/ngan-xep";
import { BaoLoi, Chu, DangTai, LoiThuLai, M, Man, Rob, The, useTai } from "@/lib/ui";

export default function DaThemKhoa() {
  const { id, ma } = useLocalSearchParams<{ id: string; ma: string }>();
  const { d, loi, matMang, tai } = useTai(() => goi<{ con: Con[] }>("gia-dinh"));
  const nav = useNavigation();
  const daBam = useRef(false);   // bấm nhanh hai lần chỉ đi một lần
  // Gỡ màn này + Khóa của con trong MỘT lần đổi ngăn xếp; `khoa` ⇒ vào thẳng khoá đó, quay lại là về hồ sơ con (#333)
  const di = (khoa?: string) => {
    if (daBam.current) return;
    daBam.current = true;
    const st = nav.getState();
    if (!st) return;
    // Web: về hồ sơ trước rồi mới mở màn học, để lịch sử của trình duyệt cũng có mục hồ sơ — đổi một lần thì nút lùi của trình duyệt
    // rơi vào mục cũ của Khóa của con. Máy thật chỉ theo ngăn xếp nên đổi một lần, không loé màn hồ sơ.
    const web = Platform.OS === "web";
    const routes = xepVeHoSo(st.routes as ManXep[], id, web ? undefined : khoa);
    nav.reset({ ...st, index: routes.length - 1, routes } as Parameters<typeof nav.reset>[0]);   // phải là trạng thái ĐỦ: Expo Router 58 bỏ qua reset thiếu key / routeNames
    if (web && khoa) setTimeout(() => router.push(`/tre/${id}/hoc?khoa=${encodeURIComponent(khoa)}`), 0);
  };
  if (!d) return <Man>{loi ? <LoiThuLai loi={loi} tai={tai} matMang={matMang} /> : <DangTai />}</Man>;
  const c = d.con.find((x) => x.id === id);
  if (!c) return <Man><BaoLoi loi="Không thấy hồ sơ này." /></Man>;
  const k = c.khoa.find((x) => x.ma === ma);
  const n = dangHocCua(c).length;
  return (
    <Man day={k ? (
      <>
        <NutTo chu="Học ngay" ic="phai" nhan={`${c.ten} học ngay ${k.ten}`} bam={() => di(k.ma)} />
        <NutTo loai="vienTim" chu={`Để sau, về hồ sơ ${c.ten}`} bam={() => di()} />
      </>
    ) : <NutTo chu={`Về hồ sơ ${c.ten}`} ic="phai" bam={() => di()} />}>
      <View style={{ alignItems: "center", gap: 8, paddingTop: 24 }}>
        <Rob ten="sao" co={128} />
        <Chu kieu="b" co={24} style={{ textAlign: "center" }}>Đã thêm khoá cho {c.ten}!</Chu>
        <Chu co={16} mau={M.chu2} style={{ textAlign: "center" }}>
          {n > 1 ? `Giờ ${c.ten} học ${n} khoá cùng Rob. Khoá cũ vẫn giữ nguyên tiến độ.` : `${c.ten} bắt đầu học cùng Rob.`}
        </Chu>
      </View>
      {k ? (
        <The style={{ paddingVertical: 16, gap: 4, backgroundColor: M.chinhSoft, borderColor: M.chinhSoft }}>
          <Chu kieu="sb" co={12} mau={M.chinhDam} style={{ textTransform: "uppercase", letterSpacing: 0.4 }}>Khoá vừa thêm</Chu>
          <Chu kieu="b" co={20} dong={2}>{k.ten}</Chu>
          <Chu co={14} mau={M.chu2} style={{ fontVariant: ["tabular-nums"] }}>{tienDo(k)} · học cùng Rob</Chu>
        </The>
      ) : null}
    </Man>
  );
}
