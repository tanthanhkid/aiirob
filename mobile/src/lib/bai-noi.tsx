// Thẻ câu mẫu và khung phản hồi khi luyện từng câu — dùng ở trang học (tre/[id]/hoc.tsx) và màn ôn câu nói sai (tre/[id]/on-cau.tsx).
import { View } from "react-native";
import Animated, { FadeInDown } from "react-native-reanimated";
import type { BuocNoi, KetQua } from "./api";
import { NutNghe } from "./giong";
import { Chu, Icon, M, Nhan, The } from "./ui";

export function PhanHoi({ kq }: { kq: Pick<KetQua, "dung" | "ganDung" | "giaiThich"> }) {
  const ok = kq.dung;
  return (
    <Animated.View entering={FadeInDown.duration(200)}
      style={{ borderRadius: 16, borderLeftWidth: 4, borderLeftColor: ok ? M.ok : M.loi, backgroundColor: ok ? M.okSoft : M.loiSoft, padding: 12, gap: 4 }}
      accessibilityLiveRegion="polite" accessibilityRole="alert">
      <View style={{ flexDirection: "row", alignItems: "center", gap: 8 }}>
        <Icon ten={ok ? "tick" : "x"} mau={ok ? M.ok : M.loi} co={20} />
        <Chu kieu="b" co={16} mau={M.chu}>{ok ? "Đúng rồi" : kq.ganDung ? "Gần đúng rồi" : "Chưa đúng"}</Chu>
      </View>
      {kq.giaiThich ? <Chu co={14} mau={M.chu2}>{kq.giaiThich}</Chu> : null}
    </Animated.View>
  );
}

/** Thẻ câu mẫu. `on` = «<mã khoá>|<id câu>» khi ôn câu nói sai (#329): loa đọc đúng câu đó, không phải câu của buổi đang học. */
export function BaiNoi({ b, conId, on }: { b: BuocNoi; conId: string; on?: string }) {
  return (
    <The style={{ paddingVertical: 16, gap: 12 }}>
      {b.tenGiaiDoan ? <Nhan chu={b.tenGiaiDoan} loai="xam" /> : null}
      {b.tinhHuong ? <Chu co={16} style={{ lineHeight: 24 }}>{b.tinhHuong}</Chu> : null}
      {b.mauCau ? (
        <View style={{ backgroundColor: M.chinhSoft, borderRadius: 12, padding: 12, gap: 4 }}>
          <Chu co={12} mau={M.chinhDam}>Câu mẫu</Chu>
          <Chu kieu="b" co={20} mau={M.chu} style={{ lineHeight: 28 }}>{b.mauCau}</Chu>
          <NutNghe chu={b.mauCau} conId={conId} nguon={on ? "on_mau" : "mau"} checkpointId={on} nhan="Nghe câu mẫu" />
        </View>
      ) : null}
      {b.tuMoi.length ? (
        <View style={{ gap: 4 }}>
          <Chu co={12} mau={M.chu3}>Từ mới</Chu>
          {b.tuMoi.map((t) => (
            <Chu key={t.noiDung} co={14}><Chu kieu="sb" co={14}>{t.noiDung}</Chu>{t.nghia ? ` — ${t.nghia}` : ""}</Chu>
          ))}
        </View>
      ) : null}
    </The>
  );
}
