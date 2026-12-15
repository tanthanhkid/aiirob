// Giọng nói trong trang học (máy chủ giong_noi.py, issue #228): nút loa đọc to một câu (TTS), nút micro ghi câu bé nói rồi trả chữ (STT).
// Khoá AIVE chỉ ở máy chủ — app gọi /api/m/giong/*. Máy chủ tắt giọng (cauHinh.giongNoi.bat ≠ true) ⇒ hai nút không hiện.
import { useEffect, useRef, useState, useSyncExternalStore } from "react";
import { ActivityIndicator, Alert, Pressable, type ViewStyle } from "react-native";
import {
  createAudioPlayer, requestRecordingPermissionsAsync, setAudioModeAsync, useAudioRecorder, RecordingPresets, type AudioPlayer,
} from "expo-audio";
import { goi, goiTho, LoiApi } from "./api";
import { usePhien } from "./phien";
import { NutTo } from "./bai-tap";
import { Chu, Icon, M } from "./ui";

const NOI_TOI_DA_MS = 15000;          // tự dừng ghi sau 15 giây — giữ tệp nhỏ (máy chủ nhận ≤ 2 MB)

export function useGiongBat() {
  return usePhien().cauHinh?.giongNoi?.bat === true;
}

// Đang ghi âm ở đâu đó trên màn ⇒ khoá nút loa (đổi chế độ âm thanh giữa chừng làm hỏng bản ghi, micro thu luôn tiếng loa).
let dangGhi = false;
const ngheGhi = new Set<() => void>();
const datDangGhi = (v: boolean) => { dangGhi = v; ngheGhi.forEach((f) => f()); };
const useDangGhi = () => useSyncExternalStore((f) => { ngheGhi.add(f); return () => { ngheGhi.delete(f); }; }, () => dangGhi, () => dangGhi);

let trinhPhat: AudioPlayer | null = null;
const phat = async (url: string) => {
  if (dangGhi) return;
  await setAudioModeAsync({ playsInSilentMode: true, allowsRecording: false }).catch(() => {});
  if (!trinhPhat) trinhPhat = createAudioPlayer(null);
  trinhPhat.replace({ uri: url });
  trinhPhat.play();
};

const baoLoi = (e: unknown) => Alert.alert("Chưa dùng được giọng nói", e instanceof LoiApi ? e.message : "Thử lại sau ít phút nhé.");

/** Nút loa nhỏ: đọc to một câu của bài đang học. App KHÔNG gửi câu — chỉ `conId` + `nguon` (rob | mau | de + checkpointId), máy chủ
 *  tự lấy câu từ bước đang học (và bỏ tên thật của con khỏi lời Rob). `chu` chỉ để ẩn nút khi câu rỗng. */
export function NutNghe({ chu, conId, nguon, checkpointId, nhan = "Nghe đọc" }: {
  chu: string; conId: string; nguon: "rob" | "mau" | "de"; checkpointId?: string; nhan?: string;
}) {
  const bat = useGiongBat();
  const ghiDang = useDangGhi();
  const [dang, setDang] = useState(false);
  if (!bat || !chu.trim()) return null;
  const bam = async () => {
    if (dang || dangGhi) return;
    setDang(true);
    try {
      const r = await goi<{ url: string; cache: boolean }>("giong/doc", { conId, nguon, checkpointId });
      await phat(r.url);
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

// Chỉ gửi MIME trong danh sách máy chủ nhận (giong_noi._DUOI): Android có thể báo audio/mp4a-latm, audio/3gpp… cho tệp .m4a.
const loaiAm = (uri: string, kieu: string) => {
  const duoi = uri.split("?")[0].split(".").pop()?.toLowerCase();
  if (duoi === "webm" || kieu.startsWith("audio/webm")) return "audio/webm";
  if (duoi === "wav") return "audio/wav";
  if (duoi === "mp3") return "audio/mpeg";
  return "audio/mp4";
};

type PropNoi = { ngonNgu: "vi" | "en"; xong: (chu: string) => void; tat?: boolean; style?: ViewStyle };

/** Nút micro: bấm để nói, bấm lần nữa (hoặc sau 15 giây) để dừng → `xong(chữ máy nghe được)`. Giọng tắt ⇒ không dựng bộ ghi âm. */
export function NutNoi(p: PropNoi) {
  return useGiongBat() ? <NutNoiBat {...p} /> : null;
}

function NutNoiBat({ ngonNgu, xong, tat, style }: PropNoi) {
  const ghi = useAudioRecorder(RecordingPresets.HIGH_QUALITY);
  const [pha, setPha] = useState<"nghi" | "ghi" | "gui">("nghi");
  const hen = useRef<ReturnType<typeof setTimeout> | null>(null);
  const phaRef = useRef(pha);
  phaRef.current = pha;
  useEffect(() => () => {
    if (hen.current) clearTimeout(hen.current);
    // hook useAudioRecorder có thể đã giải phóng bộ ghi trước cleanup này ⇒ stop() có thể ném lỗi đồng bộ
    if (phaRef.current === "ghi") { datDangGhi(false); try { ghi.stop()?.catch(() => {}); } catch { /* đã giải phóng */ } }
  }, [ghi]);

  const dung = async () => {
    if (hen.current) { clearTimeout(hen.current); hen.current = null; }
    if (phaRef.current !== "ghi") return;
    setPha("gui");
    try {
      try { await ghi.stop(); } finally { datDangGhi(false); }
      await setAudioModeAsync({ playsInSilentMode: true, allowsRecording: false }).catch(() => {});
      const uri = ghi.uri;
      if (!uri) throw new LoiApi("thieu_am", "Chưa nghe thấy gì — bấm micro rồi nói nhé.", 400);
      const tep = await (await fetch(uri)).blob();
      const r = await goiTho<{ chu: string }>(`giong/nghe?ngonNgu=${ngonNgu}`, tep, loaiAm(uri, tep.type || ""));
      if (r.chu) xong(r.chu);
      else Alert.alert("Rob chưa nghe rõ", "Con nói to và chậm hơn một chút rồi thử lại nhé.");
    } catch (e) {
      baoLoi(e);
    } finally {
      setPha("nghi");
    }
  };

  const batDau = async () => {
    try {
      const q = await requestRecordingPermissionsAsync();
      if (!q.granted) {
        Alert.alert("Cần quyền micro", "Mở Cài đặt → AiiRob → bật Micro để con trả lời bằng giọng nói.");
        return;
      }
      trinhPhat?.pause();
      datDangGhi(true);
      await setAudioModeAsync({ playsInSilentMode: true, allowsRecording: true });
      await ghi.prepareToRecordAsync();
      ghi.record();
      setPha("ghi");
      hen.current = setTimeout(() => { dung(); }, NOI_TOI_DA_MS);
    } catch (e) {
      datDangGhi(false);
      setPha("nghi");
      baoLoi(e);
    }
  };

  return (
    <NutTo loai={pha === "ghi" ? "sai" : "vien"} ic={pha === "ghi" ? "dung" : "mic"} chu={pha === "ghi" ? "Dừng" : "Nói"}
      nhan={pha === "ghi" ? "Dừng ghi âm" : "Nói câu trả lời"} dangChay={pha === "gui"} tat={tat}
      style={style} bam={() => { if (pha === "ghi") dung(); else if (pha === "nghi") batDau(); }} />
  );
}

/** Câu luyện nói là tiếng Việt (có dấu) hay tiếng Anh — để máy nghe đúng ngôn ngữ. */
export const ngonNguCua = (cau: string): "vi" | "en" => (/[À-ỹđĐ]/.test(cau) ? "vi" : "en");
