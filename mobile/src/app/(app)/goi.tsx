// Gói Premium GIA ĐÌNH (20/10): một gói cho cả nhà, giá trong app (IAP), phụ thu từ con thứ 6. Chưa thu tiền thì chỉ báo miễn phí.
// Bố cục theo Bàn ph-goi (#287): câu của Rob → thẻ gói đang dùng → thẻ Premium viền tím chọn kỳ → quyền lợi ✓ → nút mua ở đáy. Tên gói, giá, tiết kiệm
// đều lấy từ máy chủ / App Store — số trên Bàn chỉ là minh hoạ. Quyền lợi chỉ ghi tính năng đang bật.
// Luật Apple 3.1.1: trong app chỉ IAP, không link ra web trả tiền.
import { useEffect, useRef, useState } from "react";
import { Platform, View } from "react-native";
import { goi, vnd, type CauHinh } from "@/lib/api";
import { khiBoNgangGoi, moChat, T } from "@/lib/ho-tro";
import { usePhien } from "@/lib/phien";
import type { MuaApple } from "@/lib/mua-ios";
import { BaoLoi, Canh, ChonMot, Chu, DangTai, Icon, LoiThuLai, M, Man, Nhan, Nut, The, TinhTrang, useLam, useTai } from "@/lib/ui";

// expo-iap cần native module (không có trên web / Expo Go) → chỉ nạp trên iOS.
const MuaIos: typeof import("@/lib/mua-ios").MuaIos | null = (() => {
  if (Platform.OS !== "ios") return null;
  // eslint-disable-next-line @typescript-eslint/no-require-imports
  try { return require("@/lib/mua-ios").MuaIos; } catch { return null; }
})();

type DuLieu = {
  thuTien: boolean; giaApp?: { thang: number; nam: number };
  /** IAP iOS bật (env IAP_IOS=1) + mã sản phẩm App Store đúng bậc số con (null = quá bậc, liên hệ AiiLab) — docs/IAP-APPLE.md */
  iapIos?: boolean; sanPham?: { thang: string | null; nam: string | null };
  gd: { trangThai: string; han: string | null; den: string | null; conNgay: number | null; mien: boolean;
    /** Gói App Store theo bậc số con (máy chủ quyết): bậc đang mua + nhà đã nhiều con hơn bậc đó. */
    bacApple?: number | null; canNangBac?: boolean } | null;
  con: { id: string; ten: string; coPremium?: boolean | null }[];
  phuThu: { tuCon: number; giaCon: number; soConThem: number; tienThang: number };
};

const ngayVN = (d: string | null) => (d ? new Date(d).toLocaleDateString("vi-VN") : "");
/** Thẻ «gói đang dùng»: tên, nhãn, hạn, giá — theo đúng trạng thái máy chủ. Máy chủ không trả kỳ đang mua nên gói trả tiền không ghi giá. */
function goiDangDung(g: DuLieu["gd"]): { ten: string; nhan?: string; loai?: "ok" | "xam"; han: string; gia?: string } {
  if (g?.mien || g?.trangThai === "mien") return { ten: "Premium gia đình", nhan: "Đang dùng", han: "Nhà mình được miễn phí", gia: "Miễn phí" };
  if (g?.trangThai === "hieu_luc") return { ten: "Premium gia đình", nhan: "Đang dùng", han: `Hạn ${ngayVN(g.den)}` };
  if (g?.trangThai === "dung_thu") return { ten: "Dùng thử", nhan: "Đang dùng", han: `Hạn ${ngayVN(g.den)}`, gia: "Miễn phí" };
  if (g?.trangThai === "het_han" && g.den) return { ten: "Premium gia đình", nhan: "Hết hạn", loai: "xam", han: `Hết hạn ${ngayVN(g.den)}` };
  return { ten: "Chưa có gói", han: "Chọn Premium bên dưới để cả nhà cùng học." };
}

/** Quyền lợi Premium có thật và đang bật trên máy chủ (cờ ở `cau-hinh`). */
function quyenLoi(ch: CauHinh | null, tuCon: number) {
  return [
    "Một gói cho cả nhà: các con học mọi khoá",
    ch?.giaSu?.bat && !ch.giaSu.giaLap ? "Con được hỏi Rob nhiều lượt hơn mỗi tháng" : "",
    ch?.aiDanhGia ? "AI nhận xét tuần học của từng con cho Ba Mẹ" : "",
    `Giá chung cho 1–${tuCon - 1} con`,
  ].filter(Boolean);
}

export default function GoiMan() {
  const { d, loi, matMang, tai } = useTai(() => goi<DuLieu>("goi"));
  const { lam, loi: loiMua, dangChay } = useLam();
  const { cauHinh } = usePhien();
  const [soThang, setSoThang] = useState(12);   // kỳ đang chọn trong thẻ Premium
  // Rời màn gói mà chưa mua (đang thu tiền, nhà chưa có gói) → mở chat hỏi "Chưa sẵn sàng?" (lib/ho-tro.ts, tối đa 1 lần/3 ngày).
  const boNgang = useRef(false);
  useEffect(() => { boNgang.current = !!d?.thuTien && !(d.gd && (d.gd.mien || ["hieu_luc", "dung_thu", "mien"].includes(d.gd.trangThai))); }, [d]);
  useEffect(() => () => { if (boNgang.current) void khiBoNgangGoi(); }, []);
  if (!d) return <Man>{loi ? <LoiThuLai loi={loi} tai={tai} matMang={matMang} /> : <DangTai />}</Man>;
  if (!d.thuTien) {
    return (
      <Man>
        <Canh tuThe="qua" tieu="Đang miễn phí" loi="AiiRob miễn phí trong giai đoạn thử. Khi bắt đầu thu phí, bố mẹ được báo trước." />
        <Chu co={14} mau={M.chu3} style={{ textAlign: "center" }}>Chưa cần làm gì lúc này.</Chu>
      </Man>
    );
  }
  const ga = d.giaApp;
  const ky = ga ? [{ soThang: 1, ten: "1 tháng", gia: ga.thang }, { soThang: 12, ten: "1 năm", gia: ga.nam }].map((g) => ({ ...g, gia: g.gia + d.phuThu.tienThang * g.soThang })) : [];
  const tietKiem = ga ? ga.thang * 12 - ga.nam : 0;
  // iOS: chỉ mua bằng IAP (Apple 3.1.1). IAP chưa bật → «Sắp có»; nhà quá bậc con bán trong app → nhắn AiiLab. Không link web.
  const ios = Platform.OS === "ios";
  const kyIos = ky.flatMap((g) => {
    const pid = g.soThang === 12 ? d.sanPham?.nam : d.sanPham?.thang;
    return pid ? [{ ...g, pid }] : [];
  });
  const iosMua = ios && !!d.iapIos && !!MuaIos && kyIos.length > 0;
  const quaBac = ios && !!d.iapIos && !!d.sanPham && !d.sanPham.nam && !d.sanPham.thang;
  const dung = goiDangDung(d.gd);
  // Còn Premium (và chưa vượt bậc) thì không hiện nút mua — tránh trả tiền hai lần cho cùng thời gian.
  const conPremium = !!d.gd && !d.gd.canNangBac && (d.gd.mien || ["mien", "hieu_luc"].includes(d.gd.trangThai));
  const nhanMua = d.gd?.trangThai === "het_han" ? "Gia hạn" : "Mua";

  const man = (ap: MuaApple | null) => {
    const ds = ap ? kyIos : ios ? [] : ky;
    const k = ds.find((x) => x.soThang === soThang) ?? ds[0];
    const kA = ap && k ? kyIos.find((x) => x.soThang === k.soThang) : undefined;
    const mua = () => { if (ap) { if (kA) ap.mua(kA.pid); } else if (k) void lam(() => goi("goi/iap", { soThang: k.soThang, nen: Platform.OS })).then((ok) => { if (ok) void tai(); }); };
    return (
      <Man day={k && !conPremium ? <Nut chu={`${nhanMua} ${k.ten}`} dangChay={ap ? ap.dangMua : dangChay} tat={ap?.tat} bam={mua} /> : undefined}>
        <Canh tuThe="qua" tieu="Chọn gói phù hợp cho cả nhà" loi={`Một gói cho cả nhà, giá chung cho 1–${d.phuThu.tuCon - 1} con.`} />
        <The thu={0} style={{ paddingVertical: 16, gap: 4 }}>
          <View style={{ flexDirection: "row", flexWrap: "wrap", alignItems: "center", gap: 8 }}>
            <Chu kieu="b" co={20}>{dung.ten}</Chu>
            {dung.nhan ? <Nhan chu={dung.nhan} loai={dung.loai ?? "ok"} /> : null}
            {dung.gia ? <Chu kieu="sb" co={16} style={{ marginLeft: "auto" }}>{dung.gia}</Chu> : null}
          </View>
          <Chu co={14} mau={M.chu2} style={{ fontVariant: ["tabular-nums"] }}>{dung.han}</Chu>
          <Chu co={14} mau={M.chu3}>{d.con.length ? `${d.con.length} con: ${d.con.map((c) => c.ten).join(", ")}` : "Chưa thêm con"}</Chu>
        </The>
        {/* Vượt bậc gói App Store: không chặn thêm con, nhưng con vượt bậc chưa có Premium — nói rõ ai, và mua bậc nào. */}
        {d.gd?.canNangBac ? (
          <TinhTrang lv="trong-loi" so={`Gói cho ${d.gd.bacApple} con`}
            chu={`Nhà mình có ${d.con.length} con, gói App Store đang dùng cho tối đa ${d.gd.bacApple} con${
              d.con.some((c) => c.coPremium === false) ? ` — ${d.con.filter((c) => c.coPremium === false).map((c) => c.ten).join(", ")} chưa có Premium` : ""}. Mua gói ${d.con.length} con bên dưới để cả nhà cùng học.`} />
        ) : null}
        <The thu={1} style={{ paddingVertical: 16, gap: 12, borderWidth: 2, borderColor: M.chinh }}>
          <View style={{ flexDirection: "row", flexWrap: "wrap", alignItems: "center", gap: 8 }}>
            <Chu kieu="b" co={20}>Premium gia đình</Chu>
            {k?.soThang === 12 && tietKiem > 0 ? <Nhan chu={`Tiết kiệm ${vnd(tietKiem)}`} /> : null}
          </View>
          {ds.length > 1 ? <ChonMot ds={ds.map((x) => ({ gia: x.soThang, chu: x.ten }))} gia={k!.soThang} doi={setSoThang} /> : null}
          {k ? (
            <View>
              <Chu kieu="b" co={24} mau={M.chinhDam} style={{ lineHeight: 32, fontVariant: ["tabular-nums"] }}>
                {ap && kA ? ap.gia(kA) : vnd(k.gia)}<Chu co={14} mau={M.chu3}> / {k.soThang === 12 ? "năm" : "tháng"}</Chu>
              </Chu>
              {d.phuThu.soConThem ? <Chu co={12} mau={M.chu3} style={{ fontVariant: ["tabular-nums"] }}>gồm phụ thu {d.phuThu.soConThem} con</Chu> : null}
            </View>
          ) : null}
          {quyenLoi(cauHinh, d.phuThu.tuCon).map((q) => (
            <View key={q} style={{ flexDirection: "row", gap: 8, alignItems: "flex-start" }}>
              <View style={{ marginTop: 2 }}><Icon ten="tick" mau={M.ok} co={18} /></View>
              <Chu co={14} mau={M.chu2} style={{ flex: 1 }}>{q}</Chu>
            </View>
          ))}
        </The>
        <Chu co={14} mau={M.chu2} style={{ textAlign: "center", fontVariant: ["tabular-nums"] }}>
          Từ con thứ {d.phuThu.tuCon}: thêm {vnd(d.phuThu.giaCon)}/con/tháng.
        </Chu>
        {conPremium ? <Chu co={14} mau={M.chu3} style={{ textAlign: "center" }}>Nhà mình đang có Premium — chưa cần mua thêm.</Chu>
          : quaBac ? <Nut loai="vien" ic="chat" chu="Nhắn AiiLab về gói cho nhà mình" bam={() => { boNgang.current = false; moChat("paywall"); }} />
          : ios && !ap ? <Chu co={14} mau={M.chu3} style={{ textAlign: "center" }}>Sắp có — chưa cần làm gì lúc này.</Chu> : null}
        {ap?.duoi}
        <BaoLoi loi={loiMua} />
        {loiMua ? <Nut loai="nhat" ic="dau_hoi" chu={T.hoiGoi} bam={() => { boNgang.current = false; moChat("paywall"); }} /> : null}
      </Man>
    );
  };
  return iosMua && MuaIos ? <MuaIos ky={kyIos} web={cauHinh?.web ?? ""} xong={tai}>{man}</MuaIos> : man(null);
}
