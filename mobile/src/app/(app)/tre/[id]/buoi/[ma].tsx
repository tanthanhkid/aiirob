// #251 Rob nhận xét buổi học (Ba Mẹ) — theo bàn aiirob-figma «Con học hằng ngày» (249b). Mở từ Hồ sơ con → một buổi nói chuyện với Rob.
//   - Con đã nói được x/y: mỗi mục tiêu + câu con nói (máy nghe được), «nói lại n lần», «có Rob gợi ý», nhãn «Ôn buổi n».
//   - Rob nhận xét: máy chủ cho L1 đọc BẢN CHỮ lời con nói trong buổi rồi viết 1–2 câu (trích đúng một câu con nói); L1 tắt/hỏng thì
//     nhận xét dựng sẵn cũng trích câu thật. KHÔNG có nghe lại: AiiRob không ghi âm giọng con.
//   - Ba Mẹ ở nhà thử nhé: lấy từ giáo trình (#245 `ba_me_thu`), không có thì ẩn thẻ.
import { View } from "react-native";
import { Stack, useLocalSearchParams } from "expo-router";
import { goi, truoc, type BuoiNoi } from "@/lib/api";
import { Chu, DangTai, Icon, LoiThuLai, M, Man, Nhan, Nhom, The, useTai } from "@/lib/ui";
import { KetLuanBuoi } from "@/lib/xong-buoi-manh";

export default function ManBuoiNoi() {
  const { id, ma } = useLocalSearchParams<{ id: string; ma: string }>();
  const { d, loi, matMang, tai, dangTai } = useTai(() => goi<BuoiNoi>(`con/${id}/buoi-noi/${ma}`));
  if (!d) return <Man><Stack.Screen options={{ title: "" }} />{loi ? <LoiThuLai loi={loi} tai={tai} matMang={matMang} /> : <DangTai />}</Man>;

  return (
    <Man tai={tai} dangTai={dangTai}>
      <Stack.Screen options={{ title: `Buổi ${d.buoi}${d.chuDe ? ` · ${d.chuDe}` : ""}` }} />
      <View style={{ flexDirection: "row", alignItems: "center", gap: 8 }}>
        <Chu co={14} mau={M.chu3} style={{ flex: 1 }}>{[d.ten, truoc(d.luc), `${d.phut} phút`].filter(Boolean).join(" · ")}</Chu>
        <View accessible accessibilityLabel={`${d.diem} điểm`} style={{ flexDirection: "row", alignItems: "center", gap: 4, paddingHorizontal: 12, minHeight: 32, borderRadius: 16, backgroundColor: M.the, borderWidth: 1, borderColor: M.vien }}>
          <Icon ten="sao" mau={M.canh} co={16} />
          <Chu kieu="b" co={14} style={{ fontVariant: ["tabular-nums"] }}>{d.diem}</Chu>
        </View>
      </View>

      <The thu={0} style={{ gap: 4 }}>
        <Nhom tieu={`Con đã nói được ${d.soXong}/${d.soMuc}`} />
        {d.cauCon.map((m, i) => {
          const phu = [m.noi ? `«${m.noi}»` : `«${m.cau}»`, m.noiLai ? `nói lại ${m.noiLai} lần` : "", m.goiY ? "có Rob gợi ý" : "",
            m.boQua ? "đã bỏ qua" : !m.xong ? "chưa nói được" : ""].filter(Boolean).join(" · ");
          return (
            <View key={m.id} accessible accessibilityLabel={`${m.xong ? "Đã nói được" : "Chưa nói được"}: ${m.tieu}. ${phu}`}
              style={{ flexDirection: "row", gap: 12, paddingVertical: 12, borderTopWidth: i ? 1 : 0, borderTopColor: M.vien }}>
              <View style={{ width: 28, height: 28, borderRadius: 14, alignItems: "center", justifyContent: "center", backgroundColor: m.xong ? M.ok : M.xamSoft }}>
                <Icon ten={m.xong ? "tick" : "x"} mau={m.xong ? M.tren : M.chu3} co={16} />
              </View>
              <View style={{ flex: 1, gap: 2 }}>
                <View style={{ flexDirection: "row", alignItems: "center", flexWrap: "wrap", gap: 8 }}>
                  <Chu kieu="sb" co={16}>{m.tieu}</Chu>
                  {m.on ? <Nhan chu={m.onBuoi ? `Ôn buổi ${m.onBuoi}` : "Ôn"} loai="canh" /> : null}
                </View>
                <Chu co={14} mau={M.chu2}>{phu}</Chu>
              </View>
            </View>
          );
        })}
      </The>

      <The thu={1} style={{ gap: 8 }}>
        <Nhom tieu="Rob nhận xét" />
        {d.ketLuan ? <KetLuanBuoi kl={d.ketLuan} /> : null}
        <Chu co={16} style={{ lineHeight: 24 }}>{d.nhanXet.chu}</Chu>
        {d.nhanXet.dangViet ? <Chu co={12} mau={M.chu3}>Rob đang viết nhận xét kỹ hơn — kéo xuống để tải lại sau ít phút.</Chu> : null}
      </The>

      {d.baMeThu ? (
        <The thu={2} style={{ gap: 8, backgroundColor: M.okSoft, borderWidth: 1, borderColor: M.okSang }}>
          <Chu kieu="sb" co={14} mau={M.chu2} style={{ marginTop: 8, textTransform: "uppercase", letterSpacing: 0.4 }}>Ba Mẹ ở nhà thử nhé</Chu>
          <Chu co={16} style={{ lineHeight: 24 }}>{d.baMeThu}</Chu>
        </The>
      ) : null}

      <View style={{ flexDirection: "row", gap: 8, padding: 12, borderRadius: 12, backgroundColor: M.xamSoft }}>
        <Icon ten="khoa" mau={M.chu3} co={16} />
        <Chu co={12} mau={M.chu2} style={{ flex: 1 }}>{d.khongGhiAm}</Chu>
      </View>
    </Man>
  );
}
