import { useState } from "react";
import { Linking } from "react-native";
import { usePhien } from "@/lib/phien";
import { MXH } from "@/lib/mxh";
import { BaoLoi, Chu, M, Man, Nut, ONhap, useLam } from "@/lib/ui";
import { GOC } from "@/lib/api";

export default function DangKy() {
  const { dangKy } = usePhien();
  const [ten, setTen] = useState("");
  const [dd, setDd] = useState("");
  const [mk, setMk] = useState("");
  const { dangChay, loi, lam } = useLam();
  const thieuMk = mk.length > 0 && mk.length < 6;
  const gui = () => { if (ten.trim() && dd.trim() && mk.length >= 6) lam(() => dangKy(ten.trim(), dd.trim(), mk)); };
  return (
    <Man nenMem tieu="Đăng ký phụ huynh" phu="Một tài khoản cho cả nhà: thêm tên các con, mỗi con học bằng hồ sơ riêng." lv="chi">
      <ONhap nhan="Tên của bạn" value={ten} onChangeText={setTen} placeholder="vd: Mẹ Lan" autoComplete="name" />
      <ONhap nhan="Email hoặc số điện thoại" value={dd} onChangeText={setDd} autoCapitalize="none" keyboardType="email-address" autoComplete="email" />
      <ONhap nhan="Mật khẩu (ít nhất 6 ký tự)" value={mk} onChangeText={setMk} secureTextEntry autoComplete="new-password" textContentType="newPassword" onSubmitEditing={gui} />
      {thieuMk ? <Chu co={14} mau={M.chu2} style={{ marginTop: -4 }}>Mật khẩu cần ít nhất 6 ký tự (còn thiếu {6 - mk.length}).</Chu> : null}
      <BaoLoi loi={loi} />
      <Nut chu="Tạo tài khoản" dangChay={dangChay} tat={!ten || !dd || mk.length < 6} bam={gui} />
      <MXH />
      <Chu co={12} mau={M.chu3} style={{ textAlign: "center" }}>Dành cho phụ huynh. Con học ngay trong app, bằng hồ sơ riêng.</Chu>
      <Nut loai="nhat" chu="Điều khoản và quyền riêng tư" bam={() => Linking.openURL(`${GOC}/dieu-khoan`)} />
    </Man>
  );
}
