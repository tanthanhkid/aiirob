// Mảnh chung của hai màn Xong buổi: nói chuyện với Rob (tre/[id]/xong-buoi.tsx, #249) và luyện từng câu (lib/xong-luyen.tsx, #334).
import type { ReactNode } from "react";
import { Pressable, View } from "react-native";
import type { BuoiSau, KetLuan } from "./api";
import { Chu, Icon, M, Nhan, Rob, The } from "./ui";

/** Nút X ở đầu màn. */
export function NutDong({ bam, nhan = "Đóng, về trang học" }: { bam: () => void; nhan?: string }) {
  return (
    <Pressable onPress={bam} accessibilityRole="button" accessibilityLabel={nhan} hitSlop={8}
      style={{ minWidth: 44, minHeight: 44, alignItems: "center", justifyContent: "center" }}>
      <Icon ten="x" mau={M.chu} co={24} />
    </Pressable>
  );
}

/** Thẻ Rob khen: mascot + câu khen lớn + dòng điểm. */
export function TheKhen({ tieu, children }: { tieu: string; children?: ReactNode }) {
  return (
    <The style={{ flexDirection: "row", alignItems: "center", gap: 12, paddingVertical: 12 }}>
      <Rob ten="sao" co={80} />
      <View style={{ flex: 1, gap: 4 }}>
        <Chu kieu="b" co={24}>{tieu}</Chu>
        {children}
      </View>
    </The>
  );
}

/** Ô số liệu: số to + nhãn nhỏ. Các ô chia đều hàng; máy 320 thì chữ tự xuống dòng (không cắt). */
export function So({ so, nhan }: { so: number | string; nhan: string }) {
  return (
    <The style={{ flex: 1, alignItems: "center", gap: 4, paddingHorizontal: 8, paddingVertical: 12 }}>
      <View accessible accessibilityLabel={`${so} ${nhan}`} style={{ alignItems: "center", gap: 4 }}>
        <Chu kieu="b" co={24} style={{ fontVariant: ["tabular-nums"], textAlign: "center" }}>{so}</Chu>
        <Chu co={14} mau={M.chu2} style={{ textAlign: "center" }}>{nhan}</Chu>
      </View>
    </The>
  );
}

export const nhanKetQua = (k: KetLuan["ketQua"]) => (k === "dat" ? "Đạt" : "Cần ôn");

/** #349 kết luận của buổi: nhãn Đạt / Cần ôn + số câu + câu nên ôn. Dùng chung màn Xong buổi, trang buổi và báo cáo của Ba Mẹ. */
export function KetLuanBuoi({ kl }: { kl: KetLuan }) {
  return (
    <View style={{ gap: 8 }}>
      <View style={{ flexDirection: "row", flexWrap: "wrap", alignItems: "center", gap: 8 }}>
        <Nhan chu={nhanKetQua(kl.ketQua)} loai={kl.ketQua === "dat" ? "ok" : "canh"} />
        <Chu co={14} mau={M.chu2}>{kl.kiemTra ? "Kiểm tra đúng" : "Nói vững"} {kl.dung}/{kl.tong} câu</Chu>
      </View>
      {kl.canOn.length ? <Chu co={14} mau={M.chu2}>Nên ôn: {kl.canOn.map((c) => `«${c}»`).join(", ")}</Chu> : null}
    </View>
  );
}

export const DongBuoiSau = ({ sau }: { sau: BuoiSau }) => (
  <Chu co={14} mau={M.chu3} style={{ textAlign: "center" }}>Buổi sau: Buổi {sau.so}{sau.chuDe ? ` · ${sau.chuDe}` : ""}</Chu>
);
