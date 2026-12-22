// Trạng thái đăng nhập + cấu hình máy chủ cho cả app. Đăng nhập Google/Facebook: mở trình duyệt hệ thống tới
// /dang-nhap/<nen>?ve=app, máy chủ trả về deep link kèm mã một lần, app đổi mã lấy token bằng verifier PKCE của mình.
import { createContext, useCallback, useContext, useEffect, useState, type ReactNode } from "react";
import * as Crypto from "expo-crypto";
import * as Linking from "expo-linking";
import * as WebBrowser from "expo-web-browser";
import { datToken, GOC, goi, LoiApi, napToken, onHetPhien, type CauHinh, type PhienMoi, type PhuHuynh, type Toi } from "./api";
import { boLuot } from "./dang-ky-email";

WebBrowser.maybeCompleteAuthSession();

type Phien = {
  san: boolean; ph: PhuHuynh | null; cauHinh: CauHinh | null;
  /** Mở app khi mất mạng mà máy đang có phiên: KHÔNG coi là đăng xuất — hiện màn chờ mạng, tự thử lại. */
  matMangLucMo: boolean; thuLaiMo: () => Promise<void>;
  dangNhap: (dinhDanh: string, mk: string) => Promise<PhienMoi>;
  /** Bước 2 đăng ký bằng email (#293): mã 6 số đúng thì máy chủ tạo tài khoản. Bước 1 ở lib/dang-ky-email.ts. */
  dangKyEmail: (email: string, ma: string, mk: string) => Promise<PhienMoi>;
  mxh: (nen: "google" | "facebook") => Promise<PhienMoi | null>;
  /** Sign in with Apple: identity token + nonce gốc (lib/dang-nhap-apple.tsx); máy chủ tự kiểm token. */
  apple: (identityToken: string, nonce: string, ten: string) => Promise<PhienMoi>;
  dangXuat: () => Promise<void>;
  xoaKhoiMay: () => Promise<void>;
};

const Ctx = createContext<Phien | null>(null);
export const usePhien = () => useContext(Ctx)!;

const b64url = (s: string) => s.replace(/\+/g, "-").replace(/\//g, "_").replace(/=/g, "") // «=» chỉ là đệm ở cuối base64;
function ngauNhien(n = 32) {
  const b = Crypto.getRandomBytes(n);
  return b64url(btoa(String.fromCharCode(...b)));
}

export function PhienProvider({ children }: { children: ReactNode }) {
  const [san, setSan] = useState(false);
  const [ph, setPh] = useState<PhuHuynh | null>(null);
  const [cauHinh, setCauHinh] = useState<CauHinh | null>(null);
  const [matMangLucMo, setMatMangLucMo] = useState(false);
  const napPhien = useCallback(async () => {
    goi<CauHinh>("cau-hinh").then(setCauHinh).catch(() => {});
    if (await napToken()) {
      try {
        setPh((await goi<Toi>("toi")).ph);
        setMatMangLucMo(false);
      } catch (e) {
        if (!(e instanceof LoiApi) || e.status === 401) await datToken(null);
        setMatMangLucMo(e instanceof LoiApi && e.ma === "mat_mang");
      }
    }
  }, []);

  useEffect(() => {
    onHetPhien(() => setPh(null));
    void (async () => {
      await napPhien();
      setSan(true);
    })();
  }, [napPhien]);
  useEffect(() => {
    if (!matMangLucMo) return;
    const t = setInterval(napPhien, 5000);
    return () => clearInterval(t);
  }, [matMangLucMo, napPhien]);

  const nhan = useCallback(async (p: PhienMoi) => {
    await datToken(p.token);
    setPh(p.ph);
    return p;
  }, []);

  const mxh = useCallback(async (nen: "google" | "facebook") => {
    const verifier = ngauNhien();
    const thach = b64url(await Crypto.digestStringAsync(Crypto.CryptoDigestAlgorithm.SHA256, verifier, { encoding: Crypto.CryptoEncoding.BASE64 }));
    const den = Linking.createURL("oauth");
    const url = `${GOC}/dang-nhap/${nen}?ve=app&den=${encodeURIComponent(den)}&thach=${thach}`;
    const kq = await WebBrowser.openAuthSessionAsync(url, den);
    if (kq.type !== "success") return null;
    const q = Linking.parse(kq.url).queryParams ?? {};
    if (q.loi) throw new LoiApi("oauth", String(q.loi), 400);
    if (!q.ma) throw new LoiApi("oauth", "Không nhận được mã đăng nhập — thử lại", 400);
    return nhan(await goi<PhienMoi>("oauth/doi", { ma: String(q.ma), verifier }));
  }, [nhan]);

  const v: Phien = {
    san, ph, cauHinh, mxh, matMangLucMo, thuLaiMo: napPhien,
    apple: async (identityToken, nonce, ten) => nhan(await goi<PhienMoi>("oauth/apple", { identityToken, nonce, ten })),
    dangNhap: async (dinhDanh, mk) => nhan(await goi<PhienMoi>("dang-nhap", { dinhDanh, mk })),
    dangKyEmail: async (email, ma, mk) => {
      const p = await goi<PhienMoi>("dang-ky/xac-nhan", { email, ma, mk });
      boLuot();                                        // quên mật khẩu đang giữ trong RAM
      return nhan(p);
    },
    dangXuat: async () => {
      await goi("dang-xuat", {}).catch(() => {});
      await datToken(null);
      setPh(null);
    },
    xoaKhoiMay: async () => {
      await datToken(null);
      setPh(null);
    },
  };
  return <Ctx.Provider value={v}>{children}</Ctx.Provider>;
}
