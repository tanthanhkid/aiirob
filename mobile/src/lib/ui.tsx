// Bộ giao diện của app — màu như web (tokens.css), dáng và chuyển động học Kree8 (docs/MOBILE.md mục "Phong cách").
// Cùng khung với app AiiControl (aiicontrol/mobile/src/lib/ui.tsx): sửa một bên thì xem bên kia.
import { useCallback, useEffect, useRef, useState, type ComponentRef, type ReactNode, type RefObject } from "react";
import {
  ActivityIndicator, Pressable, RefreshControl, ScrollView, StyleSheet, Switch, Text, TextInput, View, type TextInputProps, type ViewStyle,
} from "react-native";
import { useFocusEffect } from "expo-router";
import { Image } from "expo-image";
import { LinearGradient } from "expo-linear-gradient";
import Animated, {
  Easing, FadeInDown, FadeOutDown, useAnimatedProps, useAnimatedStyle, useReducedMotion, useSharedValue, withRepeat, withSpring, withTiming,
} from "react-native-reanimated";
import Svg, { Circle, SvgXml } from "react-native-svg";
import { SafeAreaView } from "react-native-safe-area-context";
import SVG from "./svg.json";
import { LoiApi } from "./api";
import { anhLinhVat, clipLinhVat, type ClipLinhVat, type LinhVat } from "./linh-vat";
import { ANH } from "./anh-gemini";

export type { LinhVat };

export const M = {
  nen: "#FFF9F1", the: "#FFFFFF", vien: "#E9EAF0", vien2: "#D5D8E1", chu: "#0B1F3B", chu2: "#475467", chu3: "#667085",
  chinh: "#6C5CE7", chinhDam: "#5443D6", chinhSoft: "#EEEAFE", chinhSang: "#8B7CF6",
  ok: "#1B8C69", okSoft: "#E9F8F2", okSang: "#20B486", coral: "#FF6B5F", teal: "#14B8A6", vang: "#FBBF24",
  canh: "#A66508", canhSoft: "#FFF4E5", loi: "#C53A3A", loiSoft: "#FDECEC", lam: "#1D6FA5", lamSoft: "#E6F6FC", xamSoft: "#F2F1EE",
  troi: "#32B8E6",
  /** Viền ô nhập / ô tích / rãnh công tắc tắt: ≥ 3:1 trên trắng và trên nền kem (UI-FOUNDATIONS #9). `vien`/`vien2` chỉ cho đường kẻ trang trí. */
  vienO: "#868C9C",
  /** Chữ/icon trên nền tô đặc (nút chính, bong bóng của mình, ô tích). */
  tren: "#FFFFFF", den: "#000000",
};

const sang = (hex: string) => {
  const k = [1, 3, 5].map((i) => Number.parseInt(hex.slice(i, i + 2), 16) / 255).map((c) => (c <= 0.03928 ? c / 12.92 : ((c + 0.055) / 1.055) ** 2.4));
  return 0.2126 * k[0] + 0.7152 * k[1] + 0.0722 * k[2];
};
const tuongPhan = (a: string, b: string) => { const [x, y] = [sang(a), sang(b)].sort((p, q) => q - p); return (x + 0.05) / (y + 0.05); };
/** Chữ trên nền màu `nen`: trắng hay chữ đậm, lấy cái tương phản cao hơn (avatar nhiều màu — UI-FOUNDATIONS #9). */
export const chuTren = (nen: string) => (tuongPhan(nen, M.tren) >= tuongPhan(nen, M.chu) ? M.tren : M.chu);
const MAU_CANH = M.chinhSoft;
export const F = { r: "Nunito_400Regular", m: "Nunito_600SemiBold", sb: "Nunito_700Bold", b: "Nunito_800ExtraBold" };

export type TenIcon = keyof typeof SVG;
export function Icon({ ten, mau = M.chu2, co = 20 }: { ten: TenIcon; mau?: string; co?: number }) {
  const xml = `<svg viewBox="0 0 24 24" fill="none" stroke="${mau}" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round">${SVG[ten]}</svg>`;
  return <SvgXml xml={xml} width={co} height={co} />;
}

const EASE = Easing.inOut(Easing.quad);

/** Mascot robot AiiRob — ảnh/clip Gemini cục bộ (lib/linh-vat.ts); có clip thì phát clip (WebP động), không thì ảnh tĩnh "thở" nhẹ. */
export function Rob({ ten, clip, co = 72 }: { ten?: LinhVat; clip?: ClipLinhVat; co?: number }) {
  const nguon = clipLinhVat(clip) ?? anhLinhVat(ten);
  const giam = useReducedMotion();
  const sc = useSharedValue(1);
  const laClip = nguon !== undefined && nguon === clipLinhVat(clip);
  useEffect(() => {
    if (!giam && !laClip) sc.value = withRepeat(withTiming(1.03, { duration: 1500, easing: EASE }), -1, true);
  }, [giam, laClip, sc]);
  const st = useAnimatedStyle(() => ({ transform: [{ scale: sc.value }] }));
  if (nguon === undefined) return null;
  return (
    <Animated.View style={st} accessibilityElementsHidden importantForAccessibility="no-hide-descendants">
      <Image source={nguon} style={{ width: co, height: co }} contentFit="contain" autoplay={!giam} />
    </Animated.View>
  );
}

/**
 * CẢNH (docs/MASCOT-STYLE.md, master chốt 20/10): mascot đang làm đúng việc của màn, thông điệp nằm trong bong bóng thoại của
 * mascot. Mascot to ~45% bề ngang, thân tràn qua mép dưới cảnh, chồng lên thẻ kế tiếp (kiểu heysatya a1).
 * Có ảnh cảnh `canh-*` (Gemini, đã tách nền, cắt sát cụm nhân vật nên gần vuông) thì dùng cảnh; chưa có thì dùng ảnh tư thế `tuThe`.
 * `giua` = trạng thái trống/lỗi: cảnh lớn giữa màn, bong bóng ngay dưới, nút hành động (children) ngay dưới nữa.
 * Không vẽ nhân vật bằng code.
 */
export function Canh({ canh, tuThe, tieu, loi, children, mau = MAU_CANH, giua, gon }: {
  canh?: string; tuThe?: LinhVat; tieu: string; loi?: string; children?: ReactNode; mau?: string; giua?: boolean;
  /** Bản gọn (mascot nhỏ, khung thấp): màn cần chỗ cho nội dung chính — vd. câu mẫu luyện nói (#238). */
  gon?: boolean;
}) {
  const laCanh = !!(canh && ANH[canh]);
  const nguon = laCanh ? ANH[canh!] : anhLinhVat(tuThe);
  const giam = useReducedMotion();
  const y = useSharedValue(giam ? 0 : 16);
  useEffect(() => { if (!giam) y.value = withSpring(0, { damping: 14, stiffness: 160 }); }, [giam, y]);
  const st = useAnimatedStyle(() => ({ transform: [{ translateY: y.value }] }));
  const anh = nguon !== undefined ? (
    <Animated.View pointerEvents="none" accessibilityElementsHidden importantForAccessibility="no-hide-descendants"
      style={[giua ? { width: "78%", maxWidth: 340, aspectRatio: 1, alignSelf: "center", marginBottom: -8 }
        : gon ? { position: "absolute", zIndex: 2, bottom: -16, right: -4, width: "32%", aspectRatio: 1 }
        : { position: "absolute", zIndex: 2, bottom: -36, right: -8, width: laCanh ? "50%" : "46%", aspectRatio: 1 }, st]}>
      <Image source={nguon} style={{ width: "100%", height: "100%" }} contentFit="contain" />
    </Animated.View>
  ) : null;
  const bong = (duoi: boolean) => (
    <View style={{ backgroundColor: M.the, borderRadius: 16, paddingHorizontal: 16, paddingVertical: 12, gap: 4, zIndex: 3, alignSelf: duoi ? "stretch" : undefined }}>
      <Chu kieu="b" co={20} style={{ lineHeight: 26, textAlign: duoi ? "center" : undefined }}>{tieu}</Chu>
      {loi ? <Chu co={16} mau={M.chu2} style={{ lineHeight: 22, textAlign: duoi ? "center" : undefined }}>{loi}</Chu> : null}
      {/* đuôi bong bóng chỉ về phía mascot */}
      <View style={[{ position: "absolute", width: 16, height: 16, backgroundColor: M.the, transform: [{ rotate: "45deg" }], borderRadius: 4 },
        duoi ? { top: -6, left: "50%", marginLeft: -8 } : { right: -6, bottom: 24 }]} />
    </View>
  );
  if (giua) {
    return (
      <View style={{ flexGrow: 1, minHeight: 440, justifyContent: "center", gap: 16, paddingVertical: 16 }}>
        <View style={{ backgroundColor: mau, borderRadius: 24, padding: 16, paddingTop: 8, gap: 8 }}>
          {anh}
          {bong(true)}
        </View>
        {children}
      </View>
    );
  }
  return (
    <View style={{ marginBottom: gon ? 12 : 28, zIndex: 5 }}>
      <View style={{ zIndex: 2 }}>
        <View style={{ backgroundColor: mau, borderRadius: 24, minHeight: gon ? 112 : 168, paddingVertical: gon ? 12 : 16, paddingLeft: gon ? 12 : 16,
          paddingRight: nguon !== undefined ? (gon ? "32%" : "48%") : 16, justifyContent: "center" }}>
          {bong(false)}
        </View>
        {anh}
      </View>
      {children ? <View style={{ marginTop: 16, zIndex: 1 }}>{children}</View> : null}
    </View>
  );
}

/** Mặt mascot trong khung tròn (nút nổi chat hỗ trợ): phóng ảnh tư thế gốc, chỉ lấy phần đầu. */
export function MatLinhVat({ co = 56 }: { co?: number }) {
  const nguon = anhLinhVat("chao");
  if (nguon === undefined) return null;
  return (
    <View style={{ width: co, height: co, borderRadius: co / 2, overflow: "hidden", backgroundColor: MAU_CANH }} accessibilityElementsHidden importantForAccessibility="no-hide-descendants">
      <Image source={nguon} style={{ width: co * 1.9, height: co * 1.9, marginLeft: -co * 0.45, marginTop: -co * 0.12 }} contentFit="contain" />
    </View>
  );
}

/** Vòng đo tiến độ (vd ngày 3/20) — vòng chạy và số đếm lên khi mở màn (≤ 600 ms). */
const VongSvg = Animated.createAnimatedComponent(Circle);
export function VongDo({ da, toi, co = 132, donVi = "phút" }: { da: number; toi: number | null; co?: number; donVi?: string }) {
  const giam = useReducedMotion();
  const tiLe = toi ? Math.min(da / toi, 1) : 0;
  const p = useSharedValue(giam ? tiLe : 0);
  useEffect(() => {
    p.value = giam ? tiLe : withTiming(tiLe, { duration: 600, easing: Easing.out(Easing.cubic) });
  }, [tiLe, giam, p]);
  const day = 12, r = (co - day) / 2, chuVi = 2 * Math.PI * r;
  const ap = useAnimatedProps(() => ({ strokeDashoffset: chuVi * (1 - p.value) }));
  const so = useDemLen(da, giam ? 0 : 600);
  return (
    <View style={{ width: co, height: co, alignItems: "center", justifyContent: "center" }} accessible accessibilityRole="progressbar"
      accessibilityValue={toi ? { min: 0, max: toi, now: Math.min(da, toi), text: `${da}/${toi} ${donVi}` } : { text: `${da} ${donVi}` }}>
      <Svg width={co} height={co} style={StyleSheet.absoluteFill}>
        <Circle cx={co / 2} cy={co / 2} r={r} stroke={M.chinhSoft} strokeWidth={day} fill="none" />
        {toi ? (
          <VongSvg
            cx={co / 2} cy={co / 2} r={r} stroke={M.chinh} strokeWidth={day} fill="none" strokeLinecap="round"
            strokeDasharray={`${chuVi} ${chuVi}`} animatedProps={ap} transform={`rotate(-90 ${co / 2} ${co / 2})`}
          />
        ) : null}
      </Svg>
      <Chu kieu="b" co={co * 0.26} style={{ lineHeight: co * 0.3, fontVariant: ["tabular-nums"] }}>{so}</Chu>
      <Chu co={12} mau={M.chu3}>{toi ? `/ ${toi} ${donVi}` : donVi}</Chu>
    </View>
  );
}

/** Số đếm từ 0 lên n trong `ms` mili giây (ms = 0 thì hiện ngay). */
export function useDemLen(n: number, ms = 600) {
  const [x, setX] = useState(ms ? 0 : n);
  const raf = useRef(0);
  useEffect(() => {
    if (!ms) return;
    const bd = Date.now();
    const buoc = () => {
      const t = Math.min((Date.now() - bd) / ms, 1);
      setX(Math.round(n * (1 - Math.pow(1 - t, 3))));
      if (t < 1) raf.current = requestAnimationFrame(buoc);
    };
    raf.current = requestAnimationFrame(buoc);
    return () => cancelAnimationFrame(raf.current);
  }, [n, ms]);
  return ms ? x : n;
}

/** Thân bài 16 (UI-FOUNDATIONS #1). Line-height theo cỡ (#2): ≤16 → 1.5 (dấu tiếng Việt không bị cắt), 20 → 1.4, ≥24 → 1.25. */
export function Chu({ children, kieu = "r", co = 16, mau = M.chu, style, dong }: {
  children: ReactNode; kieu?: keyof typeof F; co?: number; mau?: string; style?: object;
  /** Số dòng tối đa — quá thì cắt «…» (tên khoá dài trên máy 320 px, #276). */
  dong?: number;
}) {
  const lh = Math.round(co * (co >= 24 ? 1.25 : co >= 20 ? 1.4 : 1.5));
  return <Text numberOfLines={dong} style={[{ fontFamily: F[kieu], fontSize: co, color: mau, lineHeight: lh }, style]}>{children}</Text>;
}

/** Khung một màn: tiêu đề + mascot, nội dung cuộn, kéo xuống để tải lại, nút chính dính đáy. */
export function Man({
  tieu, phu, lv, canh, children, day, tai, dangTai, khongCuon, tren, nenMem, noi, cuonRef, doCaoCuon,
}: {
  tieu?: string; phu?: string; lv?: LinhVat;
  /** Ảnh cảnh Gemini `canh-*` của màn (docs/ANH-GEMINI-CANH.md); chưa có ảnh thì dùng tư thế `lv`. */
  canh?: string; children: ReactNode; day?: ReactNode; tai?: () => void; dangTai?: boolean; khongCuon?: boolean; tren?: boolean;
  /** Nền gradient chàm rất nhạt kiểu Kree8 — chỉ cho màn Chào/đăng nhập. */
  nenMem?: boolean;
  /** Lớp nổi trên đáy màn (toast «Hoàn tác» — `useHoanTac().noi`). */
  noi?: ReactNode;
  /** Ref của vùng cuộn — màn tự cuộn tới một khối (vd. câu mẫu + phản hồi sau khi trả lời, #238). */
  cuonRef?: RefObject<ComponentRef<typeof ScrollView> | null>;
  /** Chiều cao vùng cuộn đang thấy (đổi khi bàn phím mở/đóng) — để màn tính vị trí cuộn. */
  doCaoCuon?: (h: number) => void;
}) {
  const dau = tieu ? (lv || canh ? <Canh canh={canh} tuThe={lv} tieu={tieu} loi={phu} /> : (
    <View style={s.dau}>
      <View style={{ flex: 1 }}>
        <Chu kieu="b" co={24}>{tieu}</Chu>
        {phu ? <Chu mau={M.chu3} co={14} style={{ marginTop: 4 }}>{phu}</Chu> : null}
      </View>
    </View>
  )) : null;
  return (
    <SafeAreaView style={{ flex: 1, backgroundColor: M.nen }} edges={tren ? ["top", "left", "right"] : ["left", "right", "bottom"]}>
      {nenMem ? <LinearGradient colors={[M.chinhSoft, M.nen]} style={StyleSheet.absoluteFill} /> : null}
      {khongCuon ? (
        <View style={[s.than, { flex: 1 }]}>{dau}{children}</View>
      ) : (
        <ScrollView ref={cuonRef} onLayout={doCaoCuon ? (e) => doCaoCuon(e.nativeEvent.layout.height) : undefined} contentContainerStyle={s.than} keyboardShouldPersistTaps="handled" refreshControl={tai ? <RefreshControl refreshing={!!dangTai} onRefresh={tai} tintColor={M.chinh} /> : undefined}>
          {dau}
          {children}
        </ScrollView>
      )}
      {day ? <View style={[s.day, nenMem && { backgroundColor: "transparent", borderTopWidth: 0 }]}>{day}</View> : null}
      {noi ? <View pointerEvents="box-none" style={{ position: "absolute", left: 16, right: 16, bottom: day ? 104 : 24, zIndex: Z.toast }}>{noi}</View> : null}
    </SafeAreaView>
  );
}

/** Thẻ trắng bo 20. `thu` = thứ tự trên màn: thẻ trượt lên + hiện dần, lệch 40 ms mỗi thẻ (Reanimated tự tắt khi bật Reduce Motion). */
export const The = ({ children, style, thu }: { children: ReactNode; style?: ViewStyle; thu?: number }) =>
  thu === undefined ? <View style={[s.the, style]}>{children}</View> : (
    <Animated.View entering={FadeInDown.delay(thu * 40).duration(320)} style={[s.the, style]}>{children}</Animated.View>
  );

export function Dong({
  ic, mauIc, chuBieu, tieu, phu, phai, bam, cuoi, chon,
}: { ic?: TenIcon; mauIc?: string; /** Chữ tắt thay icon (vd «NB» = chữ đầu tên các con). */ chuBieu?: string; tieu: string; phu?: string; phai?: ReactNode; bam?: () => void; cuoi?: boolean; chon?: boolean }) {
  const noi = (
    <View style={[s.dong, !cuoi && s.dongVien]}>
      {chuBieu ? <View style={[s.bieu, { backgroundColor: M.chinhSoft }]} accessibilityElementsHidden importantForAccessibility="no-hide-descendants"><Chu kieu="b" co={14} mau={M.chinhDam}>{chuBieu}</Chu></View>
        : ic ? <View style={[s.bieu, { backgroundColor: chon ? M.chinhSoft : M.xamSoft }]}><Icon ten={ic} mau={mauIc ?? (chon ? M.chinh : M.chu2)} /></View> : null}
      <View style={{ flex: 1 }}>
        <Chu kieu="sb">{tieu}</Chu>
        {phu ? <Chu co={14} mau={M.chu3}>{phu}</Chu> : null}
      </View>
      {phai ?? (chon ? <Icon ten="tick" mau={M.chinh} co={18} /> : bam ? <Icon ten="phai" mau={M.chu3} co={18} /> : null)}
    </View>
  );
  // Đang chọn: không chỉ đổi màu (UI-FOUNDATIONS #10) — có dấu tick và trạng thái cho trình đọc màn hình.
  return bam ? (
    <Pressable onPress={bam} style={({ pressed }) => pressed && { opacity: 0.6 }} accessibilityRole="button"
      accessibilityState={chon === undefined ? undefined : { selected: chon }}>{noi}</Pressable>
  ) : noi;
}

export function Nut({
  chu, bam, loai = "chinh", dangChay, tat, ic, nhanDoc, gon,
}: {
  /** `vienTim` = nút phụ viền tím đứng cạnh nút chính; `trang` = nút trắng trên nền tím. */
  chu: string; bam: () => void; loai?: "chinh" | "vien" | "vienTim" | "trang" | "nguy" | "nhat"; dangChay?: boolean; tat?: boolean; ic?: TenIcon;
  /** Lề ngang hẹp — hai nút chung một hàng trên máy 320 px. */
  gon?: boolean;
  /** Nhãn cho trình đọc màn hình khi `chu` không tự nói rõ. */
  nhanDoc?: string;
}) {
  const mau = { chinh: [M.chinh, M.tren, M.chinh], vien: [M.the, M.chu, M.vien2], vienTim: [M.the, M.chinhDam, M.chinh], trang: [M.the, M.chinhDam, M.the], nguy: [M.the, M.loi, M.vien2], nhat: ["transparent", M.chinh, "transparent"] }[loai];
  const giam = useReducedMotion();
  const sc = useSharedValue(1);
  const st = useAnimatedStyle(() => ({ transform: [{ scale: sc.value }] }));
  const nay = (v: number) => { if (!giam) sc.set(withSpring(v, { damping: 15, stiffness: 400 })); };
  return (
    <Animated.View style={st}>
      <Pressable
        onPress={bam} onPressIn={() => nay(0.96)} onPressOut={() => nay(1)} disabled={tat || dangChay} accessibilityRole="button"
        accessibilityLabel={nhanDoc ?? chu} accessibilityState={{ disabled: !!(tat || dangChay), busy: !!dangChay }}
        style={[s.nut, { backgroundColor: mau[0], borderColor: mau[2], opacity: tat ? 0.5 : 1 }, gon && { paddingHorizontal: 12 }, loai === "chinh" && s.nutBong]}
      >
        {dangChay ? <ActivityIndicator color={mau[1]} /> : (
          <View style={{ flexDirection: "row", alignItems: "center", gap: 8 }}>
            {ic ? <Icon ten={ic} mau={mau[1]} co={18} /> : null}
            <Chu kieu="sb" mau={mau[1]} co={16}>{chu}</Chu>
          </View>
        )}
      </Pressable>
    </Animated.View>
  );
}

export function ONhap({ nhan, ic, ...p }: TextInputProps & { nhan: string; /** Biểu tượng trang trí bên phải trong ô (#284: bút = sửa được); chạm vào vẫn là chạm ô. */ ic?: TenIcon }) {
  return (
    <View style={{ gap: 8 }}>
      <Chu kieu="m" co={14} mau={M.chu2}>{nhan}</Chu>
      <View style={{ justifyContent: "center" }}>
        <TextInput placeholderTextColor={M.chu3} style={[s.o, ic && { paddingRight: 48 }]} accessibilityLabel={nhan} {...p} />
        {ic ? <View style={{ position: "absolute", right: 16, pointerEvents: "none" }} accessibilityElementsHidden importantForAccessibility="no-hide-descendants">
          <Icon ten={ic} mau={M.chu2} co={20} /></View> : null}
      </View>
    </View>
  );
}

export const Avt = ({ ten, mau, co = 44, avatar }: { ten: string; mau: string; co?: number; /** Hình con đã chọn (#284); không có thì chữ cái đầu. */ avatar?: string }) => (
  // Chữ cái đầu chỉ để trang trí — tên con đã hiện ngay cạnh, trình đọc màn hình bỏ qua.
  <View style={{ width: co, height: co, borderRadius: co / 2, backgroundColor: avatar ? M.chinhSoft : mau, alignItems: "center", justifyContent: "center" }}
    accessibilityElementsHidden importantForAccessibility="no-hide-descendants">
    {avatar ? <Text allowFontScaling={false} style={{ fontSize: co * 0.54, lineHeight: co * 0.72, textAlign: "center" }}>{avatar}</Text>
      : <Chu kieu="b" mau={chuTren(mau)} co={co * 0.42}>{ten.trim().charAt(0).toUpperCase()}</Chu>}
  </View>
);

export const Nhan = ({ chu, loai = "ok" }: { chu: string; loai?: "ok" | "canh" | "loi" | "xam" }) => {
  const [n, c] = { ok: [M.chinhSoft, M.chinhDam], canh: [M.canhSoft, M.canh], loi: [M.loiSoft, M.loi], xam: [M.xamSoft, M.chu2] }[loai];
  return <View style={{ backgroundColor: n, borderRadius: 999, paddingHorizontal: 12, paddingVertical: 4, alignSelf: "flex-start" }}><Chu kieu="sb" co={12} mau={c} style={{ fontVariant: ["tabular-nums"] }}>{chu}</Chu></View>;
};

export const BaoLoi = ({ loi, matMang }: { loi?: string | null; matMang?: boolean }) =>
  // Chữ màu thường trên nền hồng (đỏ/hồng chỉ 3,6:1) + icon ✗ để lỗi không chỉ nhận ra bằng màu (UI-FOUNDATIONS #9, #10).
  // Rob trấn an: «đợi» khi mất mạng (app tự làm lại), «bối rối» khi lỗi — khoảnh khắc hỏng cũng được chăm như màn thành công.
  loi ? (
    <View style={[s.loi, { flexDirection: "row", gap: 8, alignItems: "center" }]} accessibilityRole="alert" accessibilityLiveRegion="polite">
      <Rob ten={matMang ? "cho" : "trong-loi"} co={40} />
      {matMang ? null : <Icon ten="x" mau={M.loi} co={18} />}
      <Chu co={14} mau={M.chu} style={{ flex: 1 }}>{loi}</Chu>
    </View>
  ) : null;

export const Nhom = ({ tieu }: { tieu: string }) => <Chu kieu="sb" co={14} mau={M.chu3} style={{ marginTop: 8, textTransform: "uppercase", letterSpacing: 0.4 }}>{tieu}</Chu>;

export function TrongRong({ chu, lv = "trong-loi", canh, children }: { chu: string; lv?: LinhVat; clip?: ClipLinhVat; canh?: string; children?: ReactNode }) {
  // Câu đầu làm tiêu đề bong bóng, phần còn lại là lời mời hành động.
  const i = chu.search(/[.!?]\s/);
  const tieu = i > 0 ? chu.slice(0, i + 1) : chu;
  const loi = i > 0 ? chu.slice(i + 2) : undefined;
  return <Canh giua canh={canh ?? "canh-trong"} tuThe={lv} tieu={tieu} loi={loi}>{children}</Canh>;
}

export function BatTat({ chu, phu, gia, doi }: { chu: string; phu?: string; gia: boolean; doi: (v: boolean) => void }) {
  return (
    // Chạm cả hàng (cả chữ) cũng bật/tắt; trình đọc màn hình đọc một khối "công tắc, <chữ>, bật/tắt".
    <Pressable onPress={() => doi(!gia)} accessibilityRole="switch" accessibilityLabel={chu} accessibilityHint={phu}
      accessibilityState={{ checked: gia }} style={({ pressed }) => [s.dong, { paddingVertical: 12 }, pressed && { opacity: 0.7 }]}>
      <View style={{ flex: 1 }}><Chu kieu="sb">{chu}</Chu>{phu ? <Chu co={14} mau={M.chu3}>{phu}</Chu> : null}</View>
      <Switch value={gia} onValueChange={doi} trackColor={{ true: M.chinhSang, false: M.vienO }} thumbColor={M.tren}
        importantForAccessibility="no-hide-descendants" accessibilityElementsHidden />
    </Pressable>
  );
}

/** Chọn một trong vài giá trị (thanh phân đoạn). */
export function ChonMot<T extends string | number>({ ds, gia, doi }: { ds: { gia: T; chu: string }[]; gia: T; doi: (v: T) => void }) {
  return (
    <View style={s.chonMot}>
      {ds.map((x) => (
        <Pressable key={String(x.gia)} onPress={() => doi(x.gia)} style={({ pressed }) => [s.chonO, x.gia === gia && s.chonOChon, pressed && { opacity: 0.7 }]} accessibilityRole="button" accessibilityState={{ selected: x.gia === gia }}>
          <Chu kieu={x.gia === gia ? "sb" : "m"} co={14} mau={x.gia === gia ? M.chinhDam : M.chu2}>{x.chu}</Chu>
        </Pressable>
      ))}
    </View>
  );
}

/** Bản nháp form lấy từ dữ liệu đã tải: dữ liệu gốc đổi (tải lại) thì nháp đặt lại theo gốc. Không dùng effect (luật React Compiler). */
export function useBanNhap<S, T>(goc: S | null | undefined, chuyen: (s: S) => T) {
  const [nguon, setNguon] = useState(goc);
  const [v, setV] = useState<T | null>(goc ? chuyen(goc) : null);
  if (goc !== nguon) {
    setNguon(goc);
    setV(goc ? chuyen(goc) : null);
  }
  return [v, setV] as const;
}

/** Tải dữ liệu mỗi lần màn được mở lại; trả { d, loi, tai, dangTai }. */
/** Câu lỗi cho người dùng: nói rõ chuyện gì + làm gì tiếp (không «Có lỗi»). */
export const cauLoi = (e: unknown) => (e instanceof LoiApi ? e.message : "App gặp lỗi lạ khi làm việc này — thử lại; nếu vẫn vậy, nhắn AiiLab ở mục Hỗ trợ.");
export const laMatMang = (e: unknown) => e instanceof LoiApi && e.ma === "mat_mang";
const CHO_MANG_MS = 5000;

/** Tải dữ liệu của màn (mỗi lần màn được mở lại). Mất mạng → `matMang`, tự tải lại mỗi 5 giây khi màn còn mở. */
export function useTai<T>(fn: () => Promise<T>) {
  const [d, setD] = useState<T | null>(null);
  const [loi, setLoi] = useState<string | null>(null);
  const [matMang, setMatMang] = useState(false);
  const [dangTai, setDangTai] = useState(false);
  const tai = useCallback(async () => {
    setDangTai(true);
    try {
      setD(await fn());
      setLoi(null);
      setMatMang(false);
    } catch (e) {
      const mm = laMatMang(e);
      setMatMang(mm);
      setLoi(mm ? "Mất kết nối mạng — AiiRob sẽ tự tải lại khi có mạng. Kiểm tra Wi‑Fi hoặc 4G." : cauLoi(e));
    } finally {
      setDangTai(false);
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);
  useFocusEffect(useCallback(() => { tai(); }, [tai]));
  useFocusEffect(useCallback(() => {
    if (!matMang) return;
    const t = setInterval(tai, CHO_MANG_MS);
    return () => clearInterval(t);
  }, [matMang, tai]));
  return { d, loi, matMang, tai, dangTai, setD };
}

/**
 * Chạy một thao tác ghi, giữ trạng thái đang chạy và lỗi để hiện ngay dưới form.
 * `hangDoi: true` — CHỈ cho thao tác đặt trạng thái (gửi lại nhiều lần vẫn ra một kết quả: đổi chế độ, lưu lịch/giới hạn, duyệt):
 * mất mạng thì giữ trong hàng đợi, thử lại mỗi 5 giây tới 2 phút khi màn còn mở, báo rõ đang chờ; có mạng lại thì gửi và chạy tiếp.
 * Thao tác cộng dồn (cộng điểm, cho thêm giờ) KHÔNG dùng hàng đợi — gửi trùng là cộng hai lần; mất mạng thì báo để bấm lại.
 */
export function useLam() {
  const [dangChay, setDangChay] = useState(false);
  const [loi, setLoi] = useState<string | null>(null);
  const [matMang, setMatMang] = useState(false);
  const [ma, setMa] = useState<string | null>(null);   // mã lỗi máy chủ (vd lech_buoc, het_han) — để màn đưa đúng bước tiếp
  const conMo = useRef(true);
  useEffect(() => () => { conMo.current = false; }, []);
  const lam = useCallback(async (fn: () => Promise<unknown>, tuyChon?: { hangDoi?: boolean }) => {
    setDangChay(true);
    setLoi(null);
    setMatMang(false);
    setMa(null);
    const het = Date.now() + 120_000;
    try {
      for (;;) {
        try {
          await fn();
          if (conMo.current) { setLoi(null); setMatMang(false); }
          return true;
        } catch (e) {
          const mm = laMatMang(e);
          if (!conMo.current) return false;
          setMatMang(mm);
          if (mm && tuyChon?.hangDoi && Date.now() < het) {
            setLoi("Mất kết nối mạng — chưa gửi được. AiiRob đang chờ mạng và sẽ tự gửi lại; đừng thoát màn này.");
            await new Promise((r) => setTimeout(r, CHO_MANG_MS));
            if (!conMo.current) return false;
            continue;
          }
          setMa(e instanceof LoiApi ? e.ma : null);
          setLoi(mm ? "Mất kết nối mạng — chưa gửi được, chưa có gì thay đổi. Có mạng lại thì bấm lần nữa." : cauLoi(e));
          return false;
        }
      }
    } finally {
      if (conMo.current) setDangChay(false);
    }
  }, []);
  return { dangChay, loi, matMang, ma, lam, setLoi };
}

/** Mốc thời gian nói cụ thể: hôm nay «lúc 14:05», ngày khác «ngày 01/11» (không «sắp», không «vài ngày nữa»). */
export function moc(d: Date | string | null | undefined): string {
  if (!d) return "";
  const t = new Date(d);
  const hh = `${String(t.getHours()).padStart(2, "0")}:${String(t.getMinutes()).padStart(2, "0")}`;
  return t.toDateString() === new Date().toDateString() ? `lúc ${hh}` : `ngày ${String(t.getDate()).padStart(2, "0")}/${String(t.getMonth() + 1).padStart(2, "0")}`;
}

/** Ngày đầu tháng sau (giờ máy) — lượt dùng theo tháng làm mới lúc này. */
export const dauThangSau = () => { const n = new Date(); return new Date(n.getFullYear(), n.getMonth() + 1, 1); };

/**
 * MỘT mẫu cho mọi tình huống lặp (premium #2 — cùng tình huống thì cùng một mẫu): hết lượt, gói hết hạn, chờ duyệt, mã hết hạn,
 * máy ngoại tuyến. Huy hiệu `so` (con số + đơn vị, vd «0/30 lượt»), MỘT câu `chu`, mốc `ngay` cụ thể (vd «Làm mới ngày 01/11»),
 * một hành động. Rob đúng tư thế (đợi / bối rối) — ảnh có sẵn.
 */
export function TinhTrang({ lv = "cho", so, chu, ngay, children }: { lv?: LinhVat; so?: string; chu: string; ngay?: string; children?: ReactNode }) {
  return (
    <View style={[s.the, { flexDirection: "row", gap: 12, alignItems: "center", paddingVertical: 12 }]} accessibilityRole="summary">
      <Rob ten={lv} co={48} />
      <View style={{ flex: 1, gap: 4 }}>
        {so ? (
          <View style={{ alignSelf: "flex-start", backgroundColor: M.xamSoft, borderRadius: 999, paddingHorizontal: 8, paddingVertical: 4 }}>
            <Chu kieu="b" co={12} mau={M.chu} style={{ fontVariant: ["tabular-nums"] }}>{so}</Chu>
          </View>
        ) : null}
        <Chu co={14} mau={M.chu}>{chu}</Chu>
        {ngay ? <Chu co={12} mau={M.chu2} style={{ fontVariant: ["tabular-nums"] }}>{ngay}</Chu> : null}
        {children ? <View style={{ marginTop: 4 }}>{children}</View> : null}
      </View>
    </View>
  );
}

const HOAN_TAC_MS = 5000;

/**
 * Hoàn tác (premium #1 — mỗi bước biết vừa xảy ra gì và rút lại được). `bao(chu, hoan)`: thao tác ĐÃ chạy, toast 5 giây có nút
 * «Hoàn tác» (gọi `hoan`). `guiCham(chu, lam, xong)`: thao tác KHÔNG đảo được trên máy chủ (từ chối xin giờ…) — đợi 5 giây rồi mới
 * gửi; bấm Hoàn tác là huỷ, rời màn giữa chừng thì gửi luôn (không mất thao tác). Gắn `noi` vào `<Man noi={…}>`.
 */
export function useHoanTac() {
  const [tb, setTb] = useState<{ chu: string; hoan?: () => void } | null>(null);
  const hen = useRef<ReturnType<typeof setTimeout> | null>(null);
  const cho = useRef<(() => void) | null>(null);
  const tat = () => { if (hen.current) clearTimeout(hen.current); hen.current = null; setTb(null); };
  useEffect(() => () => { if (hen.current) clearTimeout(hen.current); cho.current?.(); }, []);
  const bao = useCallback((chu: string, hoan?: () => void) => {
    if (hen.current) clearTimeout(hen.current);
    setTb({ chu, hoan });
    hen.current = setTimeout(() => { hen.current = null; setTb(null); }, HOAN_TAC_MS);
  }, []);
  const guiCham = useCallback((chu: string, lam: () => void, huy?: () => void) => {
    if (hen.current) clearTimeout(hen.current);
    cho.current = lam;
    setTb({ chu, hoan: () => { cho.current = null; huy?.(); } });
    hen.current = setTimeout(() => { hen.current = null; setTb(null); const f = cho.current; cho.current = null; f?.(); }, HOAN_TAC_MS);
  }, []);
  // Hiện 200 ms / tắt 120 ms (UI-FOUNDATIONS #18); Reanimated tự bỏ hoạt cảnh khi bật Giảm chuyển động (#19).
  const noi = tb ? (
    <Animated.View entering={FadeInDown.duration(200)} exiting={FadeOutDown.duration(120)} style={s.toast}
      accessibilityRole="alert" accessibilityLiveRegion="polite">
      <Chu co={14} mau={M.tren} style={{ flex: 1 }}>{tb.chu}</Chu>
      {tb.hoan ? <NutHoanTac bam={() => { const h = tb.hoan; tat(); h?.(); }} /> : null}
    </Animated.View>
  ) : null;
  return { bao, guiCham, noi };
}

/** Nút chữ «Hoàn tác» trong toast: nhấn là co 0.97 bằng spring + mờ nhẹ (UI-FOUNDATIONS #17), vùng chạm 44. */
function NutHoanTac({ bam }: { bam: () => void }) {
  const giam = useReducedMotion();
  const sc = useSharedValue(1);
  const st = useAnimatedStyle(() => ({ transform: [{ scale: sc.value }] }));
  const nay = (v: number) => { if (!giam) sc.set(withSpring(v, { damping: 20, stiffness: 300 })); };
  return (
    <Animated.View style={st}>
      <Pressable onPress={bam} onPressIn={() => nay(0.97)} onPressOut={() => nay(1)} accessibilityRole="button" accessibilityLabel="Hoàn tác"
        hitSlop={4} style={({ pressed }) => [VUNG_CHAM, { paddingHorizontal: 8, borderRadius: 8 }, pressed && { opacity: 0.8 }]}>
        <Chu kieu="b" co={14} mau={M.chinhSang}>Hoàn tác</Chu>
      </Pressable>
    </Animated.View>
  );
}

export const DangTai = () => <View style={{ padding: 48 }}><ActivityIndicator color={M.chinh} /></View>;

/** Tải hỏng: báo lỗi + Thử lại (đừng chỉ báo lỗi rồi bỏ đó — UI-FOUNDATIONS #16). */
export const LoiThuLai = ({ loi, tai, matMang }: { loi?: string | null; tai: () => void; matMang?: boolean }) =>
  loi ? <View style={{ gap: 12 }}><BaoLoi loi={loi} matMang={matMang} /><Nut loai="vien" chu={matMang ? "Thử lại ngay" : "Thử lại"} bam={tai} /></View> : null;

/** Thứ tự lớp (UI-FOUNDATIONS #20 depth/ethos-overlay): nội dung < dính < menu < modal < toast. */
export const Z = { base: 0, sticky: 10, dropdown: 20, modal: 30, toast: 40 } as const;

/** Vùng chạm tối thiểu 44×44 cho nút chỉ có icon (UI-FOUNDATIONS #13). */
export const VUNG_CHAM = { minWidth: 44, minHeight: 44, alignItems: "center", justifyContent: "center" } as const;

export function useDemNguoc(den: string | null) {
  const [bay, setBay] = useState(() => Date.now());
  useEffect(() => {
    if (!den) return;
    const h = setInterval(() => setBay(Date.now()), 1000);
    return () => clearInterval(h);
  }, [den]);
  return den ? Math.max(0, Math.round((new Date(den).getTime() - bay) / 1000)) : 0;
}

const s = StyleSheet.create({
  // paddingBottom chừa chỗ nút chat nổi (60) để dòng cuối không bị che.
  than: { padding: 16, gap: 12, paddingBottom: 96 },
  dau: { flexDirection: "row", alignItems: "flex-end", gap: 8, marginBottom: 4 },
  the: {
    backgroundColor: M.the, borderRadius: 24, borderWidth: 1, borderColor: M.vien, paddingHorizontal: 16,
    shadowColor: M.chu, shadowOpacity: 0.04, shadowRadius: 12, shadowOffset: { width: 0, height: 4 }, elevation: 1,
  },
  dong: { flexDirection: "row", alignItems: "center", gap: 12, paddingVertical: 12, minHeight: 56 },
  dongVien: { borderBottomWidth: StyleSheet.hairlineWidth, borderBottomColor: M.vien2 },
  bieu: { width: 36, height: 36, borderRadius: 12, alignItems: "center", justifyContent: "center" },
  nut: { minHeight: 52, borderRadius: 999, borderWidth: 1, alignItems: "center", justifyContent: "center", paddingHorizontal: 24 },
  nutBong: { shadowColor: M.chinh, shadowOpacity: 0.25, shadowRadius: 10, shadowOffset: { width: 0, height: 4 }, elevation: 3 },
  o: { borderWidth: 1, borderColor: M.vienO, borderRadius: 12, paddingHorizontal: 16, minHeight: 48, fontSize: 16, fontFamily: F.r, color: M.chu, backgroundColor: M.the },
  day: { padding: 16, paddingTop: 12, gap: 8, borderTopWidth: StyleSheet.hairlineWidth, borderTopColor: M.vien2, backgroundColor: M.nen },
  loi: { backgroundColor: M.loiSoft, borderRadius: 12, padding: 12 },
  toast: { flexDirection: "row", alignItems: "center", gap: 8, backgroundColor: M.chu, borderRadius: 16, paddingLeft: 16, paddingRight: 8, minHeight: 52,
    shadowColor: M.den, shadowOpacity: 0.16, shadowRadius: 12, shadowOffset: { width: 0, height: 4 }, elevation: 4 },
  chonMot: { flexDirection: "row", backgroundColor: M.xamSoft, borderRadius: 12, padding: 4, gap: 4 },
  chonO: { flex: 1, minHeight: 40, borderRadius: 8, alignItems: "center", justifyContent: "center" },
  chonOChon: { backgroundColor: M.the, borderWidth: 1, borderColor: M.vien2 },
});
