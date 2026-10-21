// Nút «Tiếp tục với Apple» (Sign in with Apple — App Store Guideline 4.8). Chỉ nạp trên iOS (mxh.tsx require có điều kiện).
// Nonce: sinh chuỗi ngẫu nhiên, đưa SHA-256 (hex) cho Apple, gửi chuỗi gốc lên máy chủ; máy chủ kiểm token bằng khoá công khai của Apple
// (dang_nhap_apple.py) — app không giữ khoá gì.
import { useEffect, useRef, useState } from "react";
import * as AppleAuthentication from "expo-apple-authentication";
import * as Crypto from "expo-crypto";
import { usePhien } from "./phien";
import { cauLoi } from "./ui";

export function NutApple({ onLoi }: { onLoi: (loi: string | null) => void }) {
  const { apple } = usePhien();
  const [co, setCo] = useState(false);
  const dang = useRef(false);
  useEffect(() => { AppleAuthentication.isAvailableAsync().then(setCo, () => setCo(false)); }, []);
  if (!co) return null;
  const bam = async () => {
    if (dang.current) return;
    dang.current = true;
    onLoi(null);
    try {
      const nonce = Crypto.randomUUID();
      const bamNonce = await Crypto.digestStringAsync(Crypto.CryptoDigestAlgorithm.SHA256, nonce);
      const c = await AppleAuthentication.signInAsync({
        requestedScopes: [AppleAuthentication.AppleAuthenticationScope.FULL_NAME, AppleAuthentication.AppleAuthenticationScope.EMAIL],
        nonce: bamNonce,
      });
      if (!c.identityToken) throw new Error("thiếu identityToken");
      // Apple chỉ đưa họ tên ở lần đầu; ghép theo thứ tự tên Việt (họ trước).
      const ten = [c.fullName?.familyName, c.fullName?.middleName, c.fullName?.givenName].filter(Boolean).join(" ");
      await apple(c.identityToken, nonce, ten);
    } catch (e) {
      if ((e as { code?: string }).code === "ERR_REQUEST_CANCELED") return;   // bố mẹ tự huỷ — không báo lỗi
      onLoi(e instanceof Error && e.message === "thiếu identityToken" ? "Apple chưa trả thông tin đăng nhập — thử lại" : cauLoi(e));
    } finally {
      dang.current = false;
    }
  };
  return (
    <AppleAuthentication.AppleAuthenticationButton
      buttonType={AppleAuthentication.AppleAuthenticationButtonType.CONTINUE}
      buttonStyle={AppleAuthentication.AppleAuthenticationButtonStyle.BLACK}
      cornerRadius={26} style={{ width: "100%", height: 52 }} onPress={bam}
    />
  );
}
