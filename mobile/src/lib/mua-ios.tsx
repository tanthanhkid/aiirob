// Mua Premium gia đình bằng In-App Purchase của Apple (StoreKit 2 qua expo-iap) + «Khôi phục giao dịch».
// Mã sản phẩm do máy chủ chọn đúng bậc số con (`GET goi` → sanPham: {thang, nam}; docs/IAP-APPLE.md). Mua xong app gửi `purchaseToken`
// (JWS signedTransaction) lên `POST goi/iap`; máy chủ tự xác minh chữ ký (iap_apple.py) rồi mới `finishTransaction` — gửi hỏng thì để
// giao dịch treo, StoreKit gửi lại lần mở app sau. Chỉ nạp trên iOS (goi.tsx require có điều kiện): cần native module, không có trên web / Expo Go.
import { useEffect, useRef, useState } from "react";
import { Linking, View } from "react-native";
import { isUserCancelledError, useIAP, type Purchase } from "expo-iap";
import { goi, vnd } from "@/lib/api";
import { BaoLoi, Chu, M, Nhan, Nut, The } from "@/lib/ui";

const EULA = "https://www.apple.com/legal/internet-services/itunes/dev/stdeula/";

export type KyIos = { pid: string; ten: string; soThang: number; gia: number };

export function MuaIos({ ky, web, xong }: { ky: KyIos[]; web: string; xong: () => void }) {
  const [loi, setLoi] = useState<string | null>(null);
  const [dang, setDang] = useState<string | null>(null);      // pid đang mua, hoặc "khoi-phuc"
  const [bao, setBao] = useState<string | null>(null);
  const khoiPhuc = useRef(false);
  const laCuaMinh = (pid: string) => pid.startsWith("vn.aiilab.aiirob.");

  const gui = async (p: Purchase) => {
    if (!p.purchaseToken) throw new Error("Giao dịch thiếu chữ ký");
    await goi("goi/iap", { signedTransaction: p.purchaseToken, nen: "ios" });
  };
  const iap = useIAP({
    onPurchaseSuccess: async (p) => {
      try {
        await gui(p);
        await iap.finishTransaction({ purchase: p, isConsumable: false });
        setBao("Đã kích hoạt Premium cho cả nhà. Cảm ơn bố mẹ!");
        xong();
      } catch (e) {
        setLoi(e instanceof Error ? e.message : "Chưa ghi được gói — mở lại app, AiiRob sẽ thử lại");
      } finally {
        setDang(null);
      }
    },
    onPurchaseError: (e) => {
      setDang(null);
      if (!isUserCancelledError(e)) setLoi(e.message || "Chưa mua được — thử lại");
    },
  });

  useEffect(() => {
    if (iap.connected) iap.fetchProducts({ skus: ky.map((k) => k.pid), type: "subs" }).catch(() => {});
  }, [iap.connected]); // eslint-disable-line react-hooks/exhaustive-deps

  // «Khôi phục giao dịch»: StoreKit đồng bộ → danh sách giao dịch đang có → gửi từng cái của AiiRob (máy chủ bỏ qua cái đã ghi).
  useEffect(() => {
    if (!khoiPhuc.current) return;
    khoiPhuc.current = false;
    (async () => {
      let n = 0;
      for (const p of iap.availablePurchases) {
        if (!laCuaMinh(p.productId)) continue;
        try { await gui(p); n++; } catch (e) { setLoi(e instanceof Error ? e.message : "Chưa khôi phục được"); }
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
      if (!isUserCancelledError(e as never)) setLoi(e instanceof Error ? e.message : "Chưa mua được — thử lại");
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
      setLoi("Chưa khôi phục được — kiểm tra mạng rồi thử lại");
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
      <BaoLoi loi={loi} />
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
