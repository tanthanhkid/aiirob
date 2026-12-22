// Đăng ký phụ huynh, bước 1: email + mật khẩu → gửi mã 6 số qua email (#293). Bước 2: xac-thuc.tsx.
import { useState } from "react";
import { Linking, Text } from "react-native";
import { router } from "expo-router";
import { MXH } from "@/lib/mxh";
import { laEmail, xinMa } from "@/lib/dang-ky-email";
import { BaoLoi, Chu, F, M, Man, Nut, ONhap, useLam } from "@/lib/ui";
import { GOC } from "@/lib/api";

const LienKet = ({ chu, duong }: { chu: string; duong: string }) => (
  <Text accessibilityRole="link" onPress={() => Linking.openURL(`${GOC}/${duong}`)}
    style={{ color: M.chinhDam, fontFamily: F.sb, textDecorationLine: "underline" }}>{chu}</Text>
);

export default function DangKy() {
  const [email, setEmail] = useState("");
  const [mk, setMk] = useState("");
  const [mk2, setMk2] = useState("");
  const { dangChay, loi, matMang, lam } = useLam();
  const em = email.trim().toLowerCase();
  const du = laEmail(em) && mk.length >= 6 && mk === mk2;
  const gui = () => {
    if (du && !dangChay) void lam(async () => { await xinMa(em, mk); router.push("/xac-thuc"); });
  };
  return (
    <Man nenMem tieu="Đăng ký Phụ huynh" phu="Một tài khoản cho cả nhà." lv="chi">
      <ONhap nhan="Email" value={email} onChangeText={setEmail} placeholder="ten@gmail.com" autoCapitalize="none" autoCorrect={false}
        keyboardType="email-address" autoComplete="email" textContentType="emailAddress" />
      <Chu co={14} mau={M.chu2} style={{ marginTop: -4 }}>Rob gửi mã xác nhận 6 số vào email này. Không dùng để quảng cáo.</Chu>
      <ONhap nhan="Mật khẩu (ít nhất 6 ký tự)" value={mk} onChangeText={setMk} secureTextEntry autoComplete="new-password" textContentType="newPassword" />
      {mk.length > 0 && mk.length < 6 ? <Chu co={14} mau={M.chu2} style={{ marginTop: -4 }}>Mật khẩu cần ít nhất 6 ký tự (còn thiếu {6 - mk.length}).</Chu> : null}
      <ONhap nhan="Nhập lại mật khẩu" value={mk2} onChangeText={setMk2} secureTextEntry autoComplete="new-password" textContentType="newPassword" onSubmitEditing={gui} />
      {mk2.length > 0 && mk2 !== mk ? <Chu co={14} mau={M.loi} style={{ marginTop: -4 }}>Mật khẩu nhập lại chưa khớp.</Chu> : null}
      <BaoLoi loi={loi} matMang={matMang} />
      <Nut chu="Gửi mã xác nhận →" nhanDoc="Gửi mã xác nhận" dangChay={dangChay} tat={!du} bam={gui} />
      <Chu co={14} mau={M.chu2} style={{ textAlign: "center" }}>
        Khi tiếp tục, Phụ huynh đồng ý với <LienKet chu="Điều khoản sử dụng" duong="dieu-khoan" /> và <LienKet chu="Chính sách bảo mật" duong="quyen-rieng-tu" />.
      </Chu>
      <MXH />
      <Nut loai="nhat" chu="Đã có tài khoản? Đăng nhập" bam={() => router.replace("/dang-nhap")} />
    </Man>
  );
}
