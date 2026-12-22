// Cài đặt (#286, Bàn ph-cai-dat): thẻ chào có Rob, thẻ tím «Gói học AiiRob», nhóm GIA ĐÌNH & TÙY CHỌN HỌC / TRỢ GIÚP, đăng xuất, xoá tài khoản.
import { Alert, Linking, View } from "react-native";
import { router } from "expo-router";
import Constants from "expo-constants";
import { chaoPhuHuynh, goi, noiTenCon, type Con } from "@/lib/api";
import { moChat } from "@/lib/ho-tro";
import { usePhien } from "@/lib/phien";
import { Canh, Chu, chuTren, Dong, LoiThuLai, M, Man, Nhom, Nut, The, useTai } from "@/lib/ui";

export default function CaiDat() {
  const { ph, cauHinh, dangXuat } = usePhien();
  const { d, loi, matMang, tai, dangTai } = useTai(() => goi<{ con: Con[] }>("gia-dinh"));
  const web = cauHinh?.web ?? "https://aiirob.aiilab.vn";
  const ten = d?.con.map((c) => c.ten) ?? [];
  const chu = chuTren(M.chinh);
  return (
    <Man tren tieu="Cài đặt" tai={tai} dangTai={dangTai}>
      <Canh tuThe="so-tay" tieu={chaoPhuHuynh(ph)}
        loi={ten.length ? `Rob đồng hành cùng ${noiTenCon(ten)} mỗi ngày.` : "Rob sẵn sàng đồng hành cùng con của bạn mỗi ngày."} />
      <LoiThuLai loi={loi} tai={tai} matMang={matMang} />
      <The thu={0} style={{ backgroundColor: M.chinh, borderColor: M.chinh, paddingVertical: 16, gap: 8 }}>
        <Chu kieu="b" co={20} mau={chu}>Gói học AiiRob</Chu>
        <Chu co={16} mau={chu}>Xem gói đang dùng và quyền lợi của gia đình.</Chu>
        <Nut loai="trang" chu="Xem gói học" bam={() => router.push("/goi")} />
      </The>
      <Nhom tieu="Gia đình & tùy chọn học" />
      <The thu={1}>
        <Dong ic="nguoi" chuBieu={ten.slice(0, 2).map((t) => t.trim().charAt(0).toUpperCase()).join("")} tieu="Hồ sơ các con" phu="Quản lý tên, ảnh của con" bam={() => router.push("/ho-so-cac-con")} />
        <Dong ic="lap_lanh" tieu="Học cùng ChatGPT/Claude" phu="Tuỳ chọn, học trên máy tính" bam={() => router.push("/ket-noi")} cuoi />
      </The>
      <Nhom tieu="Trợ giúp" />
      <The thu={2}>
        {/* Bàn ghi «Giải đáp 24/7» — dùng giờ trực thật, khớp lib/ho-tro.ts */}
        <Dong ic="chat" tieu="Chat hỗ trợ với AiiLab" phu="Thường trả lời trong ngày (8:00–21:00)" bam={() => moChat("cai_dat")} />
        <Dong ic="web" tieu="Mở bản web" phu={web.replace(/^https?:\/\//, "")} bam={() => Linking.openURL(web)} />
        <Dong ic="khien" tieu="Quyền riêng tư" bam={() => Linking.openURL(`${web}/quyen-rieng-tu`)} />
        <Dong ic="dau_hoi" tieu="Zalo AiiLab" phu="0946 011 320" bam={() => Linking.openURL("https://zalo.me/0946011320")} cuoi />
      </The>
      {/* Thẻ tài khoản đã bỏ theo Bàn — tên tài khoản đang dùng hiện ở câu hỏi đăng xuất */}
      <Nut loai="vien" ic="thoat" chu="Đăng xuất" bam={() => Alert.alert("Đăng xuất khỏi máy này?", ph ? `Tài khoản: ${ph.ten} (${ph.tenDangNhap})` : undefined,
        [{ text: "Huỷ", style: "cancel" }, { text: "Đăng xuất", onPress: dangXuat }])} />
      <View style={{ height: 24 }} />
      <Nut loai="nguy" chu="Xoá tài khoản" bam={() => router.push("/xoa-tai-khoan")} />
      <Chu co={12} mau={M.chu3} style={{ textAlign: "center" }}>AiiRob {Constants.expoConfig?.version} · AiiLab</Chu>
    </Man>
  );
}
