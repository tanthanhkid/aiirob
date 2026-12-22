// Cài đặt: tài khoản, gói, liên kết, đăng xuất, xoá tài khoản.
import { Alert, Linking, View } from "react-native";
import { router } from "expo-router";
import Constants from "expo-constants";
import { goi, type Toi } from "@/lib/api";
import { moChat, T } from "@/lib/ho-tro";
import { usePhien } from "@/lib/phien";
import { Chu, Dong, LoiThuLai, M, Man, Nhom, Nut, The, useTai } from "@/lib/ui";

export default function CaiDat() {
  const { cauHinh, dangXuat } = usePhien();
  const { d, loi, matMang, tai, dangTai } = useTai(() => goi<Toi>("toi"));
  const web = cauHinh?.web ?? "https://aiirob.aiilab.vn";
  return (
    <Man tren tieu="Cài đặt" lv="so-tay" tai={tai} dangTai={dangTai}>
      <LoiThuLai loi={loi} tai={tai} matMang={matMang} />
      <The thu={0}>
        <Dong ic="nguoi" tieu={d?.ph.ten ?? (loi ? "Chưa tải được tên" : "Đang tải…")} phu={d?.ph.tenDangNhap} />
        <Dong ic="sach" tieu="Hồ sơ các con" phu="Quản lý tên, ảnh của con" bam={() => router.push("/ho-so-cac-con")} cuoi />
      </The>
      <Nhom tieu="Gói" />
      <The thu={1}><Dong ic="qua" tieu="Gói AiiRob" phu={cauHinh?.thuTien ? "Premium gia đình — xem hạn và giá" : "Miễn phí trong giai đoạn thử"} bam={() => router.push("/goi")} cuoi /></The>
      <Nhom tieu="Khác" />
      <The thu={2}>
        <Dong ic="dau_hoi" tieu={T.tieu} phu="Chat với AiiLab ngay trong app" bam={() => moChat("cai_dat")} />
        <Dong ic="lap_lanh" tieu="Học cùng ChatGPT/Claude" phu="Tuỳ chọn thêm cho nhà đã dùng ChatGPT hoặc Claude" bam={() => router.push("/ket-noi")} />
        <Dong ic="web" tieu="Mở bản web" phu={web.replace(/^https?:\/\//, "")} bam={() => Linking.openURL(web)} />
        <Dong ic="khien" tieu="Quyền riêng tư" bam={() => Linking.openURL(`${web}/quyen-rieng-tu`)} />
        <Dong ic="dau_hoi" tieu="Zalo AiiLab" phu="0946 011 320" bam={() => Linking.openURL("https://zalo.me/0946011320")} cuoi />
      </The>
      <Nut loai="vien" ic="thoat" chu="Đăng xuất" bam={() => Alert.alert("Đăng xuất khỏi máy này?", undefined, [{ text: "Huỷ", style: "cancel" }, { text: "Đăng xuất", onPress: dangXuat }])} />
      <View style={{ height: 24 }} />
      <Nut loai="nguy" chu="Xoá tài khoản" bam={() => router.push("/xoa-tai-khoan")} />
      <Chu co={12} mau={M.chu3} style={{ textAlign: "center" }}>AiiRob {Constants.expoConfig?.version} · AiiLab</Chu>
    </Man>
  );
}
