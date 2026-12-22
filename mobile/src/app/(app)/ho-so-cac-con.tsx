// Cài đặt › Hồ sơ các con (#283, Bàn them-4uspgoft): mỗi con một thẻ — điểm thưởng, khoá học gần nhất + tiến độ, nút khoá; cuối màn «Thêm con mới».
import { Pressable } from "react-native";
import { router } from "expo-router";
import { buoiCua, dangHocCua, goi, type Con } from "@/lib/api";
import { chonKhoa, DauTheCon } from "@/lib/the-con";
import { Chu, DangTai, Icon, LoiThuLai, M, Man, Nut, The, TrongRong, useTai, VUNG_CHAM } from "@/lib/ui";

/** «Đang học Buổi 1/3» của khoá học gần nhất. */
function dongTienDo(c: Con) {
  const k = dangHocCua(c).find((x) => x.ma === c.hien?.ma) ?? (c.hien ? { ...c.hien, diem: 0, buoi: null } : null);
  if (!k) return "";
  if (k.xong) return "Đã học xong khoá";
  return k.daHoc ? `Đang học ${buoiCua(k)}` : "Chưa học buổi nào";
}

export default function HoSoCacCon() {
  const { d, loi, matMang, tai, dangTai } = useTai(() => goi<{ con: Con[] }>("gia-dinh"));
  const them = <Nut loai="vien" chu="Thêm con mới" ic="cong" bam={() => router.push("/them-con")} />;
  return (
    <Man tieu="Hồ sơ các con" tai={tai} dangTai={dangTai}>
      <LoiThuLai loi={loi} tai={tai} matMang={matMang} />
      {!d && !loi ? <DangTai /> : null}
      {d && !d.con.length ? <TrongRong lv="nghi" chu="Chưa có con nào. Thêm tên con để tạo hồ sơ đầu tiên.">{them}</TrongRong> : null}
      {d?.con.map((c, i) => (
        <The key={c.id} thu={i} style={{ paddingVertical: 16, gap: 12 }}>
          <DauTheCon c={c} i={i} phai={
            <Pressable onPress={() => router.push(`/tre/${c.id}/sua`)} accessibilityRole="button" accessibilityLabel={`Sửa tên ${c.ten}`}
              style={({ pressed }) => [VUNG_CHAM, { flexDirection: "row", gap: 4 }, pressed && { opacity: 0.6 }]}>
              <Chu kieu="sb" co={14} mau={M.chinhDam}>Sửa tên</Chu>
              <Icon ten="phai" mau={M.chinhDam} co={16} />
            </Pressable>
          }>
            <Chu kieu="b" co={20} dong={1}>{c.ten}</Chu>
            <Chu co={14} mau={M.chu3} style={{ fontVariant: ["tabular-nums"] }}>{c.diemThuong ?? 0} điểm thưởng</Chu>
          </DauTheCon>
          <Chu kieu="sb" co={16} dong={2}>{c.hien ? c.hien.ten : "Chưa chọn khoá học"}</Chu>
          <Chu co={14} mau={M.chu3} style={{ marginTop: -8, fontVariant: ["tabular-nums"] }}>{c.hien ? dongTienDo(c) : "Chọn khoá để con bắt đầu học"}</Chu>
          <Nut loai={c.hien ? "vien" : "vienTim"} chu={c.hien ? "Khoá học" : c.khoa.length ? "Chọn khoá học" : "Nhập mã lớp"}
            nhanDoc={c.hien ? `Khoá học của ${c.ten}` : c.khoa.length ? `Chọn khoá học cho ${c.ten}` : `Nhập mã lớp cho ${c.ten}`} bam={() => chonKhoa(c)} />
        </The>
      ))}
      {d?.con.length ? them : null}
    </Man>
  );
}
