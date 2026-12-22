// Học RẢNH TAY cho mọi loại khoá trong trang học (hoc.tsx): Rob đọc → app tự mở micro → con ngừng ~1 giây thì tự gửi → Rob đọc tiếp.
// Khoá luyện nói theo buổi có màn riêng (noi-chuyen.tsx, #246); thanh này phủ phần còn lại: khoá gói và «Giao tiếp tự do» (trò chuyện AI),
// khuôn 8 giai đoạn, «Luyện từng câu mẫu», bài kiến thức. Con hỏi bài / nói mình bí ⇒ Rob giảng (`hoc/giao-vien`, #318). Đọc bằng `giong/doc` theo `nguon`, nghe bằng `giong/nghe`,
// chấm và trừ lượt y như khi con gõ. Trang học quyết định MỖI LƯỢT đọc gì và làm gì sau đó (`LuotRanhTay`); đổi `khoa` = sang lượt mới.
// Không ghi âm lại: tệp tạm chỉ gửi nghe một lần.
import { useEffect, useRef, useState } from "react";
import { AppState, Linking, Pressable, View } from "react-native";
import { createAudioPlayer, getRecordingPermissionsAsync, requestRecordingPermissionsAsync, setAudioModeAsync, useAudioRecorder, type AudioPlayer } from "expo-audio";
import { useKeepAwake } from "expo-keep-awake";
import { goi, goiTho, LoiApi } from "./api";
import { datDangGhi, dungDoc, type NguonDoc } from "./giong";
import { CHO_NOI_MS, GHI, IM_MS, NGUONG_TUYET_DOI, NHIP_MS, NOI_TOI_DA_MS, NOI_TOI_THIEU_MS, TREN_NEN } from "./noi-chuyen";
import { Chu, Icon, M, Nut } from "./ui";

export type CauDoc = { nguon: NguonDoc; tinId?: string; checkpointId?: string };
export type LuotRanhTay = {
  /** Mã lượt: đổi ⇒ Rob đọc `doc` rồi làm `sau`. */ khoa: string;
  doc: CauDoc[];
  /** nghe = mở micro · tiep = gọi `tiep()` · cham = câu này chạm trên màn · nghi = dừng ở đây, con bấm nút trên màn */
  sau: "nghe" | "tiep" | "cham" | "nghi";
  ngonNgu: string;
  /** Lượt này là do câu trước chưa đúng: sai liền `SAI_TOI_DA` lần thì nghỉ (TV, người lớn nói chuyện không đốt lượt mãi). */ sai?: boolean;
};
type Pha = "nghi" | "rob" | "nghe" | "gui" | "cham";
const KHONG_RO_TOI_DA = 3;
const SAI_TOI_DA = 4;
const DOC_TOI_DA_MS = 45000;

const NHAN: Record<Pha, string> = {
  nghi: "Đang nghỉ", rob: "Rob đang nói…", nghe: "Rob đang nghe con…", gui: "Rob đang nghĩ…", cham: "Câu này con chạm trên màn nhé",
};
const NHAC: Record<Pha, string> = {
  nghi: "Bấm micro để nói tiếp với Rob", rob: "Chạm micro để nói luôn, khỏi chờ Rob", nghe: "Nói xong là Rob tự nghe, không cần bấm",
  gui: "Chờ Rob một chút", cham: "Làm xong Rob đọc câu tiếp theo",
};
const MAU: Record<Pha, string> = { nghi: M.chu3, rob: M.chinh, nghe: M.ok, gui: M.chu3, cham: M.chu3 };

/** Thanh rảnh tay ở đáy trang học. Gắn = bắt đầu, gỡ = tắt hẳn micro và tiếng.
 *  `nghe(chữ)` trả false = không dùng được câu này (chưa hiểu con chọn gì) ⇒ Rob nghe lại; "nghe_vi" = khoá tiếng Anh mà chữ khác hẳn câu
 *  mẫu ⇒ cho máy nghe lại CHÍNH tệp vừa ghi bằng tiếng Việt rồi hỏi lại kèm chữ đó (con hỏi Rob bằng tiếng Việt, #318). */
export function RanhTay({ conId, luot, dangChay, nghe: nhanLoi, tiep, tat }: {
  conId: string; luot: LuotRanhTay; dangChay: boolean; nghe: (chu: string, chuViet?: string) => boolean | "nghe_vi"; tiep: () => void; tat: () => void;
}) {
  useKeepAwake();                                       // không chạm màn hình ⇒ máy tự khoá giữa buổi, micro tắt theo
  const ghi = useAudioRecorder(GHI);
  const [pha, setPhaS] = useState<Pha>("nghi");
  const [bao, setBao] = useState<string | null>(null);
  const [chan, setChan] = useState(false);              // máy đã từ chối micro ⇒ nút mở Cài đặt
  const phaRef = useRef<Pha>("nghi");
  // Rob đang đọc hoặc micro mở ⇒ khoá các nút loa trên màn (không để hai giọng chồng nhau, micro không thu tiếng loa)
  const datPha = (p: Pha) => { phaRef.current = p; setPhaS(p); datDangGhi(p === "rob" || p === "nghe"); };
  const the = useRef(0);                                // tăng mỗi lần dừng / sang lượt ⇒ việc bất đồng bộ cũ tự bỏ
  const phat = useRef<AudioPlayer | null>(null);
  const huyDoc = useRef<(() => void) | null>(null);
  const nhip = useRef<ReturnType<typeof setInterval> | null>(null);
  const dangGhi = useRef(false);
  const xinQuyen = useRef(false);
  const daChay = useRef<string | null>(null);           // `khoa` của lượt đã chạy gần nhất
  const nguoiDung = useRef(false);                      // con tự bấm nghỉ ⇒ lượt mới không tự chạy
  const khongRo = useRef(0);
  const saiLien = useRef(0);
  // luôn đọc bản mới nhất: lượt chạy dài qua nhiều lần vẽ lại
  const moi = useRef({ luot, nhanLoi, tiep });
  moi.current = { luot, nhanLoi, tiep };

  const dungGhi = async () => {
    if (nhip.current) { clearInterval(nhip.current); nhip.current = null; }
    if (!dangGhi.current) return;
    dangGhi.current = false;
    try { await ghi.stop(); } catch { /* chưa ghi / đã giải phóng */ }
    datDangGhi(false);
  };
  const dung = async () => {
    the.current += 1;
    huyDoc.current?.();
    await dungGhi();
  };
  const nghi = (loi: string | null = null) => { datPha("nghi"); setBao(loi); };

  /** Đọc một câu, xong khi tiếng hết (hoặc bị huỷ). Câu rỗng / máy chủ không đọc được ⇒ bỏ qua câu đó; mất mạng ⇒ ném lỗi. */
  const docCau = async (c: CauDoc, t: number) => {
    let url: string;
    try { url = (await goi<{ url: string }>("giong/doc", { conId, ...c })).url; }
    catch (e) { if (e instanceof LoiApi && e.ma === "mat_mang") throw e; return; }
    if (t !== the.current) return;
    await setAudioModeAsync({ playsInSilentMode: true, allowsRecording: false }).catch(() => {});
    if (t !== the.current) return;
    if (!phat.current) phat.current = createAudioPlayer(null);
    const p = phat.current;
    await new Promise<void>((ok) => {
      let daPhat = false, xong = false;
      const het = () => {
        if (xong) return;
        xong = true;
        sub.remove();
        h1.forEach(clearTimeout);
        huyDoc.current = null;
        try { p.pause(); } catch { /* đã giải phóng */ }
        ok();
      };
      const sub = p.addListener("playbackStatusUpdate", (s) => { if (s.playing) daPhat = true; if (s.didJustFinish && daPhat) het(); });
      // tải tiếng hỏng thì không có didJustFinish ⇒ 5 giây chưa phát được, hoặc quá lâu, thì đi tiếp (chữ đã trên màn)
      const h1 = [setTimeout(() => { if (!daPhat) het(); }, 5000), setTimeout(het, DOC_TOI_DA_MS)];
      huyDoc.current = het;
      p.replace({ uri: url });
      p.play();
    });
  };

  /** Mở micro, tự dừng khi con ngừng nói ~1 giây; trả chữ máy nghe được, null = im lặng quá lâu / bị huỷ. */
  const ngheCon = async (t: number): Promise<{ chu: string; tep?: Uint8Array } | null> => {
    let q = await getRecordingPermissionsAsync();
    if (!q.granted && q.canAskAgain) {
      xinQuyen.current = true;
      try { q = await requestRecordingPermissionsAsync(); } finally { xinQuyen.current = false; }
    }
    if (t !== the.current) return null;
    if (!q.granted) { setChan(true); nghi("Rob chưa nghe được con: máy đang chặn micro."); return null; }
    setChan(false);
    dungDoc();
    dangGhi.current = true;
    datDangGhi(true);
    await setAudioModeAsync({ playsInSilentMode: true, allowsRecording: true });
    await ghi.prepareToRecordAsync();
    if (t !== the.current) { dangGhi.current = true; await dungGhi(); return null; }
    ghi.record();
    datPha("nghe");
    const coNoi = await new Promise<boolean>((ok) => {
      const dau = Date.now();
      let nen: number | null = null, toTu = 0, daNoi = false, imTu = 0, noiTu = 0;
      const mau: number[] = [];
      const het = (v: boolean) => { if (nhip.current) { clearInterval(nhip.current); nhip.current = null; } ok(v); };
      nhip.current = setInterval(() => {
        if (t !== the.current) { het(false); return; }
        const bay = Date.now();
        const m = ghi.getStatus().metering;
        if (typeof m !== "number") { if (bay - dau >= 6000) het(true); return; }   // máy không báo mức âm ⇒ ghi 6 giây rồi gửi
        if (bay - dau < 300) mau.push(m);
        else if (nen === null) nen = Math.min(mau.length ? Math.min(...mau) : -60, -40);
        const nguong = nen === null ? NGUONG_TUYET_DOI : Math.max(NGUONG_TUYET_DOI, nen + TREN_NEN);
        if (m > nguong) {
          imTu = 0;
          if (!toTu) toTu = bay;
          if (!daNoi && bay - toTu >= NOI_TOI_THIEU_MS) { daNoi = true; noiTu = toTu; }
        } else {
          toTu = 0;
          if (daNoi && !imTu) imTu = bay;
        }
        if (daNoi && (bay - noiTu >= NOI_TOI_DA_MS || (imTu && bay - imTu >= IM_MS))) het(true);
        else if (!daNoi && bay - dau >= CHO_NOI_MS) het(false);
      }, NHIP_MS);
      // dừng giữa chừng (`dungGhi` xoá nhịp) ⇒ promise này bỏ lửng: người gọi đã đổi `the`, không ai chờ kết quả
    });
    if (t !== the.current) return null;
    if (coNoi) datPha("gui");
    await dungGhi();
    await setAudioModeAsync({ playsInSilentMode: true, allowsRecording: false }).catch(() => {});
    if (t !== the.current) return null;
    if (!coNoi) { nghi("Rob chưa nghe thấy con nói. Khi nào sẵn sàng thì bấm micro nhé."); return null; }
    const uri = ghi.uri;
    const tep = uri ? new Uint8Array(await (await fetch(uri)).arrayBuffer()) : new Uint8Array();
    if (!tep.length) return { chu: "" };
    return { chu: await ngheTep(tep, moi.current.luot.ngonNgu), tep };
  };
  const ngheTep = async (tep: Uint8Array, ng: string) =>
    (await goiTho<{ chu: string }>(`giong/nghe?ngonNgu=${encodeURIComponent(ng)}`, tep, "audio/mp4", 30000)).chu;

  const vongNghe = async (t: number) => {
    for (;;) {
      const kq = await ngheCon(t);
      if (t !== the.current || kq === null) return;
      const chu = kq.chu;
      let nhan = chu.trim() ? moi.current.nhanLoi(chu.trim()) : false;
      if (nhan === "nghe_vi") {
        const vi = kq.tep ? await ngheTep(kq.tep, "vi").catch(() => "") : "";   // nghe lại hỏng ⇒ đi tiếp bằng chữ đã có
        if (t !== the.current) return;
        nhan = moi.current.nhanLoi(chu.trim(), vi.trim());
      }
      if (nhan === true) { khongRo.current = 0; datPha("gui"); return; }   // trang học gửi chấm; lượt mới về thì effect chạy tiếp
      khongRo.current += 1;
      const nghe = chu.trim() ? `Rob nghe là «${chu.trim()}» — con nói lại giúp Rob nhé.` : "Rob chưa nghe rõ, con nói to và chậm hơn một chút nhé.";
      if (khongRo.current >= KHONG_RO_TOI_DA) { khongRo.current = 0; nghi(nghe); return; }
      setBao(nghe);
    }
  };

  const chay = async (chiNghe = false) => {
    await dung();
    dungDoc();
    const t = the.current;
    const l = moi.current.luot;
    daChay.current = l.khoa;
    setBao(null);
    try {
      if (!chiNghe) {
        saiLien.current = l.sai ? saiLien.current + 1 : 0;
        if (l.doc.length) datPha("rob");
        for (const c of l.doc) { await docCau(c, t); if (t !== the.current) return; }
      }
      if (l.sau === "nghe") {
        if (!chiNghe && saiLien.current >= SAI_TOI_DA) { saiLien.current = 0; nghi("Câu này hơi khó — con nghỉ một chút rồi thử lại, hoặc bỏ qua nhé."); return; }
        await vongNghe(t);
      } else if (l.sau === "tiep") { datPha("gui"); moi.current.tiep(); }
      else if (l.sau === "cham") datPha("cham");
      else nghi();
    } catch (e) {
      if (t !== the.current) return;
      await dungGhi();
      nghi(e instanceof LoiApi ? e.message : "Micro chưa sẵn sàng — bấm micro để thử lại nhé.");
    }
  };
  const chayRef = useRef(chay);
  chayRef.current = chay;
  const dungRef = useRef(dung);
  dungRef.current = dung;

  // Lượt mới (đã gửi chấm xong) ⇒ chạy. Gửi xong mà lượt không đổi = gửi lỗi ⇒ nghỉ, trang học đã hiện lỗi.
  useEffect(() => {
    if (dangChay) {
      if (phaRef.current !== "gui") { void dungRef.current(); datPha("gui"); }   // con chạm / bấm trên màn trong lúc Rob nói hoặc micro mở
      return;
    }
    if (luot.khoa !== daChay.current) {
      if (nguoiDung.current) { daChay.current = null; datPha("nghi"); return; }
      void chayRef.current();
    } else if (phaRef.current === "gui") nghi();
  }, [luot.khoa, dangChay]); // eslint-disable-line react-hooks/exhaustive-deps

  useEffect(() => {
    const sub = AppState.addEventListener("change", (s) => {
      // cuộc gọi tới / app chạy nền ⇒ tắt micro ngay; hộp xin quyền của hệ thống cũng làm app «inactive» nên bỏ qua
      if (s === "active" || (s !== "background" && xinQuyen.current) || phaRef.current === "nghi" || phaRef.current === "cham") return;
      if (phaRef.current === "gui" && !dangGhi.current) return;   // đang chờ chấm: không có tiếng, không có micro
      void dungRef.current();
      nghi("Rob dừng lại chờ con. Bấm micro để học tiếp.");
    });
    return () => {
      sub.remove();
      void dungRef.current();
      datDangGhi(false);
      try { phat.current?.remove(); } catch { /* đã giải phóng */ }
      phat.current = null;
    };
  }, []); // eslint-disable-line react-hooks/exhaustive-deps

  const bamMic = () => {
    if (pha === "gui") return;
    if (pha === "nghe") { nguoiDung.current = true; void dung(); nghi(); return; }
    nguoiDung.current = false;
    void chay(pha === "rob" && luot.sau === "nghe");     // Rob đang nói ⇒ im ngay, nghe con; đang nghỉ ⇒ Rob nhắc lại câu
  };

  return (
    <View style={{ gap: 8 }}>
      <View style={{ flexDirection: "row", alignItems: "center", gap: 12 }}>
        <Pressable onPress={bamMic} disabled={pha === "gui"} accessibilityRole="button" accessibilityState={{ disabled: pha === "gui" }}
          accessibilityLabel={pha === "nghe" ? "Tạm nghỉ" : pha === "rob" ? "Nói luôn" : "Nói tiếp với Rob"}
          style={({ pressed }) => [{ width: 64, height: 64, borderRadius: 32, alignItems: "center", justifyContent: "center", backgroundColor: MAU[pha] }, pressed && { opacity: 0.8 }]}>
          <Icon ten="mic" mau={M.tren} co={28} />
        </Pressable>
        <View style={{ flex: 1, gap: 2 }} accessibilityLiveRegion="polite">
          <Chu kieu="sb" co={16}>{NHAN[pha]}</Chu>
          <Chu co={14} mau={M.chu2}>{bao ?? NHAC[pha]}</Chu>
        </View>
      </View>
      <View style={{ flexDirection: "row", flexWrap: "wrap", gap: 8 }}>
        {chan ? <Nut chu="Mở Cài đặt" bam={() => { void Linking.openSettings(); }} /> : null}
        <Nut loai="vien" chu="Tắt rảnh tay" bam={tat} />
      </View>
    </View>
  );
}
