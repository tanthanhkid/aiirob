// Gói AiiRob theo từng con. Chưa thu tiền thì chỉ báo miễn phí. Luật Apple 3.1.1: trong app chỉ IAP, không link ra web trả tiền.
import { Platform, View } from "react-native";
import { goi, vnd } from "@/lib/api";
import { BaoLoi, Chu, DangTai, Dong, M, Man, Nhan, Nhom, Nut, Rob, The, useLam, useTai } from "@/lib/ui";

type DuLieu = {
  thuTien: boolean; goi: { soThang: number; soTien: number; giam: number }[]; con: { id: string; ten: string; conHan: string | null }[];
  phuThu: { tuCon: number; giaCon: number; soConThem: number; tienThang: number };
};

export default function GoiMan() {
  const { d, loi } = useTai(() => goi<DuLieu>("goi"));
  const { lam, loi: loiMua, dangChay } = useLam();
  if (!d) return <Man>{loi ? <BaoLoi loi={loi} /> : <DangTai />}</Man>;
  return (
    <Man>
      <View style={{ alignItems: "center", gap: 8, paddingVertical: 8 }}>
        <Rob ten="qua" co={140} />
        <Chu kieu="b" co={24} style={{ textAlign: "center" }}>{d.thuTien ? "Gói học cho từng con" : "Đang miễn phí"}</Chu>
        <Chu mau={M.chu2} style={{ textAlign: "center", maxWidth: 320 }}>
          {d.thuTien ? "Mỗi con một gói, học mọi khoá trong giáo trình." : "AiiRob miễn phí trong giai đoạn thử. Khi bắt đầu thu phí, bố mẹ được báo trước."}
        </Chu>
      </View>
      {d.thuTien ? (
        <>
          {d.con.length ? (
            <The thu={0}>
              {d.con.map((c, i) => (
                <Dong key={c.id} ic="nguoi" tieu={c.ten} cuoi={i === d.con.length - 1}
                  phai={<Nhan chu={c.conHan ? `còn hạn tới ${new Date(c.conHan).toLocaleDateString("vi-VN")}` : "chưa có gói"} loai={c.conHan ? "ok" : "xam"} />} />
              ))}
            </The>
          ) : null}
          <Nhom tieu="Bảng giá" />
          {d.goi.map((g, i) => (
            <The key={g.soThang} thu={i + 1} style={{ paddingVertical: 16, gap: 8 }}>
              <View style={{ flexDirection: "row", justifyContent: "space-between", alignItems: "center" }}>
                <Chu kieu="b" co={18}>{g.soThang} tháng</Chu>
                {g.giam > 0 ? <Nhan chu={`Giảm ${g.giam}%`} /> : null}
              </View>
              <Chu kieu="b" co={26} mau={M.chinhDam} style={{ lineHeight: 32 }}>{vnd(g.soTien)}</Chu>
              <Nut chu={`Mua ${g.soThang} tháng`} dangChay={dangChay} bam={() => lam(() => goi("goi/iap", { soThang: g.soThang, nen: Platform.OS }))} />
            </The>
          ))}
          <Chu co={13} mau={M.chu2} style={{ textAlign: "center" }}>
            Từ con thứ {d.phuThu.tuCon}: thêm {vnd(d.phuThu.giaCon)}/con/tháng
            {d.phuThu.soConThem ? ` — nhà mình đang thêm ${vnd(d.phuThu.tienThang)}/tháng cho ${d.phuThu.soConThem} con` : ""}.
          </Chu>
          <Chu co={12} mau={M.chu3} style={{ textAlign: "center" }}>Thanh toán qua {Platform.OS === "ios" ? "App Store" : "Google Play"}.</Chu>
        </>
      ) : <Chu co={13} mau={M.chu3} style={{ textAlign: "center" }}>Chưa cần làm gì lúc này.</Chu>}
      <BaoLoi loi={loiMua} />
    </Man>
  );
}
