// Các con: mỗi con một thẻ — khoá đang học, ngày x/y, lần học gần nhất, điểm thưởng; nút chính «Học ngay» mở trang học trong app.
import { Pressable, View } from "react-native";
import { router } from "expo-router";
import { goi, tienDo, truoc, type Con } from "@/lib/api";
import { usePhien } from "@/lib/phien";
import { Avt, BaoLoi, Chu, DangTai, Icon, M, Man, Nhan, Nut, The, TrongRong, useTai } from "@/lib/ui";

const MAU = ["#6C5CE7", "#FF6B5F", "#14B8A6", "#32B8E6", "#FBBF24", "#8B7CF6"];
export const mauCon = (i: number) => MAU[i % MAU.length];

export default function CacCon() {
  const { ph } = usePhien();
  const { d, loi, tai, dangTai } = useTai(() => goi<{ con: Con[] }>("gia-dinh"));
  return (
    <Man tren tieu={`Chào ${ph?.ten ?? "bạn"}`} phu="Con học cùng gia sư Rob ngay trong app" lv="chao" tai={tai} dangTai={dangTai}>
      <BaoLoi loi={loi} />
      {!d && !loi ? <DangTai /> : null}
      {d && !d.con.length ? (
        <>
          <TrongRong lv="nghi" chu="Chưa có con nào. Thêm tên các con — mỗi con một hồ sơ, khoá và tiến độ riêng." />
          <Nut chu="Thêm con" ic="cong" bam={() => router.push("/them-con")} />
        </>
      ) : null}
      {d?.con.map((c, i) => {
        const h = c.hien;
        const pt = h?.soNgay ? Math.min(1, (h.xong ? h.soNgay : h.ngay) / h.soNgay) : 0;
        return (
          <The key={c.id} thu={i} style={{ paddingVertical: 16, gap: 12 }}>
            <Pressable onPress={() => router.push(`/tre/${c.id}`)} accessibilityRole="button" style={({ pressed }) => [{ gap: 12 }, pressed && { opacity: 0.7 }]}>
              <View style={{ flexDirection: "row", alignItems: "center", gap: 12 }}>
                <Avt ten={c.ten} mau={mauCon(i)} />
                <View style={{ flex: 1 }}>
                  <Chu kieu="b" co={19}>{c.ten}</Chu>
                  <Chu co={13} mau={M.chu3}>{h ? `${h.ten}` : c.khoa.length ? "Chưa chọn khoá" : "Chưa có khoá"}</Chu>
                </View>
                {h ? <Nhan chu={tienDo(h)} loai={h.xong ? "ok" : h.daHoc ? "ok" : "xam"} /> : null}
              </View>
              {h?.soNgay ? (
                <View style={{ height: 8, borderRadius: 4, backgroundColor: M.chinhSoft, overflow: "hidden" }}>
                  <View style={{ width: `${pt * 100}%`, height: 8, borderRadius: 4, backgroundColor: M.chinh }} />
                </View>
              ) : null}
              <View style={{ flexDirection: "row", alignItems: "center", gap: 8 }}>
                <Chu co={13} mau={M.chu3} style={{ flex: 1 }}>{c.lanCuoi ? `Học lần cuối ${truoc(c.lanCuoi)}` : "Chưa học buổi nào"}{c.lop.length ? ` · Lớp ${c.lop.map((l) => l.ten).join(", ")}` : ""}</Chu>
                {c.diemThuong ? (
                  <View style={{ flexDirection: "row", alignItems: "center", gap: 4 }} accessibilityLabel={`${c.diemThuong} điểm thưởng`}>
                    <Icon ten="sao" mau={M.canh} co={14} />
                    <Chu kieu="b" co={12} mau={M.canh} style={{ fontVariant: ["tabular-nums"] }}>{c.diemThuong}</Chu>
                  </View>
                ) : null}
              </View>
            </Pressable>
            {h ? <Nut chu={`${c.ten} học ngay`} ic="sach" bam={() => router.push(`/tre/${c.id}/hoc`)} /> : (
              <Nut loai="vien" chu={c.khoa.length ? `Chọn khoá cho ${c.ten}` : `Nhập mã lớp cho ${c.ten}`} bam={() => router.push(c.khoa.length ? `/tre/${c.id}/khoa` : `/tre/${c.id}`)} />
            )}
          </The>
        );
      })}
      {d?.con.length ? <Nut loai="vien" chu="Thêm con" ic="cong" bam={() => router.push("/them-con")} /> : null}
    </Man>
  );
}
