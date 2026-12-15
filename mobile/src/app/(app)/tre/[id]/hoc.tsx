// Học ngay trong app: con học bài đang tới ngay trên máy của gia đình — luyện nói (gõ câu), bài kiến thức (chọn/gõ/xếp/ghép),
// gói giáo trình (trò chuyện với Rob rồi bấm xong buổi). Máy chủ chấm (hoc_app.py, không gọi AI), đáp án không về máy.
// Mascot đổi tư thế theo việc đang làm: dạy = hoc/chi, đúng = xong/sao, sai = trong-loi/nghi, chờ = cho, trống = ngu.
import { useEffect, useRef, useState, type ComponentRef, type ReactNode } from "react";
import { Alert, KeyboardAvoidingView, Platform, Pressable, ScrollView, View } from "react-native";
import Animated, { FadeInDown, ZoomIn } from "react-native-reanimated";
import { router, Stack, useLocalSearchParams } from "expo-router";
import { goi, type Buoc, type BuocKienThuc, type BuocNoi, type Hoc, type KetQua } from "@/lib/api";
import { DiemKiemO, NutTo, OGo } from "@/lib/bai-tap";
import { docNgay, huyDocNgay, NutNghe, NutNoi, ngonNguCua, useGiongBat } from "@/lib/giong";
import { khiVui } from "@/lib/ho-tro";
import { BaoLoi, Canh, Chu, DangTai, Icon, M, Man, Nhan, Nut, The, useDemLen, useLam, LoiThuLai, useTai, type LinhVat, moc } from "@/lib/ui";

const cung = (a: Buoc | null, b: Buoc | null) => !!a && !!b && a.nodeId === b.nodeId && a.viTri === b.viTri;

export default function HocNgay() {
  const { id } = useLocalSearchParams<{ id: string }>();
  const { d, loi, matMang, tai, dangTai, setD } = useTai(() => goi<Hoc>(`con/${id}/hoc`));
  const [kq, setKq] = useState<KetQua | null>(null);
  const [ke, setKe] = useState<KetQua | null>(null);   // đã đúng / xong phần: chờ trẻ bấm Tiếp tục mới sang bước sau
  const [chu, setChu] = useState("");
  const { lam, loi: loiGui, matMang: mmGui, ma: maGui, dangChay, setLoi } = useLam();
  const coGiong = useGiongBat();
  // #238: trả lời xong ở bước luyện nói ⇒ cuộn để thấy cả ĐẦU thẻ câu mẫu lẫn ĐÁY phản hồi; màn thấp không đủ chỗ
  // cho cả hai thì ưu tiên phản hồi (lời Rob + «Nghe lại câu mẫu»). Không cuộn thẳng xuống đáy làm khuất câu mẫu.
  const cuon = useRef<ComponentRef<typeof ScrollView>>(null);
  const yMau = useRef(0);       // đỉnh thẻ câu mẫu trong vùng cuộn
  const yPhanHoi = useRef(0);   // đáy khối lời Rob + phản hồi
  const caoCuon = useRef(0);
  useEffect(() => {
    if (!kq || ke || d?.buoc?.loai !== "noi") return;     // đúng / bỏ qua ⇒ thẻ câu mẫu đã gỡ, không cuộn theo số đo cũ
    const h = setTimeout(() => {
      const y = Math.max(0, yMau.current - 8, yPhanHoi.current - caoCuon.current + 8);
      cuon.current?.scrollTo({ y, animated: true });
    }, 200);                     // chờ khối phản hồi dựng xong (onLayout) mới đo
    return () => clearTimeout(h);
  }, [kq]); // eslint-disable-line react-hooks/exhaustive-deps -- chỉ chạy khi có kết quả mới
  useEffect(() => huyDocNgay, []);   // rời màn ⇒ bỏ lượt Rob đọc lại câu mẫu đang chờ mạng

  const buoc = d?.buoc ?? null;
  const gui = (body: Record<string, unknown>) => lam(async () => {
    const r = await goi<KetQua>(`con/${id}/hoc/tra-loi`, { nodeId: buoc?.nodeId, ...body });
    setKq(r);
    setD((x) => (x ? { ...x, diemThuong: r.diemThuong.tong } : x));
    if (r.dung) khiVui();
    if (r.nutKe && cung(r.nutKe, buoc) && !r.xongBuoi) {
      setD((x) => (x ? { ...x, buoc: r.nutKe } : x));        // còn ở bước này (sai, hoặc còn điểm kiểm khác)
      // #238 shadowing: nói/gõ chưa đúng ⇒ Rob đọc lại câu mẫu ngay để con nghe và nói theo (máy chủ đọc câu mẫu của bước đang học)
      if (!r.dung && !body.boQua && buoc?.loai === "noi" && buoc.mauCau && coGiong && d) docNgay(d.con.id, "mau");
    } else {
      setKe(r);
    }
    if (r.dung || r.goiY === null) setChu("");
  });
  const tiep = () => {
    if (!ke) return;
    setD((x) => (x ? { ...x, buoc: ke.nutKe, xongKhoa: ke.xongKhoa, khoa: ke.khoa ?? x.khoa } : x));
    setKe(null);
    setKq(null);
    setChu("");
    setLoi(null);
  };
  // Học lại từ đầu không có API hoàn tác → hỏi rõ trước, nói rõ cái gì mất / cái gì giữ.
  const hocLaiThat = () => lam(async () => {
    await goi(`con/${id}/hoc/tra-loi`, { hocLai: true });
    setKq(null);
    setKe(null);
    await tai();
  });
  const hocLai = () => Alert.alert("Học lại khoá này từ đầu?", "Con quay về ngày 1 của khoá. Lịch sử học và điểm thưởng vẫn giữ nguyên.", [
    { text: "Huỷ", style: "cancel" }, { text: "Học lại từ đầu", onPress: () => { hocLaiThat(); } },
  ]);

  const tieu = d?.con.ten ? `${d.con.ten} học` : "Học";
  if (!d) {
    return <Man><Stack.Screen options={{ title: "" }} />{loi ? <LoiThuLai loi={loi} tai={tai} matMang={matMang} /> : <DangTai />}</Man>;
  }

  const lv: LinhVat = dangChay ? "cho"
    : d.xongKhoa ? "sao"
    : ke?.xongBuoi ? "sao"
    : kq?.dung ? "xong"
    : kq && !kq.dung ? (buoc?.loai === "noi" && buoc.daSai >= 2 ? "nghi" : "trong-loi")
    : buoc?.loai === "kien_thuc" ? "chi" : "hoc";

  // ---------------------------------------------------------------- trạng thái không có bài
  if (d.hetHan || !d.khoa || (!buoc && !d.xongKhoa)) {
    return (
      <Man tai={tai} dangTai={dangTai}>
        <Stack.Screen options={{ title: tieu }} />
        {d.hetHan ? (
          <>
            <Canh giua canh="canh-trong" tuThe="ngu" tieu={d.hetHanLuc ? `Premium hết hạn ${moc(d.hetHanLuc)}` : "Gói học đã hết hạn"} loi="Tiến độ của con vẫn được giữ nguyên — gia hạn là học tiếp được ngay.">
              <Nut chu="Xem gói học" bam={() => router.push("/goi")} />
            </Canh>
          </>
        ) : (
          <>
            <Canh giua canh="canh-trong" tuThe="ngu" tieu={`${d.con.ten} chưa có khoá`} loi="Chọn một khoá là Rob bắt đầu dạy ngay.">
              <Nut chu="Chọn khoá" bam={() => router.push(`/tre/${id}/khoa`)} />
            </Canh>
          </>
        )}
      </Man>
    );
  }

  const hoiRob = () => router.push(`/tre/${id}/gia-su`);
  const laNoi = !ke && buoc?.loai === "noi";
  const pt = buoc ? Math.min(1, (buoc.viTri + (ke ? 1 : 0)) / Math.max(1, buoc.tong)) : 1;

  // ---------------------------------------------------------------- nút đáy: một hành động chính
  let day: ReactNode = null;
  if (d.xongKhoa && !ke) {
    day = <NutTo chu="Học lại từ đầu" dangChay={dangChay} bam={hocLai} />;
  } else if (ke) {
    day = <NutTo chu={ke.xongKhoa ? "Xem kết quả" : ke.xongBuoi ? "Sang phần tiếp" : "Câu tiếp theo"} ic="phai" bam={tiep} />;
  } else if (buoc?.loai === "noi") {
    const nop = () => { if (chu.trim()) gui({ traLoi: chu.trim() }); };
    day = (
      <View style={{ gap: 8 }}>
        <OGo value={chu} doi={setChu} goi="Gõ câu con nói ở đây" gui={nop} nhan="Câu trả lời của con" />
        <View style={{ flexDirection: "row", gap: 8 }}>
          {/* nói thay vì gõ: chữ máy nghe được điền vào ô, con xem lại rồi mới bấm Trả lời (máy chủ chấm như câu gõ).
              Ngôn ngữ nghe theo khoá (máy chủ tính ngonNgu: Nhật, Đức…), máy chủ cũ chưa có thì đoán theo chữ của câu mẫu. */}
          <NutNoi ngonNgu={buoc.ngonNgu || ngonNguCua(buoc.mauCau)} xong={(t) => setChu(t.slice(0, 300))} tat={dangChay} style={{ flex: 1 }} />
          <NutTo chu="Trả lời" ic="gui" style={{ flex: 2 }} tat={!chu.trim()} dangChay={dangChay} bam={nop} />
        </View>
        {/* «Bỏ qua» là lối phụ, dòng riêng dưới hàng nút chính (chung hàng thì bóp nút «Nói» xuống dòng «Nó / i», #234).
            Thao tác không hoàn tác — nói rõ hệ quả ngay cạnh nút (câu không được điểm và sẽ gặp lại). */}
        {/* #238: dòng phụ gọn một dòng chữ nhỏ để thanh đáy không che câu mẫu */}
        {kq?.boQuaDuoc || buoc.daSai >= 2 ? (
          <View style={{ flexDirection: "row", alignItems: "center", gap: 8 }}>
            <Chu co={12} mau={M.chu2} style={{ flex: 1 }}>Bỏ qua: câu này không tính điểm, gặp lại buổi sau.</Chu>
            <Nut loai="vien" chu="Bỏ qua" tat={dangChay} bam={() => gui({ boQua: true })} />
          </View>
        ) : null}
      </View>
    );
  } else if (buoc?.loai === "goi") {
    day = <NutTo chu="Học với Rob" ic="lap_lanh" bam={hoiRob} />;
  }

  return (
    <KeyboardAvoidingView style={{ flex: 1 }} behavior={Platform.OS === "ios" ? "padding" : undefined} keyboardVerticalOffset={Platform.OS === "ios" ? 100 : 0}>
      <Stack.Screen options={{ title: tieu }} />
      <Man tai={tai} dangTai={dangTai} day={day} cuonRef={cuon} doCaoCuon={(h) => { caoCuon.current = h; }}>
        {/* đầu: khoá, tiến độ, điểm thưởng */}
        <View style={{ flexDirection: "row", alignItems: "center", gap: 8 }}>
          <View style={{ flex: 1, gap: 4 }}>
            <Chu kieu="b" co={16} style={{ lineHeight: 22 }}>{d.khoa.ten}</Chu>
            <Chu co={12} mau={M.chu3} style={{ fontVariant: ["tabular-nums"] }}>
              {buoc?.loai === "noi" ? `Buổi ${buoc.buoi.so}/${buoc.buoi.tong} · câu ${buoc.viTri + 1}/${buoc.tong}`
                : buoc ? `Phần ${buoc.viTri + 1}/${buoc.tong}` : "Đã học xong khoá"}
            </Chu>
          </View>
          <DiemThuong tong={d.diemThuong} cong={kq?.diemThuong.cong ?? 0} lan={kq} />
        </View>
        <View style={{ height: 8, borderRadius: 4, backgroundColor: M.chinhSoft, overflow: "hidden" }} accessibilityRole="progressbar"
          accessibilityValue={{ min: 0, max: 100, now: Math.round(pt * 100) }}>
          <View style={{ width: `${pt * 100}%`, height: 8, borderRadius: 4, backgroundColor: M.chinh }} />
        </View>

        {/* #238 luyện nói (shadowing): câu mẫu + «Nghe câu mẫu» lên ĐẦU, ngay dưới tiến độ — không bị thanh đáy che;
            lời Rob (bản gọn) + phản hồi xuống dưới, sát vùng Nói / Trả lời */}
        {laNoi ? <View onLayout={(e) => { yMau.current = e.nativeEvent.layout.y; }}><BaiNoi b={buoc} conId={d.con.id} /></View> : null}

        {/* mascot + lời Rob */}
        <Canh key={lv} canh={kq ? undefined : "canh-hoc"} tuThe={lv} gon={laNoi}
          tieu={kq ? (kq.dung ? "Đúng rồi!" : "Gần được rồi!") : ke ? "Giỏi lắm!" : "Rob nè!"} loi={loiRob(d, buoc, kq, ke)}>
          {/* lời dạy của bước (máy chủ đọc đúng câu này từ bài); lời khen/gợi ý sau khi trả lời không đọc */}
          {coGiong && buoc && !kq && !ke && !d.xongKhoa ? <NutNghe chu={loiRob(d, buoc, null, null)} conId={d.con.id} nguon="rob" nhan="Nghe Rob nói" /> : null}
          {/* luyện nói chưa đúng: Rob đã tự đọc lại câu mẫu; nút loa ngay cạnh phản hồi để nghe lại bao nhiêu lần cũng được */}
          {laNoi && kq && !kq.dung ? <NutNghe chu={buoc.mauCau} conId={d.con.id} nguon="mau" nhan="Nghe lại câu mẫu" /> : null}
        </Canh>

        <BaoLoi loi={loiGui} matMang={mmGui} />
        {/* Lỗi có bước tiếp rõ: bài đã sang bước khác (mở trên máy khác / ChatGPT) → mở lại bài; gói hết hạn → xem gói. */}
        {maGui === "lech_buoc" ? <Nut loai="vien" chu="Mở lại bài" bam={() => { setLoi(null); setKq(null); setKe(null); tai(); }} /> : null}
        {maGui === "het_han" ? <Nut loai="vien" chu="Xem gói học" bam={() => router.push("/goi")} /> : null}
        {kq ? <PhanHoi kq={kq} /> : null}
        {laNoi ? <View onLayout={(e) => { yPhanHoi.current = e.nativeEvent.layout.y; }} /> : null}

        {!ke && buoc?.loai === "kien_thuc" ? <BaiKienThuc b={buoc} conId={d.con.id} gui={(traLoi, ck) => gui({ checkpointId: ck, traLoi })} dangChay={dangChay} /> : null}
        {!ke && buoc?.loai === "goi" ? (
          <The style={{ paddingVertical: 16, gap: 12 }}>
            <Chu kieu="b" co={20}>{buoc.ten}</Chu>
            <Chu co={14} mau={M.chu2}>Hỏi Rob từng phần của buổi, làm bài Rob đưa ra. Xong thì bấm nút dưới đây để ghi tiến độ.</Chu>
            <Nut loai="vien" chu="Xong buổi hôm nay" ic="tick" dangChay={dangChay} bam={() => gui({ xongNgay: true })} />
          </The>
        ) : null}
        {d.xongKhoa && !ke ? (
          <Canh giua canh="canh-diem" tuThe="sao" tieu="Xong khoá!" loi={`${d.con.ten} đã học hết «${d.khoa.ten}» và có ${d.diemThuong} điểm thưởng.`}>
            <Nut loai="vien" chu="Chọn khoá khác" bam={() => router.push(`/tre/${id}/khoa`)} />
          </Canh>
        ) : null}

      </Man>
    </KeyboardAvoidingView>
  );
}

function loiRob(d: Hoc, b: Buoc | null, kq: KetQua | null, ke: KetQua | null): string {
  if (ke?.xongKhoa) return "Con học xong cả khoá rồi! Rob tự hào lắm.";
  if (ke?.xongBuoi) return ke.ket || ke.khen || "Xong phần này rồi, giỏi quá!";
  if (kq?.dung) return kq.khen || "Đúng rồi!";
  if (kq && !kq.dung) return kq.goiY || kq.moiNoiLai || "Chưa đúng — thử lại nhé, con làm được mà.";
  if (d.xongKhoa) return "Khoá này xong rồi. Muốn ôn thì học lại từ đầu, hoặc chọn khoá mới nhé.";
  if (!b) return "";
  if (b.loai === "noi") return b.loiRob || "Đọc tình huống rồi gõ câu con sẽ nói nhé.";
  if (b.loai === "kien_thuc") return b.mucTieuHoc ? `Phần này mình học: ${b.mucTieuHoc}` : "Đọc kỹ rồi làm bài bên dưới nhé.";
  return b.loiRob;
}

function DiemThuong({ tong, cong, lan }: { tong: number; cong: number; lan: KetQua | null }) {
  const so = useDemLen(tong, 400);
  return (
    <View style={{ alignItems: "flex-end" }}>
      <View style={{ flexDirection: "row", alignItems: "center", gap: 4, backgroundColor: M.canhSoft, borderRadius: 999, paddingHorizontal: 12, minHeight: 32 }}
        accessibilityLabel={`${tong} điểm thưởng`}>
        <Icon ten="sao" mau={M.canh} co={16} />
        <Chu kieu="b" co={14} mau={M.chu} style={{ fontVariant: ["tabular-nums"] }}>{so}</Chu>
      </View>
      {cong > 0 && lan ? (
        <Animated.View key={`${lan.diemThuong.tong}`} entering={ZoomIn.springify().damping(12)}>
          <Chu kieu="b" co={14} mau={M.chu} style={{ fontVariant: ["tabular-nums"] }}>+{cong}</Chu>
        </Animated.View>
      ) : null}
    </View>
  );
}

function PhanHoi({ kq }: { kq: KetQua }) {
  const ok = kq.dung;
  return (
    <Animated.View entering={FadeInDown.duration(200)}
      style={{ borderRadius: 16, borderLeftWidth: 4, borderLeftColor: ok ? M.ok : M.loi, backgroundColor: ok ? M.okSoft : M.loiSoft, padding: 12, gap: 4 }}
      accessibilityLiveRegion="polite" accessibilityRole="alert">
      <View style={{ flexDirection: "row", alignItems: "center", gap: 8 }}>
        <Icon ten={ok ? "tick" : "x"} mau={ok ? M.ok : M.loi} co={20} />
        <Chu kieu="b" co={16} mau={M.chu}>{ok ? "Đúng rồi" : kq.ganDung ? "Gần đúng rồi" : "Chưa đúng"}</Chu>
      </View>
      {kq.giaiThich ? <Chu co={14} mau={M.chu2}>{kq.giaiThich}</Chu> : null}
    </Animated.View>
  );
}

function BaiNoi({ b, conId }: { b: BuocNoi; conId: string }) {
  return (
    <The style={{ paddingVertical: 16, gap: 12 }}>
      {b.tenGiaiDoan ? <Nhan chu={b.tenGiaiDoan} loai="xam" /> : null}
      {b.tinhHuong ? <Chu co={16} style={{ lineHeight: 24 }}>{b.tinhHuong}</Chu> : null}
      {b.mauCau ? (
        <View style={{ backgroundColor: M.chinhSoft, borderRadius: 12, padding: 12, gap: 4 }}>
          <Chu co={12} mau={M.chinhDam}>Câu mẫu</Chu>
          <Chu kieu="b" co={20} mau={M.chu} style={{ lineHeight: 28 }}>{b.mauCau}</Chu>
          <NutNghe chu={b.mauCau} conId={conId} nguon="mau" nhan="Nghe câu mẫu" />
        </View>
      ) : null}
      {b.tuMoi.length ? (
        <View style={{ gap: 4 }}>
          <Chu co={12} mau={M.chu3}>Từ mới</Chu>
          {b.tuMoi.map((t) => (
            <Chu key={t.noiDung} co={14}><Chu kieu="sb" co={14}>{t.noiDung}</Chu>{t.nghia ? ` — ${t.nghia}` : ""}</Chu>
          ))}
        </View>
      ) : null}
    </The>
  );
}

function BaiKienThuc({ b, conId, gui, dangChay }: { b: BuocKienThuc; conId: string; gui: (traLoi: unknown, ck: string) => void; dangChay: boolean }) {
  const can = b.diemKiem.filter((x) => !x.daDat);
  const dat = b.diemKiem.length - can.length;
  const [moKt, setMoKt] = useState(dat === 0);
  return (
    <>
      <The style={{ paddingVertical: 16, gap: 8 }}>
        <Pressable onPress={() => setMoKt((x) => !x)} accessibilityRole="button" accessibilityState={{ expanded: moKt }}
          style={{ flexDirection: "row", alignItems: "center", gap: 8, minHeight: 44 }}>
          <Chu kieu="b" co={20} style={{ flex: 1 }}>{b.ten}</Chu>
          <Icon ten={moKt ? "tru" : "cong"} mau={M.chu3} co={20} />
        </Pressable>
        {moKt ? b.kienThuc.map((k) => <Chu key={k.id} co={16} style={{ lineHeight: 24 }}>• {k.noiDung}</Chu>) : null}
        {moKt && b.thuatNgu.length ? (
          <View style={{ gap: 4, marginTop: 4 }}>
            <Chu co={12} mau={M.chu3}>Thuật ngữ</Chu>
            {b.thuatNgu.map((t) => <Chu key={t.goc} co={14}><Chu kieu="sb" co={14}>{t.goc}</Chu> — {t.dich}</Chu>)}
          </View>
        ) : null}
      </The>
      <Chu kieu="sb" co={14} mau={M.chu3} style={{ fontVariant: ["tabular-nums"] }}>Bài tập · xong {dat}/{b.diemKiem.length}</Chu>
      {can.slice(0, 1).map((x) => (
        <The key={x.id} style={{ paddingVertical: 16, gap: 8 }}>
          <NutNghe chu={x.de} conId={conId} nguon="de" checkpointId={x.id} nhan="Nghe đề" />
          <DiemKiemO dk={x} dangChay={dangChay} gui={(t) => gui(t, x.id)} />
        </The>
      ))}
    </>
  );
}
