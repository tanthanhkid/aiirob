// Chép một chạm (câu học cho ChatGPT/Claude — đường phụ, địa chỉ máy chủ) — sau khi chép đổi chữ nút 2 giây cho phụ huynh biết đã chép.
import { useState } from "react";
import { Share, View } from "react-native";
import * as Clipboard from "expo-clipboard";
import { Chu, M, Nut } from "./ui";

export function NutChep({ chu, nhan, hien, chiaSe }: { chu: string; nhan: string; hien?: boolean; chiaSe?: boolean }) {
  const [da, setDa] = useState(false);
  return (
    <View style={{ gap: 8 }}>
      {hien ? (
        <View style={{ backgroundColor: M.chinhSoft, borderRadius: 16, padding: 12 }}>
          <Chu co={14} mau={M.chu}>{chu}</Chu>
        </View>
      ) : null}
      <Nut
        ic={da ? "tick" : "chep"} chu={da ? "Đã chép — dán vào ChatGPT/Claude" : nhan}
        bam={async () => { await Clipboard.setStringAsync(chu); setDa(true); setTimeout(() => setDa(false), 2000); }}
      />
      {chiaSe ? <Nut loai="nhat" ic="gui" chu="Gửi sang máy con" bam={() => Share.share({ message: chu })} /> : null}
    </View>
  );
}
