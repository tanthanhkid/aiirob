// Nói chuyện với Rob (#246 phần chạy). Bố cục tối thiểu để chạy vòng lượt rảnh tay; màn hoàn chỉnh (3 nút, ô mục tiêu 2×2, gõ câu trả lời,
// máy 320) làm ở #250, lỗi micro/mạng/cuộc gọi ở #248, màn Xong buổi ở #249. Mọi gói dùng được; tiến độ lưu ở máy chủ từng lượt.
import { useCallback } from "react";
import { Pressable, View } from "react-native";
import { router, Stack, useFocusEffect, useLocalSearchParams } from "expo-router";
import { NutTo } from "@/lib/bai-tap";
import { useGiongBat } from "@/lib/giong";
import { CauRob, useNoiChuyen, type Pha } from "@/lib/noi-chuyen";
import { BaoLoi, Chu, DangTai, Icon, M, Man, Rob, The } from "@/lib/ui";

const NHAC: Record<Pha, string> = {
  nghi: "Bấm nút lớn để nói chuyện với Rob",
  rob: "Chạm vào Rob để Rob dừng lại",
  nghe: "Rob đang nghe con nói…",
  gui: "Rob đang nghĩ…",
  xong: "Xong buổi rồi!",
};

export default function NoiChuyenRob() {
  const { id } = useLocalSearchParams<{ id: string }>();
  const coGiong = useGiongBat();
  const nc = useNoiChuyen(id, coGiong);
  useFocusEffect(useCallback(() => () => { nc.dung(); }, [])); // eslint-disable-line react-hooks/exhaustive-deps -- rời màn ⇒ Rob im, micro tắt

  const { st, pha, luot, loi, beNoi } = nc;
  if (!st) return <Man><Stack.Screen options={{ title: "Nói chuyện với Rob" }} />{loi ? <BaoLoi loi={loi} /> : <DangTai />}</Man>;

  const xongMuc = st.mucTieu.filter((m) => m.xong).length;
  const day = pha === "xong" || st.xongKhoa ? (
    <NutTo chu="Về trang học" ic="phai" bam={() => router.back()} />
  ) : (
    <View style={{ flexDirection: "row", gap: 8 }}>
      <NutTo chu={pha === "nghi" ? "Nói chuyện với Rob" : pha === "nghe" ? "Đang nghe" : "Tạm dừng"} ic={pha === "nghi" ? "mic" : "dung"}
        loai={pha === "nghe" ? "ok" : "chinh"} style={{ flex: 2 }} dangChay={pha === "gui"}
        bam={() => { if (pha === "nghi") nc.batDau(); else nc.dung(); }} />
      <NutTo chu="Kết thúc" ic="x" loai="vien" style={{ flex: 1 }} bam={() => { nc.dung(); router.back(); }} />
    </View>
  );

  return (
    <Man day={day}>
      <Stack.Screen options={{ title: `Buổi ${st.buoi.so}/${st.buoi.tong}` }} />
      <View style={{ flexDirection: "row", flexWrap: "wrap", gap: 8 }}>
        {st.mucTieu.map((m) => (
          <View key={m.id} style={{ flexGrow: 1, flexBasis: "45%", padding: 8, borderRadius: 12, borderWidth: 2,
            borderColor: m.xong ? M.ok : m.id === st.dang ? M.chinh : M.vien, backgroundColor: m.xong ? M.okSoft : M.the }}>
            <View style={{ flexDirection: "row", alignItems: "center", gap: 4 }}>
              {m.xong ? <Icon ten="tick" mau={M.ok} co={16} /> : null}
              <Chu kieu="sb" co={12} mau={M.chu3}>{m.on ? "Ôn buổi trước" : m.tinhHuong}</Chu>
            </View>
            <Chu co={14}>{m.cau}</Chu>
          </View>
        ))}
      </View>
      <Chu co={12} mau={M.chu3}>{xongMuc}/{st.mucTieu.length} mục tiêu · +{st.diemBuoi} điểm</Chu>
      <Pressable onPress={nc.chamRob} accessibilityRole="button" accessibilityLabel="Chạm vào Rob để Rob dừng lại"
        style={{ alignItems: "center", paddingVertical: 8 }}>
        <Rob ten={pha === "nghe" ? "cho" : luot?.ket === "dung" ? "xong" : "hoc"} co={140} />
      </Pressable>
      {st.robNoi || luot ? (
        <The style={{ gap: 4 }}>
          {(luot?.robNoi ?? st.robNoi) ? <CauRob rn={(luot?.robNoi ?? st.robNoi)!} /> : null}
          {(luot?.robNoi ?? st.robNoi)?.nghia ? <Chu co={14} mau={M.chu2}>{(luot?.robNoi ?? st.robNoi)?.nghia}</Chu> : null}
        </The>
      ) : null}
      {beNoi ? <Chu co={14} mau={M.chu2}>Con nói: «{beNoi}»</Chu> : null}
      <Chu co={14} mau={M.chu3} style={{ textAlign: "center" }}>{NHAC[pha]}</Chu>
      {!coGiong ? <Chu co={14} mau={M.canh}>Giọng nói đang tắt trên máy chủ.</Chu> : null}
      {loi ? <BaoLoi loi={loi} /> : null}
    </Man>
  );
}
