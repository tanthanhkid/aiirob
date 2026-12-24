// Các con: mỗi con một thẻ (#330) — đầu thẻ có số khoá đang học, lần học gần nhất, điểm thưởng; dưới là các khoá đang học, mỗi khoá một nút
// vào đúng khoá đó. Khoá học gần nhất đứng đầu và là nút đặc duy nhất; nhiều hơn hai khoá thì «Xem thêm», «＋ Khoá» mở màn Khóa của con (#279).
import { Pressable, View } from "react-native";
import { router } from "expo-router";
import { dangHocCua, goi, truoc, type Con, type KhoaDangHoc } from "@/lib/api";
import { chaoCacCon } from "@/lib/loi-chao";
import { trangThaiKhoa, xepGanNhat } from "@/lib/mo-ta-khoa";
import { docNhanHocThe, nhanHocThe } from "@/lib/nhan-hoc";
import { usePhien } from "@/lib/phien";
import { chonKhoa, mauCon, vaoHoc } from "@/lib/the-con";
import { Avt, Canh, Chu, DangTai, Icon, LoiThuLai, M, Man, Nut, The, useTai } from "@/lib/ui";

const TOI_DA_KHOA = 2;   // số khoá hiện trên thẻ, nhiều hơn thì «Xem thêm»

/** Câu Rob nói ở đầu trang: con nào chưa chọn khoá, con nào đang học. */
function loiChao(con: Con[]) {
  const chua = con.filter((c) => !dangHocCua(c).length).map((c) => c.ten);
  if (chua.length) return `${chua.join(", ")} chưa chọn khoá — chọn khoá là học được ngay.`;
  return "Hôm nay con học cùng Rob nhé — chọn khoá rồi đưa máy cho con.";
}

/** Một khoá trên thẻ con: tên (tối đa 2 dòng), trạng thái, nút vào học. Chữ hệ thống lớn không đủ chỗ thì nút xuống dòng riêng. */
function DongKhoaCon({ c, k, gan }: { c: Con; k: KhoaDangHoc; gan: boolean }) {
  return (
    <View style={{ flexDirection: "row", flexWrap: "wrap", alignItems: "center", columnGap: 12, rowGap: 8, paddingVertical: 12, borderTopWidth: 1, borderTopColor: M.vien }}>
      <View style={{ flexGrow: 1, flexShrink: 1, flexBasis: 140, minWidth: 0, gap: 2 }}>
        <Chu kieu="b" co={16} dong={2}>{k.ten}</Chu>
        <Chu co={14} mau={M.chu3} style={{ fontVariant: ["tabular-nums"] }}>{trangThaiKhoa(k)}</Chu>
      </View>
      <View style={{ flexShrink: 0 }}>
        <Nut gon loai={gan ? "chinh" : "vienTim"} chu={nhanHocThe(k)} nhanDoc={docNhanHocThe(c.ten, k)} bam={() => vaoHoc(c, k.ma)} />
      </View>
    </View>
  );
}

function TheCon({ c, i }: { c: Con; i: number }) {
  const ds = xepGanNhat(dangHocCua(c), c.hien);
  const du = ds.length - TOI_DA_KHOA;
  const moKhoa = () => router.push(`/tre/${c.id}/khoa`);
  return (
    <The thu={i} style={{ paddingVertical: 16 }}>
      <Pressable onPress={() => router.push(`/tre/${c.id}`)} accessibilityRole="button" accessibilityHint={`Mở hồ sơ ${c.ten}`}
        style={({ pressed }) => [{ gap: 8, paddingBottom: 12 }, pressed && { opacity: 0.7 }]}>
        <View style={{ flexDirection: "row", alignItems: "center", gap: 12 }}>
          <Avt ten={c.ten} mau={mauCon(i)} avatar={c.avatar} />
          <View style={{ flex: 1, minWidth: 0 }}>
            <Chu kieu="b" co={20} dong={2}>{c.ten}</Chu>
            <Chu co={14} mau={M.chu3}>{ds.length ? `Đang học ${ds.length} khoá` : c.khoa.length ? "Chưa chọn khoá" : "Chưa có khoá"}</Chu>
          </View>
        </View>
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
      {ds.slice(0, TOI_DA_KHOA).map((k, j) => <DongKhoaCon key={k.ma} c={c} k={k} gan={j === 0} />)}
      {du > 0 ? (
        <Pressable onPress={moKhoa} accessibilityRole="button" accessibilityLabel={`Xem thêm ${du} khoá của ${c.ten}`}
          style={({ pressed }) => [{ minHeight: 44, flexDirection: "row", alignItems: "center", gap: 4, borderTopWidth: 1, borderTopColor: M.vien }, pressed && { opacity: 0.7 }]}>
          <Chu kieu="sb" co={14} mau={M.chinhDam}>Xem thêm {du} khoá</Chu>
          <Icon ten="phai" mau={M.chinhDam} co={16} />
        </Pressable>
      ) : null}
      {ds.length ? <Nut loai="vien" chu="Khoá" ic="cong" nhanDoc={`Thêm khoá cho ${c.ten}`} bam={moKhoa} />
        : <Nut loai="vien" chu={c.khoa.length ? `Chọn khoá cho ${c.ten}` : `Nhập mã lớp cho ${c.ten}`} bam={() => chonKhoa(c)} />}
    </The>
  );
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
      {d?.con.map((c, i) => <TheCon key={c.id} c={c} i={i} />)}
      {d?.con.length ? <Nut loai="vien" chu="Thêm con" ic="cong" bam={() => router.push("/them-con")} /> : null}
    </Man>
  );
}
