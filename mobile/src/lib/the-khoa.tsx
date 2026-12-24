// #276 một con học nhiều khoá: các mảnh dùng chung cho Trang học, Khóa của <con>, Hồ sơ con — ô chữ tắt (EN/TO…), thanh tiến độ,
// ô nét đứt «+ Thêm khoá …».
import type { ReactNode } from "react";
import { Pressable, ScrollView, useWindowDimensions, View } from "react-native";
import { chuTat, tiLe, type Khoa, type Mon } from "@/lib/api";
import { Chu, M } from "@/lib/ui";

/** Từ bề ngang này (iPad, web rộng) nhãn / nút nằm bên phải tên khoá; hẹp hơn thì xuống dòng phụ để tên không bị cắt ngắn (#290). */
export const MAN_RONG = 600;

export function ChuTat({ k, dam }: { k: { ma: string; ten: string }; dam?: boolean }) {
  return (
    <View style={{ width: 44, height: 44, borderRadius: 12, alignItems: "center", justifyContent: "center", backgroundColor: dam ? M.chinh : M.chinhSoft }}>
      <Chu kieu="b" co={14} mau={dam ? M.tren : M.chinhDam}>{chuTat(k)}</Chu>
    </View>
  );
}

export function ThanhTienDo({ k, nhan }: { k: Khoa; nhan: string }) {
  const pt = tiLe(k);
  return (
    <View style={{ height: 6, borderRadius: 3, backgroundColor: M.vien, overflow: "hidden" }} accessible accessibilityRole="progressbar"
      accessibilityLabel={nhan} accessibilityValue={{ min: 0, max: 100, now: Math.round(pt * 100) }}>
      <View style={{ width: `${pt * 100}%`, height: 6, borderRadius: 3, backgroundColor: M.chinh }} />
    </View>
  );
}

/** Một dòng khoá: chữ tắt · tên (tối đa 2 dòng, dài hơn mới «…») · dòng phụ · thanh tiến độ · `phai` (nút / chữ nhỏ). Điện thoại: `phai` nằm cùng
 *  dòng phụ, tên giữ hết bề ngang — hai khoá trùng tiền tố vẫn phân biệt được ở 320 px (#290).
 *  Nút cách thanh tiến độ 12 (4 + 8, #302); chữ hệ thống lớn không đủ chỗ thì `phai` xuống dòng riêng.
 *  `benTu` = bề ngang màn từ đó `phai` đứng bên phải (mặc định `MAN_RONG`). */
export function DongKhoa({ k, phu, phai, khongThanh, benTu = MAN_RONG }: { k: Khoa; phu: string; phai?: ReactNode; khongThanh?: boolean; benTu?: number }) {
  const rong = useWindowDimensions().width >= benTu;
  const o = phai ? <View style={{ flexShrink: 0 }}>{phai}</View> : null;
  return (
    <View style={{ flexDirection: "row", alignItems: "center", gap: 12 }}>
      <ChuTat k={k} />
      <View style={{ flex: 1, gap: 4, minWidth: 0 }}>
        <Chu kieu="b" co={16} dong={2}>{k.ten}</Chu>
        <View style={{ flexDirection: "row", flexWrap: "wrap", alignItems: "center", gap: 8 }}>
          <Chu co={13} mau={M.chu3} style={{ flexGrow: 1, flexShrink: 1, flexBasis: 88, fontVariant: ["tabular-nums"] }}>{phu}</Chu>
          {rong ? null : o}
        </View>
        {khongThanh ? null : (
          <View style={{ marginTop: o && !rong ? 8 : 0 }}>
            <ThanhTienDo k={k} nhan={`Tiến độ khoá ${k.ten}`} />
          </View>
        )}
      </View>
      {rong ? o : null}
    </View>
  );
}

/** #332 Hàng nút lọc theo môn: «Tất cả» rồi từng môn, dài quá màn thì cuộn ngang (tràn ra tới mép màn). `chon` null = «Tất cả». */
export function LocMon({ ds, chon, doi }: { ds: Mon[]; chon: string | null; doi: (ma: string | null) => void }) {
  return (
    <ScrollView horizontal showsHorizontalScrollIndicator={false} keyboardShouldPersistTaps="handled" style={{ marginHorizontal: -16, flexGrow: 0 }}
      contentContainerStyle={{ paddingHorizontal: 16, gap: 8 }} role="radiogroup" accessibilityLabel="Lọc khoá theo môn">
      {[{ ma: null, ten: "Tất cả" }, ...ds].map((m) => {
        const dang = m.ma === chon;
        return (
          <Pressable key={m.ma ?? ""} onPress={() => doi(m.ma)} role="radio" aria-checked={dang}
            style={({ pressed }) => [{ minHeight: 44, minWidth: 44, paddingHorizontal: 16, borderRadius: 12, borderWidth: 1, alignItems: "center", justifyContent: "center",
              backgroundColor: dang ? M.chinh : M.the, borderColor: dang ? M.chinh : M.vien2 }, pressed && { opacity: 0.7 }]}>
            <Chu kieu="sb" co={14} mau={dang ? M.tren : M.chu}>{m.ten}</Chu>
          </Pressable>
        );
      })}
    </ScrollView>
  );
}

/** Nhãn vàng «Mới thêm» — khoá trong danh sách đang học mà con chưa học buổi nào. */
export const NhanMoi = () => (
  <View style={{ paddingHorizontal: 8, paddingVertical: 2, borderRadius: 8, backgroundColor: M.canhSoft }}>
    <Chu kieu="sb" co={12} mau={M.canh}>Mới thêm</Chu>
  </View>
);

/** Ô nét đứt «+ Thêm khoá cho Na». */
export function OThem({ chu, bam }: { chu: string; bam: () => void }) {
  return (
    <Pressable onPress={bam} accessibilityRole="button" style={({ pressed }) => [{ minHeight: 52, borderRadius: 16, borderWidth: 1.5, borderStyle: "dashed",
      borderColor: M.chinhSang, backgroundColor: M.chinhSoft, alignItems: "center", justifyContent: "center", paddingHorizontal: 16 }, pressed && { opacity: 0.7 }]}>
      <Chu kieu="sb" co={15} mau={M.chinhDam}>+ {chu}</Chu>
    </Pressable>
  );
}
