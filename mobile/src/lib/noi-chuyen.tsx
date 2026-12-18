// Nói chuyện với Rob — PHẦN CHẠY (#246, máy chủ noi_chuyen.py). Màn hình ở tre/[id]/noi-chuyen.tsx (#250); đây là vòng lượt rảnh tay giống app AIVE:
//   Rob nói (TTS câu soạn sẵn, lấy cache) → app tự mở micro nghe → bé ngừng nói ~1 giây thì tự dừng, gửi chữ máy nghe (STT) → máy chủ chấm,
//   LƯU TIẾN ĐỘ NGAY rồi trả câu Rob kế → Rob nói … Bé chạm vào Rob khi Rob đang nói ⇒ Rob im ngay, chuyển sang nghe.
// Không ghi âm lại: tệp ghi tạm của máy chỉ dùng để gửi nghe một lần (máy chủ chỉ giữ chữ). Nói chen bằng giọng để bản sau.
import { useCallback, useEffect, useRef, useState } from "react";
import { AppState, Text } from "react-native";
import {
  createAudioPlayer, getRecordingPermissionsAsync, requestRecordingPermissionsAsync, setAudioModeAsync, useAudioRecorder, RecordingPresets,
  type AudioPlayer, type RecordingOptions,
} from "expo-audio";
import { goi, goiTho, LoiApi } from "./api";
import { dungDoc } from "./giong";
import { Chu, M } from "./ui";

export type MucTieu = { id: string; cau: string; goiY: string | null; tinhHuong: string; on: boolean; xong: boolean };
/** `doan` (#247): lời Rob cắt đoạn; `thieu` = chữ bé nói thiếu / nói khác so với câu mẫu ⇒ tô vàng + gạch chân (`CauRob`). */
export type DoanRob = { chu: string; thieu: boolean };
export type RobNoi = { id: string; chu: string; nghia: string; doan?: DoanRob[] };
export type NoiChuyen = {
  xongKhoa: boolean; buoi: { so: number; tong: number }; mucTieu: MucTieu[]; dang: string | null; robNoi: RobNoi | null;
  diemBuoi: number; luotHoi: { con: number; tran: number }; hoiRob: boolean; ngonNgu?: string;
};
export type KetLuot = "dung" | "gan_dung" | "chua_ro" | "hoi_rob" | "het_luot_hoi" | "rob_loi" | "lech" | "nghe_lai_vi";
export type LuotNoi = {
  ket: KetLuot; robNoi: RobNoi; mucXong: string | null; diemCong: number; xongBuoi: boolean; xongKhoa: boolean; ganDung: boolean;
  diemThuong: { cong: number; tong: number }; noiChuyen: NoiChuyen;
  /** chữ lời bé máy chủ đã dùng (#247: có thể là bản nghe lại bằng tiếng Việt) */
  beNoi?: string;
};
/** nghi = chưa chạy / tạm dừng · rob = Rob đang nói · nghe = micro mở · gui = đang gửi, chờ Rob · xong = hết buổi */
export type Pha = "nghi" | "rob" | "nghe" | "gui" | "xong";

// Ngưỡng VAD theo mức âm (dBFS, expo-audio `metering`): bé nói xong, im ~1 giây ⇒ tự gửi (không bấm nút).
const IM_MS = 1000;
const NOI_TOI_THIEU_MS = 250;          // tiếng to liên tục ≥ ngần này mới tính là bé đã bắt đầu nói (tránh tiếng gõ, tiếng ho)
const CHO_NOI_MS = 10000;              // mở micro mà 10 giây chưa nói gì ⇒ tạm dừng (không gửi đoạn im lặng đi nghe, đỡ tốn lượt STT)
const NOI_TOI_DA_MS = 15000;           // một lượt nói tối đa (máy chủ nhận ≤ 2 MB)
const NHIP_MS = 100;
const NGUONG_TUYET_DOI = -45;          // dB: trên mức này coi là tiếng nói khi nền quá ồn không đo được
const TREN_NEN = 12;                   // dB trên mức nền đo ở 300 ms đầu
const GHI: RecordingOptions = { ...RecordingPresets.HIGH_QUALITY, isMeteringEnabled: true };

const khoaMoi = () => `nc-${Date.now().toString(36)}-${Math.random().toString(36).slice(2, 10)}`;

/** Vòng lượt nói chuyện với Rob cho một con. `batDau()` khi bé bấm nút lớn; `chamRob()` khi bé chạm Rob; `dung()` khi rời màn / Kết thúc. */
export function useNoiChuyen(conId: string, coGiong: boolean) {
  const ghi = useAudioRecorder(GHI);
  const [st, setSt] = useState<NoiChuyen | null>(null);
  const [pha, setPhaS] = useState<Pha>("nghi");
  const [luot, setLuot] = useState<LuotNoi | null>(null);
  const [loi, setLoi] = useState<string | null>(null);
  const [beNoi, setBeNoi] = useState("");            // chữ máy nghe được của lượt vừa gửi (hiện cho bé thấy)
  const phaRef = useRef<Pha>("nghi");
  const datPha = (p: Pha) => { phaRef.current = p; setPhaS(p); };
  const song = useRef(true);
  const phat = useRef<AudioPlayer | null>(null);
  const nghePhat = useRef<{ remove: () => void } | null>(null);
  const nhip = useRef<ReturnType<typeof setInterval> | null>(null);
  const the = useRef(0);                              // tăng mỗi lần dừng/chạm ⇒ việc bất đồng bộ cũ tự bỏ
  const stRef = useRef<NoiChuyen | null>(null);
  const khongDo = useRef(false);                     // máy không báo mức âm ⇒ không tự mở micro lại sau lượt không nghe rõ (khỏi lặp tốn lượt)
  const xinQuyen = useRef(false);                    // hộp xin quyền micro đang mở (iOS chuyển app sang «inactive» ⇒ không coi là chạy nền)
  const khongRo = useRef(0);                         // số lượt «chưa nghe rõ» liền nhau — 3 lượt (TV, quạt ồn) ⇒ tạm dừng, khỏi đốt lượt nghe
  const sauRob = useRef<"nghe" | "nghi" | "xong">("nghe");   // Rob nói xong câu này thì làm gì — chạm Rob / tạm dừng giữa lời kết không mở micro
  const henPhat = useRef<ReturnType<typeof setTimeout>[]>([]);   // hẹn giờ dự phòng khi tiếng Rob không phát được
  const go = useRef(false);                          // chế độ gõ câu trả lời (#250, máy không có micro): Rob nói xong không mở micro
  stRef.current = st;

  const tai = useCallback(async () => {
    try { const s = await goi<NoiChuyen>(`con/${conId}/hoc/noi-chuyen`); if (song.current) setSt(s); setLoi(null); return s; }
    catch (e) { if (song.current) setLoi(e instanceof LoiApi ? e.message : "Chưa mở được buổi nói chuyện."); return null; }
  }, [conId]);

  const tatNhip = () => { if (nhip.current) { clearInterval(nhip.current); nhip.current = null; } };
  const imRob = () => {
    henPhat.current.forEach(clearTimeout);
    henPhat.current = [];
    nghePhat.current?.remove();
    nghePhat.current = null;
    try { phat.current?.pause(); } catch { /* đã giải phóng */ }
  };
  const dungGhi = async () => { try { await ghi.stop(); } catch { /* chưa ghi */ } };

  /** Dừng mọi thứ (rời màn, app chạy nền, bấm Kết thúc). Tiến độ đã lưu ở máy chủ từng lượt nên không mất gì. */
  const dung = useCallback(async () => {
    the.current += 1;
    tatNhip();
    imRob();
    if (phaRef.current === "nghe") await dungGhi();
    if (phaRef.current !== "xong") datPha(sauRob.current === "xong" ? "xong" : "nghi");
  }, []); // eslint-disable-line react-hooks/exhaustive-deps

  useEffect(() => {
    song.current = true;
    tai();
    // cuộc gọi tới / chạy nền ⇒ tạm dừng ngay; trừ lúc hộp xin quyền micro của hệ thống đang mở
    const sub = AppState.addEventListener("change", (s) => { if (s === "background" || (s !== "active" && !xinQuyen.current)) dung(); });
    return () => { song.current = false; sub.remove(); dung(); try { phat.current?.remove(); } catch { /* */ } phat.current = null; };
  }, [tai, dung]);

  // ---------------------------------------------------------------- nghe: micro + VAD theo mức âm
  const nghe = async (t: number) => {
    if (!coGiong) { datPha("nghi"); return; }
    let q = await getRecordingPermissionsAsync();
    if (!q.granted && q.canAskAgain) {
      xinQuyen.current = true;
      try { q = await requestRecordingPermissionsAsync(); } finally { xinQuyen.current = false; }
    }
    if (t !== the.current) return;
    if (!q.granted) { datPha("nghi"); setLoi("Cần quyền micro để nói chuyện với Rob."); return; }
    await setAudioModeAsync({ playsInSilentMode: true, allowsRecording: true });
    await ghi.prepareToRecordAsync();
    if (t !== the.current) { await dungGhi(); return; }
    ghi.record();
    datPha("nghe");
    const dau = Date.now();
    let nen: number | null = null, mauNen: number[] = [], toTu = 0, daNoi = false, imTu = 0;
    tatNhip();
    nhip.current = setInterval(() => {
      if (t !== the.current) { tatNhip(); return; }
      const bay = Date.now();
      const m = ghi.getStatus().metering;
      if (typeof m !== "number") khongDo.current = true;
      if (typeof m === "number") {
        if (bay - dau < 300) mauNen.push(m);
        // bé nói ngay khi micro mở thì 300 ms đầu là tiếng nói, không phải nền ⇒ kẹp nền ≤ -40 dB (ngưỡng tối đa -28 dB)
        else if (nen === null) nen = Math.min(mauNen.length ? Math.min(...mauNen) : -60, -40);
        const nguong = nen === null ? NGUONG_TUYET_DOI : Math.max(NGUONG_TUYET_DOI, nen + TREN_NEN);   // phòng ồn ⇒ ngưỡng lên theo nền
        if (m > nguong) {
          imTu = 0;
          if (!toTu) toTu = bay;
          if (!daNoi && bay - toTu >= NOI_TOI_THIEU_MS) daNoi = true;
        } else {
          toTu = 0;
          if (daNoi && !imTu) imTu = bay;
        }
      }
      const het = bay - dau >= NOI_TOI_DA_MS || (daNoi && imTu && bay - imTu >= IM_MS) || (typeof m !== "number" && bay - dau >= 6000);
      if (het) { tatNhip(); guiGhi(t); return; }
      if (!daNoi && bay - dau >= CHO_NOI_MS) { tatNhip(); dungGhi(); datPha("nghi"); }   // im lặng: tạm dừng, chờ bé bấm (#248 làm màn)
    }, NHIP_MS);
  };

  // ---------------------------------------------------------------- gửi: STT → chấm ở máy chủ (lưu ngay) → Rob nói tiếp
  const guiGhi = async (t: number) => {
    datPha("gui");
    try {
      await dungGhi();
      await setAudioModeAsync({ playsInSilentMode: true, allowsRecording: false }).catch(() => {});
      const uri = ghi.uri;
      const tep = uri ? new Uint8Array(await (await fetch(uri)).arrayBuffer()) : new Uint8Array();
      const ng = stRef.current?.ngonNgu ?? "en";
      const chu = tep.length ? await ngheTep(tep, ng) : "";
      if (t !== the.current) return;
      await guiChu(chu, t, tep.length ? tep : undefined);
    } catch (e) {
      await baoLoiLuot(e, t);
    }
  };

  const ngheTep = async (tep: Uint8Array, ng: string) =>
    (await goiTho<{ chu: string }>(`giong/nghe?ngonNgu=${encodeURIComponent(ng)}`, tep, "audio/mp4", 30000)).chu;

  /** Gửi một câu (từ giọng nói, hoặc ô gõ của #250). Mất mạng giữa chừng ⇒ gửi lại cùng `khoa`, máy chủ không chấm hai lần.
   *  `tep` = tệp vừa ghi (chỉ giữ trong bộ nhớ cho lượt này): máy chủ thấy câu lệch kịch bản mà khoá là ngoại ngữ ⇒ trả `nghe_lai_vi`,
   *  app cho máy nghe lại CHÍNH tệp đó bằng tiếng Việt rồi gửi lại cùng `khoa` (#247: bé hỏi Rob bằng tiếng Việt). */
  const guiChu = async (chu: string, t = the.current, tep?: Uint8Array) => {
    datPha("gui");
    setBeNoi(chu);
    const khoa = khoaMoi();
    const gui = async (body: object) => {
      for (let lan = 0; ; lan++) {
        try { return await goi<LuotNoi>(`con/${conId}/hoc/noi-chuyen`, body); }
        catch (e) { if (lan || !(e instanceof LoiApi && e.ma === "mat_mang")) throw e; }
      }
    };
    const body = { noiDung: chu, khoa, mucTieu: stRef.current?.dang ?? undefined, ...(tep ? { coAm: true } : {}) };
    let r: LuotNoi | null = await gui(body);
    if (r?.ket === "nghe_lai_vi") {
      if (!tep || t !== the.current) return;
      // nghe lại hỏng (hết lượt nghe, mạng, AIVE) ⇒ gửi chữ rỗng: máy chủ đi tiếp bằng chữ đã nghe theo tiếng của khoá, không mất lượt
      const vi = await ngheTep(tep, "vi").catch(() => "");
      if (t !== the.current) return;
      r = await gui({ ...body, noiDungVi: vi });
    }
    if (!r || !song.current) return;
    if (typeof r.beNoi === "string") setBeNoi(r.beNoi);
    setLuot(r);                                       // máy chủ đã lưu lượt này ⇒ luôn cập nhật, kể cả khi bé vừa bấm tạm dừng
    setSt(r.noiChuyen);
    stRef.current = r.noiChuyen;
    setLoi(null);
    if (r.xongBuoi || r.xongKhoa) sauRob.current = "xong";
    if (t !== the.current) { if (sauRob.current === "xong") datPha("xong"); return; }
    khongRo.current = r.ket === "chua_ro" ? khongRo.current + 1 : 0;
    const dungLai = r.ket === "chua_ro" && (khongDo.current || khongRo.current >= 3);
    if (dungLai) khongRo.current = 0;
    await robNoi(r.robNoi, t, r.xongBuoi || r.xongKhoa ? "xong" : dungLai ? "nghi" : "nghe");
  };

  /** Lỗi lượt: bước đã đổi (máy khác, trang học thường, buổi vừa xong) ⇒ tải lại trạng thái, lần bấm sau không gửi mục tiêu cũ. */
  const baoLoiLuot = async (e: unknown, t: number) => {
    if (t !== the.current) return;
    datPha("nghi");
    setLoi(e instanceof LoiApi ? e.message : "Rob chưa nghe được, thử lại nhé.");
    if (e instanceof LoiApi && ["lech_buoc", "xong_buoi", "xong_khoa", "dang_tra_loi"].includes(e.ma)) {
      const s = await tai();
      if (s) setLoi(null);
    }
  };

  // ---------------------------------------------------------------- Rob nói: TTS cache, đọc xong tự mở micro
  const robNoi = async (rn: RobNoi | null, t: number, sau: "nghe" | "nghi" | "xong" = "nghe") => {
    sauRob.current = sau;
    const tiep = () => {
      if (t !== the.current) return;
      if (sau !== "nghe") datPha(sau);
      else if (go.current) datPha("nghi");
      else nghe(t).catch(() => { if (t === the.current) datPha("nghi"); });
    };
    if (!rn || !coGiong) { tiep(); return; }
    datPha("rob");
    try {
      const { url } = await goi<{ url: string }>("giong/doc", { conId, nguon: "noi_chuyen", tinId: rn.id });
      if (t !== the.current) return;
      await setAudioModeAsync({ playsInSilentMode: true, allowsRecording: false }).catch(() => {});
      if (!phat.current) phat.current = createAudioPlayer(null);
      const p = phat.current;
      nghePhat.current?.remove();
      let daPhat = false, xong = false;
      const het = () => { if (xong) return; xong = true; sub.remove(); nghePhat.current = null; henPhat.current.forEach(clearTimeout); henPhat.current = []; tiep(); };
      const sub = p.addListener("playbackStatusUpdate", (s) => { if (s.playing) daPhat = true; if (s.didJustFinish) het(); });
      nghePhat.current = sub;
      // tải tiếng hỏng / mạng rớt thì không có didJustFinish ⇒ 5 s chưa phát được, hoặc 30 s chưa xong, thì đi tiếp (chữ Rob đã trên màn)
      henPhat.current = [setTimeout(() => { if (!daPhat) { imRob(); het(); } }, 5000), setTimeout(() => { imRob(); het(); }, 30000)];
      p.replace({ uri: url });
      p.play();
    } catch {
      tiep();                                         // không đọc được thì vẫn nghe tiếp — chữ Rob đã hiện trên màn
    }
  };

  /** Bé bấm nút lớn: bắt đầu / học tiếp. Rob nói câu đang chờ rồi tự nghe. */
  const batDau = async () => {
    await dung();
    dungDoc();
    const t = the.current;
    if (sauRob.current === "xong") { datPha("xong"); return; }
    const s = stRef.current ?? (await tai());
    if (!s || s.xongKhoa || t !== the.current) return;
    await robNoi(s.robNoi, t);
  };

  /** Bé chạm vào Rob: Rob đang nói ⇒ im ngay (pause đồng bộ, ≤ 0,5 s), chuyển sang nghe. */
  const chamRob = () => {
    if (phaRef.current !== "rob") return;
    the.current += 1;
    imRob();
    if (sauRob.current !== "nghe" || go.current) { datPha(sauRob.current === "xong" ? "xong" : "nghi"); return; }   // lời kết / chế độ gõ: chạm Rob chỉ để Rob im
    const t = the.current;
    nghe(t).catch(() => { if (t === the.current) datPha("nghi"); });
  };

  /** Bật/tắt chế độ gõ (#250). Bật ⇒ tắt micro / Rob đang nói; các câu Rob sau vẫn đọc nhưng đọc xong chờ bé gõ. */
  // bật khi micro đang mở HOẶC nghe() còn chờ hộp quyền / prepare (pha vẫn «rob»/«nghi») ⇒ dung() tăng `the`, nghe() cũ tự bỏ, không mở micro
  const datGo = useCallback(async (v: boolean) => { go.current = v; if (v && phaRef.current !== "gui" && phaRef.current !== "xong") await dung(); }, [dung]);

  return { st, pha, luot, loi, beNoi, batDau, chamRob, dung, datGo, guiChu: (chu: string) => { const t = the.current; return guiChu(chu, t).catch((e) => baoLoiLuot(e, t)); }, tai };
}

/** Lời Rob (#247): chữ bé nói thiếu / nói khác tô VÀNG + GẠCH CHÂN (không chỉ dùng màu — người khó phân biệt màu vẫn thấy). */
export function CauRob({ rn, co = 16, kieu = "sb" }: { rn: RobNoi; co?: number; kieu?: "r" | "sb" }) {
  if (!rn.doan?.length) return <Chu kieu={kieu} co={co}>{rn.chu}</Chu>;
  return (
    <Chu kieu={kieu} co={co}>
      {rn.doan.map((d, i) => d.thieu
        ? <Text key={i} style={{ backgroundColor: VANG_NHAT, textDecorationLine: "underline", textDecorationColor: M.canh }}>{d.chu}</Text>
        : <Text key={i}>{d.chu}</Text>)}
    </Chu>
  );
}
const VANG_NHAT = "#FDE68A";                          // nền vàng nhạt dưới chữ đậm #0B1F3B: tương phản ≥ 12:1
