// Lõi của lib/hoi.ts (#309), tách khỏi react-native để kiểm bằng node: node --test src/lib/hoi.test.mjs
// `Alert.alert` của react-native-web là hàm rỗng ⇒ trên web mọi hộp hỏi/báo phải đi qua hộp thoại của trình duyệt.
type NutHoi = { text: string; style?: "cancel" | "default" | "destructive"; onPress?: () => void };
type May = { web: boolean; alert: (tieu: string, loi?: string, nut?: NutHoi[]) => void; trang: { confirm?: (chu: string) => boolean; alert?: (chu: string) => void } };
export type HoiXacNhan = { tieu: string; loi?: string; /** chữ nút đồng ý (native) */ dongY: string; /** chữ nút thôi, mặc định «Huỷ» */ huy?: string; /** nút đồng ý màu đỏ */ nguy?: boolean; lam: () => void };

const gop = (tieu: string, loi?: string) => (loi ? `${tieu}\n${loi}` : tieu);

export const taoHoi = (may: May) => ({
  /** Hỏi trước khi làm; chỉ chạy `lam` khi người dùng đồng ý. */
  hoiXacNhan({ tieu, loi, dongY, huy = "Huỷ", nguy, lam }: HoiXacNhan) {
    if (may.web) { if (may.trang.confirm?.(gop(tieu, loi))) lam(); return; }
    may.alert(tieu, loi, [{ text: huy, style: "cancel" }, { text: dongY, ...(nguy ? { style: "destructive" as const } : {}), onPress: lam }]);
  },
  /** Báo tin chỉ có nút OK. */
  baoTin(tieu: string, loi?: string) {
    if (may.web) may.trang.alert?.(gop(tieu, loi));
    else may.alert(tieu, loi);
  },
});
