// «Đã thêm khoá cho <con>!» (#276, Bàn them-1pxin8eh) — sau khi bấm «+ Thêm» ở màn Khóa của con. Khoá cũ vẫn giữ nguyên tiến độ.
import { View } from "react-native";
import { router, useLocalSearchParams } from "expo-router";
import { dangHocCua, goi, tienDo, type Con } from "@/lib/api";
import { NutTo } from "@/lib/bai-tap";
import { BaoLoi, Chu, DangTai, LoiThuLai, M, Man, Rob, The, useTai } from "@/lib/ui";

export default function DaThemKhoa() {
  const { id, ma } = useLocalSearchParams<{ id: string; ma: string }>();
  const { d, loi, matMang, tai } = useTai(() => goi<{ con: Con[] }>("gia-dinh"));
  // Về hồ sơ con: gỡ màn Khóa của con + màn này (hồ sơ nằm ngay dưới); mở từ chỗ khác (Trang học…) thì thay bằng hồ sơ
  const ve = () => (router.canDismiss() ? router.dismissTo(`/tre/${id}`) : router.replace(`/tre/${id}`));
  if (!d) return <Man>{loi ? <LoiThuLai loi={loi} tai={tai} matMang={matMang} /> : <DangTai />}</Man>;
  const c = d.con.find((x) => x.id === id);
  if (!c) return <Man><BaoLoi loi="Không thấy hồ sơ này." /></Man>;
  const k = c.khoa.find((x) => x.ma === ma);
  const n = dangHocCua(c).length;
  return (
    <Man day={<NutTo chu={`Về hồ sơ ${c.ten}`} ic="phai" bam={ve} />}>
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
