// Trò chuyện AI trong trang học (máy chủ hoi_thoai.py, #235): giai đoạn «Giao tiếp tự do» và khoá gói, chỉ gia đình Premium.
// Máy chủ giữ toàn bộ cuộc trò chuyện và quyết khi nào đủ để sang phần sau; app chỉ vẽ `buoc.hoiThoai` và gửi câu của con.
import { View } from "react-native";
import Animated, { FadeInDown } from "react-native-reanimated";
import type { HoiThoaiAi, TinHoiThoai } from "./api";
import { NutNghe } from "./giong";
import { Chu, Icon, M, Rob } from "./ui";

/** `dangGui`: câu con vừa gửi, hiện mờ trong lúc chờ Rob (rỗng = bấm Bắt đầu); null = không chờ. */
export function TroChuyen({ ht, conId, dangGui }: { ht: HoiThoaiAi; conId: string; dangGui: string | null }) {
  return (
    <View style={{ gap: 12 }}>
      {ht.tin.map((t) => (t.vai === "rob" ? <TinRob key={t.id} t={t} conId={conId} /> : <TinCon key={t.id} t={t} />))}
      {dangGui ? (
        <View style={{ alignSelf: "flex-end", maxWidth: "80%", backgroundColor: M.chinh, opacity: 0.7, borderRadius: 24, borderBottomRightRadius: 4, paddingHorizontal: 16, paddingVertical: 8 }}>
          <Chu co={16} mau={M.tren} style={{ lineHeight: 24 }}>{dangGui}</Chu>
        </View>
      ) : null}
      {dangGui !== null ? <Chu co={14} mau={M.chu3} style={{ marginLeft: 52 }}>Rob đang nghĩ…</Chu> : null}
    </View>
  );
}

function TinRob({ t, conId }: { t: TinHoiThoai; conId: string }) {
  return (
    <Animated.View entering={FadeInDown.duration(200)} style={{ flexDirection: "row", alignItems: "flex-end", gap: 8 }}>
      <Rob ten="hoc" co={44} />
      <View style={{ flexShrink: 1, maxWidth: "84%", backgroundColor: M.the, borderWidth: 1, borderColor: M.vien, borderRadius: 24, borderBottomLeftRadius: 4, paddingHorizontal: 16, paddingVertical: 12, gap: 4 }}>
        <Chu co={16} style={{ lineHeight: 24 }}>{t.noiDung}</Chu>
        {t.nghia ? <Chu co={14} mau={M.chu2} style={{ lineHeight: 20 }}>{t.nghia}</Chu> : null}
        {t.bang ? (
          <View style={{ backgroundColor: M.chinhSoft, borderRadius: 12, padding: 12, marginTop: 4 }}>
            <Chu co={14} style={{ lineHeight: 22 }}>{t.bang}</Chu>
          </View>
        ) : null}
        <NutNghe chu={t.noiDung} conId={conId} nguon="hoi_thoai" tinId={t.id} nhan="Nghe" />
      </View>
    </Animated.View>
  );
}

function TinCon({ t }: { t: TinHoiThoai }) {
  return (
    <Animated.View entering={FadeInDown.duration(200)} style={{ alignSelf: "flex-end", maxWidth: "84%", gap: 4 }}>
      <View style={{ alignSelf: "flex-end", backgroundColor: M.chinh, borderRadius: 24, borderBottomRightRadius: 4, paddingHorizontal: 16, paddingVertical: 8 }}>
        <Chu co={16} mau={M.tren} style={{ lineHeight: 24 }}>{t.noiDung}</Chu>
      </View>
      {t.sua || t.gopY ? (
        <View style={{ backgroundColor: t.sua ? M.canhSoft : M.okSoft, borderRadius: 12, padding: 12, gap: 4 }} accessibilityLiveRegion="polite">
          {t.sua ? (
            <View style={{ flexDirection: "row", gap: 8 }}>
              <Icon ten="lap_lanh" mau={M.canh} co={16} />
              <Chu kieu="sb" co={14} style={{ flex: 1, lineHeight: 20 }}>Nói hay hơn: {t.sua}</Chu>
            </View>
          ) : null}
          {t.gopY ? <Chu co={14} mau={M.chu2} style={{ lineHeight: 20 }}>{t.gopY}</Chu> : null}
        </View>
      ) : null}
    </Animated.View>
  );
}
