// Tab Học: "Hôm nay ai học?" — chạm tên con là vào học ngay (con/[id]/hoc). Đưa máy cho con từ đây.
import { Pressable, View } from "react-native";
import { router } from "expo-router";
import { dangHocCua, goi, laDiemTong, type Con } from "@/lib/api";
import { Avt, Chu, DangTai, Icon, LoiThuLai, M, Man, Nut, The, TrongRong, useTai } from "@/lib/ui";
import { mauCon } from "./index";

export default function ChonConHoc() {
  const { d, loi, matMang, tai, dangTai } = useTai(() => goi<{ con: Con[] }>("gia-dinh"));
  return (
    <Man tren tieu="Hôm nay ai học?" phu="Chạm tên con rồi đưa máy cho con học cùng Rob." lv={d && !d.con.length ? undefined : "hoc"} tai={tai} dangTai={dangTai}>
      <LoiThuLai loi={loi} tai={tai} matMang={matMang} />
      {!d && !loi ? <DangTai /> : null}
      {d && !d.con.length ? (
        <>
          <TrongRong lv="ngu" chu="Chưa có con nào. Thêm tên con để bắt đầu học.">
            <Nut chu="Thêm con" ic="cong" bam={() => router.push("/them-con")} />
          </TrongRong>
        </>
      ) : null}
      {d?.con.map((c, i) => (
        <The key={c.id} thu={i} style={{ paddingHorizontal: 0 }}>
          <Pressable onPress={() => router.push(c.hien ? `/tre/${c.id}/hoc` : c.khoa.length ? `/tre/${c.id}/khoa` : `/tre/${c.id}`)} accessibilityRole="button"
            accessibilityLabel={c.hien ? `${c.ten} học ngay: ${c.hien.ten}` : c.khoa.length ? `Chọn khoá cho ${c.ten}` : `Nhập mã lớp cho ${c.ten}`}
            style={({ pressed }) => [{ flexDirection: "row", alignItems: "center", gap: 12, padding: 16, minHeight: 72 }, pressed && { opacity: 0.7, transform: [{ scale: 0.98 }] }]}>
            <Avt ten={c.ten} mau={mauCon(i)} co={48} />
            <View style={{ flex: 1, gap: 2 }}>
              <Chu kieu="b" co={20}>{c.ten}</Chu>
              {/* Lần đầu dùng: nói rõ bước tiếp (chọn khoá / buổi đầu) bằng màu nhấn, không chỉ chữ xám. */}
              {c.hien ? (
                <Chu co={14} mau={c.lanCuoi ? M.chu3 : M.chinhDam} dong={1}>{dangHocCua(c).length > 1 ? `Đang học ${dangHocCua(c).length} khoá · ${c.hien.ten}`
                  : c.lanCuoi ? c.hien.ten : `${c.hien.ten} · Chạm để học buổi đầu`}</Chu>
              ) : (
                <Chu kieu="sb" co={14} mau={M.chinhDam}>{c.khoa.length ? "Chọn khoá để bắt đầu học" : "Nhập mã lớp để có khoá học"}</Chu>
              )}
            </View>
            {c.diemThuong ? (
              <View style={{ flexDirection: "row", alignItems: "center", gap: 4 }} accessibilityLabel={laDiemTong(c) ? `${c.diemThuong} điểm thưởng (tất cả khoá)` : `${c.diemThuong} điểm thưởng`}>
                <Icon ten="sao" mau={M.canh} co={16} />
                <Chu kieu="b" co={14} mau={M.canh} style={{ fontVariant: ["tabular-nums"] }}>{laDiemTong(c) ? `Tổng ${c.diemThuong}` : c.diemThuong}</Chu>
              </View>
            ) : null}
            <Icon ten="phai" mau={M.chu3} co={20} />
          </Pressable>
        </The>
      ))}
    </Man>
  );
}
