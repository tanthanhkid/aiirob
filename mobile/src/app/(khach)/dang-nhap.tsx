import { useState } from "react";
import { Linking, View } from "react-native";
import { usePhien } from "@/lib/phien";
import { MXH } from "@/lib/mxh";
import { BaoLoi, Man, Nut, ONhap, useLam } from "@/lib/ui";
import { GOC } from "@/lib/api";

export default function DangNhap() {
  const { dangNhap } = usePhien();
  const [dd, setDd] = useState("");
  const [mk, setMk] = useState("");
  const { dangChay, loi, lam } = useLam();
  const gui = () => { if (dd.trim() && mk) lam(() => dangNhap(dd.trim(), mk)); };   // Enter trên bàn phím đi qua cùng điều kiện với nút
  return (
    <Man tieu="Phụ huynh đăng nhập" lv="chao" nenMem>
      <ONhap nhan="Email hoặc số điện thoại" value={dd} onChangeText={setDd} autoCapitalize="none" keyboardType="email-address" autoComplete="username" textContentType="username" />
      <ONhap nhan="Mật khẩu" value={mk} onChangeText={setMk} secureTextEntry autoComplete="current-password" textContentType="password" onSubmitEditing={gui} />
      <BaoLoi loi={loi} />
      <Nut chu="Đăng nhập" dangChay={dangChay} tat={!dd || !mk} bam={gui} />
      <View style={{ height: 8 }} />
      <MXH />
      <Nut loai="nhat" chu="Quyền riêng tư" bam={() => Linking.openURL(`${GOC}/quyen-rieng-tu`)} />
    </Man>
  );
}
