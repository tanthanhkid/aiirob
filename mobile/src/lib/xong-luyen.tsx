// #334 Xong một buổi «Luyện từng câu mẫu» (Bàn them-15p11zep): con làm được gì hôm nay, rồi tự chọn nghỉ hay học tiếp.
// Vẽ ngay trong màn học (hoc.tsx) vì «học tiếp» dùng bước kế đang giữ ở đó; số liệu là `tomBuoi` máy chủ trả ở câu cuối buổi.
import { useEffect, useLayoutEffect, useRef } from "react";
import { Pressable, View } from "react-native";
import { useNavigation } from "expo-router";
import type { TomBuoi } from "./api";
import { NutTo } from "./bai-tap";
import { Chu, Icon, M, Man, Nhom, The } from "./ui";
import { DongBuoiSau, NutDong, So, TheKhen } from "./xong-buoi-manh";

export function XongLuyen({ t, ten, diemTong, ve, dangVe, hocTiep }: {
  t: TomBuoi; ten: string; diemTong: number; ve: () => void; dangVe: boolean; hocTiep: () => void;
}) {
  const nav = useNavigation();
  const veMoi = useRef(ve);
  useEffect(() => { veMoi.current = ve; });
  useLayoutEffect(() => {
    nav.setOptions({
      title: `Xong buổi ${t.buoi} rồi!`,
      headerLeft: () => <NutDong bam={() => veMoi.current()} />,
      headerRight: () => (
        <View accessible accessibilityLabel={`${diemTong} điểm thưởng`} style={{ flexDirection: "row", alignItems: "center", gap: 4, paddingHorizontal: 12, minHeight: 32 }}>
          <Icon ten="sao" mau={M.canh} co={16} />
          <Chu kieu="b" co={14} style={{ fontVariant: ["tabular-nums"] }}>{diemTong}</Chu>
        </View>
      ),
    });
    return () => nav.setOptions({ headerLeft: undefined, headerRight: undefined });      // học tiếp trong cùng màn: trả lại nút lùi
  }, [nav, t.buoi, diemTong]);
  const sau = t.buoiSau;
  return (
    <Man day={
      <View style={{ gap: 8 }}>
        {sau ? <DongBuoiSau sau={sau} /> : null}
        <NutTo chu="Về trang học" dangChay={dangVe} bam={ve} />
        {sau ? (
          <Pressable onPress={hocTiep} disabled={dangVe} accessibilityRole="button" style={{ minHeight: 44, alignItems: "center", justifyContent: "center" }}>
            <Chu kieu="sb" mau={M.chinhDam} style={{ textDecorationLine: "underline", textAlign: "center" }}>
              {sau.so === t.buoi ? `Con muốn học lại buổi ${sau.so}` : `Con muốn học tiếp buổi ${sau.so}`}
            </Chu>
          </Pressable>
        ) : null}
      </View>
    }>
      {t.chuDe ? <Chu co={14} mau={M.chu3}>{t.chuDe}</Chu> : null}
      <TheKhen tieu={`${ten} giỏi quá!`}>
        <Chu co={16} mau={M.chu2}>
          {t.diem === null ? `${t.soXong} câu hôm nay` : <><Chu kieu="b" co={16}>+{t.diem} điểm</Chu> cho {t.soXong} câu hôm nay</>}
        </Chu>
      </TheKhen>
      <View style={{ flexDirection: "row", gap: 8 }}>
        <So so={`${t.soXong}/${t.soMuc}`} nhan="câu nói được" />
        <So so={t.dungLanDau} nhan="đúng lần đầu" />
        {t.phut === null ? null : <So so={`${t.phut} phút`} nhan="luyện nói" />}
      </View>
      {t.cauOn.length ? (
        <The style={{ gap: 4, paddingVertical: 12 }}>
          <Nhom tieu={`Mai ôn lại ${t.cauOn.length === 1 ? "câu này" : "hai câu này"}`} />
          {t.cauOn.map((c) => <Chu key={c.cau} style={{ lineHeight: 24 }}>“{c.cau}”</Chu>)}
        </The>
      ) : null}
    </Man>
  );
}
