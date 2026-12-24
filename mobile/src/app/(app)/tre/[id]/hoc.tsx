// Học ngay trong app: con học bài đang tới ngay trên máy của gia đình — luyện nói (gõ câu), bài kiến thức (chọn/gõ/xếp/ghép),
// gói giáo trình (trò chuyện với Rob rồi bấm xong buổi). Máy chủ chấm (hoc_app.py, không gọi AI), đáp án không về máy.
// Gia đình Premium: «Giao tiếp tự do» (S6) và khoá gói là trò chuyện AI ngay tại đây (`buoc.hoiThoai`, hoi_thoai.py).
// Mascot đổi tư thế theo việc đang làm: dạy = hoc/chi, đúng = xong/sao, sai = trong-loi/nghi, chờ = cho, trống = ngu.
// #276 một con học nhiều khoá: `?khoa=<mã>` học đúng khoá đó; không có `khoa` mà con đang học ≥ 2 khoá ⇒ Trang học «hôm nay học khoá nào?»
// (Bàn ph-trang-hoc). Khoá của màn được nhớ ở `datKhoaHoc` ⇒ các màn con (nói chuyện, xong buổi, hỏi Rob, đọc to) tự gửi đúng khoá.
import { useCallback, useEffect, useRef, useState, type ComponentRef, type ReactNode } from "react";
import { KeyboardAvoidingView, Platform, Pressable, ScrollView, useWindowDimensions, View } from "react-native";
import Animated, { FadeInDown, ZoomIn } from "react-native-reanimated";
import { router, Stack, useFocusEffect, useLocalSearchParams } from "expo-router";
import { dangHocCua, datKhoaHoc, goi, quenKhoaHoc, goiTho, LoiApi, tienDo, type Buoc, type BuocKienThuc, type BuocNoi, type Con, type Hoc, type HoiThoaiAi, type KetQua, type KhoaDangHoc, type LuotGiang, type NoiChuyenBuoi } from "@/lib/api";
import { ChuTat, MAN_RONG, NhanMoi, OThem, ThanhTienDo } from "@/lib/the-khoa";
import { docNhanHoc, nhanHoc } from "@/lib/nhan-hoc";
import { DiemKiemO, NutTo, OGo } from "@/lib/bai-tap";
import { docNgay, dungDoc, NutNghe, NutNoi, NutTuDoc, ngonNguCua, useGiongBat } from "@/lib/giong";
import { RanhTay, type CauDoc, type LuotRanhTay } from "@/lib/ranh-tay";
import { giongMau, laCauViet, laHoi, noiDuoc, traLoiTuLoi } from "@/lib/tra-loi-noi";
import { tieuPhanHoi } from "@/lib/tieu-phan-hoi";
import { TroChuyen } from "@/lib/tro-chuyen";
import { hoiXacNhan } from "@/lib/hoi";
import { khiVui } from "@/lib/ho-tro";
import { XongLuyen } from "@/lib/xong-luyen";
import { BaoLoi, Canh, Chu, DangTai, Icon, M, Man, Nhan, Nhom, Nut, The, useDemLen, useLam, LoiThuLai, useTai, type LinhVat, moc } from "@/lib/ui";

const cung = (a: Buoc | null, b: Buoc | null) => !!a && !!b && a.nodeId === b.nodeId && a.viTri === b.viTri;

export default function ManHoc() {
  const { id, khoa } = useLocalSearchParams<{ id: string; khoa?: string }>();
  return khoa ? <HocNgay id={id} khoa={khoa} /> : <TrangHoc id={id} />;
}

/** #276 Trang học (Bàn ph-trang-hoc): mỗi khoá đang học một thẻ — khoá học gần nhất viền tím + nút đặc, chữ nút theo trạng thái khoá (`nhanHoc`, #302),
 *  khoá mới thêm có nhãn «Mới thêm». Con chỉ học một khoá (hoặc máy chủ cũ) ⇒ vào học luôn như trước. */
function TrangHoc({ id }: { id: string }) {
  const { d, loi, matMang, tai, dangTai } = useTai(() => goi<{ con: Con[] }>("gia-dinh"));
  if (!d) return <Man><Stack.Screen options={{ title: "" }} />{loi ? <LoiThuLai loi={loi} tai={tai} matMang={matMang} /> : <DangTai />}</Man>;
  const c = d.con.find((x) => x.id === id);
  if (!c) return <Man><BaoLoi loi="Không thấy hồ sơ này." /></Man>;
  const dang = dangHocCua(c);
  if (dang.length < 2) return <HocNgay id={id} khoa={dang[0]?.ma} />;
  const gan = dang.some((k) => k.ma === c.chon) ? c.chon : dang[dang.length - 1].ma;
  return (
    <Man tai={tai} dangTai={dangTai}>
      <Stack.Screen options={{ title: `${c.ten} học` }} />
      <Nhom tieu={`${c.ten} đang học ${dang.length} khoá · hôm nay học khoá nào?`} />
      {dang.map((k, i) => <TheKhoaHoc key={k.ma} k={k} thu={i} gan={k.ma === gan} ten={c.ten}
        bam={() => router.push(`/tre/${id}/hoc?khoa=${encodeURIComponent(k.ma)}`)} />)}
      <OThem chu={`Thêm khóa cho ${c.ten}`} bam={() => router.push(`/tre/${id}/khoa`)} />
      <Chu co={13} mau={M.chu3} style={{ textAlign: "center" }}>Mỗi khóa giữ tiến độ riêng — học xen kẽ thoải mái.</Chu>
    </Man>
  );
}

function TheKhoaHoc({ k, thu, gan, ten, bam }: { k: KhoaDangHoc; thu: number; gan: boolean; ten: string; bam: () => void }) {
  const rong = useWindowDimensions().width >= MAN_RONG;
  const b = k.buoi;
  const dong1 = b ? `Buổi ${b.so}/${b.tong}${b.chuDe ? ` · ${b.chuDe}` : ""}` : tienDo(k);
  const [nhoTren, toDuoi] = !k.daHoc ? ["Chưa học buổi nào", `Bắt đầu ${b ? "buổi 1" : "khoá này"}`]
    : b ? [`Buổi ${b.so} · con sẽ nói được`, b.cauMau || b.chuDe || `Buổi ${b.so}`]
    : k.xong ? ["Đã học xong khoá", "Ôn lại khi muốn"] : ["Đang học", tienDo(k)];
  const nhan = (
    <View style={{ flexShrink: 0 }}>
      {k.daHoc ? (
        <View style={{ paddingHorizontal: 8, paddingVertical: 2, borderRadius: 8, backgroundColor: M.okSoft }}>
          <Chu kieu="sb" co={12} mau={M.ok} style={{ fontVariant: ["tabular-nums"] }}>{k.diem} điểm</Chu>
        </View>
      ) : <NhanMoi />}
    </View>
  );
  // #290 điện thoại: điểm / «Mới thêm» nằm ở dòng phụ, tên khoá giữ hết bề ngang (tối đa 2 dòng); màn rộng: ở góc phải như cũ
  return (
    <The thu={thu} style={{ paddingVertical: 16, gap: 12, borderColor: gan ? M.chinh : M.vien, borderWidth: gan ? 2 : 1 }}>
      <View style={{ flexDirection: "row", alignItems: "center", gap: 12 }}>
        <ChuTat k={k} dam={gan} />
        <View style={{ flex: 1, gap: 2, minWidth: 0 }}>
          <Chu kieu="b" co={16} dong={2}>{k.ten}</Chu>
          <View style={{ flexDirection: "row", alignItems: "center", gap: 8 }}>
            <Chu co={13} mau={M.chu3} dong={1} style={{ flex: 1, fontVariant: ["tabular-nums"] }}>{dong1}</Chu>
            {rong ? null : nhan}
          </View>
        </View>
        {rong ? nhan : null}
      </View>
      <ThanhTienDo k={k} nhan={`Tiến độ khoá ${k.ten}`} />
      <View style={{ height: 1, backgroundColor: M.vien }} />
      <View style={{ flexDirection: "row", alignItems: "center", gap: 12 }}>
        <View style={{ flex: 1, gap: 2, minWidth: 0 }}>
          <Chu co={13} mau={M.chu3} dong={1}>{nhoTren}</Chu>
          <Chu kieu="b" co={15} dong={2}>{toDuoi}</Chu>
        </View>
        <Nut loai={gan ? "chinh" : "vien"} chu={nhanHoc(k)} nhanDoc={docNhanHoc(ten, k)} bam={bam} />
      </View>
    </The>
  );
}

function HocNgay({ id, khoa }: { id: string; khoa?: string }) {
  // khoá của màn này cho mọi lời gọi học (kể cả màn con mở chồng lên); vào lại màn (quay về từ khoá khác) thì đặt lại
  datKhoaHoc(id, khoa);
  useFocusEffect(useCallback(() => { datKhoaHoc(id, khoa); }, [id, khoa]));
  // rời hẳn màn học (không phải mở màn con chồng lên — gia-su / xong-buoi cần khoá) ⇒ quên khoá, Hồ sơ con không gửi khoá cũ
  useEffect(() => () => { if (khoa) quenKhoaHoc(id, khoa); }, [id, khoa]);   // chỉ quên đúng khoá của màn này
  const { d, loi, matMang, tai, dangTai, setD } = useTai(() => goi<Hoc>(`con/${id}/hoc`).catch((e) => {
    // khoá vừa bị ngừng (ở màn Khóa của con / máy khác) ⇒ về Trang học, không đứng ở bài cũ mà thao tác nào cũng 409
    if (e instanceof LoiApi && e.ma === "khoa_chua_them") { datKhoaHoc(id, null); router.replace(`/tre/${id}/hoc`); }
    throw e;
  }));
  const [kq, setKq] = useState<KetQua | null>(null);
  const [ke, setKe] = useState<KetQua | null>(null);   // đã đúng / xong phần: chờ trẻ bấm Tiếp tục mới sang bước sau
  const [chu, setChu] = useState("");
  const { lam, loi: loiGui, matMang: mmGui, ma: maGui, dangChay, setLoi } = useLam();
  const coGiong = useGiongBat();
  // #249: vừa xong buổi nói chuyện mà chưa xem tổng kết ⇒ mở màn Xong buổi MỘT lần (màn đó đánh dấu đã xem)
  const daMoXong = useRef<string | null>(null);           // khoá theo mã tổng kết (khoá + mốc), không theo số buổi: đổi khoá / học lại vẫn mở
  const xbm = d?.xongBuoiMoi ?? null;
  useEffect(() => {
    if (!xbm) return;
    const ma = xbm.ma ?? `${xbm.buoi}`;
    if (daMoXong.current === ma) return;
    daMoXong.current = ma;
    router.push(`/tre/${id}/xong-buoi`);
  }, [xbm, id]);
  const [xemTom, setXemTom] = useState(false);              // #334: đang xem kết quả buổi luyện từng câu (số ở `ke.tomBuoi`)
  const [cachCu, setCachCu] = useState(false);              // #249: lối phụ «Luyện từng câu mẫu» (trang học cũ, từng câu một)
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
  // Rời màn (kể cả mở màn khác chồng lên) ⇒ Rob im; câu trả lời về sau đó cũng không tự đọc.
  const oMan = useRef(false);
  // Rảnh tay (mọi loại khoá): bật thì thanh `RanhTay` tự đọc + tự nghe theo từng lượt ⇒ các chỗ tự đọc khác im, khỏi hai giọng chồng nhau.
  const [ranhTay, setRanhTay] = useState(false);
  const [lan, setLan] = useState(0);                        // số lần đã chấm ở màn này — trả lời sai liền nhau vẫn là lượt mới
  useFocusEffect(useCallback(() => { oMan.current = true; return () => { oMan.current = false; dungDoc(); setRanhTay(false); }; }, []));
  const tuDoc = (...a: Parameters<typeof docNgay>) => { if (oMan.current && !ranhTay) void docNgay(...a); };

  const buoc = d?.buoc ?? null;
  const ht = buoc && buoc.loai !== "kien_thuc" ? buoc.hoiThoai ?? null : null;
  const [luyenMau, setLuyenMau] = useState(false);          // con chọn luyện câu mẫu thay cho trò chuyện AI ở bước này
  const [dangNoi, setDangNoi] = useState<string | null>(null);   // câu đang chờ Rob đáp
  const luotGui = useRef<{ chu: string; khoa: string } | null>(null);   // gửi lại cùng câu sau lỗi mạng ⇒ cùng mã, máy chủ không tính lượt hai lần

  // Rob tự nói lời mở đầu mỗi chặng (buổi nói: đổi giai đoạn; kiến thức / gói: sang phần mới). Vào lại giữa cuộc trò chuyện ⇒ đọc câu Rob gần nhất.
  const chang = !buoc || d?.hetHan ? "" : buoc.loai === "noi" ? `${buoc.buoi.so}|${buoc.giaiDoan}` : buoc.nodeId;
  useEffect(() => {
    if (!chang || !coGiong || !d) return;
    const cuoi = ht?.tin.filter((t) => t.vai === "rob").pop();
    if (cuoi) tuDoc(d.con.id, "hoi_thoai", { tinId: cuoi.id });
    else tuDoc(d.con.id, "rob");
  }, [chang, coGiong]); // eslint-disable-line react-hooks/exhaustive-deps -- chỉ đọc khi sang chặng mới

  const datHt = (f: (x: HoiThoaiAi) => HoiThoaiAi) => setD((x) => (x?.buoc && x.buoc.loai !== "kien_thuc" && x.buoc.hoiThoai
    ? { ...x, buoc: { ...x.buoc, hoiThoai: f(x.buoc.hoiThoai) } } : x));
  const noiVoiRob = (cau: string, batDau = false) => {
    const c = cau.trim();
    if (!buoc || !d || dangChay || (!c && !batDau)) return;
    if (luotGui.current?.chu !== c) luotGui.current = { chu: c, khoa: `${Date.now().toString(36)}-${Math.random().toString(36).slice(2, 12)}` };
    const khoa = luotGui.current.khoa;
    setChu(c);                       // giữ câu trong ô tới khi Rob đáp xong: lỗi thì con bấm gửi lại, không phải nói lại
    setDangNoi(c);
    lam(async () => {
      try {
        const r = await goiTho<{ tinMoi: string | null; hoiThoai: HoiThoaiAi }>(`con/${id}/hoc/hoi-thoai`,
          JSON.stringify({ nodeId: buoc.nodeId, khoa, ...(batDau ? { batDau: true } : { noiDung: c }) }), "application/json", 60000);
        luotGui.current = null;
        datHt(() => r.hoiThoai);
        setChu("");
        if (coGiong && r.tinMoi) tuDoc(d.con.id, "hoi_thoai", { tinId: r.tinMoi });
      } catch (e) {
        if (e instanceof LoiApi && e.ma === "ai_loi" && buoc.loai === "noi") datHt((x) => ({ ...x, boQuaDuoc: !x.xongDuoc }));
        throw e;
      } finally {
        setDangNoi(null);
      }
    });
  };
  const soTin = ht?.tin.length ?? 0;
  useEffect(() => {
    if (soTin < 2 && dangNoi === null) return;
    const h = setTimeout(() => cuon.current?.scrollToEnd({ animated: true }), 250);
    return () => clearTimeout(h);
  }, [soTin, dangNoi]);

  // #318 Rob giảng bài khi học rảnh tay: con hỏi / bí / trả lời sai ⇒ câu giảng này thay cho câu đọc của lượt. `buoc` = đúng câu đang học.
  const [giang, setGiang] = useState<{ id: string; noiDung: string; cho: "bai" | "rob"; cau: string; sai: boolean } | null>(null);
  const tatGiang = useRef(false);                           // máy chủ cũ chưa có / đang tắt / hết lượt hôm nay ⇒ học như cũ, không hỏi lại mỗi câu
  const [docLai, setDocLai] = useState(false);              // lượt này Rob đọc lại câu vì chưa giảng được: tính như một lần hỏng, liền mấy lần thì nghỉ
  const cham = async (body: Record<string, unknown>) => {
    setGiang(null);
    setDocLai(false);
    const r = await goi<KetQua>(`con/${id}/hoc/tra-loi`, { nodeId: buoc?.nodeId, ...body });
    setKq(r);
    setLan((x) => x + 1);
    setD((x) => (x ? { ...x, diemThuong: r.diemThuong.tong, diemKhoa: r.diemThuong.khoa ?? x.diemKhoa } : x));
    if (r.dung) void khiVui();
    if (r.dung && coGiong && d) tuDoc(d.con.id, "phan_hoi");     // Rob đọc lời khen (máy chủ nhớ câu vừa trả)
    if (r.nutKe && cung(r.nutKe, buoc) && !r.xongBuoi) {
      setD((x) => (x ? { ...x, buoc: r.nutKe } : x));        // còn ở bước này (sai, hoặc còn điểm kiểm khác)
      // #238 shadowing: nói/gõ chưa đúng ⇒ Rob đọc lại câu mẫu ngay để con nghe và nói theo (máy chủ đọc câu mẫu của bước đang học)
      if (!r.dung && !body.boQua && buoc?.loai === "noi" && buoc.mauCau && coGiong && d) tuDoc(d.con.id, "mau");
    } else {
      setKe(r);
    }
    if (r.dung || r.goiY === null) setChu("");
    return r;
  };
  const gui = (body: Record<string, unknown>) => lam(async () => { await cham(body); });
  /** Hỏi giáo viên: "cham" = con đã nói đúng, null = không giảng được ⇒ người gọi đi theo cách cũ. */
  const hoiGiang = async (cau: string, loi: string, them: { checkpointId?: string; traLoi?: string; sauSai?: boolean }): Promise<"cham" | "giang" | null> => {
    if (tatGiang.current) return null;
    try {
      const r = await goiTho<LuotGiang>(`con/${id}/hoc/giao-vien`, JSON.stringify({ nodeId: buoc?.nodeId, noiDung: loi, ...them,
        khoa: `${Date.now().toString(36)}-${Math.random().toString(36).slice(2, 12)}` }), "application/json", 30000);
      if (r.ket === "cham") return "cham";
      setDocLai(false);
      if (!them.sauSai) setKq(null);                        // con đang hỏi ⇒ bỏ thẻ «Chưa đúng» của câu trước
      setGiang({ id: r.tin.id, noiDung: r.tin.noiDung, cho: r.cho, cau, sai: !!them.sauSai || r.loai === "lac_de" });
      return "giang";
    } catch (e) {
      if (!(e instanceof LoiApi) || ["mat_mang", "lech_buoc", "het_han"].includes(e.ma)) throw e;
      if ([404, 429, 503].includes(e.status) && !["dang_ban", "kho_loi"].includes(e.ma)) tatGiang.current = true;
      return null;
    }
  };
  /** Một câu con nói khi rảnh tay. `traLoi` = đáp án hiểu được từ lời nói; `hoi` = con đang hỏi / đáp lại câu hỏi nhỏ của Rob. */
  const guiRt = (cau: string, loi: string, hoi: boolean, traLoi: string | null, checkpointId?: string) => lam(async () => {
    const ck = checkpointId ? { checkpointId } : {};
    const kem = { ...ck, ...(traLoi !== null ? { traLoi } : {}) };
    const ket = hoi ? await hoiGiang(cau, loi, kem) : "cham";
    if (ket === "giang") return;
    // chưa hiểu con chọn gì, hoặc con chỉ hỏi / đáp lại Rob mà Rob chưa giảng được ⇒ đọc lại câu, không chấm lời hỏi thành câu sai
    if (traLoi === null || ket === null) { setGiang(null); setDocLai(true); setLan((x) => x + 1); return; }
    const r = await cham({ ...ck, traLoi });
    // đã chấm xong: lỗi lúc hỏi thêm lời giảng không được làm mất kết quả ⇒ Rob nhắc câu mẫu / đề như cũ
    if (!r.dung) await hoiGiang(cau, loi, { ...kem, sauSai: true }).catch(() => null);
  });
  const tiep = () => {
    if (!ke) return;
    dungDoc();
    setLuyenMau(false);
    setD((x) => (x ? { ...x, buoc: ke.nutKe, xongKhoa: ke.xongKhoa, khoa: ke.khoa ?? x.khoa } : x));
    setKe(null);
    setKq(null);
    setGiang(null);
    setDocLai(false);
    setChu("");
    setLoi(null);
  };
  // #334: rời màn kết quả buổi. Về trang học = thẻ buổi kế (khoá có phần nói chuyện với Rob), không có / mất mạng thì lùi về màn trước.
  const hocTiep = () => { setXemTom(false); setCachCu(true); tiep(); };
  const veTrangHoc = () => lam(async () => {
    dungDoc();
    const moi = d?.noiChuyen ? await goi<Hoc>(`con/${id}/hoc`).catch(() => null) : null;
    if (!moi?.noiChuyenBuoi) { if (router.canGoBack()) router.back(); else router.replace(`/tre/${id}`); return; }
    tiep();
    setD(moi);
    setCachCu(false);
    setXemTom(false);
  });
  // Học lại từ đầu không có API hoàn tác → hỏi rõ trước, nói rõ cái gì mất / cái gì giữ.
  const hocLaiThat = () => lam(async () => {
    await goi(`con/${id}/hoc/tra-loi`, { hocLai: true });
    setKq(null);
    setKe(null);
    await tai();
  });
  const hocLai = () => hoiXacNhan({ tieu: "Học lại khoá này từ đầu?", loi: "Con quay về buổi 1 của khoá. Lịch sử học và điểm thưởng vẫn giữ nguyên.",
    dongY: "Học lại từ đầu", lam: () => { hocLaiThat(); } });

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

  // ---------------------------------------------------------------- #249 trang học theo buổi (nói chuyện với Rob)
  if (d.noiChuyen && d.noiChuyenBuoi && buoc?.loai === "noi" && !cachCu && !kq && !ke && !d.xongKhoa) {
    return <TrangBuoi id={id} ten={d.khoa.ten} diem={d.diemKhoa ?? d.diemThuong} nb={d.noiChuyenBuoi} tai={tai} dangTai={dangTai} tieu={tieu}
      cachCu={() => { dungDoc(); setCachCu(true); }} />;
  }

  if (xemTom && ke?.tomBuoi) {
    return <XongLuyen t={ke.tomBuoi} ten={d.con.ten} diemTong={d.diemThuong} ve={veTrangHoc} dangVe={dangChay} hocTiep={hocTiep} />;
  }

  const hoiRob = () => router.push(`/tre/${id}/gia-su`);
  const diem = d.diemKhoa ?? d.diemThuong;            // #291: màn học một khoá hiện điểm của khoá đó; máy chủ cũ chỉ có tổng
  const laAi = !ke && !!ht && !luyenMau && !d.xongKhoa;
  const laNoi = !ke && buoc?.loai === "noi" && !laAi;
  const pt = buoc ? Math.min(1, (buoc.viTri + (ke ? 1 : 0)) / Math.max(1, buoc.tong)) : 1;

  // ---------------------------------------------------------------- rảnh tay: lượt này Rob đọc gì, xong thì làm gì
  const ckDang = buoc?.loai === "kien_thuc" ? buoc.diemKiem.find((x) => !x.daDat) ?? null : null;
  const cauDang = buoc ? `${buoc.nodeId}|${buoc.viTri}|${ckDang?.id ?? ""}` : "";
  const giangDang = giang?.cau === cauDang ? giang : null;
  const luotRt = ((): LuotRanhTay | null => {
    if (!coGiong || !buoc || (d.xongKhoa && !ke)) return null;
    const ngonNgu = buoc.loai === "kien_thuc" ? buoc.lang || "vi" : buoc.ngonNgu || (buoc.loai === "noi" ? ngonNguCua(buoc.mauCau) : "vi");
    // đúng rồi ⇒ Rob khen rồi tự sang câu kế; hết phần / hết khoá thì dừng để con xem kết quả
    if (ke) return { khoa: `ke|${lan}`, doc: [{ nguon: "phan_hoi" }], sau: ke.xongBuoi || ke.xongKhoa ? "nghi" : "tiep", ngonNgu };
    if (laAi && ht) {
      if (ht.canBatDau) return { khoa: `mo|${buoc.nodeId}`, doc: [], sau: "tiep", ngonNgu };
      const rob = ht.tin.filter((t) => t.vai === "rob").pop();
      return { khoa: `ai|${buoc.nodeId}|${rob?.id}|${ht.tin.length}`, doc: rob ? [{ nguon: "hoi_thoai", tinId: rob.id }] : [], sau: ht.conLuot > 0 ? "nghe" : "nghi", ngonNgu };
    }
    const sai = docLai || (!!kq && !kq.dung);
    if (giangDang) return { khoa: `gv|${giangDang.id}`, doc: [{ nguon: "giao_vien", tinId: giangDang.id }], sau: ckDang && !noiDuoc(ckDang) ? "cham" : "nghe", ngonNgu, sai: giangDang.sai };
    if (buoc.loai === "noi") {
      const mau: CauDoc[] = buoc.mauCau ? [{ nguon: "mau" }] : [];
      // lời Rob thường đã có sẵn câu mẫu ⇒ không đọc hai lần
      const doc: CauDoc[] = sai && mau.length ? mau : [{ nguon: "rob" }, ...(buoc.loiRob.includes(buoc.mauCau) ? [] : mau)];
      return { khoa: `noi|${buoc.nodeId}|${buoc.viTri}|${lan}|${luyenMau}`, doc, sau: "nghe", ngonNgu, sai };
    }
    if (buoc.loai === "kien_thuc" && ckDang) {
      const de: CauDoc = { nguon: "de", checkpointId: ckDang.id };
      const doc: CauDoc[] = sai ? [de] : [{ nguon: kq ? "phan_hoi" : "rob" }, de];
      return { khoa: `kt|${buoc.nodeId}|${ckDang.id}|${lan}`, doc, sau: noiDuoc(ckDang) ? "nghe" : "cham", ngonNgu, sai };
    }
    return null;                                            // khoá gói chưa mở trò chuyện AI: học ở màn Hỏi Rob
  })();
  const dangRt = ranhTay && !!luotRt;
  const ngheRt = (c: string, viet?: string): boolean | "nghe_vi" => {
    if (dangChay || ke || !buoc) return false;
    if (laAi) { noiVoiRob(c.slice(0, 300)); return true; }
    const loi = c.slice(0, 300), dapRob = giangDang?.cho === "rob";
    if (buoc.loai === "noi") {
      const mau = buoc.mauCau;
      if (viet && (laHoi(viet, mau) || laCauViet(viet))) { guiRt(cauDang, viet.slice(0, 300), true, loi); return true; }
      if (laHoi(loi, mau) || (dapRob && giongMau(loi, mau) < 0.5)) { guiRt(cauDang, loi, true, loi); return true; }
      // khoá tiếng Anh: máy nghe câu tiếng Việt ra chữ Anh vô nghĩa ⇒ khác hẳn câu mẫu thì nghe lại bằng tiếng Việt trước khi chấm sai
      if (viet === undefined && !tatGiang.current && (buoc.ngonNgu || ngonNguCua(mau)) === "en" && giongMau(loi, mau) < 0.34) return "nghe_vi";
      guiRt(cauDang, loi, false, loi);
      return true;
    }
    if (!ckDang) return false;
    const tl = traLoiTuLoi(c, ckDang);
    if (tl === null && tatGiang.current) return false;
    guiRt(cauDang, loi, tl === null || dapRob || laHoi(loi), tl, ckDang.id);
    return true;
  };
  const batRt = () => { dungDoc(); setRanhTay(true); };

  // ---------------------------------------------------------------- nút đáy: một hành động chính
  let day: ReactNode = null;
  if (d.xongKhoa && !ke) {
    day = <NutTo chu="Học lại từ đầu" dangChay={dangChay} bam={hocLai} />;
  } else if (ke) {
    day = ke.tomBuoi && !ke.xongKhoa
      ? <NutTo chu="Xem kết quả buổi" ic="phai" bam={() => { dungDoc(); setRanhTay(false); setXemTom(true); }} />
      : <NutTo chu={ke.xongKhoa ? "Xem kết quả" : ke.xongBuoi ? "Sang phần tiếp" : "Câu tiếp theo"} ic="phai" bam={tiep} />;
  } else if (laAi && ht && buoc && buoc.loai !== "kien_thuc") {
    const goTay = !dangRt;                                  // rảnh tay ⇒ ẩn ô gõ + nút Nói (một micro một lúc), giữ nút sang phần
    const gg = () => noiVoiRob(chu);
    const ngonNgu = buoc.ngonNgu || (buoc.loai === "noi" ? ngonNguCua(buoc.mauCau) : "vi");
    const xong = buoc.loai === "noi" ? () => gui({ xongHoiThoai: true }) : () => gui({ xongNgay: true });
    const nutXong = <NutTo chu={buoc.loai === "noi" ? "Sang phần ôn lại" : "Xong buổi hôm nay"} ic="phai" loai={ht.conLuot > 0 ? "vien" : "chinh"} tat={dangChay} bam={xong} />;
    // gói: Rob lỗi / hết lượt ⇒ về cách học cũ (gia sư + «Xong buổi hôm nay»), không để kẹt buổi
    const veCachCu = buoc.loai === "goi" && (ht.conLuot === 0 || (!!maGui && ["ai_loi", "qua_han", "het_luot", "dang_ban"].includes(maGui)))
      ? <Nut loai="vien" chu="Hỏi Rob" tat={dangChay} bam={() => { setLuyenMau(true); setLoi(null); hoiRob(); }} /> : null;
    day = ht.canBatDau && dangRt ? null : ht.canBatDau ? <View style={{ gap: 8 }}><NutTo chu="Bắt đầu với Rob" ic="lap_lanh" dangChay={dangChay} bam={() => noiVoiRob("", true)} />{veCachCu}</View> : (
      <View style={{ gap: 8 }}>
        {goTay && ht.conLuot > 0 ? (
          <>
            <OGo value={chu} doi={setChu} goi="Nói hoặc gõ câu của con" gui={gg} nhan="Câu con nói với Rob" />
            <View style={{ flexDirection: "row", gap: 8 }}>
              {/* trò chuyện hai chiều: máy nghe xong là gửi luôn cho Rob, không cần bấm thêm */}
              <NutNoi ngonNgu={ngonNgu} xong={(t) => noiVoiRob(t.slice(0, 300))} tat={dangChay} style={{ flex: 1 }} />
              <NutTo chu="Gửi" ic="gui" style={{ flex: 1 }} tat={!chu.trim()} dangChay={dangChay} bam={gg} />
            </View>
          </>
        ) : null}
        {ht.xongDuoc ? nutXong : (
          <View style={{ flexDirection: "row", flexWrap: "wrap", alignItems: "center", gap: 8 }}>
            <Chu co={12} mau={M.chu2} style={{ flex: 1, minWidth: 120, fontVariant: ["tabular-nums"] }}>
              {ht.boQuaDuoc ? "Bỏ qua: phần này không tính điểm." : `Nói tốt ${ht.dat}/${ht.canDat} câu là sang phần sau.`}
            </Chu>
            {ht.boQuaDuoc ? <Nut loai="vien" chu="Bỏ qua" tat={dangChay} bam={() => gui({ boQua: true })} /> : null}
            {buoc.loai === "noi" ? <Nut loai="vien" chu="Luyện câu mẫu" tat={dangChay} bam={() => { setLuyenMau(true); setLoi(null); }} /> : null}
            {veCachCu}
          </View>
        )}
      </View>
    );
  } else if (buoc?.loai === "noi") {
    const nop = () => { if (chu.trim()) gui({ traLoi: chu.trim() }); };
    day = (
      <View style={{ gap: 8 }}>
        {dangRt ? null : <OGo value={chu} doi={setChu} goi="Gõ câu con nói ở đây" gui={nop} nhan="Câu trả lời của con" />}
        {dangRt ? null : <View style={{ flexDirection: "row", gap: 8 }}>
          {/* nói thay vì gõ: chữ máy nghe được điền vào ô, con xem lại rồi mới bấm Trả lời (máy chủ chấm như câu gõ).
              Ngôn ngữ nghe theo khoá (máy chủ tính ngonNgu: Nhật, Đức…), máy chủ cũ chưa có thì đoán theo chữ của câu mẫu. */}
          <NutNoi ngonNgu={buoc.ngonNgu || ngonNguCua(buoc.mauCau)} xong={(t) => setChu(t.slice(0, 300))} tat={dangChay} style={{ flex: 1 }} />
          <NutTo chu="Trả lời" ic="gui" style={{ flex: 2 }} tat={!chu.trim()} dangChay={dangChay} bam={nop} />
        </View>}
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
  if (dangRt && luotRt) {
    day = <View style={{ gap: 12 }}><RanhTay conId={d.con.id} luot={luotRt} dangChay={dangChay} nghe={ngheRt} tat={() => setRanhTay(false)}
      tiep={() => { if (ke) tiep(); else if (ht?.canBatDau) noiVoiRob("", true); }} />{day}</View>;
  } else if (luotRt && !ke) {
    day = <View style={{ gap: 8 }}><NutTo loai="vien" ic="mic" chu="Học rảnh tay với Rob" tat={dangChay} bam={batRt} />{day}</View>;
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
          <NutTuDoc />
          <DiemThuong tong={diem} cong={kq?.diemThuong.cong ?? 0} lan={kq} />
        </View>
        <View style={{ height: 8, borderRadius: 4, backgroundColor: M.chinhSoft, overflow: "hidden" }} accessibilityRole="progressbar"
          accessibilityValue={{ min: 0, max: 100, now: Math.round(pt * 100) }}>
          <View style={{ width: `${pt * 100}%`, height: 8, borderRadius: 4, backgroundColor: M.chinh }} />
        </View>
        {/* #246: nói chuyện rảnh tay với Rob theo mục tiêu của buổi (mọi gói); giọng tắt vẫn vào được để gõ câu trả lời (#250). */}
        {buoc?.loai === "noi" && d.noiChuyen ? <Nut loai="vien" chu="Nói chuyện với Rob" bam={() => { setCachCu(false); router.push(`/tre/${id}/noi-chuyen`); }} /> : null}

        {/* #238 luyện nói (shadowing): câu mẫu + «Nghe câu mẫu» lên ĐẦU, ngay dưới tiến độ — không bị thanh đáy che;
            lời Rob (bản gọn) + phản hồi xuống dưới, sát vùng Nói / Trả lời */}
        {laNoi ? <View onLayout={(e) => { yMau.current = e.nativeEvent.layout.y; }}><BaiNoi b={buoc} conId={d.con.id} /></View> : null}

        {laAi && ht && buoc ? (
          <>
            {buoc.loai === "noi" ? <Nhan chu={buoc.tenGiaiDoan} loai="xam" /> : <Chu kieu="b" co={20}>{buoc.ten}</Chu>}
            <TroChuyen ht={ht} conId={d.con.id} dangGui={dangNoi} />
          </>
        ) : null}

        {/* mascot + lời Rob */}
        {laAi ? null : <Canh key={lv} canh={kq ? undefined : "canh-hoc"} tuThe={lv} gon={laNoi}
          tieu={giangDang && !ke ? "Rob giảng nè!" : kq ? tieuPhanHoi(kq, !!ke) : ke ? "Giỏi lắm!" : "Rob nè!"} loi={giangDang && !ke ? giangDang.noiDung : loiRob(d, buoc, kq, ke)}>
          {/* lời dạy của bước (máy chủ đọc đúng câu này từ bài); lời khen/gợi ý sau khi trả lời không đọc */}
          {coGiong && buoc && !kq && !ke && !d.xongKhoa ? (
            giangDang ? <NutNghe chu={giangDang.noiDung} conId={d.con.id} nguon="giao_vien" tinId={giangDang.id} nhan="Nghe Rob nói" />
              : <NutNghe chu={loiRob(d, buoc, null, null)} conId={d.con.id} nguon="rob" nhan="Nghe Rob nói" />) : null}
          {/* luyện nói chưa đúng: Rob đã tự đọc lại câu mẫu; nút loa ngay cạnh phản hồi để nghe lại bao nhiêu lần cũng được */}
          {laNoi && kq && !kq.dung ? <NutNghe chu={buoc.mauCau} conId={d.con.id} nguon="mau" nhan="Nghe lại câu mẫu" /> : null}
        </Canh>}
        {ht && luyenMau && !ke && !d.xongKhoa ? <Nut loai="vien" chu="Trò chuyện với Rob" ic="chat" bam={() => { setLuyenMau(false); setKq(null); setLoi(null); }} /> : null}

        <BaoLoi loi={loiGui} matMang={mmGui} />
        {/* Lỗi có bước tiếp rõ: bài đã sang bước khác (mở trên máy khác / ChatGPT) → mở lại bài; gói hết hạn → xem gói.
            Premium hết / trò chuyện vừa tắt giữa chừng → mở lại bài để học theo cách cũ. */}
        {maGui && ["lech_buoc", "can_premium", "hoi_thoai_tat"].includes(maGui) ? <Nut loai="vien" chu="Mở lại bài" bam={() => { setLoi(null); setKq(null); setKe(null); tai(); }} /> : null}
        {maGui === "het_han" ? <Nut loai="vien" chu="Xem gói học" bam={() => router.push("/goi")} /> : null}
        {kq ? <PhanHoi kq={kq} /> : null}
        {laNoi ? <View onLayout={(e) => { yPhanHoi.current = e.nativeEvent.layout.y; }} /> : null}

        {!ke && buoc?.loai === "kien_thuc" ? <BaiKienThuc b={buoc} conId={d.con.id} gui={(traLoi, ck) => gui({ checkpointId: ck, traLoi })} dangChay={dangChay} /> : null}
        {!ke && !laAi && buoc?.loai === "goi" ? (
          <The style={{ paddingVertical: 16, gap: 12 }}>
            <Chu kieu="b" co={20}>{buoc.ten}</Chu>
            <Chu co={14} mau={M.chu2}>Hỏi Rob từng phần của buổi, làm bài Rob đưa ra. Xong thì bấm nút dưới đây để ghi tiến độ.</Chu>
            <Nut loai="vien" chu="Xong buổi hôm nay" ic="tick" dangChay={dangChay} bam={() => gui({ xongNgay: true })} />
          </The>
        ) : null}
        {d.xongKhoa && !ke ? (
          <Canh giua canh="canh-diem" tuThe="sao" tieu="Xong khoá!" loi={`${d.con.ten} đã học hết «${d.khoa.ten}» và có ${diem} điểm${d.diemKhoa != null ? " ở khoá này" : " thưởng"}.${diem < d.diemThuong ? ` Tổng các khoá: ${d.diemThuong} điểm.` : ""}`}>
            <Nut loai="vien" chu="Chọn khoá khác" bam={() => router.push(`/tre/${id}/khoa`)} />
          </Canh>
        ) : null}

      </Man>
    </KeyboardAvoidingView>
  );
}

/** #249 Trang học: thẻ khoá (Buổi x/y · chủ đề, điểm), mục tiêu hôm nay (mục ôn có nhãn «Ôn buổi n», mục xong có tick), nút lớn
 *  «Nói chuyện với Rob», tên buổi sau. Không đồng hồ (thời gian chỉ ở màn Xong buổi). Đường gõ câu trả lời nằm trong màn nói chuyện. */
function TrangBuoi({ id, ten, diem, nb, tai, dangTai, tieu, cachCu }: {
  id: string; ten: string; diem: number; nb: NoiChuyenBuoi; tai: () => void; dangTai: boolean; tieu: string; cachCu: () => void;
}) {
  const daXong = nb.mucTieu.filter((m) => m.xong).length;
  const sau = nb.buoiSau;
  return (
    <Man tai={tai} dangTai={dangTai} day={
      <View style={{ gap: 8 }}>
        <NutTo chu={daXong > 0 ? "Nói tiếp với Rob" : "Nói chuyện với Rob"} ic="mic" bam={() => router.push(`/tre/${id}/noi-chuyen`)} />
        {sau ? <Chu co={14} mau={M.chu3} style={{ textAlign: "center" }}>Buổi sau: {sau.chuDe || `Buổi ${sau.so}`}</Chu> : null}
      </View>
    }>
      <Stack.Screen options={{ title: tieu }} />
      <The style={{ gap: 4 }}>
        <View style={{ flexDirection: "row", alignItems: "center", gap: 8 }}>
          <View style={{ flex: 1 }}><Nhom tieu="Khoá đang học" /></View>
          <View style={{ flexDirection: "row", alignItems: "center", gap: 4, paddingHorizontal: 12, minHeight: 32, borderRadius: 16,
            borderWidth: 1, borderColor: M.vien2 }} accessible accessibilityLabel={`${diem} điểm thưởng`}>
            <Icon ten="sao" mau={M.canh} co={16} />
            <Chu kieu="sb" co={14} style={{ fontVariant: ["tabular-nums"] }}>{diem} điểm</Chu>
          </View>
        </View>
        <Chu kieu="b" co={20} style={{ lineHeight: 28 }}>{ten}</Chu>
        <Chu co={14} mau={M.chu2} style={{ fontVariant: ["tabular-nums"] }}>
          Buổi {nb.buoi.so}/{nb.buoi.tong}{nb.buoi.chuDe ? ` · ${nb.buoi.chuDe}` : ""}
        </Chu>
        <Pressable onPress={() => router.push(`/tre/${id}/khoa`)} accessibilityRole="button" hitSlop={4}
          style={{ flexDirection: "row", alignItems: "center", gap: 4, minHeight: 44, alignSelf: "flex-start" }}>
          <Chu kieu="sb" co={14} mau={M.chinhDam}>Khoá học</Chu>
          <Icon ten="phai" mau={M.chinhDam} co={16} />
        </Pressable>
      </The>
      <The style={{ gap: 4 }}>
        <Nhom tieu={`Buổi ${nb.buoi.so} · con sẽ nói được`} />
        {nb.mucTieu.map((m, i) => (
          <View key={m.id} style={{ flexDirection: "row", gap: 12, paddingVertical: 12, borderTopWidth: i ? 1 : 0, borderTopColor: M.vien }}
            accessible accessibilityLabel={`${m.tinhHuong || `Câu ${i + 1}`}${m.on ? `, ôn buổi ${m.onBuoi ?? ""}` : ""}: ${m.cau}${m.xong ? ", đã xong" : ""}`}>
            <View style={{ width: 32, height: 32, borderRadius: 16, alignItems: "center", justifyContent: "center",
              backgroundColor: m.xong ? M.ok : M.chinhSoft }}>
              {m.xong ? <Icon ten="tick" mau={M.tren} co={16} /> : <Chu kieu="sb" co={14} mau={M.chinhDam}>{i + 1}</Chu>}
            </View>
            <View style={{ flex: 1, gap: 2 }}>
              <View style={{ flexDirection: "row", flexWrap: "wrap", alignItems: "center", gap: 8 }}>
                <Chu kieu="sb">{m.tinhHuong || `Câu ${i + 1}`}</Chu>
                {m.on ? (
                  <View style={{ paddingHorizontal: 8, borderRadius: 8, backgroundColor: M.canhSoft }}>
                    <Chu kieu="sb" co={12} mau={M.chu}>{m.onBuoi ? `Ôn buổi ${m.onBuoi}` : "Ôn bài cũ"}</Chu>
                  </View>
                ) : null}
              </View>
              <Chu co={14} mau={M.chu2}>{m.cau}</Chu>
            </View>
          </View>
        ))}
      </The>
      <Pressable onPress={cachCu} accessibilityRole="button" hitSlop={4}
        style={{ minHeight: 44, alignItems: "center", justifyContent: "center" }}>
        <Chu kieu="sb" co={14} mau={M.chinhDam}>Luyện từng câu mẫu</Chu>
      </Pressable>
    </Man>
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
