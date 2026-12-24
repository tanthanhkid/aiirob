// Giọng nói trong trang học (máy chủ giong_noi.py, issue #228): nút loa đọc to một câu (TTS), nút micro ghi câu bé nói rồi trả chữ (STT).
// Khoá AIVE chỉ ở máy chủ — app gọi /api/m/giong/*. Máy chủ tắt giọng (cauHinh.giongNoi.bat ≠ true) ⇒ hai nút không hiện.
import { useEffect, useRef, useState, useSyncExternalStore } from "react";
import { ActivityIndicator, Platform, Pressable, type ViewStyle } from "react-native";
import {
  createAudioPlayer, getRecordingPermissionsAsync, requestRecordingPermissionsAsync, setAudioModeAsync, useAudioRecorder, RecordingPresets,
  type AudioPlayer,
} from "expo-audio";
import * as SecureStore from "expo-secure-store";
import { goi, goiTho, LoiApi } from "./api";
import { baoTin } from "./hoi";
import { usePhien } from "./phien";
import { NutTo } from "./bai-tap";
import { Chu, Icon, M } from "./ui";

const NOI_TOI_DA_MS = 15000;          // tự dừng ghi sau 15 giây — giữ tệp nhỏ (máy chủ nhận ≤ 2 MB)
const CHUAN_BI_TOI_DA_MS = 8000;      // bật micro (chế độ âm thanh + chuẩn bị bộ ghi) quá hạn ⇒ báo lỗi, không để nút treo
const GUI_TOI_DA_MS = 30000;          // gửi bản ghi + chờ máy nghe trả chữ

/** Promise quá `ms` ⇒ ném LoiApi «qua_han» (promise gốc vẫn chạy tiếp — người gọi tự dọn). */
const hanChot = <T,>(p: Promise<T>, ms: number, thongDiep: string): Promise<T> => {
  let hen: ReturnType<typeof setTimeout> | undefined;
  return Promise.race([p, new Promise<never>((_, loi) => { hen = setTimeout(() => loi(new LoiApi("qua_han", thongDiep, 0)), ms); })])
    .finally(() => clearTimeout(hen));
};

export function useGiongBat() {
  return usePhien().cauHinh?.giongNoi?.bat === true;
}

// Đang ghi âm ở đâu đó trên màn ⇒ khoá nút loa (đổi chế độ âm thanh giữa chừng làm hỏng bản ghi, micro thu luôn tiếng loa).
let dangGhi = false;
const ngheGhi = new Set<() => void>();
// Lượt đọc tự động (`docNgay`): bắt đầu ghi âm / rời màn ⇒ tăng số lượt, lượt đọc đang chờ mạng bị bỏ.
let luotDoc = 0;
/** Im hẳn: bỏ lượt đang chờ mạng VÀ dừng câu đang phát (rời màn, sang câu khác, tắt tiếng). */
export const dungDoc = () => { luotDoc += 1; try { trinhPhat?.pause(); } catch { /* trình phát đã giải phóng */ } };
/** Micro đang mở (nút «Nói» / học rảnh tay) ⇒ khoá nút loa, bỏ lượt tự đọc đang chờ. */
export const datDangGhi = (v: boolean) => { if (v) luotDoc += 1; dangGhi = v; ngheGhi.forEach((f) => f()); };
const useDangGhi = () => useSyncExternalStore((f) => { ngheGhi.add(f); return () => { ngheGhi.delete(f); }; }, () => dangGhi, () => dangGhi);

let trinhPhat: AudioPlayer | null = null;
const phat = async (url: string, luot: number) => {
  if (dangGhi || luot !== luotDoc) return;
  await setAudioModeAsync({ playsInSilentMode: true, allowsRecording: false }).catch(() => {});
  if (dangGhi || luot !== luotDoc) return;   // đã rời màn / có câu mới hơn, hoặc micro vừa bật trong lúc chờ đổi chế độ âm thanh ⇒ không phát (micro thu tiếng loa)
  if (!trinhPhat) trinhPhat = createAudioPlayer(null);
  trinhPhat.replace({ uri: url });
  trinhPhat.play();
};

/** rob = lời Rob của bước · mau = câu mẫu · de = đề bài · phan_hoi = lời khen vừa nhận · hoi_thoai = câu Rob có id `tinId` trong cuộc trò chuyện */
export type NguonDoc = "rob" | "mau" | "de" | "phan_hoi" | "hoi_thoai" | /** Rob giảng bài (#318), kèm tinId */ "giao_vien"
  | /** câu mẫu đang ôn (#329), `checkpointId` = «<mã khoá>|<id câu>» */ "on_mau";

// «Rob tự đọc» bật/tắt — nhớ trên máy. Tắt thì chỉ bỏ phần TỰ đọc; nút loa bấm tay vẫn dùng được.
const KHOA_TU_DOC = "aiirob_rob_tu_doc";
let tuDoc = true;
const ngheTuDoc = new Set<() => void>();
const napTuDoc = (async () => {
  try {
    const v = Platform.OS === "web" ? globalThis.localStorage?.getItem(KHOA_TU_DOC) : await SecureStore.getItemAsync(KHOA_TU_DOC);
    if (v === "0") { tuDoc = false; ngheTuDoc.forEach((f) => f()); }
  } catch { /* chưa lưu ⇒ bật */ }
})();
const datTuDoc = (v: boolean) => {
  tuDoc = v;
  if (!v) dungDoc();
  ngheTuDoc.forEach((f) => f());
  try {
    if (Platform.OS === "web") globalThis.localStorage?.setItem(KHOA_TU_DOC, v ? "1" : "0");
    else SecureStore.setItemAsync(KHOA_TU_DOC, v ? "1" : "0").catch(() => {});
  } catch { /* không lưu được thì chỉ có tác dụng lần này */ }
};

/** Nút bật/tắt tiếng Rob tự đọc. Máy chủ tắt giọng ⇒ không hiện. */
export function NutTuDoc() {
  const bat = useGiongBat();
  const v = useSyncExternalStore((f) => { ngheTuDoc.add(f); return () => { ngheTuDoc.delete(f); }; }, () => tuDoc, () => tuDoc);
  if (!bat) return null;
  return (
    <Pressable onPress={() => datTuDoc(!v)} accessibilityRole="switch" accessibilityLabel="Rob tự đọc" accessibilityState={{ checked: v }} hitSlop={4}
      style={({ pressed }) => [{ width: 44, height: 44, borderRadius: 22, alignItems: "center", justifyContent: "center", backgroundColor: v ? M.chinhSoft : M.xamSoft }, pressed && { opacity: 0.7 }]}>
      <Icon ten={v ? "loa" : "loa_tat"} mau={v ? M.chinhDam : M.chu3} co={20} />
    </Pressable>
  );
}

/** Tự đọc một câu của bước đang học (không cần bấm) — vd. đọc lại câu mẫu ngay khi con trả lời chưa đúng (#238).
 *  Lỗi mạng / máy chủ tắt giọng thì im lặng: đây là phần thêm, nút loa vẫn còn để con bấm nghe lại. */
export const docNgay = async (conId: string, nguon: NguonDoc, them?: { checkpointId?: string; tinId?: string }) => {
  if (dangGhi) return;
  const luot = ++luotDoc;
  await napTuDoc;
  if (!tuDoc || luot !== luotDoc) return;
  try {
    const r = await goi<{ url: string; cache: boolean }>("giong/doc", { conId, nguon, ...them });
    await phat(r.url, luot);           // con đã bấm Nói / rời màn / bấm nghe câu khác trong lúc chờ máy chủ ⇒ không phát
  } catch {
    /* im lặng */
  }
};

const baoLoi = (e: unknown) => baoTin("Chưa dùng được giọng nói", e instanceof LoiApi ? e.message : "Thử lại sau ít phút nhé.");

/** Nút loa nhỏ: đọc to một câu của bài đang học. App KHÔNG gửi câu — chỉ `conId` + `nguon` (+ checkpointId / tinId), máy chủ
 *  tự lấy câu từ bước đang học (và bỏ tên thật của con khỏi lời Rob). `chu` chỉ để ẩn nút khi câu rỗng. */
export function NutNghe({ chu, conId, nguon, checkpointId, tinId, nhan = "Nghe đọc" }: {
  chu: string; conId: string; nguon: NguonDoc; checkpointId?: string; tinId?: string; nhan?: string;
}) {
  const bat = useGiongBat();
  const ghiDang = useDangGhi();
  const [dang, setDang] = useState(false);
  if (!bat || !chu.trim()) return null;
  const bam = async () => {
    if (dang || dangGhi) return;
    setDang(true);
    const luot = ++luotDoc;              // bấm tay thắng lượt tự đọc đang chờ: không để câu cũ chen ngang
    try {
      const r = await goi<{ url: string; cache: boolean }>("giong/doc", { conId, nguon, checkpointId, tinId });
      await phat(r.url, luot);
    } catch (e) {
      baoLoi(e);
    } finally {
      setDang(false);
    }
  };
  return (
    <Pressable onPress={bam} accessibilityRole="button" accessibilityLabel={nhan} hitSlop={8} disabled={dang || ghiDang}
      accessibilityState={{ disabled: dang || ghiDang }}
      style={({ pressed }) => [ghiDang && { opacity: 0.4 }, { flexDirection: "row", alignItems: "center", gap: 4, minHeight: 44, minWidth: 44, paddingHorizontal: 8,
        borderRadius: 999, backgroundColor: M.chinhSoft, alignSelf: "flex-start", justifyContent: "center" }, pressed && { opacity: 0.7 }]}>
      {dang ? <ActivityIndicator color={M.chinhDam} /> : <Icon ten="loa" mau={M.chinhDam} co={20} />}
      <Chu kieu="sb" co={14} mau={M.chinhDam}>{nhan}</Chu>
    </Pressable>
  );
}

// MIME theo đuôi tệp (máy chủ giong_noi nhận dạng theo byte đầu tệp là chính, header chỉ là dự phòng). Bộ ghi dùng HIGH_QUALITY ⇒ .m4a.
const loaiAm = (uri: string) => {
  const duoi = uri.split("?")[0].split(".").pop()?.toLowerCase();
  if (duoi === "webm") return "audio/webm";
  if (duoi === "wav") return "audio/wav";
  if (duoi === "mp3") return "audio/mpeg";
  return "audio/mp4";
};

/** `ngonNgu`: mã ngôn ngữ con nói (vi, en, ja, de…) — máy chủ gửi vi/en cho máy nghe, mã khác thì để máy nghe tự nhận (#233). */
type PropNoi = { ngonNgu: string; xong: (chu: string) => void; tat?: boolean; style?: ViewStyle };

/** Nút micro: bấm để nói, bấm lần nữa (hoặc sau 15 giây) để dừng → `xong(chữ máy nghe được)`. Giọng tắt ⇒ không dựng bộ ghi âm. */
export function NutNoi(p: PropNoi) {
  return useGiongBat() ? <NutNoiBat {...p} /> : null;
}

type Pha = "nghi" | "chuan_bi" | "ghi" | "gui";

function NutNoiBat({ ngonNgu, xong, tat, style }: PropNoi) {
  const ghi = useAudioRecorder(RecordingPresets.HIGH_QUALITY);
  const [pha, setPha] = useState<Pha>("nghi");
  const hen = useRef<ReturnType<typeof setTimeout> | null>(null);
  const phaRef = useRef<Pha>(pha);
  const datPha = (p: Pha) => { phaRef.current = p; setPha(p); };
  const conSong = useRef(true);
  useEffect(() => {
    conSong.current = true;
    return () => {
      conSong.current = false;
      if (hen.current) clearTimeout(hen.current);
      // hook useAudioRecorder có thể đã giải phóng bộ ghi trước cleanup này ⇒ stop() có thể ném lỗi đồng bộ
      if (phaRef.current === "ghi" || phaRef.current === "chuan_bi") {
        datDangGhi(false);
        try { ghi.stop()?.catch(() => {}); } catch { /* đã giải phóng */ }
      }
    };
  }, [ghi]);

  // Xin quyền micro NGAY khi bước luyện nói hiện ra (nút này chỉ dựng ở bước nói) — bấm «Nói» khỏi chờ hộp quyền.
  useEffect(() => {
    void (async () => {
      try {
        const q = await getRecordingPermissionsAsync();
        if (!q.granted && q.canAskAgain && conSong.current) await requestRecordingPermissionsAsync();
      } catch { /* bấm Nói sẽ hỏi lại */ }
    })();
  }, []);

  // Bộ ghi kẹt ở trạng thái đã chuẩn bị (chuẩn bị quá hạn rồi mới xong) ⇒ stop() để lần sau prepare được.
  const donBoGhi = () => { try { ghi.stop()?.catch(() => {}); } catch { /* chưa chuẩn bị */ } };

  const dung = async () => {
    if (hen.current) { clearTimeout(hen.current); hen.current = null; }
    if (phaRef.current !== "ghi") return;
    datPha("gui");
    try {
      try { await hanChot(ghi.stop(), CHUAN_BI_TOI_DA_MS, "Micro không dừng được — thử lại nhé."); } finally { datDangGhi(false); }
      await setAudioModeAsync({ playsInSilentMode: true, allowsRecording: false }).catch(() => {});
      const uri = ghi.uri;
      if (!uri) throw new LoiApi("thieu_am", "Chưa nghe thấy gì — bấm micro rồi nói nhé.", 400);
      // Đọc byte (KHÔNG .blob()): Blob từ file:// trên Android có type rỗng và expo/fetch lấy type đó làm Content-Type ⇒ máy chủ báo 415.
      const tep = new Uint8Array(await (await fetch(uri)).arrayBuffer());
      if (!tep.length) throw new LoiApi("thieu_am", "Chưa nghe thấy gì — bấm micro rồi nói nhé.", 400);
      const r = await goiTho<{ chu: string }>(`giong/nghe?ngonNgu=${encodeURIComponent(ngonNgu)}`, tep, loaiAm(uri), GUI_TOI_DA_MS);
      if (!conSong.current) return;
      if (r.chu) xong(r.chu);
      else baoTin("Rob chưa nghe rõ", "Con nói to và chậm hơn một chút rồi thử lại nhé.");
    } catch (e) {
      if (conSong.current) baoLoi(e);
    } finally {
      if (conSong.current) datPha("nghi");
    }
  };

  const batDau = async () => {
    if (phaRef.current !== "nghi") return;             // chặn bấm dồn khi đang chuẩn bị (bấm lần 2 ⇒ prepare lần 2 ném lỗi)
    datPha("chuan_bi");
    try {
      let q = await getRecordingPermissionsAsync();
      if (!q.granted && q.canAskAgain) q = await requestRecordingPermissionsAsync();
      if (!q.granted) {
        datPha("nghi");
        baoTin("Cần quyền micro", "Mở Cài đặt → Ứng dụng → AiiRob → Quyền → bật Micro để con trả lời bằng giọng nói.");
        return;
      }
      trinhPhat?.pause();
      datDangGhi(true);
      await hanChot((async () => {
        await setAudioModeAsync({ playsInSilentMode: true, allowsRecording: true });
        await ghi.prepareToRecordAsync();
      })(), CHUAN_BI_TOI_DA_MS, "Micro chưa sẵn sàng — đóng app đang dùng micro (gọi điện, ghi âm) rồi thử lại nhé.");
      if (!conSong.current) { donBoGhi(); return; }
      ghi.record();
      datPha("ghi");
      hen.current = setTimeout(() => { void dung(); }, NOI_TOI_DA_MS);
    } catch (e) {
      datDangGhi(false);
      donBoGhi();
      if (conSong.current) { datPha("nghi"); baoLoi(e); }
    }
  };

  return (
    <NutTo loai={pha === "ghi" ? "sai" : "vien"} ic={pha === "ghi" ? "dung" : "mic"} chu={pha === "ghi" ? "Dừng" : pha === "chuan_bi" ? "Đang mở mic" : "Nói"}
      nhan={pha === "ghi" ? "Dừng ghi âm" : pha === "chuan_bi" ? "Đang mở micro" : "Nói câu trả lời"} dangChay={pha === "gui" || pha === "chuan_bi"}
      tat={tat} style={style} bam={() => { if (pha === "ghi") void dung(); else if (pha === "nghi") void batDau(); }} />
  );
}

/** Dự phòng khi máy chủ chưa gửi `buoc.ngonNgu`: đoán theo chữ của câu mẫu (giống `giong_noi.ngon_ngu_cau`, không có tên khoá).
 *  Chữ Việt chỉ tính chữ riêng (ă đ ơ ư ĩ ũ + dấu thanh) — ä ö ü của tiếng Đức không còn bị coi là tiếng Việt. */
export const ngonNguCua = (cau: string): string => {
  const c = (cau || "").normalize("NFC");
  if (/[\u3040-\u30ff]/.test(c)) return "ja";
  if (/[\uac00-\ud7af\u1100-\u11ff]/.test(c)) return "ko";
  if (/[\u0e00-\u0e7f]/.test(c)) return "th";
  if (/[\u0400-\u04ff]/.test(c)) return "ru";
  if (/[ăđơưĩũĂĐƠƯĨŨ\u1ea0-\u1ef9]/.test(c)) return "vi";
  if (/[\u4e00-\u9fff]/.test(c)) return "zh";
  if (/[äöüßÄÖÜ]/.test(c)) return "de";
  if (/[ñ¿¡Ñ]/.test(c)) return "es";
  // dấu Latin khác (à é ê ô… — «Xin chào», «Tôi tên là An») mà không có dấu riêng của Đức/Tây Ban Nha/Pháp ⇒ tiếng Việt
  if (/[àáâãèéêìíòóôõùúýÀÁÂÃÈÉÊÌÍÒÓÔÕÙÚÝ]/.test(c) && !/[äöüßñçœëïîûÄÖÜÑÇŒËÏÎÛ¿¡]/.test(c)) return "vi";
  return "en";
};
