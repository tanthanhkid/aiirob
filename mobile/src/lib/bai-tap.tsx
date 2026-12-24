// Ô làm bài cho trẻ trong trang học (con/[id]/hoc.tsx): nút to ≥56, một chạm là chọn, đáp án KHÔNG có trên máy —
// mỗi ô chỉ gom câu trả lời rồi gửi lên máy chủ chấm (hoc_app.py → cham_kt). Định dạng câu trả lời theo cham_kt.cham:
// trac_nghiem = id hoặc [id] · tinh_so/dien_cho_trong = chữ · sap_xep = [id theo thứ tự] · ghep_cap = {idTrái: idPhải}.
import { useState, type ReactNode } from "react";
import { ActivityIndicator, Pressable, StyleSheet, TextInput, View, type ViewStyle } from "react-native";
import Animated, { useAnimatedStyle, useReducedMotion, useSharedValue, withSpring } from "react-native-reanimated";
import type { DiemKiem, LuaChon } from "./api";
import { Chu, F, Icon, M, type TenIcon } from "./ui";

/** Nút cỡ trẻ em: cao ≥56, bo 16, nhún spring khi nhấn (tắt khi bật Giảm chuyển động). */
export function NutTo({
  chu, bam, loai = "chinh", tat, dangChay, ic, nhan, style, children,
}: {
  chu?: string; bam: () => void; loai?: "chinh" | "vien" | "vienTim" | "chon" | "ok" | "sai"; tat?: boolean; dangChay?: boolean; ic?: TenIcon;
  nhan?: string; style?: ViewStyle; children?: ReactNode;
}) {
  const giam = useReducedMotion();
  const sc = useSharedValue(1);
  const st = useAnimatedStyle(() => ({ transform: [{ scale: sc.value }] }));
  const nay = (v: number) => { if (!giam) sc.set(withSpring(v, { damping: 15, stiffness: 400 })); };
  const [nen, chuMau, vien] = {
    chinh: [M.chinh, M.tren, M.chinh], vien: [M.the, M.chu, M.vien2], vienTim: [M.the, M.chinhDam, M.chinh], chon: [M.chinhSoft, M.chinhDam, M.chinh],
    ok: [M.okSoft, M.chu, M.ok], sai: [M.loiSoft, M.chu, M.loi],
  }[loai];
  return (
    <Animated.View style={[st, style]}>
      <Pressable
        onPress={bam} onPressIn={() => nay(0.97)} onPressOut={() => nay(1)} disabled={tat || dangChay}
        accessibilityRole="button" accessibilityLabel={nhan ?? chu} accessibilityState={{ disabled: !!(tat || dangChay), selected: loai === "chon" }}
        hitSlop={4}
        style={({ pressed }) => [s.nut, { backgroundColor: nen, borderColor: vien, opacity: tat ? 0.5 : pressed ? 0.85 : 1 }]}
      >
        {dangChay ? <ActivityIndicator color={chuMau} /> : children ?? (
          <View style={{ flexDirection: "row", alignItems: "center", gap: 8 }}>
            {ic ? <Icon ten={ic} mau={chuMau} co={20} /> : null}
            {chu ? <Chu kieu="sb" co={16} mau={chuMau} style={{ textAlign: "center", flexShrink: 1 }}>{chu}</Chu> : null}
          </View>
        )}
      </Pressable>
    </Animated.View>
  );
}

export function OGo({ value, doi, goi, gui, so, nhan }: { value: string; doi: (t: string) => void; goi: string; gui: () => void; so?: boolean; nhan: string }) {
  return (
    <TextInput
      value={value} onChangeText={doi} placeholder={goi} placeholderTextColor={M.chu3} onSubmitEditing={gui} returnKeyType="send"
      keyboardType={so ? "decimal-pad" : "default"} autoCorrect={false} autoCapitalize="none" maxLength={300} accessibilityLabel={nhan}
      selectionColor={M.chinh} cursorColor={M.chinh} style={s.o}
    />
  );
}

/** Một điểm kiểm chưa đạt: vẽ ô làm theo loại, `gui(traLoi)` khi trẻ chốt. */
export function DiemKiemO({ dk, gui, dangChay }: { dk: DiemKiem; gui: (traLoi: unknown) => void; dangChay: boolean }) {
  return (
    <View style={{ gap: 12 }}>
      <Chu kieu="sb" co={16} style={{ lineHeight: 24 }}>{dk.de}</Chu>
      {dk.loai === "trac_nghiem" ? <TracNghiem dk={dk} gui={gui} dangChay={dangChay} /> : null}
      {dk.loai === "tinh_so" || dk.loai === "dien_cho_trong" ? <GoChu dk={dk} gui={gui} dangChay={dangChay} /> : null}
      {dk.loai === "sap_xep" ? <SapXep ds={dk.muc ?? []} gui={gui} dangChay={dangChay} /> : null}
      {dk.loai === "ghep_cap" ? <GhepCap trai={dk.trai ?? []} phai={dk.phai ?? []} gui={gui} dangChay={dangChay} /> : null}
    </View>
  );
}

function TracNghiem({ dk, gui, dangChay }: { dk: DiemKiem; gui: (t: unknown) => void; dangChay: boolean }) {
  const [chon, setChon] = useState<string[]>([]);
  const ds = dk.luaChon ?? [];
  if (!dk.nhieuDapAn) {
    return (
      <View style={{ gap: 8 }}>
        {ds.map((c) => <NutTo key={c.id} loai="vien" chu={c.noiDung} tat={dangChay} bam={() => gui(c.id)} />)}
      </View>
    );
  }
  const doi = (id: string) => setChon((x) => (x.includes(id) ? x.filter((y) => y !== id) : [...x, id]));
  return (
    <View style={{ gap: 8 }}>
      <Chu co={14} mau={M.chu3}>Chọn tất cả ý đúng rồi bấm Kiểm tra.</Chu>
      {ds.map((c) => (
        <NutTo key={c.id} loai={chon.includes(c.id) ? "chon" : "vien"} bam={() => doi(c.id)} nhan={c.noiDung}>
          <View style={{ flexDirection: "row", alignItems: "center", gap: 8 }}>
            {chon.includes(c.id) ? <Icon ten="tick" mau={M.chinhDam} co={20} /> : null}
            <Chu kieu="sb" co={16} mau={chon.includes(c.id) ? M.chinhDam : M.chu} style={{ flexShrink: 1 }}>{c.noiDung}</Chu>
          </View>
        </NutTo>
      ))}
      <NutTo chu="Kiểm tra" tat={!chon.length} dangChay={dangChay} bam={() => gui(chon)} />
    </View>
  );
}

function GoChu({ dk, gui, dangChay }: { dk: DiemKiem; gui: (t: unknown) => void; dangChay: boolean }) {
  const [v, setV] = useState("");
  const so = dk.loai === "tinh_so";
  const nop = () => { if (v.trim()) gui(v.trim()); };
  return (
    <View style={{ gap: 8 }}>
      <View style={{ flexDirection: "row", alignItems: "center", gap: 8 }}>
        <View style={{ flex: 1 }}><OGo value={v} doi={setV} goi={so ? "Gõ số" : "Gõ câu trả lời"} gui={nop} so={so} nhan={dk.de} /></View>
        {dk.donVi ? <Chu kieu="sb" co={16} mau={M.chu2}>{dk.donVi}</Chu> : null}
      </View>
      <NutTo chu="Kiểm tra" tat={!v.trim()} dangChay={dangChay} bam={nop} />
    </View>
  );
}

function SapXep({ ds, gui, dangChay }: { ds: LuaChon[]; gui: (t: unknown) => void; dangChay: boolean }) {
  const [thu, setThu] = useState<string[]>([]);
  const ten = (id: string) => ds.find((x) => x.id === id)?.noiDung ?? id;
  const con = ds.filter((x) => !thu.includes(x.id));
  return (
    <View style={{ gap: 8 }}>
      <Chu co={14} mau={M.chu3}>Chạm lần lượt theo đúng thứ tự. Chạm vào mục đã xếp để bỏ ra.</Chu>
      {thu.map((id, i) => (
        <NutTo key={id} loai="chon" bam={() => setThu((x) => x.filter((y) => y !== id))} nhan={`Bỏ ${ten(id)} khỏi vị trí ${i + 1}`}>
          <View style={{ flexDirection: "row", alignItems: "center", gap: 12, alignSelf: "stretch" }}>
            <View style={s.so}><Chu kieu="b" co={14} mau={M.tren} style={{ fontVariant: ["tabular-nums"] }}>{i + 1}</Chu></View>
            <Chu kieu="sb" co={16} mau={M.chinhDam} style={{ flexShrink: 1 }}>{ten(id)}</Chu>
          </View>
        </NutTo>
      ))}
      {con.map((x) => <NutTo key={x.id} loai="vien" chu={x.noiDung} bam={() => setThu((t) => [...t, x.id])} />)}
      <NutTo chu="Kiểm tra" tat={thu.length !== ds.length} dangChay={dangChay} bam={() => gui(thu)} />
    </View>
  );
}

function GhepCap({ trai, phai, gui, dangChay }: { trai: LuaChon[]; phai: LuaChon[]; gui: (t: unknown) => void; dangChay: boolean }) {
  const [cap, setCap] = useState<Record<string, string>>({});
  const [dang, setDang] = useState<string | null>(null);
  const daDung = new Set(Object.values(cap));
  const ghep = (p: string) => {
    if (!dang) return;
    setCap((x) => ({ ...Object.fromEntries(Object.entries(x).filter(([, v]) => v !== p)), [dang]: p }));
    setDang(null);
  };
  const tenPhai = (id: string) => phai.find((x) => x.id === id)?.noiDung ?? "";
  return (
    <View style={{ gap: 8 }}>
      <Chu co={14} mau={M.chu3}>Chạm một ô bên trái, rồi chạm ô khớp với nó ở dưới.</Chu>
      {trai.map((t) => (
        <NutTo key={t.id} loai={dang === t.id ? "chon" : "vien"} bam={() => setDang(dang === t.id ? null : t.id)} nhan={t.noiDung}>
          <View style={{ alignSelf: "stretch", gap: 4 }}>
            <Chu kieu="sb" co={16} mau={dang === t.id ? M.chinhDam : M.chu}>{t.noiDung}</Chu>
            <Chu co={14} mau={cap[t.id] ? M.chu2 : M.chu3}>{cap[t.id] ? `→ ${tenPhai(cap[t.id])}` : dang === t.id ? "Giờ chạm ô khớp ở dưới" : "Chưa ghép"}</Chu>
          </View>
        </NutTo>
      ))}
      <View style={{ height: 4 }} />
      {phai.map((p) => (
        <NutTo key={p.id} loai={daDung.has(p.id) ? "ok" : "vien"} tat={!dang} bam={() => ghep(p.id)} chu={p.noiDung}
          ic={daDung.has(p.id) ? "tick" : undefined} nhan={daDung.has(p.id) ? `${p.noiDung}, đã ghép` : undefined} />
      ))}
      <NutTo chu="Kiểm tra" tat={Object.keys(cap).length !== trai.length} dangChay={dangChay} bam={() => gui(cap)} />
    </View>
  );
}

const s = StyleSheet.create({
  nut: { minHeight: 56, borderRadius: 16, borderWidth: 1.5, alignItems: "center", justifyContent: "center", paddingHorizontal: 16, paddingVertical: 12 },
  o: { borderWidth: 1.5, borderColor: M.vienO, borderRadius: 16, paddingHorizontal: 16, minHeight: 56, fontSize: 16, fontFamily: F.r, color: M.chu, backgroundColor: M.the },
  so: { width: 28, height: 28, borderRadius: 14, backgroundColor: M.chinh, alignItems: "center", justifyContent: "center" },
});
