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
import { Canh, Chu, F, Icon, laMatMang, LoiThuLai, M, Nut, Rob, cauLoi, DangTai } from "@/lib/ui";

const KH: KichHoat[] = ["cai_dat", "nut_noi", "paywall", "y_kien", "onboarding"];
const CACH_PHUT = 15;

export default function HoTro() {
  // `nd`: câu soạn sẵn kèm ngữ cảnh (vd lỗi mua gói) — mở chat là có sẵn trong ô, bố mẹ chỉ cần bấm gửi.
  const p = useLocalSearchParams<{ kh?: string; nd?: string }>();
  const kh = KH.includes(p.kh as KichHoat) ? (p.kh as KichHoat) : "nut_noi";
  const coKichBan = kh === "paywall" || kh === "y_kien" || kh === "onboarding";
  const [ht, setHt] = useState<HoiThoai | null>(null);
  const [tin, setTin] = useState<Tin[]>([]);
  const [loi, setLoi] = useState<string | null>(null);
  const [matMang, setMatMang] = useState(false);
  const [lan, setLan] = useState(0);   // bấm Thử lại → tải lại hội thoại
  const [pollHong, setPollHong] = useState(false);   // hỏi tin mới 5 giây/lần bị hỏng → nói rõ, không im lặng
  const [chu, setChu] = useState(typeof p.nd === "string" ? p.nd.slice(0, 2000) : "");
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
      setLoi(null);
    }, (e) => {
      setMatMang(laMatMang(e));
      setLoi(laMatMang(e) ? "Mất kết nối mạng — chưa tải được tin nhắn. Có mạng lại thì bấm Thử lại; tin bạn gõ vẫn giữ trong ô." : cauLoi(e));
    });
  }, [kh, coKichBan, lan]);

  // Poll tin mới khi màn đang mở.
  const tinRef = useRef(tin);
  useEffect(() => { tinRef.current = tin; }, [tin]);
  useFocusEffect(useCallback(() => {
    const h = setInterval(() => {
      const that = tinRef.current.filter((x) => !x.dangGui && !x.loi);
      taiHoiThoai(that.at(-1)?.luc).then((r) => {
        setHt((x) => (x ? { ...x, adminXemLuc: r.adminXemLuc, trangThai: r.trangThai, id: r.id } : r));
        if (r.tin.length) gop(r.tin);
        setPollHong(false);
      }, () => setPollHong(true));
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
    void daTraLoiYKien();
    void gui(tot ? T.on : T.chuaOn, tot ? T.camOn : T.tiepChuaOn);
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
          <Canh tuThe="chi" tieu={T.aiilab} loi={T.phu} />
          {ht && pollHong ? (
            <Chu co={12} mau={M.chu2} style={{ textAlign: "center", paddingVertical: 4 }}>
              Đang mất kết nối — tin trả lời mới của AiiLab sẽ hiện khi có mạng lại.
            </Chu>
          ) : null}
          {!ht ? (loi ? <LoiThuLai loi={loi} tai={() => { setLoi(null); setLan((x) => x + 1); }} matMang={matMang} /> : <DangTai />) : null}
          {ds.map((x, i) => {
            const truoc = ds[i - 1];
            const sau = ds[i + 1];
            const moc = !truoc || new Date(x.luc).getTime() - new Date(truoc.luc).getTime() > CACH_PHUT * 60000;
            const toi = x.vai === "ph";
            const cuoiNhom = !sau || (sau.vai === "ph") !== toi || new Date(sau.luc).getTime() - new Date(x.luc).getTime() > CACH_PHUT * 60000;
            const dauNhom = moc || !truoc || (truoc.vai === "ph") !== toi;
            return (
              <View key={x.id}>
                {moc ? <Chu co={12} mau={M.chu3} style={{ textAlign: "center", marginVertical: 12 }}>{nhanNgay(x.luc)} {gioPhut(x.luc)}</Chu> : null}
                {!toi && dauNhom ? <Chu co={12} mau={M.chu3} style={{ marginLeft: 40, marginBottom: 4 }}>{T.aiilab}</Chu> : null}
                <Animated.View entering={FadeInDown.duration(220)} style={{ flexDirection: "row", justifyContent: toi ? "flex-end" : "flex-start", alignItems: "flex-end", gap: 6 }}>
                  {!toi ? <View style={{ width: 34 }}>{cuoiNhom ? <Rob ten="chi" co={34} /> : null}</View> : null}
                  <Pressable disabled={!x.loi} onPress={() => gui(x.noiDung, undefined, x.id)}
                    style={[{ maxWidth: "78%", paddingHorizontal: 16, paddingVertical: 8, borderRadius: 24 },
                      toi ? { backgroundColor: x.loi ? M.loiSoft : M.chinh, borderBottomRightRadius: cuoiNhom ? 4 : 24 }
                        : { backgroundColor: M.the, borderWidth: 1, borderColor: M.vien, borderBottomLeftRadius: cuoiNhom ? 4 : 24 }]}>
                    <Chu co={16} mau={toi ? (x.loi ? M.loi : M.tren) : M.chu} style={{ lineHeight: 22 }}>{x.noiDung}</Chu>
                  </Pressable>
                </Animated.View>
                {moiDanhGia(i) ? (
                  <View style={{ marginLeft: 40, marginTop: 8, alignSelf: "flex-start" }}>
                    <Nut chu={T.danhGia} ic="sao" bam={moDanhGia} />
                  </View>
                ) : null}
                {toi && (x.id === cuoiPh?.id || x.loi) ? (
                  <Chu co={12} mau={x.loi ? M.loi : M.chu3} style={{ textAlign: "right", marginTop: 4, marginRight: 4 }}>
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
                style={({ pressed }) => [{ borderWidth: 1.5, borderColor: M.chinh, borderRadius: 16, paddingHorizontal: 16, paddingVertical: 8, minHeight: 44, justifyContent: "center", backgroundColor: M.the }, pressed && { opacity: 0.6 }]}>
                <Chu kieu="sb" mau={M.chinh}>{tot ? T.on : T.chuaOn}</Chu>
              </Pressable>
            ))}
          </View>
        ) : null}
        <View style={{ flexDirection: "row", alignItems: "flex-end", gap: 8, paddingHorizontal: 12, paddingVertical: 8, borderTopWidth: 1, borderTopColor: M.vien, backgroundColor: M.the }}>
          <TextInput
            value={chu} onChangeText={setChu} placeholder={T.nhap} placeholderTextColor={M.chu3} multiline maxLength={2000} accessibilityLabel={T.nhap}
            style={{ flex: 1, minHeight: 48, maxHeight: 120, borderWidth: 1, borderColor: M.vienO, borderRadius: 24, paddingHorizontal: 16, paddingTop: 12, paddingBottom: 12, fontFamily: F.r, fontSize: 16, color: M.chu, backgroundColor: M.nen }}
          />
          <Pressable onPress={() => gui(chu)} disabled={!chu.trim()} accessibilityRole="button" accessibilityLabel={T.gui}
            accessibilityState={{ disabled: !chu.trim() }} hitSlop={4}
            style={({ pressed }) => [{ width: 48, height: 48, borderRadius: 24, backgroundColor: chu.trim() ? M.chinh : M.vien2, alignItems: "center", justifyContent: "center" }, pressed && { transform: [{ scale: 0.95 }] }]}>
            <Icon ten="gui" mau={M.tren} co={20} />
          </Pressable>
        </View>
      </KeyboardAvoidingView>
    </SafeAreaView>
  );
}
