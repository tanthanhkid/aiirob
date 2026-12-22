// Tab Học (#281, Bàn ph-tab-hoc): mỗi con một thẻ «Khoá đang học» + nút «Học ngay» (khoá học gần nhất); chưa có khoá thì «Chọn khoá».
// Chỉ nút mới vào học — chạm tên con mở hồ sơ, để khỏi bấm nhầm khi đưa máy cho con.
import { View } from "react-native";
import { router } from "expo-router";
import { goi, laDiemTong, type Con } from "@/lib/api";
import { chonKhoa, DauTheCon, vaoHoc } from "@/lib/the-con";
import { Chu, DangTai, Icon, LoiThuLai, M, Man, Nut, The, TrongRong, useTai } from "@/lib/ui";

export default function ChonConHoc() {
  const { d, loi, matMang, tai, dangTai } = useTai(() => goi<{ con: Con[] }>("gia-dinh"));
  return (
    <Man tren tieu="Chọn hồ sơ của con để học" phu="Rob sẽ học cùng con theo đúng khoá đã chọn." lv={d && !d.con.length ? undefined : "hoc"} tai={tai} dangTai={dangTai}>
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
        <The key={c.id} thu={i} style={{ paddingVertical: 16, gap: 12 }}>
          <DauTheCon c={c} i={i}>
            <View style={{ flexDirection: "row", alignItems: "center", gap: 8 }}>
              <Chu kieu="b" co={20} dong={1} style={{ flex: 1 }}>{c.ten}</Chu>
              {c.diemThuong ? (
                <View style={{ flexDirection: "row", alignItems: "center", gap: 4 }} accessibilityLabel={laDiemTong(c) ? `${c.diemThuong} điểm thưởng (tất cả khoá)` : `${c.diemThuong} điểm thưởng`}>
                  <Icon ten="sao" mau={M.canh} co={16} />
                  <Chu kieu="b" co={14} mau={M.canh} style={{ fontVariant: ["tabular-nums"] }}>{laDiemTong(c) ? `Tổng ${c.diemThuong}` : c.diemThuong}</Chu>
                </View>
              ) : null}
            </View>
            <Chu co={12} mau={M.chu3}>Khoá đang học</Chu>
            <Chu kieu="sb" co={14} mau={c.hien ? M.chu : M.chu3} dong={2}>{c.hien ? c.hien.ten : "Chưa chọn khoá"}</Chu>
          </DauTheCon>
          {c.hien ? <Nut chu="Học ngay" nhanDoc={`${c.ten} học ngay: ${c.hien.ten}`} ic="sach" bam={() => vaoHoc(c)} /> : (
            <Nut loai="vienTim" chu={c.khoa.length ? "Chọn khoá" : "Nhập mã lớp"} nhanDoc={c.khoa.length ? `Chọn khoá cho ${c.ten}` : `Nhập mã lớp cho ${c.ten}`} bam={() => chonKhoa(c)} />
          )}
        </The>
      ))}
    </Man>
  );
}
