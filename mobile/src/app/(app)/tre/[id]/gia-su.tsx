// Hỏi gia sư Rob: trò chuyện theo bài con đang học (gia_su.py — máy chủ gọi AI, giới hạn lượt theo gói/tháng/gia đình).
// Rob không nói đáp án bài tập; máy chủ chưa có khoá AI thì trả lời mẫu (giaLap) để vẫn thử được luồng.
import { useRef, useState, type ComponentRef } from "react";
import { KeyboardAvoidingView, Platform, Pressable, ScrollView, TextInput, View } from "react-native";
import Animated, { FadeInDown } from "react-native-reanimated";
import { SafeAreaView } from "react-native-safe-area-context";
import { router, Stack, useLocalSearchParams } from "expo-router";
import { goi, LoiApi, type LuotGiaSu, type TinGiaSu, type TraLoiGiaSu } from "@/lib/api";
import { BaoLoi, Canh, Chu, DangTai, F, Icon, M, Nut, LoiThuLai, Rob, useTai , dauThangSau, moc, TinhTrang } from "@/lib/ui";

type Dong = TinGiaSu & { tam?: boolean; loi?: boolean };
const GOI_Y = ["Con chưa hiểu bài này", "Cho con một ví dụ", "Gợi ý cho con bài tập với"];

export default function GiaSu() {
  const { id } = useLocalSearchParams<{ id: string }>();
  const { d, loi, matMang, tai } = useTai(() => goi<LuotGiaSu & { tin: TinGiaSu[] }>(`con/${id}/hoc/hoi`));
  const [them, setThem] = useState<Dong[]>([]);
  const [luot, setLuot] = useState<LuotGiaSu | null>(null);
  const [chu, setChu] = useState("");
  const [dang, setDang] = useState(false);
  const [loiGui, setLoiGui] = useState<LoiApi | null>(null);
  const cuon = useRef<ComponentRef<typeof ScrollView>>(null);

  const tt = luot ?? d;
  const ds: Dong[] = [...(d?.tin ?? []), ...them];
  const hetLuot = !!tt && tt.luotCon <= 0;

  const gui = async (noiDung: string) => {
    const c = noiDung.trim();
    if (!c || dang) return;
    setChu("");
    setLoiGui(null);
    setDang(true);
    const tam: Dong = { vai: "con", noiDung: c, luc: new Date().toISOString(), giaLap: false, tam: true };
    setThem((x) => [...x, tam]);
    try {
      const r = await goi<TraLoiGiaSu>(`con/${id}/hoc/hoi`, { noiDung: c });
      setThem((x) => [...x.filter((y) => y !== tam), ...r.tin]);
      setLuot({ luotCon: r.luotCon, luotThang: r.luotThang, premium: tt?.premium ?? false, giaLap: r.giaLap });
    } catch (e) {
      setThem((x) => x.map((y) => (y === tam ? { ...y, tam: false, loi: true } : y)));
      setLoiGui(e instanceof LoiApi ? e : new LoiApi("loi", "Chưa gửi được câu hỏi cho Rob — chạm vào bong bóng để gửi lại.", 0));
      if (e instanceof LoiApi && e.ma === "het_luot" && tt) setLuot({ ...tt, luotCon: 0 });
    } finally {
      setDang(false);
    }
  };

  return (
    <SafeAreaView style={{ flex: 1, backgroundColor: M.nen }} edges={["left", "right", "bottom"]}>
      <Stack.Screen options={{ title: "Hỏi Rob" }} />
      <KeyboardAvoidingView style={{ flex: 1 }} behavior={Platform.OS === "ios" ? "padding" : undefined} keyboardVerticalOffset={Platform.OS === "ios" ? 100 : 0}>
        <ScrollView ref={cuon} contentContainerStyle={{ padding: 16, gap: 8 }} onContentSizeChange={() => cuon.current?.scrollToEnd({ animated: true })}
          keyboardShouldPersistTaps="handled">
          <Canh canh={dang || loiGui || ds.length ? undefined : "canh-hoc"} tuThe={dang ? "cho" : loiGui ? "trong-loi" : ds.length ? "chi" : "hoc"}
            tieu={dang ? "Rob đang nghĩ…" : "Gia sư Rob"} loi="Rob giúp con hiểu bài đang học — gợi ý từng bước, không làm hộ." />
          <View style={{ alignItems: "center" }}>
            {tt && tt.luotCon > 0 ? (
              <Chu co={12} mau={M.chu3} style={{ fontVariant: ["tabular-nums"] }}>
                Còn {tt.luotCon}/{tt.luotThang} lượt tháng này · làm mới {moc(tt.lamMoi ?? dauThangSau())}{tt.giaLap ? " · bản thử (trả lời mẫu)" : ""}
              </Chu>
            ) : null}
          </View>
          {!d && !loi ? <DangTai /> : null}
          <LoiThuLai loi={loi} tai={tai} matMang={matMang} />
          {ds.map((x, i) => {
            const con = x.vai === "con";
            return (
              <Animated.View key={`${x.luc}-${i}`} entering={FadeInDown.duration(200)}
                style={{ flexDirection: "row", justifyContent: con ? "flex-end" : "flex-start", alignItems: "flex-end", gap: 8 }}>
                {!con ? <Rob ten={i === ds.length - 1 ? "chi" : "hoc"} co={44} /> : null}
                <Pressable disabled={!x.loi} onPress={() => { setThem((y) => y.filter((z) => z !== x)); void gui(x.noiDung); }}
                  accessibilityRole={x.loi ? "button" : "text"} accessibilityHint={x.loi ? "Gửi lại" : undefined}
                  style={[{ maxWidth: "80%", paddingHorizontal: 16, paddingVertical: 8, borderRadius: 24 },
                    con ? { backgroundColor: x.loi ? M.loiSoft : M.chinh, borderBottomRightRadius: 4, opacity: x.tam ? 0.7 : 1 }
                      : { backgroundColor: M.the, borderWidth: 1, borderColor: M.vien, borderBottomLeftRadius: 4 }]}>
                  <Chu co={16} mau={con && !x.loi ? M.tren : M.chu} style={{ lineHeight: 24 }}>{x.noiDung}</Chu>
                  {x.loi ? <Chu co={12} mau={M.chu2}>Chưa gửi được — chạm để gửi lại</Chu> : null}
                </Pressable>
              </Animated.View>
            );
          })}
          {/* thẳng mép chữ bong bóng của Rob: avatar 44 + gap 8 (căn quang học #7) */}
          {dang ? <Chu co={14} mau={M.chu3} style={{ marginLeft: 52 }}>Rob đang nghĩ…</Chu> : null}
          {loiGui ? <BaoLoi loi={loiGui.message} /> : null}
          {tt && tt.luotCon <= 0 ? (
            <TinhTrang lv="cho" so={`0/${tt.luotThang} lượt`} chu={tt.premium ? "Cả nhà đã dùng hết lượt hỏi Rob tháng này. Con vẫn học bài và làm bài tập bình thường."
              : "Cả nhà đã dùng hết lượt hỏi Rob tháng này. Con vẫn học bài bình thường; gói Premium có nhiều lượt hơn."} ngay={`Làm mới ${moc(tt.lamMoi ?? dauThangSau())}`}>
              {!tt.premium ? <Nut loai="vien" chu="Xem gói Premium" bam={() => router.push("/goi")} /> : null}
            </TinhTrang>
          ) : loiGui?.ma === "het_luot" && !tt?.premium ? <Nut chu="Xem gói Premium" bam={() => router.push("/goi")} />
            : loiGui?.ma === "het_han" ? <Nut loai="vien" chu="Xem gói học" bam={() => router.push("/goi")} /> : null}
          {d && !ds.length ? (
            <View style={{ gap: 8, marginTop: 8 }}>
              <Chu co={12} mau={M.chu3}>Thử hỏi:</Chu>
              {GOI_Y.map((g) => (
                <Pressable key={g} onPress={() => gui(g)} disabled={hetLuot} accessibilityRole="button" accessibilityState={{ disabled: hetLuot }}
                  style={({ pressed }) => [{ minHeight: 48, justifyContent: "center", borderWidth: 1.5, borderColor: M.chinh, borderRadius: 16, paddingHorizontal: 16, backgroundColor: M.the }, hetLuot && { opacity: 0.5 }, pressed && { opacity: 0.6 }]}>
                  <Chu kieu="sb" co={16} mau={M.chinh}>{g}</Chu>
                </Pressable>
              ))}
            </View>
          ) : null}
        </ScrollView>
        <View style={{ flexDirection: "row", alignItems: "flex-end", gap: 8, paddingHorizontal: 12, paddingVertical: 8, borderTopWidth: 1, borderTopColor: M.vien, backgroundColor: M.the }}>
          <TextInput
            value={chu} onChangeText={setChu} placeholder={hetLuot ? "Hết lượt hỏi tháng này" : "Hỏi Rob về bài đang học"} placeholderTextColor={M.chu3}
            multiline maxLength={500} editable={!hetLuot} accessibilityLabel="Câu hỏi cho Rob" selectionColor={M.chinh}
            style={{ flex: 1, minHeight: 48, maxHeight: 120, borderWidth: 1, borderColor: M.vienO, borderRadius: 24, paddingHorizontal: 16, paddingTop: 12, paddingBottom: 12, fontFamily: F.r, fontSize: 16, color: M.chu, backgroundColor: M.nen }}
          />
          <Pressable onPress={() => gui(chu)} disabled={!chu.trim() || dang || hetLuot} accessibilityRole="button" accessibilityLabel="Gửi" hitSlop={4}
            accessibilityState={{ disabled: !chu.trim() || dang || hetLuot }}
            style={({ pressed }) => [{ width: 48, height: 48, borderRadius: 24, backgroundColor: chu.trim() && !hetLuot ? M.chinh : M.vien2, alignItems: "center", justifyContent: "center" }, pressed && { transform: [{ scale: 0.95 }] }]}>
            <Icon ten="gui" mau={M.tren} co={20} />
          </Pressable>
        </View>
      </KeyboardAvoidingView>
    </SafeAreaView>
  );
}
