// Mua Premium gia đình bằng In-App Purchase của Apple (StoreKit 2 qua expo-iap) + «Khôi phục giao dịch».
// Mã sản phẩm do máy chủ chọn đúng bậc số con (`GET goi` → sanPham: {thang, nam}; docs/IAP-APPLE.md). Mua xong app gửi `purchaseToken`
// (JWS signedTransaction) lên `POST goi/iap`; máy chủ tự xác minh chữ ký (iap_apple.py) rồi mới `finishTransaction` — gửi hỏng thì để
// giao dịch treo, StoreKit gửi lại lần mở app sau. Chỉ nạp trên iOS (goi.tsx require có điều kiện): cần native module, không có trên web / Expo Go.
import { useEffect, useRef, useState } from "react";
import { Linking, View } from "react-native";
import { isUserCancelledError, useIAP, type Purchase } from "expo-iap";
import { goi, vnd } from "@/lib/api";
import { moChat } from "@/lib/ho-tro";
import { BaoLoi, cauLoi, Chu, laMatMang, M, Nhan, Nut, The } from "@/lib/ui";

/** Khoảnh khắc hỏng khi mua (premium #3): nói rõ tiền đã trừ hay chưa, gói ra sao, bước tiếp + nút Hỗ trợ kèm ngữ cảnh tại chỗ. */
type LoiMua = { chu: string; nguCanh: string; matMang?: boolean };

const EULA = "https://www.apple.com/legal/internet-services/itunes/dev/stdeula/";

export type KyIos = { pid: string; ten: string; soThang: number; gia: number };

const laCuaMinh = (pid: string) => pid.startsWith("vn.aiilab.aiirob.");
async function gui(p: Purchase) {
  if (!p.purchaseToken) throw new Error("Giao dịch thiếu chữ ký");
  await goi("goi/iap", { signedTransaction: p.purchaseToken, nen: "ios" });
}

/** Màn Gói đang mở thì `MuaIos` tự xử lý giao dịch (có báo trên màn); bộ nghe nền nhường để không gửi/finish hai lần. */
const manGoi = { mo: 0 };   // đếm, không cờ: hai màn Gói chồng nhau thì đóng một cái không làm bộ nền tranh xử lý

/**
 * Bộ nghe giao dịch dở cho CẢ vòng đời app (gắn ở layout (app), chỉ iOS) — master 21/10, Codex P1 #194: trước đây `useIAP` chỉ sống ở màn
 * Gói, nên «đã trả tiền mà AiiRob chưa ghi» (mất mạng / app bị tắt giữa chừng) chỉ tự ghi khi phụ huynh mở lại đúng màn Gói, trái với câu
 * «mở lại app, AiiRob sẽ tự ghi». Giao dịch tới (kể cả StoreKit gửi lại lúc mở app) → gửi máy chủ → finish; gửi hỏng thì để treo, StoreKit
 * gửi lại. Mỗi lần mở app đồng bộ một lần các giao dịch đang có (máy chủ bỏ qua cái đã ghi — không trừ tiền, không cộng đôi).
 */
export function BoNgheIap() {
  const daDongBo = useRef(false);
  const iap = useIAP({
    onPurchaseSuccess: async (p) => {
      if (manGoi.mo || !laCuaMinh(p.productId)) return;
      try {
        await gui(p);
        await iap.finishTransaction({ purchase: p, isConsumable: false });
      } catch {
        // chưa ghi được: KHÔNG finish — StoreKit gửi lại lần sau
      }
    },
  });
  useEffect(() => {
    if (!iap.connected || daDongBo.current) return;
    daDongBo.current = true;
    iap.getAvailablePurchases().catch(() => {});
  }, [iap.connected]); // eslint-disable-line react-hooks/exhaustive-deps
  useEffect(() => {
    if (manGoi.mo) return;
    for (const p of iap.availablePurchases) if (laCuaMinh(p.productId)) gui(p).catch(() => {});
  }, [iap.availablePurchases]);
  return null;
}

export function MuaIos({ ky, web, xong }: { ky: KyIos[]; web: string; xong: () => void }) {
  useEffect(() => { manGoi.mo++; return () => { manGoi.mo--; }; }, []);
  const [loi, setLoi] = useState<LoiMua | null>(null);
  const loiCua = (buoc: string, e: unknown, chu: string): LoiMua =>
    ({ chu: laMatMang(e) ? `${chu} Mất kết nối mạng — kiểm tra Wi‑Fi hoặc 4G.` : chu, matMang: laMatMang(e),
      nguCanh: `[Mua gói AiiRob — ${buoc}] ${new Date().toLocaleString("vi-VN")} · ${cauLoi(e)}` });
  const [dang, setDang] = useState<string | null>(null);      // pid đang mua, hoặc "khoi-phuc"
  const [bao, setBao] = useState<string | null>(null);
  const khoiPhuc = useRef(false);

  const iap = useIAP({
    onPurchaseSuccess: async (p) => {
      try {
        await gui(p);
        await iap.finishTransaction({ purchase: p, isConsumable: false });
        setBao("Đã kích hoạt Premium cho cả nhà. Cảm ơn bố mẹ!");
        xong();
      } catch (e) {
        // Apple ĐÃ nhận tiền nhưng máy chủ chưa ghi: không finish → StoreKit gửi lại lần mở app sau; dặn đừng mua lại.
        setLoi({ ...loiCua("ghi gói", e, "Apple đã nhận thanh toán nhưng AiiRob chưa ghi được gói. Đừng mua lại — mở lại app, AiiRob sẽ tự ghi; hoặc bấm «Khôi phục giao dịch»."),
          nguCanh: `[Mua gói AiiRob — đã thanh toán, chưa ghi gói] ${new Date().toLocaleString("vi-VN")} · sản phẩm ${p.productId} · ${cauLoi(e)}` });
      } finally {
        setDang(null);
      }
    },
    onPurchaseError: (e) => {
      setDang(null);
      if (isUserCancelledError(e)) setBao("Đã huỷ mua — Apple chưa trừ tiền, gói giữ nguyên.");
      else setLoi(loiCua("mua", e, "Chưa mua được — Apple chưa trừ tiền, gói giữ nguyên. Thử lại sau ít phút."));
    },
  });

  useEffect(() => {
    if (iap.connected) iap.fetchProducts({ skus: ky.map((k) => k.pid), type: "subs" }).catch(() => {});
  }, [iap.connected]); // eslint-disable-line react-hooks/exhaustive-deps

  // «Khôi phục giao dịch»: StoreKit đồng bộ → danh sách giao dịch đang có → gửi từng cái của AiiRob (máy chủ bỏ qua cái đã ghi).
  useEffect(() => {
    if (!khoiPhuc.current) return;
    khoiPhuc.current = false;
    void (async () => {
      let n = 0;
      for (const p of iap.availablePurchases) {
        if (!laCuaMinh(p.productId)) continue;
        try { await gui(p); n++; } catch (e) { setLoi(loiCua("khôi phục", e, "Chưa khôi phục được một giao dịch — không trừ thêm tiền. Thử lại sau ít phút.")); }
      }
      setBao(n ? `Đã khôi phục ${n} giao dịch.` : "Không thấy gói nào đã mua bằng Apple ID này.");
      if (n) xong();
      setDang(null);
    })();
  }, [iap.availablePurchases]); // eslint-disable-line react-hooks/exhaustive-deps

  const mua = async (pid: string) => {
    setLoi(null); setBao(null); setDang(pid);
    try {
      await iap.requestPurchase({ request: { apple: { sku: pid } }, type: "subs" });
    } catch (e) {
      setDang(null);
      if (isUserCancelledError(e as never)) setBao("Đã huỷ mua — Apple chưa trừ tiền, gói giữ nguyên.");
      else setLoi(loiCua("mở mua", e, "Chưa mở được bước mua của Apple — chưa trừ tiền, gói giữ nguyên. Thử lại sau ít phút."));
    }
  };
  const khoiPhucBam = async () => {
    setLoi(null); setBao(null); setDang("khoi-phuc");
    khoiPhuc.current = true;
    try {
      await iap.restorePurchases();
      await iap.getAvailablePurchases();
    } catch {
      khoiPhuc.current = false;
      setDang(null);
      setLoi({ chu: "Chưa khôi phục được — không trừ thêm tiền. Kiểm tra mạng rồi thử lại.", nguCanh: `[Mua gói AiiRob — khôi phục] ${new Date().toLocaleString("vi-VN")}` });
    }
  };

  const thang = ky.find((k) => k.soThang === 1);
  return (
    <>
      {ky.map((k, i) => {
        const sp = iap.subscriptions.find((s) => s.id === k.pid);
        const tiet = k.soThang === 12 && thang && k.gia < thang.gia * 12 ? thang.gia * 12 - k.gia : 0;
        return (
          <The key={k.pid} thu={i + 1} style={{ paddingVertical: 16, gap: 8 }}>
            <View style={{ flexDirection: "row", justifyContent: "space-between", alignItems: "center" }}>
              <Chu kieu="b" co={20}>{k.ten}</Chu>
              {tiet ? <Nhan chu={`Tiết kiệm ${vnd(tiet)}`} /> : null}
            </View>
            {/* Giá App Store trả về (đúng tiền tệ, đúng bậc giá); chưa tải được thì giá niêm yết của máy chủ. */}
            <Chu kieu="b" co={24} mau={M.chinhDam} style={{ lineHeight: 32, fontVariant: ["tabular-nums"] }}>
              {sp?.displayPrice ?? vnd(k.gia)}<Chu co={14} mau={M.chu3}> / {k.soThang === 12 ? "năm" : "tháng"}</Chu>
            </Chu>
            <Nut loai={k.soThang === 12 ? "chinh" : "vien"} chu={`Mua ${k.ten}`} tat={!iap.connected || (!!dang && dang !== k.pid)}
              dangChay={dang === k.pid} bam={() => mua(k.pid)} />
          </The>
        );
      })}
      <BaoLoi loi={loi?.chu} matMang={loi?.matMang} />
      {loi ? <Nut loai="vien" ic="chat" chu="Nhắn AiiLab về lỗi này" bam={() => moChat("paywall", `${loi.nguCanh}
Mình cần giúp: `)} /> : null}
      {bao ? <Chu co={14} mau={M.chu2} style={{ textAlign: "center" }}>{bao}</Chu> : null}
      <Nut loai="nhat" chu="Khôi phục giao dịch" dangChay={dang === "khoi-phuc"} tat={!iap.connected || (!!dang && dang !== "khoi-phuc")} bam={khoiPhucBam} />
      {/* Apple 3.1.2: tự gia hạn, giá, kỳ hạn, cách huỷ + link Điều khoản (EULA chuẩn của Apple) và Quyền riêng tư. */}
      <Chu co={12} mau={M.chu3} style={{ textAlign: "center" }}>
        Gói tự gia hạn theo kỳ (1 tháng / 1 năm) với giá trên, trừ vào tài khoản Apple khi xác nhận mua. Gói tự gia hạn trừ khi tắt ít nhất 24 giờ
        trước khi hết kỳ, trong Cài đặt → Apple ID → Đăng ký.
      </Chu>
      <View style={{ flexDirection: "row", justifyContent: "center", gap: 16 }}>
        <Nut loai="nhat" chu="Điều khoản (EULA)" bam={() => Linking.openURL(EULA)} />
        <Nut loai="nhat" chu="Quyền riêng tư" bam={() => Linking.openURL(`${web}/quyen-rieng-tu`)} />
      </View>
    </>
  );
}
