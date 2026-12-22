// Xoá tài khoản ngay trong app (Apple 5.1.1(v)) — máy chủ xoá thật phụ huynh, hồ sơ các con, tiến độ học (kho.xoa_tk_ph).
// Gói mua qua App Store KHÔNG tự huỷ khi xoá tài khoản (Apple quản lý) → nhắc phụ huynh tự huỷ trước, có nút mở trang Đăng ký của Apple.
import { useState } from "react";
import { Linking, Pressable, View } from "react-native";
import { goi, type Toi } from "@/lib/api";
import { baoTin } from "@/lib/hoi";
import { usePhien } from "@/lib/phien";
import { BaoLoi, Chu, Icon, M, Man, Nut, The, useLam, useTai } from "@/lib/ui";

const DANG_KY_APPLE = "https://apps.apple.com/account/subscriptions";

export default function XoaTaiKhoan() {
  const { xoaKhoiMay } = usePhien();
  const [dongY, setDongY] = useState(false);
  const { lam, loi, dangChay } = useLam();
  const { d, loi: loiTai } = useTai(() => goi<Toi>("toi"));
  // Codex P1 #205: chưa kiểm xong gói (đang tải / lỗi) thì KHÔNG để bố mẹ xoá mà chưa thấy lời nhắc huỷ gói App Store.
  const dangKiem = !d && !loiTai;
  const nhacApple = d ? !!d.goiAppleDen : !!loiTai;
  const coApple = !!d?.lienKet?.includes("apple");
  const xoa = () => lam(async () => {
    await goi("xoa-tai-khoan", { dongY: true });
    baoTin("Đã xoá tài khoản", "Mọi dữ liệu của gia đình trên AiiRob đã được xoá. Cảm ơn phụ huynh đã dùng AiiRob.");
    await xoaKhoiMay();
  });
  return (
    <Man tieu="Xoá tài khoản" lv="trong-loi" day={<Nut loai="nguy" chu="Xoá vĩnh viễn" tat={!dongY || dangKiem} dangChay={dangChay || dangKiem} bam={xoa} />}>
      <The style={{ paddingVertical: 16, gap: 8 }}>
        <Chu kieu="sb">Sẽ bị xoá ngay và không khôi phục được:</Chu>
        {[
          "Tài khoản phụ huynh, mọi phiên đăng nhập và liên kết Apple/Google/Facebook",
          "Hồ sơ các con, khoá đang học, tiến độ, điểm thưởng",
          "Lịch sử hỏi gia sư Rob, nhận xét AI và tin nhắn hỗ trợ",
          "Kết nối AiiRob trong ChatGPT/Claude — AI không còn đọc được giáo trình",
          "Lớp các con đã vào (chỗ ngồi trả lại lớp) và thông tin gói trên AiiRob",
        ].map((x) => (
          <View key={x} style={{ flexDirection: "row", gap: 8 }}><Chu mau={M.chu3}>•</Chu><Chu mau={M.chu2} style={{ flex: 1 }}>{x}</Chu></View>
        ))}
      </The>
      {nhacApple ? (
        <The style={{ paddingVertical: 16, gap: 12, backgroundColor: M.canhSoft, borderColor: M.canhSoft }}>
          <View style={{ flexDirection: "row", gap: 8, alignItems: "flex-start" }}>
            <Icon ten="qua" mau={M.canh} co={18} />
            <Chu kieu="sb" style={{ flex: 1 }}>{d ? "Gói đang trả tiền qua App Store chưa bị huỷ" : "Nếu bạn có gói mua qua App Store"}</Chu>
          </View>
          <Chu co={14} mau={M.chu}>
            Xoá tài khoản không huỷ gói — Apple vẫn tự gia hạn và trừ tiền. Huỷ trước trong Cài đặt → tên bạn → Đăng ký → AiiRob.
          </Chu>
          <Nut loai="vien" chu="Mở Đăng ký của Apple" bam={() => Linking.openURL(DANG_KY_APPLE)} />
        </The>
      ) : null}
      {coApple ? (
        <Chu co={14} mau={M.chu2}>
          Bạn đăng nhập bằng Apple: AiiRob xoá mọi dữ liệu phía mình. Muốn gỡ hẳn AiiRob khỏi Apple ID: Cài đặt → tên bạn →
          Đăng nhập bằng Apple → AiiRob → Ngừng sử dụng.
        </Chu>
      ) : null}
      <Pressable onPress={() => setDongY(!dongY)} accessibilityRole="checkbox" accessibilityState={{ checked: dongY }} style={{ flexDirection: "row", gap: 12, alignItems: "center", paddingVertical: 8, minHeight: 48 }}>
        <View style={{ width: 24, height: 24, borderRadius: 8, borderWidth: 2, borderColor: dongY ? M.loi : M.vienO, backgroundColor: dongY ? M.loi : M.the, alignItems: "center", justifyContent: "center" }}>
          {dongY ? <Icon ten="tick" mau={M.tren} co={16} /> : null}
        </View>
        <Chu style={{ flex: 1 }}>Tôi hiểu và muốn xoá tài khoản.</Chu>
      </Pressable>
      <BaoLoi loi={loi} />
    </Man>
  );
}
