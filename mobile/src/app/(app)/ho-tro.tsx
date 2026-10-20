// ph-ho-tro: chat hỗ trợ với AiiLab kiểu iMessage — bong bóng, giờ, đã gửi/đã xem, trả lời nhanh. Mở từ Cài đặt, nút nổi ở các tab,
// hoặc tự mở theo kịch bản (`?kh=paywall|y_kien|onboarding`, xem lib/ho-tro.ts). Poll tin mới 5 giây/lần khi màn đang mở.
import { useCallback, useEffect, useRef, useState, type ComponentRef } from "react";
import { KeyboardAvoidingView, Platform, Pressable, ScrollView, TextInput, View } from "react-native";
import Animated, { FadeInDown } from "react-native-reanimated";
import { SafeAreaView } from "react-native-safe-area-context";
import { Stack, useFocusEffect, useLocalSearchParams } from "expo-router";
import {
  chaoCua, daTraLoiYKien, gioPhut, guiTin, moDanhGia, nhanNgay, T, taiHoiThoai, type HoiThoai, type KichHoat, type Tin,
} from "@/lib/ho-tro";
import { BaoLoi, Chu, F, Icon, M, Nut, Rob } from "@/lib/ui";

const KH: KichHoat[] = ["cai_dat", "nut_noi", "paywall", "y_kien", "onboarding"];
const CACH_PHUT = 15;

export default function HoTro() {
  const p = useLocalSearchParams<{ kh?: string }>();
  const kh = KH.includes(p.kh as KichHoat) ? (p.kh as KichHoat) : "nut_noi";
  const coKichBan = kh === "paywall" || kh === "y_kien" || kh === "onboarding";
  const [ht, setHt] = useState<HoiThoai | null>(null);
  const [tin, setTin] = useState<Tin[]>([]);
  const [loi, setLoi] = useState<string | null>(null);
  const [chu, setChu] = useState("");
  // Tin chào của kịch bản chỉ nằm trên máy cho tới khi phụ huynh trả lời (khi đó gửi kèm để máy chủ ghi cả hai).
  const [chao, setChao] = useState<Tin | null>(null);
  const [daTraLoi, setDaTraLoi] = useState(false);
  const dem = useRef(0);
  const cuon = useRef<ComponentRef<typeof ScrollView>>(null);

  const gop = useCallback((moi: Tin[]) => setTin((cu) => {
    const ids = new Set(cu.map((x) => x.id));
    return [...cu, ...moi.filter((x) => !ids.has(x.id))];
  }), []);

  useEffect(() => {
    taiHoiThoai().then((h) => {
      setHt(h);
      setTin(h.tin);
      if (coKichBan || !h.tin.length) setChao({ id: "chao", vai: "tu_dong", noiDung: chaoCua(coKichBan ? kh : undefined), kichHoat: coKichBan ? kh : null, luc: new Date().toISOString() });
    }, (e) => setLoi(e.message));
  }, [kh, coKichBan]);

  // Poll tin mới khi màn đang mở.
  const tinRef = useRef(tin);
  useEffect(() => { tinRef.current = tin; }, [tin]);
  useFocusEffect(useCallback(() => {
    const h = setInterval(() => {
      const that = tinRef.current.filter((x) => !x.dangGui && !x.loi);
      taiHoiThoai(that.at(-1)?.luc).then((r) => {
        setHt((x) => (x ? { ...x, adminXemLuc: r.adminXemLuc, trangThai: r.trangThai, id: r.id } : r));
        if (r.tin.length) gop(r.tin);
      }, () => {});
    }, 5000);
    return () => clearInterval(h);
  }, [gop]));

  const gui = async (noiDung: string, tiep?: string, maCu?: string) => {
    const chu = noiDung.trim();
    const tam = maCu ?? `tam-${++dem.current}`;
    if (!chu) return;
    setChu("");
    setTin((cu) => [...cu.filter((x) => x.id !== tam), { id: tam, vai: "ph", noiDung: chu, kichHoat: null, luc: new Date().toISOString(), dangGui: true }]);
    try {
      const r = await guiTin(chu, chao ? (chao.kichHoat as KichHoat) ?? kh : kh, chao?.noiDung, tiep);
      setChao(null);
      setTin((cu) => {
        const ids = new Set(cu.map((x) => x.id));
        return [...cu.filter((x) => x.id !== tam), ...r.tin.filter((x) => !ids.has(x.id))];
      });
      setHt((x) => (x ? { ...x, id: r.id, trangThai: "mo" } : x));
    } catch {
      setTin((cu) => cu.map((x) => (x.id === tam ? { ...x, dangGui: false, loi: true } : x)));
    }
  };

  const traLoiNhanh = (tot: boolean) => {
    setDaTraLoi(true);
    daTraLoiYKien();
    gui(tot ? T.on : T.chuaOn, tot ? T.camOn : T.tiepChuaOn);
  };

  const ds = chao ? [...tin.filter((x) => x.luc < chao.luc), chao, ...tin.filter((x) => x.luc >= chao.luc)] : tin;
  const cuoiPh = [...ds].reverse().find((x) => x.vai === "ph");
  const hoiYKien = chao?.kichHoat === "y_kien" && !daTraLoi;
  // Câu cảm ơn sau "👍" (kịch bản hỏi ý kiến) → hiện nút đánh giá ngay dưới.
  const moiDanhGia = (i: number) => ds[i].vai === "tu_dong" && ds[i].kichHoat === "y_kien" && ds[i - 1]?.vai === "ph" && ds[i - 1].noiDung.startsWith("👍");

  return (
    <SafeAreaView style={{ flex: 1, backgroundColor: M.nen }} edges={["left", "right", "bottom"]}>
      <Stack.Screen options={{ title: T.tieu }} />
      <KeyboardAvoidingView style={{ flex: 1 }} behavior={Platform.OS === "ios" ? "padding" : undefined} keyboardVerticalOffset={Platform.OS === "ios" ? 100 : 0}>
        <ScrollView ref={cuon} contentContainerStyle={{ padding: 16, gap: 4 }} onContentSizeChange={() => cuon.current?.scrollToEnd({ animated: true })}>
          <View style={{ alignItems: "center", gap: 6, paddingVertical: 12 }}>
            <Rob ten="chi" co={96} />
            <Chu kieu="b" co={18}>{T.aiilab}</Chu>
            <Chu co={13} mau={M.chu3} style={{ textAlign: "center" }}>{T.phu}</Chu>
          </View>
          <BaoLoi loi={loi} />
          {ds.map((x, i) => {
            const truoc = ds[i - 1];
            const sau = ds[i + 1];
            const moc = !truoc || new Date(x.luc).getTime() - new Date(truoc.luc).getTime() > CACH_PHUT * 60000;
            const toi = x.vai === "ph";
            const cuoiNhom = !sau || (sau.vai === "ph") !== toi || new Date(sau.luc).getTime() - new Date(x.luc).getTime() > CACH_PHUT * 60000;
            const dauNhom = moc || !truoc || (truoc.vai === "ph") !== toi;
            return (
              <View key={x.id}>
                {moc ? <Chu co={12} mau={M.chu3} style={{ textAlign: "center", marginVertical: 10 }}>{nhanNgay(x.luc)} {gioPhut(x.luc)}</Chu> : null}
                {!toi && dauNhom ? <Chu co={12} mau={M.chu3} style={{ marginLeft: 40, marginBottom: 2 }}>{x.vai === "ai" ? T.ai : T.aiilab}</Chu> : null}
                <Animated.View entering={FadeInDown.duration(220)} style={{ flexDirection: "row", justifyContent: toi ? "flex-end" : "flex-start", alignItems: "flex-end", gap: 6 }}>
                  {!toi ? <View style={{ width: 34 }}>{cuoiNhom ? <Rob ten="chi" co={34} /> : null}</View> : null}
                  <Pressable disabled={!x.loi} onPress={() => gui(x.noiDung, undefined, x.id)}
                    style={[{ maxWidth: "78%", paddingHorizontal: 14, paddingVertical: 9, borderRadius: 20 },
                      toi ? { backgroundColor: x.loi ? M.loiSoft : M.chinh, borderBottomRightRadius: cuoiNhom ? 6 : 20 }
                        : { backgroundColor: M.the, borderWidth: 1, borderColor: M.vien, borderBottomLeftRadius: cuoiNhom ? 6 : 20 }]}>
                    <Chu co={16} mau={toi ? (x.loi ? M.loi : "#fff") : M.chu} style={{ lineHeight: 22 }}>{x.noiDung}</Chu>
                  </Pressable>
                </Animated.View>
                {moiDanhGia(i) ? (
                  <View style={{ marginLeft: 40, marginTop: 8, alignSelf: "flex-start" }}>
                    <Nut chu={T.danhGia} ic="sao" bam={moDanhGia} />
                  </View>
                ) : null}
                {toi && (x.id === cuoiPh?.id || x.loi) ? (
                  <Chu co={12} mau={x.loi ? M.loi : M.chu3} style={{ textAlign: "right", marginTop: 3, marginRight: 4 }}>
                    {x.loi ? T.guiLoi : x.dangGui ? T.dangGui : ht?.adminXemLuc && ht.adminXemLuc >= x.luc ? T.daXem : T.daGui}
                  </Chu>
                ) : null}
              </View>
            );
          })}
          {ht?.trangThai === "xong" && tin.length ? <Chu co={12} mau={M.chu3} style={{ textAlign: "center", marginTop: 12 }}>{T.xong}</Chu> : null}
        </ScrollView>
        {hoiYKien ? (
          <View style={{ flexDirection: "row", justifyContent: "flex-end", gap: 8, paddingHorizontal: 16, paddingBottom: 8 }}>
            {[true, false].map((tot) => (
              <Pressable key={String(tot)} onPress={() => traLoiNhanh(tot)} accessibilityRole="button"
                style={({ pressed }) => [{ borderWidth: 1.5, borderColor: M.chinh, borderRadius: 18, paddingHorizontal: 14, paddingVertical: 8, backgroundColor: M.the }, pressed && { opacity: 0.6 }]}>
                <Chu kieu="sb" mau={M.chinh}>{tot ? T.on : T.chuaOn}</Chu>
              </Pressable>
            ))}
          </View>
        ) : null}
        <View style={{ flexDirection: "row", alignItems: "flex-end", gap: 8, paddingHorizontal: 12, paddingVertical: 8, borderTopWidth: 1, borderTopColor: M.vien, backgroundColor: M.the }}>
          <TextInput
            value={chu} onChangeText={setChu} placeholder={T.nhap} placeholderTextColor="#8a8d96" multiline maxLength={2000}
            style={{ flex: 1, minHeight: 40, maxHeight: 120, borderWidth: 1, borderColor: M.vien2, borderRadius: 20, paddingHorizontal: 14, paddingTop: 10, paddingBottom: 10, fontFamily: F.r, fontSize: 16, color: M.chu, backgroundColor: M.nen }}
          />
          <Pressable onPress={() => gui(chu)} disabled={!chu.trim()} accessibilityRole="button" accessibilityLabel={T.gui}
            style={{ width: 40, height: 40, borderRadius: 20, backgroundColor: chu.trim() ? M.chinh : M.vien2, alignItems: "center", justifyContent: "center" }}>
            <Icon ten="gui" mau="#fff" co={20} />
          </Pressable>
        </View>
      </KeyboardAvoidingView>
    </SafeAreaView>
  );
}
