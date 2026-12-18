// Nói chuyện với Rob — màn hình (#250; phần chạy ở lib/noi-chuyen.tsx, #246). Thiết kế: bàn aiirob-figma «Con học hằng ngày»
// (Vào buổi · Xin micro · Rob đang nói · Máy nhỏ 320 · Gõ câu trả lời). Mọi gói dùng được; tiến độ lưu ở máy chủ từng lượt.
//   - Hàng nút dưới đúng 3: Gợi ý · Mic lớn · Kết thúc. Mic đổi màu theo trạng thái: tím = Rob đang nói, xanh = đang nghe, xám = tạm dừng / chờ mạng.
//   - 2–4 ô mục tiêu trên cùng: xanh + tick = xong, viền tím = đang làm, trắng = chưa. Máy hẹp (< 360) hoặc nhãn dài ⇒ 2 cột.
//   - Không đồng hồ (thời gian chỉ ở màn Xong buổi, #249). Không emoji: icon bộ chung `Icon`. Chữ chỉ 12/14/16/20/24, thân bài 16.
//   - «Gõ câu trả lời» cho máy không có micro: gửi qua cùng đường chấm như khi nói (`guiChu`).
// Lỗi micro bị chặn / mất mạng / cuộc gọi ở #248; màn Xong buổi ở #249.
import { useCallback, useEffect, useRef, useState, type ComponentRef } from "react";
import { ActivityIndicator, KeyboardAvoidingView, Modal, Platform, Pressable, ScrollView, TextInput, useWindowDimensions, View } from "react-native";
import { router, Stack, useFocusEffect, useLocalSearchParams } from "expo-router";
import { getRecordingPermissionsAsync, requestRecordingPermissionsAsync } from "expo-audio";
import { NutTo } from "@/lib/bai-tap";
import { useGiongBat } from "@/lib/giong";
import { CauRob, useNoiChuyen, type DoanRob, type MucTieu, type Pha, type RobNoi } from "@/lib/noi-chuyen";
import { BaoLoi, Chu, DangTai, F, Icon, M, Man, Nhom, Nut, Rob, The, type TenIcon } from "@/lib/ui";

const NHAC: Record<Pha, string> = {
  nghi: "Bấm micro để nói tiếp với Rob",
  rob: "Chạm vào Rob để Rob dừng lại",
  nghe: "Con nói xong là Rob tự nghe, không cần bấm",
  gui: "Rob đang nghĩ…",
  xong: "Xong buổi rồi!",
};
const TRANG_THAI_ROB: Record<Pha, string> = { nghi: "Rob chờ con…", rob: "Rob đang nói…", nghe: "Rob đang nghe con…", gui: "Rob đang nghĩ…", xong: "Xong buổi rồi!" };
const NHAN_MIC: Record<Pha, string> = { nghi: "Tạm dừng", rob: "Rob đang nói", nghe: "Đang nghe", gui: "Chờ Rob", xong: "Xong" };
/** Màu mic theo trạng thái — icon trắng trên cả ba màu ≥ 3:1 (UI-FOUNDATIONS #9). */
const MAU_MIC: Record<Pha, string> = { nghi: M.chu3, rob: M.chinh, nghe: M.ok, gui: M.chu3, xong: M.chu3 };

type Tin = { id: string; ai: "rob" | "be"; chu: string; nghia?: string; doan?: DoanRob[] };

/** Nhãn ngắn của ô mục tiêu: câu ôn ⇒ «Ôn bài»; còn lại là tình huống của câu (giáo trình soạn sẵn). */
const nhanMuc = (m: MucTieu, i: number) => (m.on ? "Ôn bài" : m.tinhHuong.trim() || `Câu ${i + 1}`);

export default function NoiChuyenRob() {
  const { id } = useLocalSearchParams<{ id: string }>();
  const coGiong = useGiongBat();
  const nc = useNoiChuyen(id, coGiong);
  const { width } = useWindowDimensions();
  const nho = width < 360;
  const [vao, setVao] = useState(false);              // đã qua màn «Vào buổi»
  const [go, setGo] = useState(!coGiong);             // chế độ gõ câu trả lời (giọng tắt ⇒ chỉ có đường gõ)
  const [goiY, setGoiY] = useState(false);
  const [xinMic, setXinMic] = useState(false);        // bảng giải thích trước hộp xin quyền micro của hệ thống (lần đầu)
  const [chu, setChu] = useState("");
  const [tin, setTin] = useState<Tin[]>([]);
  const cuon = useRef<ComponentRef<typeof ScrollView> | null>(null);
  const dangGui = useRef(false);
  useFocusEffect(useCallback(() => () => { nc.dung(); }, [])); // eslint-disable-line react-hooks/exhaustive-deps -- rời màn ⇒ Rob im, micro tắt

  const { st, pha, luot, loi, beNoi } = nc;
  useEffect(() => { if (!coGiong) setGo(true); }, [coGiong]);
  useEffect(() => { nc.datGo(go); }, [go]); // eslint-disable-line react-hooks/exhaustive-deps

  // Đoạn hội thoại của lần mở màn này (máy chủ chỉ trả câu Rob mới nhất): mỗi lượt = lời bé + câu Rob kế.
  useEffect(() => {
    if (!luot) return;
    setGoiY(false);
    setChu((c) => (c.trim() === beNoi.trim() ? "" : c));
    setTin((ds) => ds.some((x) => x.id === luot.robNoi.id) ? ds : [
      ...ds, ...(beNoi.trim() ? [{ id: `be-${luot.robNoi.id}`, ai: "be" as const, chu: beNoi.trim() }] : []),
      { id: luot.robNoi.id, ai: "rob" as const, chu: luot.robNoi.chu, nghia: luot.robNoi.nghia, doan: luot.robNoi.doan },
    ]);
  }, [luot]); // eslint-disable-line react-hooks/exhaustive-deps -- beNoi đã đặt trước khi lượt về
  const rn: RobNoi | null | undefined = st?.robNoi;
  useEffect(() => {
    if (rn) setTin((ds) => ds.some((x) => x.id === rn.id) ? ds : [...ds, { id: rn.id, ai: "rob" as const, chu: rn.chu, nghia: rn.nghia, doan: rn.doan }]);
  }, [rn?.id]); // eslint-disable-line react-hooks/exhaustive-deps
  useEffect(() => { if (vao) setTimeout(() => cuon.current?.scrollToEnd({ animated: true }), 50); }, [tin.length, goiY, vao]);

  if (!st) return <Man><Stack.Screen options={{ title: "Nói chuyện với Rob" }} />{loi ? <BaoLoi loi={loi} /> : <DangTai />}</Man>;

  const xong = pha === "xong" || st.xongKhoa;
  // hết mục tiêu (dang = null) ⇒ Rob đang đọc lời kết buổi: không cho gõ / nói thêm (lượt lạc sẽ mở luôn buổi sau ở máy chủ)
  const hetBuoi = xong || !st.dang;
  const dang = st.mucTieu.find((m) => m.id === st.dang) ?? null;
  const daXong = st.mucTieu.filter((m) => m.xong).length;
  const ketThuc = () => { nc.dung(); router.back(); };

  /** Bắt đầu nói: lần đầu (chưa có quyền, còn hỏi được) ⇒ giải thích trước rồi mới để hệ thống hỏi. */
  const noi = async () => {
    if (pha === "gui") return;                              // đang chờ Rob trả lời lượt vừa gửi — bấm lúc này làm mất câu Rob kế
    setVao(true);
    if (go) { setGo(false); await nc.datGo(false); }
    const q = await getRecordingPermissionsAsync().catch(() => null);
    if (q && !q.granted && q.canAskAgain) { setXinMic(true); return; }
    nc.batDau();
  };
  /** «Tiếp tục» trên bảng giải thích: hộp quyền của hệ thống hiện NGAY (không đợi Rob đọc xong câu mở). */
  const tiepMic = async () => {
    setXinMic(false);
    const q = await requestRecordingPermissionsAsync().catch(() => null);
    if (!q?.granted) { setGo(true); await nc.datGo(true); }   // từ chối ⇒ sang đường gõ, nghe() không hỏi quyền lần hai (Android)
    nc.batDau();
  };
  const moGo = async () => {
    setVao(true);
    setGo(true);
    await nc.datGo(true);
    if (pha === "nghi" && !tin.some((x) => x.ai === "be")) nc.batDau();   // vào thẳng đường gõ: Rob vẫn đọc câu mở (đọc xong chờ gõ)
  };
  const gui = async () => {
    const c = chu.trim();
    if (!c || pha === "gui" || hetBuoi || dangGui.current) return;    // ref: hai lần chạm trong cùng một khung hình không gửi hai lượt
    dangGui.current = true;                                 // ô chỉ xoá khi lượt về (hiệu ứng `luot`): gửi hỏng thì chữ con gõ vẫn còn
    try { await nc.dung(); await nc.guiChu(c); } finally { dangGui.current = false; }
  };

  const dau = (
    <Stack.Screen options={{
      title: "Nói chuyện với Rob",
      headerRight: () => (
        <View style={{ flexDirection: "row", alignItems: "center", gap: 4, paddingHorizontal: 12, minHeight: 32, borderRadius: 16,
          borderWidth: 1, borderColor: M.vien2, backgroundColor: M.the }} accessible accessibilityLabel={`Buổi này được ${st.diemBuoi} điểm`}>
          <Icon ten="sao" mau={M.canh} co={16} />
          <Chu kieu="sb" co={14}>{st.diemBuoi}</Chu>
        </View>
      ),
    }} />
  );

  // ---------------------------------------------------------------- màn «Vào buổi»
  if (!vao && !xong) {
    const tiep = daXong > 0;
    return (
      <Man day={
        <View style={{ gap: 8 }}>
          <NutTo chu={tiep ? "Nói tiếp với Rob" : "Bắt đầu nói chuyện"} ic="mic" bam={coGiong ? noi : moGo} />
          <Chu co={12} mau={M.chu3} style={{ textAlign: "center" }}>
            {coGiong ? "Con nói xong là Rob tự nghe, không cần bấm nút" : "Giọng nói đang tắt — con gõ câu trả lời, Rob vẫn chấm như khi nói"}
          </Chu>
          {coGiong ? <LinkNho ic="chat" chu="Máy không có micro? Gõ câu trả lời" bam={moGo} /> : null}
        </View>
      }>
        {dau}
        <Chu co={14} mau={M.chu3}>Buổi {st.buoi.so}/{st.buoi.tong}</Chu>
        <The style={{ flexDirection: "row", alignItems: "center", gap: 12 }}>
          <Rob ten="chao" co={nho ? 64 : 80} />
          <View style={{ flex: 1, gap: 4 }}>
            <Chu kieu="b" co={20}>Hôm nay con nói chuyện với Rob nha!</Chu>
            <Chu co={14} mau={M.chu2}>{st.hoiRob ? "Con cứ nói tự nhiên. Bí thì nói tiếng Việt, Rob giúp liền." : "Con cứ nói tự nhiên, nói sai thì thử lại."}</Chu>
          </View>
        </The>
        <The style={{ gap: 4 }}>
          <Nhom tieu="Hôm nay con sẽ nói được" />
          {st.mucTieu.map((m, i) => (
            <View key={m.id} style={{ flexDirection: "row", gap: 12, paddingVertical: 8, borderTopWidth: i ? 1 : 0, borderTopColor: M.vien }}>
              <View style={{ width: 28, height: 28, borderRadius: 14, alignItems: "center", justifyContent: "center",
                backgroundColor: m.xong ? M.ok : M.chinhSoft }}>
                {m.xong ? <Icon ten="tick" mau={M.tren} co={16} /> : <Chu kieu="sb" co={14} mau={M.chinhDam}>{i + 1}</Chu>}
              </View>
              <View style={{ flex: 1 }}>
                <View style={{ flexDirection: "row", flexWrap: "wrap", alignItems: "center", gap: 8 }}>
                  <Chu kieu="sb">{m.on ? "Ôn lại" : m.tinhHuong || `Câu ${i + 1}`}</Chu>
                  {m.on ? <View style={{ paddingHorizontal: 8, borderRadius: 8, backgroundColor: M.canhSoft }}><Chu kieu="sb" co={12} mau={M.chu}>Ôn bài cũ</Chu></View> : null}
                </View>
                <Chu co={14} mau={M.chu2}>{m.cau}</Chu>
              </View>
            </View>
          ))}
        </The>
        {loi ? <BaoLoi loi={loi} /> : null}
        <XinMic mo={xinMic} dong={() => setXinMic(false)} tiep={tiepMic} />
      </Man>
    );
  }

  // ---------------------------------------------------------------- đang nói chuyện
  const n = st.mucTieu.length;                              // thiết kế 2–4 ô: 3 hoặc > 4 ô (buổi có câu ôn + 4 câu mới) ⇒ 2 cột
  const cot = nho || n === 3 || n > 4 || st.mucTieu.some((m, i) => nhanMuc(m, i).length > 12) ? 2 : Math.max(1, n);
  const hang: MucTieu[][] = [];
  st.mucTieu.forEach((m, i) => { if (i % cot === 0) hang.push([]); hang[hang.length - 1].push(m); });
  const mucCong = luot && luot.diemCong > 0 && luot.mucXong ? st.mucTieu.find((m) => m.id === luot.mucXong) ?? null : null;
  const coRob = nho ? 72 : 104;

  const day = hetBuoi ? (
    <NutTo chu="Về trang học" ic="phai" bam={() => router.back()} />
  ) : go ? (
    <View style={{ gap: 8 }}>
      <View style={{ flexDirection: "row", alignItems: "center", gap: 8 }}>
        <Chu co={14} mau={M.chu2} style={{ flex: 1 }}>Con gõ câu trả lời nhé. Rob vẫn chấm như khi nói.</Chu>
        {/* chế độ gõ vẫn giữ Gợi ý + Kết thúc (giọng tắt thì đây là đường duy nhất) */}
        <NutTron ic="lap_lanh" nhan="Gợi ý" nen={goiY ? M.chinh : M.chinhSoft} mauIc={goiY ? M.tren : M.chinhDam} co={44} tat={!dang} bam={() => setGoiY((v) => !v)} />
        <NutTron ic="dung" nhan="Kết thúc" nen={M.loiSoft} mauIc={M.loi} co={44} bam={ketThuc} />
      </View>
      <View style={{ flexDirection: "row", alignItems: "center", gap: 8 }}>
        <TextInput value={chu} onChangeText={setChu} placeholder="Gõ câu trả lời…" placeholderTextColor={M.chu3} onSubmitEditing={gui}
          returnKeyType="send" autoCorrect={false} autoCapitalize="sentences" maxLength={300} accessibilityLabel="Câu trả lời của con"
          selectionColor={M.chinh} cursorColor={M.chinh} editable={pha !== "gui"}
          style={{ flex: 1, minHeight: 48, borderRadius: 12, borderWidth: 2, borderColor: M.chinh, backgroundColor: M.the,
            paddingHorizontal: 12, paddingVertical: 8, fontFamily: F.r, fontSize: 16, color: M.chu }} />
        <NutTron ic="gui" nhan="Gửi câu trả lời" nen={M.chinh} mauIc={M.tren} co={48} tat={!chu.trim() || pha === "gui"} bam={gui} />
      </View>
      {coGiong ? <LinkNho ic="mic" chu="Dùng micro" bam={noi} tat={pha === "gui"} /> : null}
    </View>
  ) : (
    <View style={{ gap: 8, alignItems: "center" }}>
      <Chu co={14} mau={M.chu2} style={{ textAlign: "center" }}>{NHAC[pha]}</Chu>
      <View style={{ flexDirection: "row", alignItems: "flex-start", justifyContent: "space-evenly", alignSelf: "stretch" }}>
        <NutPhu ic="lap_lanh" chu="Gợi ý" nen={M.chinhSoft} mau={M.chinhDam} chon={goiY} bam={() => setGoiY((v) => !v)} tat={!dang} />
        <View style={{ alignItems: "center", gap: 4 }}>
          <View style={{ width: 88, height: 88, borderRadius: 44, alignItems: "center", justifyContent: "center",
            backgroundColor: pha === "nghe" ? M.okSoft : "transparent" }}>
            <NutTron ic="mic" nhan={pha === "nghe" ? "Đang nghe — bấm để tạm dừng" : pha === "rob" ? "Rob đang nói — bấm để Rob dừng và nghe con" : "Bấm để nói với Rob"}
              nen={MAU_MIC[pha]} mauIc={M.tren} co={72} dangChay={pha === "gui"}
              bam={() => { if (pha === "nghi") noi(); else if (pha === "rob") nc.chamRob(); else if (pha === "nghe") nc.dung(); }} />
          </View>
          <Chu kieu="sb" co={12} mau={M.chu2}>{NHAN_MIC[pha]}</Chu>
        </View>
        <NutPhu ic="dung" chu="Kết thúc" nen={M.loiSoft} mau={M.loi} bam={ketThuc} />
      </View>
      <LinkNho ic="chat" chu="Gõ câu trả lời" bam={moGo} />
    </View>
  );

  return (
    <KeyboardAvoidingView style={{ flex: 1 }} behavior={Platform.OS === "ios" ? "padding" : undefined} keyboardVerticalOffset={Platform.OS === "ios" ? 100 : 0}>
      <Man day={day} cuonRef={cuon}>
        {dau}
        <Chu co={14} mau={M.chu3}>Buổi {st.buoi.so}/{st.buoi.tong} · {daXong}/{st.mucTieu.length} mục tiêu</Chu>
        <View style={{ gap: 8 }} accessibilityRole="list">
          {hang.map((h, j) => (
            <View key={j} style={{ flexDirection: "row", gap: 8 }}>
              {h.map((m) => <OMuc key={m.id} m={m} nhan={nhanMuc(m, st.mucTieu.indexOf(m))} dang={m.id === st.dang} />)}
              {Array.from({ length: cot - h.length }, (_, k) => <View key={`o${k}`} style={{ flex: 1 }} />)}
            </View>
          ))}
        </View>
        {mucCong ? (
          <View style={{ flexDirection: "row", alignItems: "center", gap: 12, padding: 12, borderRadius: 16, borderWidth: 1.5, borderColor: M.ok, backgroundColor: M.okSoft }}
            accessibilityLiveRegion="polite">
            <View style={{ width: 40, height: 40, borderRadius: 20, alignItems: "center", justifyContent: "center", backgroundColor: M.ok }}>
              <Icon ten="sao" mau={M.tren} co={20} />
            </View>
            <Chu kieu="sb" style={{ flex: 1 }}>+{luot!.diemCong} điểm · Xong «{nhanMuc(mucCong, st.mucTieu.indexOf(mucCong))}»</Chu>
          </View>
        ) : null}
        <Pressable onPress={nc.chamRob} accessibilityRole="button" accessibilityLabel="Rob — chạm để Rob dừng lại"
          style={{ alignItems: "center", gap: 4, paddingVertical: 4 }}>
          <View style={{ width: coRob + 24, height: coRob + 24, borderRadius: (coRob + 24) / 2, alignItems: "center", justifyContent: "center",
            backgroundColor: pha === "nghe" ? M.okSoft : M.chinhSoft }}>
            <Rob ten={pha === "nghe" ? "cho" : luot?.ket === "dung" ? "xong" : "hoc"} co={coRob} />
          </View>
          <Chu kieu="sb" co={14} mau={pha === "nghe" ? M.chu2 : M.chinhDam}>{go && pha === "nghi" ? "Rob chờ con gõ…" : TRANG_THAI_ROB[pha]}</Chu>
        </Pressable>
        <View style={{ gap: 8 }}>
          {tin.map((x) => <BongBong key={x.id} t={x} />)}
        </View>
        {goiY && dang && !hetBuoi ? (
          <The style={{ gap: 8, borderWidth: 1.5, borderColor: M.chinhSang }}>
            <View style={{ flexDirection: "row", alignItems: "center", gap: 8 }}>
              <Icon ten="lap_lanh" mau={M.chinhDam} co={16} />
              <Chu kieu="sb" co={14} mau={M.chinhDam}>Rob gợi ý · con có thể nói</Chu>
            </View>
            <Chu kieu="b" co={20}>{dang.cau}</Chu>
            {dang.goiY ? <Chu co={14} mau={M.chu2}>{dang.goiY}</Chu> : null}
            <View style={{ flexDirection: "row", flexWrap: "wrap", gap: 8 }}>
              {coGiong && pha !== "gui" ? <NutVien ic="loa" chu="Rob nói lại" bam={() => { setGoiY(false); nc.batDau(); }} /> : null}
              <NutVien chu="Ẩn gợi ý" bam={() => setGoiY(false)} />
            </View>
          </The>
        ) : null}
        {loi ? <BaoLoi loi={loi} /> : null}
        <XinMic mo={xinMic} dong={() => setXinMic(false)} tiep={tiepMic} />
      </Man>
    </KeyboardAvoidingView>
  );
}

/** Ô mục tiêu (chữ ≥ 4.5:1 trên nền ô — M.ok trên okSoft chỉ 3.8 nên chữ dùng M.chu, tick giữ xanh): xanh + tick = xong, viền tím + chấm = đang làm, trắng = chưa. Chữ xuống dòng, không cắt (máy 320). */
function OMuc({ m, nhan, dang }: { m: MucTieu; nhan: string; dang: boolean }) {
  return (
    <View accessible accessibilityLabel={`${nhan}: ${m.xong ? "đã xong" : dang ? "đang làm" : "chưa làm"}`}
      style={{ flex: 1, minHeight: 40, flexDirection: "row", alignItems: "center", justifyContent: "center", gap: 4, paddingHorizontal: 8,
        paddingVertical: 4, borderRadius: 12, borderWidth: dang ? 2 : 1.5,
        borderColor: m.xong ? M.ok : dang ? M.chinh : M.vien2, backgroundColor: m.xong ? M.okSoft : dang ? M.chinhSoft : M.the }}>
      {m.xong ? <Icon ten="tick" mau={M.ok} co={16} /> : dang ? <View style={{ width: 6, height: 6, borderRadius: 3, backgroundColor: M.chinhDam }} /> : null}
      <Chu kieu="sb" co={14} mau={m.xong ? M.chu : dang ? M.chinhDam : M.chu2} style={{ textAlign: "center", flexShrink: 1 }}>{nhan}</Chu>
    </View>
  );
}

function BongBong({ t }: { t: Tin }) {
  const be = t.ai === "be";
  return (
    <View style={{ alignSelf: be ? "flex-end" : "flex-start", maxWidth: "88%", paddingHorizontal: 12, paddingVertical: 8, borderRadius: 16,
      backgroundColor: be ? M.chinh : M.the, borderWidth: be ? 0 : 1, borderColor: M.vien }}
      accessible accessibilityLabel={`${be ? "Con" : "Rob"}: ${t.chu}${t.nghia ? `. ${t.nghia}` : ""}`}>
      {!be && t.doan?.length ? <CauRob rn={{ id: t.id, chu: t.chu, nghia: "", doan: t.doan }} kieu="r" />   /* #247: chữ thiếu tô vàng + gạch chân */
        : <Chu kieu={be ? "sb" : "r"} mau={be ? M.tren : M.chu}>{t.chu}</Chu>}
      {t.nghia ? <Chu co={14} mau={be ? M.tren : M.chu3}>{t.nghia}</Chu> : null}
    </View>
  );
}

function NutTron({ ic, nhan, nen, mauIc, co, bam, tat, dangChay }: {
  ic: TenIcon; nhan: string; nen: string; mauIc: string; co: number; bam: () => void; tat?: boolean; dangChay?: boolean;
}) {
  return (
    <Pressable onPress={bam} disabled={tat || dangChay} accessibilityRole="button" accessibilityLabel={nhan}
      accessibilityState={{ disabled: !!(tat || dangChay), busy: !!dangChay }} hitSlop={4}
      style={({ pressed }) => ({ width: co, height: co, borderRadius: co / 2, alignItems: "center", justifyContent: "center",
        backgroundColor: nen, opacity: tat ? 0.5 : pressed ? 0.85 : 1 })}>
      {dangChay ? <ActivityIndicator color={mauIc} /> : <Icon ten={ic} mau={mauIc} co={Math.round(co * 0.42)} />}
    </Pressable>
  );
}

/** Nút tròn nhỏ hai bên mic (Gợi ý, Kết thúc): vùng chạm 56 cho trẻ em (UI-FOUNDATIONS #12), nhãn 12 bên dưới. */
function NutPhu({ ic, chu, nen, mau, bam, chon, tat }: { ic: TenIcon; chu: string; nen: string; mau: string; bam: () => void; chon?: boolean; tat?: boolean }) {
  return (
    <Pressable onPress={bam} disabled={tat} accessibilityRole="button" accessibilityLabel={chu}
      accessibilityState={{ disabled: !!tat, ...(chon === undefined ? {} : { selected: chon }) }}
      style={({ pressed }) => ({ alignItems: "center", gap: 4, minWidth: 64, paddingTop: 16, opacity: tat ? 0.5 : pressed ? 0.7 : 1 })}>
      <View style={{ width: 56, height: 56, borderRadius: 28, alignItems: "center", justifyContent: "center", backgroundColor: nen,
        borderWidth: chon ? 2 : 0, borderColor: mau }}>
        <Icon ten={ic} mau={mau} co={24} />
      </View>
      <Chu kieu="sb" co={12} mau={M.chu2}>{chu}</Chu>
    </Pressable>
  );
}

function NutVien({ ic, chu, bam }: { ic?: TenIcon; chu: string; bam: () => void }) {
  return (
    <Pressable onPress={bam} accessibilityRole="button" accessibilityLabel={chu}
      style={({ pressed }) => ({ flexDirection: "row", alignItems: "center", gap: 8, minHeight: 44, paddingHorizontal: 16, borderRadius: 22,
        backgroundColor: ic ? M.chinhSoft : M.xamSoft, opacity: pressed ? 0.7 : 1 })}>
      {ic ? <Icon ten={ic} mau={M.chinhDam} co={18} /> : null}
      <Chu kieu="sb" co={14} mau={ic ? M.chinhDam : M.chu2}>{chu}</Chu>
    </Pressable>
  );
}

function LinkNho({ ic, chu, bam, tat }: { ic: TenIcon; chu: string; bam: () => void; tat?: boolean }) {
  return (
    <Pressable onPress={bam} disabled={tat} accessibilityRole="button" accessibilityLabel={chu} accessibilityState={{ disabled: !!tat }} hitSlop={4}
      style={({ pressed }) => ({ flexDirection: "row", alignItems: "center", justifyContent: "center", gap: 4, minHeight: 44, opacity: tat ? 0.5 : pressed ? 0.6 : 1 })}>
      <Icon ten={ic} mau={M.chinhDam} co={16} />
      <Chu kieu="sb" co={14} mau={M.chinhDam} style={{ textDecorationLine: "underline" }}>{chu}</Chu>
    </Pressable>
  );
}

/** Lần đầu: giải thích vì sao cần micro trước khi hệ thống hỏi (bàn: «Xin quyền micro (lần đầu)»). Micro bị chặn hẳn ⇒ #248. */
function XinMic({ mo, dong, tiep }: { mo: boolean; dong: () => void; tiep: () => void }) {
  return (
    <Modal visible={mo} transparent animationType="slide" onRequestClose={dong}>
      <View style={{ flex: 1, justifyContent: "flex-end", backgroundColor: "rgba(11,31,59,0.45)" }}>
        <View style={{ backgroundColor: M.the, borderTopLeftRadius: 24, borderTopRightRadius: 24, padding: 24, paddingBottom: 32, gap: 16, alignItems: "center" }}>
          <View style={{ width: 56, height: 56, borderRadius: 28, alignItems: "center", justifyContent: "center", backgroundColor: M.chinhSoft }}>
            <Icon ten="mic" mau={M.chinhDam} co={28} />
          </View>
          <Chu kieu="b" co={24} style={{ textAlign: "center" }}>Cho Rob nghe con nói nha!</Chu>
          <Chu mau={M.chu2} style={{ textAlign: "center" }}>Rob cần micro để nghe con nói. Ba mẹ bấm «Cho phép» ở bảng tiếp theo giúp con.</Chu>
          <View style={{ flexDirection: "row", gap: 8, alignSelf: "stretch", padding: 12, borderRadius: 12, backgroundColor: M.xamSoft }}>
            <Icon ten="khoa" mau={M.chu2} co={16} />
            <Chu co={14} mau={M.chu2} style={{ flex: 1 }}>Rob chỉ nghe lúc đang học và không ghi âm giọng con.</Chu>
          </View>
          <View style={{ alignSelf: "stretch", gap: 8 }}>
            <NutTo chu="Tiếp tục" bam={tiep} />
            <Nut loai="nhat" chu="Để sau" bam={dong} />
          </View>
        </View>
      </View>
    </Modal>
  );
}
