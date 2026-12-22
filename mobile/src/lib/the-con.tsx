// Mảnh thẻ con dùng chung cho tab Học (#281) và Cài đặt › Hồ sơ các con (#283): màu avatar theo thứ tự con, đường «vào học» / «chọn khoá».
import { Pressable, View } from "react-native";
import { router } from "expo-router";
import type { ReactNode } from "react";
import type { Con } from "@/lib/api";
import { Avt, M } from "@/lib/ui";

const MAU = [M.chinh, M.coral, M.teal, M.troi, M.vang, M.chinhSang];
export const mauCon = (i: number) => MAU[i % MAU.length];

/** Vào học đúng khoá học gần nhất (`hien`) — cùng khoá ở mọi thẻ của con. */
export const vaoHoc = (c: Con) => router.push(c.hien ? `/tre/${c.id}/hoc?khoa=${encodeURIComponent(c.hien.ma)}` : `/tre/${c.id}/khoa`);
/** Con chưa chọn khoá: có khoá được cấp thì mở màn Khóa của con, chưa có khoá nào thì tới chỗ nhập mã lớp ở hồ sơ con. */
export const chonKhoa = (c: Con) => router.push(c.khoa.length ? `/tre/${c.id}/khoa` : `/tre/${c.id}`);

/** Hàng đầu của thẻ con: avatar + nội dung, chạm vào mở hồ sơ con. `phai` nằm ngoài vùng chạm đó (nút / liên kết riêng). */
export function DauTheCon({ c, i, children, phai }: { c: Con; i: number; children: ReactNode; phai?: ReactNode }) {
  return (
    <View style={{ flexDirection: "row", alignItems: "center", gap: 12 }}>
      <Pressable onPress={() => router.push(`/tre/${c.id}`)} accessibilityRole="button" accessibilityHint={`Mở hồ sơ ${c.ten}`}
        style={({ pressed }) => [{ flex: 1, minWidth: 0, minHeight: 48, flexDirection: "row", alignItems: "center", gap: 12 }, pressed && { opacity: 0.7 }]}>
        <Avt ten={c.ten} mau={mauCon(i)} co={48} avatar={c.avatar} />
        <View style={{ flex: 1, minWidth: 0, gap: 2 }}>{children}</View>
      </Pressable>
      {phai}
    </View>
  );
}
