// Gói Premium GIA ĐÌNH (20/10): một gói cho cả nhà, giá trong app (IAP), phụ thu từ con thứ 6. Chưa thu tiền thì chỉ báo miễn phí.
// Luật Apple 3.1.1: trong app chỉ IAP, không link ra web trả tiền.
import { useEffect, useRef, useState } from "react";
import { Platform, View } from "react-native";
import { goi, vnd } from "@/lib/api";
import { khiBoNgangGoi, moChat, T } from "@/lib/ho-tro";
import { usePhien } from "@/lib/phien";
import { BaoLoi, Canh, Chu, DangTai, Dong, LoiThuLai, M, Man, Nhan, Nhom, Nut, The, TinhTrang, useLam, useTai } from "@/lib/ui";

// expo-iap cần native module (không có trên web / Expo Go) → chỉ nạp trên iOS.
const MuaIos: typeof import("@/lib/mua-ios").MuaIos | null = (() => {
  if (Platform.OS !== "ios") return null;
  // eslint-disable-next-line @typescript-eslint/no-require-imports
  try { return require("@/lib/mua-ios").MuaIos; } catch { return null; }
})();

type DuLieu = {
  thuTien: boolean; giaApp: { thang: number; nam: number };
  /** IAP iOS bật (env IAP_IOS=1) + mã sản phẩm App Store đúng bậc số con (null = quá bậc, liên hệ AiiLab) — docs/IAP-APPLE.md */
  iapIos?: boolean; sanPham?: { thang: string | null; nam: string | null };
  gd: { trangThai: string; han: string | null; den: string | null; conNgay: number | null; mien: boolean;
    /** Gói App Store theo bậc số con (máy chủ quyết): bậc đang mua + nhà đã nhiều con hơn bậc đó. */
    bacApple?: number | null; canNangBac?: boolean } | null;
  con: { id: string; ten: string; coPremium?: boolean | null }[];
  phuThu: { tuCon: number; giaCon: number; soConThem: number; tienThang: number };
};

const ngayVN = (d: string | null) => (d ? new Date(d).toLocaleDateString("vi-VN") : "");
function trangThai(g: NonNullable<DuLieu["gd"]>): [string, "ok" | "xam"] {
  if (g.mien || g.trangThai === "mien") return ["Được miễn phí", "ok"];
  if (g.trangThai === "hieu_luc") return [`Còn hạn tới ${ngayVN(g.den)}`, "ok"];
  if (g.trangThai === "dung_thu") return [`Dùng thử tới ${ngayVN(g.den)}`, "ok"];
  if (g.trangThai === "het_han" && g.den) return [`Hết hạn ${ngayVN(g.den)}`, "xam"];
  return ["Chưa có gói", "xam"];
}

export default function GoiMan() {
  const { d, loi, matMang, tai } = useTai(() => goi<DuLieu>("goi"));
  const { lam, loi: loiMua, dangChay } = useLam();
  const { cauHinh } = usePhien();
  const [dangMua, setDangMua] = useState<number | null>(null);   // kỳ đang mua — chỉ nút đó quay
  // Rời màn gói mà chưa mua (đang thu tiền, nhà chưa có gói) → mở chat hỏi "Chưa sẵn sàng?" (lib/ho-tro.ts, tối đa 1 lần/3 ngày).
  const boNgang = useRef(false);
  useEffect(() => { boNgang.current = !!d?.thuTien && !(d.gd && (d.gd.mien || ["hieu_luc", "dung_thu", "mien"].includes(d.gd.trangThai))); }, [d]);
  useEffect(() => () => { if (boNgang.current) khiBoNgangGoi(); }, []);
  if (!d) return <Man>{loi ? <LoiThuLai loi={loi} tai={tai} matMang={matMang} /> : <DangTai />}</Man>;
  const ky = [{ soThang: 1, ten: "1 tháng", gia: d.giaApp.thang }, { soThang: 12, ten: "1 năm", gia: d.giaApp.nam }];
  const tt0 = d.gd ? trangThai(d.gd) : null;
  // Codex P1 #179: hạn «gói nhà mình» là hạn XA NHẤT (gồm cả gói cũ theo từng con) — có con không còn Premium (gói cũ của con đó hết,
  // hoặc vượt bậc App Store) thì đừng hiện như cả nhà còn hạn: nói rõ bao nhiêu con, và ai chưa có.
  const thieu = d.con.filter((c) => c.coPremium === false);
  const tt: [string, "ok" | "canh" | "loi" | "xam"] | null = tt0 && tt0[1] === "ok" && thieu.length
    ? [`Còn hạn cho ${d.con.length - thieu.length}/${d.con.length} con`, "canh"] : tt0;
  // iOS: chỉ mua bằng IAP (Apple 3.1.1). IAP chưa bật hoặc nhà quá bậc con bán trong app → «Sắp có», không nút, không link web.
  const kyIos = ky.flatMap((g) => {
    const pid = g.soThang === 12 ? d.sanPham?.nam : d.sanPham?.thang;
    return pid ? [{ pid, ten: g.ten, soThang: g.soThang, gia: g.gia + d.phuThu.tienThang * g.soThang }] : [];
  });
  const ios = Platform.OS === "ios";
  const iosMua = ios && !!d.iapIos && !!MuaIos && kyIos.length > 0;
  return (
    <Man>
      <Canh tuThe="qua" tieu={d.thuTien ? "Premium gia đình" : "Đang miễn phí"}
        loi={d.thuTien ? `Một gói cho cả nhà: các con học mọi khoá, kèm AI nhận xét tuần. Giá chung cho 1–${d.phuThu.tuCon - 1} con.`
          : "AiiRob miễn phí trong giai đoạn thử. Khi bắt đầu thu phí, bố mẹ được báo trước."} />
      {d.thuTien ? (
        <>
          <The thu={0}>
            <Dong ic="nha" tieu="Gói của nhà mình" phai={tt ? <Nhan chu={tt[0]} loai={tt[1]} /> : null} />
            <Dong ic="nguoi" tieu={`${d.con.length} con`} phu={d.con.map((c) => c.ten).join(", ") || "Chưa thêm con"} cuoi />
          </The>
          {/* Vượt bậc gói App Store: không chặn thêm con, nhưng con vượt bậc chưa có Premium — nói rõ ai, và mua bậc nào. */}
          {d.gd?.canNangBac ? (
            <TinhTrang lv="trong-loi" so={`Gói cho ${d.gd.bacApple} con`}
              chu={`Nhà mình có ${d.con.length} con, gói App Store đang dùng cho tối đa ${d.gd.bacApple} con${
                d.con.some((c) => c.coPremium === false) ? ` — ${d.con.filter((c) => c.coPremium === false).map((c) => c.ten).join(", ")} chưa có Premium` : ""}. Mua gói ${d.con.length} con bên dưới để cả nhà cùng học.`} />
          ) : thieu.length && tt0?.[1] === "ok" ? (
            <TinhTrang lv="trong-loi" so="Chưa có Premium"
              chu={`${thieu.map((c) => c.ten).join(", ")} chưa có Premium — gói cũ theo từng con đã hết hạn. Gia hạn gói gia đình bên dưới để cả nhà cùng học.`} />
          ) : null}
          <Nhom tieu="Bảng giá" />
          {iosMua && MuaIos ? <MuaIos ky={kyIos} web={cauHinh?.web ?? ""} xong={tai} /> : ios ? (
            <Chu co={14} mau={M.chu3} style={{ textAlign: "center" }}>Sắp có — chưa cần làm gì lúc này.</Chu>
          ) : ky.map((g, i) => (
            <The key={g.soThang} thu={i + 1} style={{ paddingVertical: 16, gap: 8 }}>
              <View style={{ flexDirection: "row", justifyContent: "space-between", alignItems: "center" }}>
                <Chu kieu="b" co={20}>{g.ten}</Chu>
                {g.soThang === 12 && d.giaApp.nam < d.giaApp.thang * 12 ? <Nhan chu={`Tiết kiệm ${vnd(d.giaApp.thang * 12 - d.giaApp.nam)}`} /> : null}
              </View>
              <Chu kieu="b" co={24} mau={M.chinhDam} style={{ lineHeight: 32, fontVariant: ["tabular-nums"] }}>{vnd(g.gia + d.phuThu.tienThang * g.soThang)}</Chu>
              {d.phuThu.soConThem ? <Chu co={12} mau={M.chu3} style={{ fontVariant: ["tabular-nums"] }}>gồm {vnd(d.phuThu.tienThang * g.soThang)} phụ thu {d.phuThu.soConThem} con</Chu> : null}
              <Nut loai={g.soThang === 12 ? "chinh" : "vien"} chu={`Mua ${g.ten}`} dangChay={dangChay && dangMua === g.soThang} tat={dangChay && dangMua !== g.soThang}
                bam={async () => { setDangMua(g.soThang); if (await lam(() => goi("goi/iap", { soThang: g.soThang, nen: Platform.OS }))) tai(); }} />
            </The>
          ))}
          <Chu co={14} mau={M.chu2} style={{ textAlign: "center", fontVariant: ["tabular-nums"] }}>
            Từ con thứ {d.phuThu.tuCon}: thêm {vnd(d.phuThu.giaCon)}/con/tháng.
          </Chu>
        </>
      ) : <Chu co={14} mau={M.chu3} style={{ textAlign: "center" }}>Chưa cần làm gì lúc này.</Chu>}
      <BaoLoi loi={loiMua} />
      {loiMua ? <Nut loai="nhat" ic="dau_hoi" chu={T.hoiGoi} bam={() => { boNgang.current = false; moChat("paywall"); }} /> : null}
    </Man>
  );
}
