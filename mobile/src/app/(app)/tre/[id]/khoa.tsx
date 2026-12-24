// Khóa của <con> (#276, Bàn them-xxk2z464): một con học NHIỀU khoá cùng lúc. Hai phần — «<con> đang học · N khóa» (tiến độ + «Ngừng học»)
// và «Thêm khóa khác» (lọc theo môn, độ tuổi · số buổi · phút mỗi buổi, nút «+ Thêm» — #332). Ngừng học hỏi lại một câu, tiến độ giữ nguyên (máy chủ #275). Danh sách chỉ đổi khi máy chủ trả OK.
import { useState } from "react";
import { ActivityIndicator, Pressable, useWindowDimensions } from "react-native";
import { router, useLocalSearchParams } from "expo-router";
import { buoiCua, dangHocCua, goi, quenKhoaHoc, type Con } from "@/lib/api";
import { hoiXacNhan } from "@/lib/hoi";
import { khiVui } from "@/lib/ho-tro";
import { dsMon, moTaKhoa } from "@/lib/mo-ta-khoa";
import { DongKhoa, LocMon } from "@/lib/the-khoa";
import { BaoLoi, Chu, DangTai, LoiThuLai, M, Man, Nhom, Nut, The, useLam, useTai } from "@/lib/ui";

function hoiNgung(ten: string, con: string, lam: () => void) {
  hoiXacNhan({ tieu: `Ngừng khoá «${ten}» cho ${con}?`, loi: "Tiến độ vẫn giữ, thêm lại là học tiếp.", dongY: "Ngừng", huy: "Thôi", nguy: true, lam });
}

export default function KhoaCuaCon() {
  const { id } = useLocalSearchParams<{ id: string }>();
  const { d, loi, matMang, tai } = useTai(() => goi<{ con: Con[] }>("gia-dinh"));
  const { lam, loi: loiGhi, matMang: mmGhi, dangChay } = useLam();
  const [dangGhi, setDangGhi] = useState<string | null>(null);   // khoá đang lưu — vòng quay ở đúng dòng đó
  // Từ máy 375 nút «+ Thêm» đứng bên phải; máy hẹp hơn hoặc chữ hệ thống lớn thì ở dòng phụ, tên khoá giữ hết bề ngang (#290)
  const benTu = 375 * Math.max(1, useWindowDimensions().fontScale);
  const [monChon, setMonChon] = useState<string | null>(null);   // môn đang lọc ở «Thêm khóa khác»; null = tất cả
  if (!d) return <Man>{loi ? <LoiThuLai loi={loi} tai={tai} matMang={matMang} /> : <DangTai />}</Man>;
  const c = d.con.find((x) => x.id === id);
  if (!c) return <Man><BaoLoi loi="Không thấy hồ sơ này." /></Man>;
  const dang = dangHocCua(c);
  const khac = c.khoa.filter((k) => !dang.some((x) => x.ma === k.ma));
  const mon = dsMon(khac), coLoc = mon.length > 1;
  // Môn đang lọc hết khoá để thêm (vừa thêm khoá cuối cùng của môn đó) ⇒ về «Tất cả», không để danh sách trống
  if (monChon && !(coLoc && mon.some((m) => m.ma === monChon))) setMonChon(null);
  const hienKhac = monChon ? khac.filter((k) => k.mon?.ma === monChon) : khac;
  const them = (ma: string) => {
    setDangGhi(ma);
    void lam(async () => {
      await goi(`con/${id}/khoa`, { ma, chiThem: true });
      void khiVui();
      router.push(`/tre/${id}/da-them?ma=${encodeURIComponent(ma)}`);
    }).finally(() => setDangGhi(null));
  };
  const ngung = (ma: string) => {
    setDangGhi(ma);
    void lam(async () => { await goi(`con/${id}/khoa/ngung`, { ma }); quenKhoaHoc(id, ma); await tai(); }).finally(() => setDangGhi(null));
  };
  const xong = () => (router.canGoBack() ? router.back() : router.replace(`/tre/${id}`));
  return (
    <Man tieu={`Khóa của ${c.ten}`} lv="hoc" day={<Nut chu="Xong" bam={xong} />}>
      {!c.khoa.length ? (
        <The style={{ gap: 12 }}>
          <Chu mau={M.chu2}>{c.ten} chưa có khoá nào để chọn. Nhập mã lớp thầy cô đưa ở hồ sơ con, hoặc nhắn AiiLab mở khoá.</Chu>
          <Nut loai="vien" chu="Nhập mã lớp" bam={() => router.replace(`/tre/${id}`)} />
        </The>
      ) : null}
      {dang.length ? (
        <>
          <Nhom tieu={`${c.ten} đang học · ${dang.length} khóa`} />
          {dang.map((k, i) => (
            <The key={k.ma} thu={i} style={{ paddingVertical: 16 }}>
              <DongKhoa k={k} phu={`${buoiCua(k)} · ${k.daHoc ? `${k.diem} điểm` : "mới thêm"}`} phai={
                dangChay && dangGhi === k.ma ? <ActivityIndicator color={M.chinh} /> : (
                  <Pressable onPress={() => hoiNgung(k.ten, c.ten, () => ngung(k.ma))} disabled={dangChay} accessibilityRole="button"
                    accessibilityLabel={`Ngừng học ${k.ten}`} hitSlop={8} style={{ minHeight: 44, justifyContent: "center" }}>
                    <Chu kieu="sb" co={13} mau={M.chu3}>Ngừng học</Chu>
                  </Pressable>
                )} />
            </The>
          ))}
        </>
      ) : null}
      {khac.length ? (
        <>
          <Nhom tieu="Thêm khóa khác" />
          {coLoc ? <LocMon ds={mon} chon={monChon} doi={setMonChon} /> : null}
          {hienKhac.map((k, i) => (
            <The key={k.ma} thu={dang.length + i} style={{ paddingVertical: 16 }}>
              <DongKhoa k={k} phu={moTaKhoa(k)} khongThanh benTu={benTu} phai={
                dangChay && dangGhi === k.ma ? <ActivityIndicator color={M.chinh} />
                  : <Nut gon loai="vienTim" chu="+ Thêm" nhanDoc={`Thêm khoá ${k.ten} cho ${c.ten}`} tat={dangChay} bam={() => them(k.ma)} />} />
            </The>
          ))}
        </>
      ) : null}
      <BaoLoi loi={loiGhi} matMang={mmGhi} />
    </Man>
  );
}
