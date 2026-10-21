// Chat hỗ trợ trong app (kiểu Reception, tự viết — không SDK chat ngoài). Máy chủ: GET/POST /api/m/ho-tro (server/lib/ho-tro.ts).
// Giá trị chính là mở chat ĐÚNG LÚC: bỏ ngang màn gói (upsell), lúc phụ huynh đang vui (hỏi ý kiến → mời đánh giá cửa hàng),
// bước cuối cài đặt (onboarding). Mỗi kịch bản có giới hạn tần suất, mốc lưu trên máy — không làm phiền.
// Ngôn ngữ: tiếng Việt mặc định, máy để ngôn ngữ khác thì tiếng Anh.
import * as SecureStore from "expo-secure-store";
import Constants from "expo-constants";
import { router } from "expo-router";
import { Linking, Platform } from "react-native";
import { goi } from "./api";

export const TEN_APP = "AiiRob";
const ANDROID_ID = Constants.expoConfig?.android?.package ?? "vn.aiilab.aiirob";
/** Mã app trên App Store (số) — có sau khi tạo app record; chưa có thì mở trang tìm kiếm. */
const IOS_ID = process.env.EXPO_PUBLIC_IOS_APP_ID ?? "";

export type VaiTin = "ph" | "aiilab" | "tu_dong";
export type Tin = { id: string; vai: VaiTin; noiDung: string; kichHoat: string | null; luc: string; dangGui?: boolean; loi?: boolean };
export type HoiThoai = { id: string | null; trangThai: "mo" | "xong"; adminXemLuc: string | null; tin: Tin[] };
export type KichHoat = "cai_dat" | "nut_noi" | "paywall" | "y_kien" | "onboarding";

// ------------------------------------------------------------------ ngôn ngữ
const locale = (() => {
  try {
    return Intl.DateTimeFormat().resolvedOptions().locale ?? "vi";
  } catch {
    return "vi";
  }
})();
export const NGON_NGU: "vi" | "en" = /^vi\b|^vi-/i.test(locale) || !/^[a-z]{2}/i.test(locale) ? "vi" : "en";

const CHU = {
  vi: {
    tieu: "Hỗ trợ", phu: "AiiLab thường trả lời trong ngày (8:00–21:00)", nhap: "Nhắn cho AiiLab…", gui: "Gửi",
    daGui: "Đã gửi", daXem: "Đã xem", dangGui: "Đang gửi…", guiLoi: "Chưa gửi được — chạm để gửi lại",
    aiilab: "AiiLab", xong: "AiiLab đã đánh dấu xong — nhắn tiếp nếu anh/chị cần thêm.", hom: "Hôm nay", qua: "Hôm qua",
    loiChao: `Chào anh/chị 👋 AiiLab có thể giúp gì với ${TEN_APP}?`,
    paywall: "Chưa sẵn sàng? Anh/chị cần hỏi gì về gói Premium không? AiiLab trả lời ngay trong ngày.",
    yKien: `Anh/chị thấy ${TEN_APP} dùng ổn không?`, on: "👍 Ổn lắm", chuaOn: "👎 Chưa ổn",
    camOn: "Cảm ơn anh/chị! Nếu thấy hữu ích, anh/chị dành 10 giây đánh giá 5 sao giúp AiiLab nhé — các phụ huynh khác sẽ dễ tìm thấy app hơn.",
    tiepChuaOn: "AiiLab xin lỗi vì trải nghiệm chưa tốt. Anh/chị gặp khó ở đâu ạ? AiiLab đọc và sửa sớm nhất.",
    danhGia: Platform.OS === "ios" ? "Đánh giá trên App Store" : "Đánh giá trên Google Play",
    onboarding: "Cần giúp chọn khoá cho con hay cho con bắt đầu học? Anh/chị nhắn ở đây, AiiLab hướng dẫn từng bước.",
    canGiup: "Cần giúp? Chat với AiiLab", hoiGoi: "Hỏi AiiLab về gói",
  },
  en: {
    tieu: "Support", phu: "AiiLab usually replies the same day", nhap: "Message AiiLab…", gui: "Send",
    daGui: "Sent", daXem: "Seen", dangGui: "Sending…", guiLoi: "Not sent — tap to retry",
    aiilab: "AiiLab", xong: "AiiLab marked this as resolved — message again if you need more help.", hom: "Today", qua: "Yesterday",
    loiChao: `Hi 👋 How can AiiLab help you with ${TEN_APP}?`,
    paywall: "Not ready yet? Any questions about Premium? AiiLab replies the same day.",
    yKien: `Is ${TEN_APP} working well for you?`, on: "👍 Love it", chuaOn: "👎 Not really",
    camOn: "Thank you! If it helps your family, please take 10 seconds to rate us 5 stars — it helps other parents find the app.",
    tiepChuaOn: "Sorry it isn't working well yet. What went wrong? AiiLab will look into it right away.",
    danhGia: Platform.OS === "ios" ? "Rate on the App Store" : "Rate on Google Play",
    onboarding: "Need help picking a course or getting your child started? Message us here and AiiLab will guide you step by step.",
    canGiup: "Need help? Chat with AiiLab", hoiGoi: "Ask AiiLab about plans",
  },
} as const;
export const T = CHU[NGON_NGU];

/** Tin chào hiện sẵn khi mở chat theo kịch bản (chỉ ghi lên máy chủ khi phụ huynh trả lời). */
export const chaoCua = (k?: KichHoat) =>
  k === "paywall" ? T.paywall : k === "y_kien" ? T.yKien : k === "onboarding" ? T.onboarding : T.loiChao;

// ------------------------------------------------------------------ máy chủ
const meta = () => ({ phienBan: Constants.expoConfig?.version ?? "", nen: Platform.OS, ngonNgu: NGON_NGU });
export const taiHoiThoai = (sau?: string) => goi<HoiThoai>(`ho-tro${sau ? `?sau=${encodeURIComponent(sau)}` : ""}`);
export const soChuaDoc = () => goi<{ n: number }>("ho-tro/chua-doc").then((r) => r.n);
export const guiTin = (noiDung: string, kh?: KichHoat, chao?: string, tiep?: string) =>
  goi<{ id: string; tin: Tin[] }>("ho-tro/gui", { noiDung, kichHoat: kh, chao, tiep, ...meta() });

// ------------------------------------------------------------------ mốc trên máy (giới hạn tần suất)
const doc = async (k: string) => {
  try {
    return Platform.OS === "web" ? (globalThis.localStorage?.getItem(k) ?? null) : await SecureStore.getItemAsync(k);
  } catch {
    return null;
  }
};
const ghi = async (k: string, v: string) => {
  try {
    if (Platform.OS === "web") globalThis.localStorage?.setItem(k, v);
    else await SecureStore.setItemAsync(k, v);
  } catch {}
};
const NGAY = 86400000;
const quaHan = async (k: string, ngay: number) => Date.now() - Number((await doc(k)) ?? 0) > ngay * NGAY;

/** Mở chat Hỗ trợ. `nd`: câu soạn sẵn kèm ngữ cảnh (màn, mã lỗi, thời điểm) để AiiLab biết ngay chuyện gì. */
export const moChat = (kh: KichHoat = "nut_noi", nd?: string) => router.push({ pathname: "/ho-tro", params: nd ? { kh, nd } : { kh } });

/** Bỏ ngang màn gói: tối đa 1 lần / 3 ngày. Gọi khi rời màn gói mà chưa mua (hoặc huỷ IAP). */
export async function khiBoNgangGoi() {
  if (!(await quaHan("ht_paywall", 3))) return;
  await ghi("ht_paywall", String(Date.now()));
  setTimeout(() => moChat("paywall"), 450);
}

/** Một khoảnh khắc vui (con học xong bài, chọn khoá…). Đủ 3 lần và 60 ngày chưa hỏi (đã trả lời thì 180 ngày) → hỏi ý kiến trong chat. */
export async function khiVui() {
  const n = Number((await doc("ht_vui")) ?? 0) + 1;
  await ghi("ht_vui", String(n));
  if (n < 3 || !(await quaHan("ht_y_kien", 60)) || !(await quaHan("ht_da_tra_loi", 180))) return;
  await ghi("ht_y_kien", String(Date.now()));
  await ghi("ht_vui", "0");
  setTimeout(() => moChat("y_kien"), 700);
}
export const daTraLoiYKien = () => ghi("ht_da_tra_loi", String(Date.now()));

/** Mời đánh giá trên cửa hàng: không có thư viện StoreReview nên mở thẳng trang viết đánh giá. */
export async function moDanhGia() {
  const url = Platform.OS === "ios"
    ? IOS_ID ? `itms-apps://apps.apple.com/app/id${IOS_ID}?action=write-review` : `https://apps.apple.com/vn/search?term=${encodeURIComponent(TEN_APP)}`
    : Platform.OS === "android" ? `market://details?id=${ANDROID_ID}&showAllReviews=true` : `https://play.google.com/store/apps/details?id=${ANDROID_ID}`;
  try {
    await Linking.openURL(url);
  } catch {
    await Linking.openURL(`https://play.google.com/store/apps/details?id=${ANDROID_ID}`).catch(() => {});
  }
}

// ------------------------------------------------------------------ hiển thị
export const gioPhut = (iso: string) => new Date(iso).toLocaleTimeString(NGON_NGU === "vi" ? "vi-VN" : "en-US", { hour: "2-digit", minute: "2-digit" });
export function nhanNgay(iso: string) {
  const d = new Date(iso), nay = new Date();
  const cung = (a: Date, b: Date) => a.toDateString() === b.toDateString();
  if (cung(d, nay)) return T.hom;
  if (cung(d, new Date(nay.getTime() - NGAY))) return T.qua;
  return d.toLocaleDateString(NGON_NGU === "vi" ? "vi-VN" : "en-US", { day: "numeric", month: "numeric" });
}
