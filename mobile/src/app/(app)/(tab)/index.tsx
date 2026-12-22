// Các con: mỗi con một thẻ — khoá học gần nhất (#276: con học nhiều khoá thì thẻ hiện khoá vừa học, «Học ngay» vào đúng khoá đó), buổi x/y, lần học gần nhất, điểm thưởng; nút chính «Học ngay» mở trang học trong app, «＋ Khoá» mở màn Khóa của con (#279).
import { Pressable, View } from "react-native";
import { router } from "expo-router";
import { goi, tienDo, tiLe, truoc, type Con } from "@/lib/api";
import { chaoCacCon } from "@/lib/loi-chao";
import { usePhien } from "@/lib/phien";
import { chonKhoa, mauCon, vaoHoc } from "@/lib/the-con";
import { Avt, Canh, Chu, DangTai, Icon, LoiThuLai, M, Man, Nhan, Nut, The, useTai } from "@/lib/ui";

/** Câu Rob nói ở đầu trang: con nào chưa chọn khoá, con nào đang học. */
function loiChao(con: Con[]) {
  const chua = con.filter((c) => !c.hien).map((c) => c.ten);
  if (chua.length) return `${chua.join(", ")} chưa chọn khoá — chọn khoá là học được ngay.`;
  return "Hôm nay con học cùng Rob nhé — chạm «học ngay» rồi đưa máy cho con.";
}

export default function CacCon() {
  const { ph } = usePhien();
  const { d, loi, matMang, tai, dangTai } = useTai(() => goi<{ con: Con[] }>("gia-dinh"));
  return (
    <Man tren tieu="Các con" tai={tai} dangTai={dangTai}>
      {d?.con.length ? (
        <Canh canh="canh-cac-con" tuThe="chao" tieu={chaoCacCon(ph)} loi={loiChao(d.con)} />
      ) : null}
      <LoiThuLai loi={loi} tai={tai} matMang={matMang} />
      {!d && !loi ? <DangTai /> : null}
      {d && !d.con.length ? (
        <>
          <Canh giua canh="canh-trong" tuThe="nghi" tieu="Rob đang chờ học trò" loi="Thêm tên các con — mỗi con một hồ sơ, khoá và tiến độ riêng.">
            <Nut chu="Thêm con" ic="cong" bam={() => router.push("/them-con")} />
          </Canh>
        </>
      ) : null}
      {d?.con.map((c, i) => {
        const h = c.hien;
        const pt = h ? tiLe(h) : 0;
        return (
          <The key={c.id} thu={i} style={{ paddingVertical: 16, gap: 12 }}>
            <Pressable onPress={() => router.push(`/tre/${c.id}`)} accessibilityRole="button" style={({ pressed }) => [{ gap: 12 }, pressed && { opacity: 0.7 }]}>
              <View style={{ flexDirection: "row", alignItems: "center", gap: 12 }}>
                <Avt ten={c.ten} mau={mauCon(i)} avatar={c.avatar} />
                {/* Tên giữ ít nhất nửa hàng; nhãn tiến độ không đủ chỗ thì tự xuống dưới tên khoá (#304). */}
                <View style={{ flex: 1, minWidth: 0, flexDirection: "row", flexWrap: "wrap", alignItems: "center", columnGap: 12, rowGap: 4 }}>
                  <View style={{ flexGrow: 1, flexShrink: 1, flexBasis: "50%", minWidth: 0 }}>
                    <Chu kieu="b" co={20} dong={2}>{c.ten}</Chu>
                    <Chu co={14} mau={M.chu3} dong={2}>{h ? `${h.ten}` : c.khoa.length ? "Chưa chọn khoá" : "Chưa có khoá"}</Chu>
                  </View>
                  {h ? <View style={{ flexShrink: 0 }}><Nhan chu={tienDo(h)} loai={h.xong ? "ok" : h.daHoc ? "ok" : "xam"} /></View> : null}
                </View>
              </View>
              {h?.soNgay ? (
                <View style={{ height: 8, borderRadius: 4, backgroundColor: M.chinhSoft, overflow: "hidden" }} accessible accessibilityRole="progressbar"
                  accessibilityLabel={`Tiến độ khoá của ${c.ten}`} accessibilityValue={{ min: 0, max: 100, now: Math.round(pt * 100) }}>
                  <View style={{ width: `${pt * 100}%`, height: 8, borderRadius: 4, backgroundColor: M.chinh }} />
                </View>
              ) : null}
              <View style={{ flexDirection: "row", alignItems: "center", gap: 8 }}>
                <Chu co={14} mau={M.chu3} style={{ flex: 1 }}>{c.lanCuoi ? `Học lần cuối ${truoc(c.lanCuoi)}` : "Chưa học buổi nào"}{c.lop.length ? ` · Lớp ${c.lop.map((l) => l.ten).join(", ")}` : ""}</Chu>
                {c.diemThuong ? (
                  <View style={{ flexDirection: "row", alignItems: "center", gap: 4 }} accessibilityLabel={`${c.diemThuong} điểm thưởng`}>
                    <Icon ten="sao" mau={M.canh} co={14} />
                    <Chu kieu="b" co={12} mau={M.canh} style={{ fontVariant: ["tabular-nums"] }}>{c.diemThuong}</Chu>
                  </View>
                ) : null}
              </View>
            </Pressable>
            {h ? (
              <View style={{ flexDirection: "row", flexWrap: "wrap", gap: 8 }}>
                <View style={{ flexGrow: 1 }}>
                  <Nut gon chu="Học ngay" nhanDoc={`${c.ten} học ngay`} ic="sach" bam={() => vaoHoc(c)} />
                </View>
                <View style={{ flexShrink: 0 }}>
                  <Nut gon loai="vienTim" chu="Khoá" ic="cong" nhanDoc={`Thêm khoá cho ${c.ten}`} bam={() => router.push(`/tre/${c.id}/khoa`)} />
                </View>
              </View>
            ) : (
              <Nut loai="vien" chu={c.khoa.length ? `Chọn khoá cho ${c.ten}` : `Nhập mã lớp cho ${c.ten}`} bam={() => chonKhoa(c)} />
            )}
          </The>
        );
      })}
      {d?.con.length ? <Nut loai="vien" chu="Thêm con" ic="cong" bam={() => router.push("/them-con")} /> : null}
    </Man>
  );
}
