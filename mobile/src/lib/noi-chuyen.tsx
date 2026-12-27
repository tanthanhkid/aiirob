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

export type MucTieu = { id: string; cau: string; goiY: string | null; tinhHuong: string; on: boolean; xong: boolean; boQua?: boolean };
/** `doan` (#247): lời Rob cắt đoạn; `thieu` = chữ bé nói thiếu / nói khác so với câu mẫu ⇒ tô vàng + gạch chân (`CauRob`). */
export type DoanRob = { chu: string; thieu: boolean };
export type RobNoi = { id: string; chu: string; nghia: string; doan?: DoanRob[] };
export type NoiChuyen = {
  xongKhoa: boolean; buoi: { so: number; tong: number; /** tên chủ đề (#257); máy chủ cũ chưa gửi */ chuDe?: string }; mucTieu: MucTieu[]; dang: string | null; robNoi: RobNoi | null;
  diemBuoi: number; luotHoi: { con: number; tran: number }; hoiRob: boolean; ngonNgu?: string;
  luyen?: { i: number; tong: number };
  /** cổng cuối buổi: hoi = không hiện câu mẫu / gợi ý · day = học lại câu chưa đạt */
  kiemTra?: { vong: number; buoc: "hoi" | "day" };
};
export type KetLuot = "dung" | "gan_dung" | "chua_ro" | "hoi_rob" | "het_luot_hoi" | "rob_loi" | "lech" | "nghe_lai_vi" | "bo_qua"
  /** #244: ngan = con đáp cụt mà có nghĩa («Pizza») · do_dang = con mới nói «I like» rồi ngừng ⇒ Rob mời nói cả câu, không tính sai */
  | "ngan" | "do_dang"
  /** #244: con vừa đáp câu Rob hỏi thêm theo ý con ⇒ không điểm, không tính sai; `noiChuyen.dang` cho biết còn ở câu đó hay đã về mục tiêu của buổi */
  | "tiep"
  | "lt_nhac" | "lt_dung" | "lt_sai" | "lt_day" | "lt_xong" | "kt_nhac" | "kt_dung" | "kt_sai" | "kt_day" | "kt_dat" | "kt_can_on";
export type LuotNoi = {
  ket: KetLuot; robNoi: RobNoi; mucXong: string | null; diemCong: number; xongBuoi: boolean; xongKhoa: boolean; ganDung: boolean;
  diemThuong: { cong: number; tong: number }; noiChuyen: NoiChuyen;
  /** chữ lời bé máy chủ đã dùng (#247: có thể là bản nghe lại bằng tiếng Việt) */
  beNoi?: string;
};
/** nghi = chưa chạy / tạm dừng · rob = Rob đang nói · nghe = micro mở · gui = đang gửi, chờ Rob · xong = hết buổi */
export type Pha = "nghi" | "rob" | "nghe" | "gui" | "xong";
/** Vì sao đang tạm dừng (#248): im_lang = 30 giây không nghe thấy gì · nen = cuộc gọi tới / app chạy nền · mat_mang = lượt gửi không tới
 *  máy chủ · mic_chan = máy đã từ chối micro (màn chỉ đường mở Cài đặt). Màn hiện bảng tương ứng; `batDau()` / `thuLai()` gỡ. */
export type TamDung = "im_lang" | "nen" | "mat_mang" | "mic_chan";

// Ngưỡng VAD theo mức âm (dBFS, expo-audio `metering`): bé nói xong, im ~1 giây ⇒ tự gửi (không bấm nút).
export const IM_MS = 1000;
export const NOI_TOI_THIEU_MS = 250;          // tiếng to liên tục ≥ ngần này mới tính là bé đã bắt đầu nói (tránh tiếng gõ, tiếng ho)
export const CHO_NOI_MS = 30000;              // #248: mở micro mà 30 giây chưa nói gì ⇒ tạm dừng «Con còn đó không?» (không gửi đoạn im lặng đi nghe)
export const NOI_TOI_DA_MS = 15000;           // một lượt nói tối đa, tính từ lúc bé bắt đầu nói (máy chủ nhận ≤ 2 MB: 45 s AAC ~ 0,7 MB)
const GOI_MS = 60000;                  // tạm dừng vì im lặng: còn nghe «Rob ơi» tối đa ngần này (mỗi lần có tiếng thì đếm lại)
const GOI_TOI_DA = 3;                  // … và tối đa ngần này lần gửi nghe (STT) cho một lần tạm dừng — TV ồn không đốt lượt nghe
const THU_MANG_MS = 5000;              // mất mạng: tự thử lại mỗi 5 giây (GET nhẹ), có mạng là nói tiếp ngay
const THU_MANG_TOI_DA = 60;
export const NHIP_MS = 100;
export const NGUONG_TUYET_DOI = -45;          // dB: trên mức này coi là tiếng nói khi nền quá ồn không đo được
export const TREN_NEN = 12;                   // dB trên mức nền đo ở 300 ms đầu
export const GHI: RecordingOptions = { ...RecordingPresets.HIGH_QUALITY, isMeteringEnabled: true };

const khoaMoi = () => `nc-${Date.now().toString(36)}-${Math.random().toString(36).slice(2, 10)}`;
/** Chữ máy nghe (tiếng Việt) có phải bé gọi «Rob ơi» không — S1 hay ra «Rốp ơi», «Róp à», «Lốp ơi», «robot ơi». Bắt buộc có tiếng gọi
 *  (ơi / à / nè) ngay sau tên: «lớp học», «lốp xe» từ TV không đánh thức Rob. */
export const laGoiRob = (chu: string) =>
  /(^|[\s,.!?])([rl][oóòỏõọôốồổỗộơớờởỡợ]{1,2}[bp]|robot|rô bốt)[\s,.!?]*(ơi|ới|à|nè)(?=$|[\s,.!?])/i.test(chu.normalize("NFC"));
type Treo = { body: { noiDung: string; khoa: string; mucTieu?: string; coAm?: boolean; boQua?: boolean; noiDungVi?: string }; tep?: Uint8Array } | { tep: Uint8Array; body?: undefined };

/** Vòng lượt nói chuyện với Rob cho một con. `batDau()` khi bé bấm nút lớn; `chamRob()` khi bé chạm Rob; `dung()` khi rời màn / Kết thúc. */
export function useNoiChuyen(conId: string, coGiong: boolean) {
  const ghi = useAudioRecorder(GHI);
  const [st, setSt] = useState<NoiChuyen | null>(null);
  const [pha, setPhaS] = useState<Pha>("nghi");
  const [luot, setLuot] = useState<LuotNoi | null>(null);
  const [loi, setLoi] = useState<string | null>(null);
  const [beNoi, setBeNoi] = useState("");            // chữ máy nghe được của lượt vừa gửi (hiện cho bé thấy)
  const [tamDung, setTamDungS] = useState<TamDung | null>(null);
  const [dangThu, setDangThu] = useState(false);     // đang thử kết nối lại (nút «Thử kết nối lại» quay)
  const dangThuRef = useRef(false);
  const ngungThu = useRef(false);
  const dangBatDau = useRef(false);
  const dangGuiP = useRef<Promise<unknown> | null>(null);   // POST lượt đang bay (kể cả khi bé vừa tạm dừng giữa chừng)                    // màn đang hỏi «Dừng buổi học nha?» ⇒ không tự thử lại (Rob không được nói sau bảng hỏi)
  const tamDungRef = useRef<TamDung | null>(null);
  const datTamDung = (v: TamDung | null) => { tamDungRef.current = v; setTamDungS(v); };
  const dangGhi = useRef(false);                     // micro đang mở (kể cả lúc nghe «Rob ơi» khi tạm dừng — pha vẫn «nghi»)
  const goiLan = useRef(0);                          // số lần đã gửi nghe «Rob ơi» trong lần tạm dừng này
  const treo = useRef<Treo | null>(null);            // lượt chưa tới máy chủ vì mất mạng — thử lại gửi CÙNG `khoa` (máy chủ không chấm hai lần)
  const batDauRef = useRef<() => Promise<void>>(async () => {});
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
  const dungGhi = async () => { dangGhi.current = false; try { await ghi.stop(); } catch { /* chưa ghi */ } };

  /** Dừng mọi thứ (rời màn, app chạy nền, bấm Kết thúc). Tiến độ đã lưu ở máy chủ từng lượt nên không mất gì. */
  const dung = useCallback(async () => {
    the.current += 1;
    tatNhip();
    imRob();
    if (phaRef.current === "nghe" || dangGhi.current) await dungGhi();
    if (phaRef.current !== "xong") datPha(sauRob.current === "xong" ? "xong" : "nghi");
  }, []); // eslint-disable-line react-hooks/exhaustive-deps

  useEffect(() => {
    song.current = true;
    tai();
    // cuộc gọi tới / chạy nền ⇒ tạm dừng ngay; trừ lúc hộp xin quyền micro của hệ thống đang mở
    // #248: đang học dở (Rob nói / micro mở / chờ Rob) ⇒ quay lại thấy «Rob dừng lại chờ con», bấm Học tiếp thì Rob nhắc lại câu vừa hỏi
    const sub = AppState.addEventListener("change", (s) => {
      if (s === "active") {
        if (tamDungRef.current === "mic_chan")       // vừa mở Cài đặt bật micro rồi quay lại ⇒ Rob tự nghe lại, không cần mở lại buổi
          getRecordingPermissionsAsync().then((q) => { if (q.granted && tamDungRef.current === "mic_chan" && song.current && !ngungThu.current) batDauRef.current(); }).catch(() => {});
        return;
      }
      if (s !== "background" && xinQuyen.current) return;
      const dangHoc = phaRef.current === "rob" || phaRef.current === "nghe" || phaRef.current === "gui";
      dung();
      if (dangHoc && !tamDungRef.current) datTamDung("nen");
    });
    return () => { song.current = false; sub.remove(); dung(); try { phat.current?.remove(); } catch { /* */ } phat.current = null; };
  }, [tai, dung]);

  // ---------------------------------------------------------------- nghe: micro + VAD theo mức âm
  /** `goi` = tạm dừng vì im lặng, micro còn mở chờ bé nói «Rob ơi» (pha vẫn «nghi»; tiếng nói được gửi nghe bằng tiếng Việt). */
  const nghe = async (t: number, goi = false) => {
    if (!coGiong) { datPha("nghi"); return; }
    let q = await getRecordingPermissionsAsync();
    if (!q.granted && q.canAskAgain && !goi) {
      xinQuyen.current = true;
      try { q = await requestRecordingPermissionsAsync(); } finally { xinQuyen.current = false; }
    }
    if (t !== the.current) return;
    if (!q.granted) { datPha("nghi"); if (!goi) datTamDung("mic_chan"); return; }   // #248: máy đã từ chối ⇒ màn chỉ đường mở Cài đặt
    await setAudioModeAsync({ playsInSilentMode: true, allowsRecording: true });
    await ghi.prepareToRecordAsync();
    if (t !== the.current) { await dungGhi(); return; }
    ghi.record();
    dangGhi.current = true;
    if (!goi) datPha("nghe");
    const dau = Date.now();
    let nen: number | null = null, mauNen: number[] = [], toTu = 0, daNoi = false, imTu = 0, noiTu = 0;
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
          if (!daNoi && bay - toTu >= NOI_TOI_THIEU_MS) { daNoi = true; noiTu = toTu; }
        } else {
          toTu = 0;
          if (daNoi && !imTu) imTu = bay;
        }
      }
      const het = (daNoi && (bay - noiTu >= NOI_TOI_DA_MS || (imTu && bay - imTu >= IM_MS))) || (typeof m !== "number" && bay - dau >= 6000);
      if (het) { tatNhip(); if (goi) void ngheGoi(t); else void guiGhi(t); return; }
      if (!daNoi && bay - dau >= (goi ? GOI_MS : CHO_NOI_MS)) {
        tatNhip();
        void dungGhi();
        if (goi) return;                              // hết giờ chờ «Rob ơi»: tắt micro, còn nút Học tiếp
        datPha("nghi");
        datTamDung("im_lang");                        // #248: «Con ơi, con còn đó không?» — vẫn nghe «Rob ơi» một lúc (máy đo được mức âm)
        goiLan.current = 0;
        if (!khongDo.current) setTimeout(() => { if (t === the.current) nghe(t, true).catch(() => {}); }, 300);
      }
    }, NHIP_MS);
  };

  // ---------------------------------------------------------------- gửi: STT → chấm ở máy chủ (lưu ngay) → Rob nói tiếp
  const docTep = async () => {
    await dungGhi();
    await setAudioModeAsync({ playsInSilentMode: true, allowsRecording: false }).catch(() => {});
    const uri = ghi.uri;
    return uri ? new Uint8Array(await (await fetch(uri)).arrayBuffer()) : new Uint8Array();
  };

  /** Bé nói khi đang tạm dừng vì im lặng: «Rob ơi» ⇒ học tiếp (Rob nhắc lại câu vừa hỏi); tiếng khác ⇒ nghe tiếp, tối đa GOI_TOI_DA lần. */
  const ngheGoi = async (t: number) => {
    goiLan.current += 1;
    try {
      const tep = await docTep();
      const chu = tep.length ? await ngheTep(tep, "vi") : "";
      if (t !== the.current) return;
      if (laGoiRob(chu)) { await batDauRef.current(); return; }
    } catch { return; }                               // mạng / hết lượt nghe ⇒ thôi nghe gọi, còn nút Học tiếp
    if (t === the.current && goiLan.current < GOI_TOI_DA) nghe(t, true).catch(() => {});
  };

  const guiGhi = async (t: number, coSan?: Uint8Array) => {
    datPha("gui");
    let tep: Uint8Array | undefined = coSan;
    try {
      if (!tep) tep = await docTep();
      treo.current = tep.length ? { tep } : null;     // mất mạng lúc gửi nghe ⇒ thử lại gửi chính tệp này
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
  const guiChu = async (chu: string, t = the.current, tep?: Uint8Array, cu?: Treo["body"]) => {
    datPha("gui");
    setBeNoi(chu);
    const gui = async (body: object) => {
      const p = (async () => {
        for (let lan = 0; ; lan++) {
          try { return await goi<LuotNoi>(`con/${conId}/hoc/noi-chuyen`, body); }
          catch (e) { if (lan || !(e instanceof LoiApi && e.ma === "mat_mang")) throw e; }
        }
      })();
      dangGuiP.current = p;                           // «Học tiếp» chờ lượt này về rồi Rob mới nói (không đọc câu máy chủ đã qua)
      try { return await p; } finally { if (dangGuiP.current === p) dangGuiP.current = null; }
    };
    const body = cu ?? { noiDung: chu, khoa: khoaMoi(), mucTieu: stRef.current?.dang ?? undefined, ...(tep ? { coAm: true } : {}) };
    treo.current = { body, tep };
    let r: LuotNoi | null = await gui(body);
    if (r?.ket === "nghe_lai_vi") {
      if (!tep || t !== the.current) { treo.current = null; return; }   // bé đã bỏ lượt này: Học tiếp = Rob hỏi lại, không gửi lại
      // nghe lại hỏng (hết lượt nghe, mạng, AIVE) ⇒ gửi chữ rỗng: máy chủ đi tiếp bằng chữ đã nghe theo tiếng của khoá, không mất lượt
      const vi = await ngheTep(tep, "vi").catch(() => "");
      if (t !== the.current) { treo.current = null; return; }
      const body2 = { ...body, noiDungVi: vi };
      treo.current = { body: body2, tep };            // mất mạng ở lần gửi này ⇒ gửi lại KÈM chữ tiếng Việt, không nghe lại lần nữa
      r = await gui(body2);
    }
    treo.current = null;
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
    const matMang = e instanceof LoiApi && e.ma === "mat_mang";
    if (t !== the.current) {                          // lượt đã bị tạm dừng: mất mạng thì giữ lượt treo (Học tiếp gửi lại), lỗi khác thì bỏ
      if (!matMang) treo.current = null;
      return;
    }
    datPha("nghi");
    if (matMang) { datTamDung("mat_mang"); return; }   // #248: giữ lượt treo, thử lại cùng `khoa`
    treo.current = null;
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
      else nghe(t).catch(() => { if (t === the.current) { datPha("nghi"); datTamDung("mic_chan"); } });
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
    } catch (e) {
      if (t !== the.current) return;
      if (sau !== "nghe") { datPha(sau); return; }   // lời kết / tạm dừng: không đọc được thì thôi, không bật bảng mất mạng
      if (e instanceof LoiApi && e.ma === "mat_mang") { treo.current = null; datPha("nghi"); datTamDung("mat_mang"); return; }   // không có lượt treo: thử lại = Rob nói lại   // #248: mở micro lúc này cũng không gửi được
      tiep();                                         // không đọc được thì vẫn nghe tiếp — chữ Rob đã hiện trên màn
    }
  };

  /** Bé bấm nút lớn: bắt đầu / học tiếp. Rob nói câu đang chờ rồi tự nghe. */
  const batDau = async () => {
    if (dangBatDau.current) return;                  // bấm Học tiếp hai lần lúc lượt cũ còn đang bay ⇒ chỉ một lần chạy
    dangBatDau.current = true;
    try { await batDau1(); } finally { dangBatDau.current = false; }
  };
  const batDau1 = async () => {
    const cho = dangGuiP.current;
    await dung();
    dungDoc();
    if (cho) {                                        // tạm dừng lúc đang gửi: chờ lượt đó về (st mới) rồi Rob mới nói
      setDangThu(true);
      await cho.catch(() => {});
      await new Promise((r) => setTimeout(r, 0));    // để guiChu / baoLoiLuot của lượt đó chạy xong (xoá hay giữ lượt treo) trước khi xét
      if (song.current) setDangThu(false);
      await dung();
    }
    // lượt con đã nói mà chưa tới máy chủ (mất mạng lúc gọi điện / chạy nền) ⇒ gửi lại cùng `khoa`, không bỏ câu trả lời của con
    if (treo.current) { await thuLai(); return; }
    datTamDung(null);                              // Học tiếp = bắt đầu lại từ câu Rob đang chờ, không gửi lượt cũ đã bỏ dở
    const t = the.current;
    if (sauRob.current === "xong") { datPha("xong"); return; }
    const s = stRef.current ?? (await tai());
    if (!s || s.xongKhoa || t !== the.current) return;
    await robNoi(s.robNoi, t);
  };

  batDauRef.current = batDau;

  /** Mất mạng (#248): «Thử kết nối lại» (và tự thử mỗi 5 giây). Có mạng ⇒ gửi lại lượt treo CÙNG `khoa` (đã chấm rồi thì máy chủ trả kết quả cũ),
   *  hoặc Rob nói lại câu đang chờ. Mục tiêu đã xong nằm ở máy chủ từ trước nên không mất gì. */
  const thuLai = async () => {
    if (dangThuRef.current) return;
    dangThuRef.current = true;
    setDangThu(true);
    try {
      await dung();
      const t = the.current;
      if (sauRob.current === "xong") { datTamDung(null); datPha("xong"); return; }   // buổi đã xong: không GET (máy chủ sẽ mở buổi kế)
      // có lượt treo ⇒ gửi lại NGAY cùng `khoa` (máy chủ xét khoa trước khi dựng buổi: lượt vừa xong buổi vẫn ra kết quả cũ, không nhảy buổi);
      // GET chỉ khi không còn gì treo (GET mở buổi kế nếu buổi này đã hết mục tiêu)
      const tr = treo.current;
      if (tr) {
        datTamDung(null);
        if (tr.body) await guiChu(tr.body.noiDung, t, tr.tep, tr.body).catch((e) => baoLoiLuot(e, t));
        else await guiGhi(t, tr.tep);
        return;
      }
      const s = await goi<NoiChuyen>(`con/${conId}/hoc/noi-chuyen`).catch(() => null);
      if (!song.current || t !== the.current) return;
      if (!s) { datTamDung("mat_mang"); return; }    // vẫn chưa có mạng: giữ bảng mất mạng
      setSt(s);
      stRef.current = s;
      datTamDung(null);
      if (!s.xongKhoa) await robNoi(s.robNoi, t);
    } finally { dangThuRef.current = false; if (song.current) setDangThu(false); }
  };
  useEffect(() => {
    if (tamDung !== "mat_mang") return;
    let lan = 0;
    // chỉ tự thử khi app đang mở và không có bảng «Dừng buổi học nha?» — không để Rob nói / micro mở sau bảng hỏi hay khi chạy nền
    const h = setInterval(() => {
      if (++lan > THU_MANG_TOI_DA) clearInterval(h);
      else if (!ngungThu.current && AppState.currentState === "active") void thuLai();
    }, THU_MANG_MS);
    return () => clearInterval(h);
  }, [tamDung]); // eslint-disable-line react-hooks/exhaustive-deps

  /** «Nghe mẫu» (thẻ Rob lỗi #248, thẻ gợi ý #257): Rob đọc câu mẫu của mục tiêu đang làm rồi mở micro để bé nói theo (vẫn chấm, vẫn +10). */
  const ngheMau = async (mucId: string) => {
    const p = dung(), t = the.current;                // chốt lượt NGAY: bấm hai lần liền thì lần trước tự bỏ, không đọc chồng hai lượt
    await p;
    if (t !== the.current) return;
    dungDoc();
    await robNoi({ id: `mau:${mucId}`, chu: "", nghia: "" }, t);
  };

  /** «Bỏ qua câu này» khi Rob lỗi (#248): không điểm, sang câu kế. Máy chủ chỉ cho khi Rob đã lỗi ở câu này. */
  const boQua = async () => {
    await dung();
    const t = the.current;
    const body = { noiDung: "", khoa: khoaMoi(), mucTieu: stRef.current?.dang ?? undefined, boQua: true };
    return guiChu("", t, undefined, body).catch((e) => baoLoiLuot(e, t));
  };

  /** Bé chạm vào Rob: Rob đang nói ⇒ im ngay (pause đồng bộ, ≤ 0,5 s), chuyển sang nghe. */
  const chamRob = () => {
    if (phaRef.current !== "rob") return;
    the.current += 1;
    imRob();
    if (sauRob.current !== "nghe" || go.current) { datPha(sauRob.current === "xong" ? "xong" : "nghi"); return; }   // lời kết / chế độ gõ: chạm Rob chỉ để Rob im
    const t = the.current;
    nghe(t).catch(() => { if (t === the.current) { datPha("nghi"); datTamDung("mic_chan"); } });
  };

  /** Bật/tắt chế độ gõ (#250). Bật ⇒ tắt micro / Rob đang nói; các câu Rob sau vẫn đọc nhưng đọc xong chờ bé gõ. */
  // bật khi micro đang mở HOẶC nghe() còn chờ hộp quyền / prepare (pha vẫn «rob»/«nghi») ⇒ dung() tăng `the`, nghe() cũ tự bỏ, không mở micro
  const datGo = useCallback(async (v: boolean) => { go.current = v; if (v && phaRef.current !== "gui" && phaRef.current !== "xong") await dung(); }, [dung]);

  const boTamDung = () => datTamDung(null);
  const baoMicChan = () => datTamDung("mic_chan");
  const datNgungThu = (v: boolean) => { ngungThu.current = v; };
  return { st, pha, luot, loi, beNoi, tamDung, dangThu, thuLai, datNgungThu, ngheMau, boQua, boTamDung, baoMicChan, batDau, chamRob, dung, datGo, guiChu: (chu: string) => { const t = the.current; return guiChu(chu, t).catch((e) => baoLoiLuot(e, t)); }, tai };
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
