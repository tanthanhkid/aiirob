// #329 Ôn lại đúng những câu con nói sai, mở từ Báo cáo học tập (nút «Ôn N câu này»). Cùng thẻ câu mẫu, ô trả lời, phản hồi với luyện từng câu;
// lượt ôn đứng riêng ở máy chủ (on_cau.py): không đụng buổi đang học, không cộng điểm. Xong hoặc thoát thì về Báo cáo (tự tải lại danh sách).
import { useCallback, useRef, useState } from "react";
import { KeyboardAvoidingView, Platform, View } from "react-native";
import { router, Stack, useFocusEffect, useLocalSearchParams } from "expo-router";
import { goi, LoiApi, type BuocOn, type KetQuaOn } from "@/lib/api";
import { BaiNoi, PhanHoi } from "@/lib/bai-noi";
import { NutTo, OGo } from "@/lib/bai-tap";
import { docNgay, dungDoc, ngonNguCua, NutNghe, NutNoi, useGiongBat } from "@/lib/giong";
import { tieuPhanHoi } from "@/lib/tieu-phan-hoi";
import { BaoLoi, Canh, Chu, DangTai, LoiThuLai, M, Man, Nut, TrongRong, useLam, useTai } from "@/lib/ui";

const docDs = (cau?: string): unknown => { try { return JSON.parse(cau ?? "[]"); } catch { return []; } };

export default function OnCau() {
  const { id, cau } = useLocalSearchParams<{ id: string; cau?: string }>();
  const daMo = useRef<BuocOn[] | null>(null);              // quay lại màn (vd. sau khi mở màn khác chồng lên) thì ôn tiếp, không mở lượt mới
  const { d, loi, matMang, tai } = useTai(async () => {
    daMo.current ??= (await goi<{ cau: BuocOn[] }>(`con/${id}/on-cau`, { cau: docDs(cau) })).cau;
    return daMo.current;
  });
  const [i, setI] = useState(0);
  const [kq, setKq] = useState<KetQuaOn | null>(null);
  const [sai, setSai] = useState(0);
  const [chu, setChu] = useState("");
  const luot = useRef<{ chu: string; khoa: string } | null>(null);      // gửi lại cùng câu sau lỗi mạng ⇒ cùng mã, máy chủ không ghi hai lần
  const { lam, loi: loiGui, matMang: mmGui, dangChay, setLoi } = useLam();
  const coGiong = useGiongBat();

  // rời màn (nút lùi, vuốt) ⇒ Rob im; câu trả lời về sau đó, hay lần bấm thứ hai, không đọc và không lùi thêm một màn
  const oMan = useRef(false);
  useFocusEffect(useCallback(() => { oMan.current = true; return () => { oMan.current = false; dungDoc(); }; }, []));

  const ve = () => { if (!oMan.current) return; dungDoc(); if (router.canGoBack()) router.back(); else router.replace(`/tre/${id}/bao-cao`); };
  if (!d) return <Man>{loi ? <LoiThuLai loi={loi} tai={tai} matMang={matMang} /> : <DangTai />}</Man>;
  const b = d[i];
  if (!b) return <Man><TrongRong chu="Các câu này không còn trong khoá con đang học."><Nut chu="Về báo cáo" bam={ve} /></TrongRong></Man>;

  const cuoi = i + 1 >= d.length, on = `${b.ma}|${b.id}`;
  const tiep = () => {
    if (cuoi) return ve();
    dungDoc();
    setI(i + 1); setKq(null); setSai(0); setChu(""); setLoi(null);
  };
  const nop = () => {
    const c = chu.trim();
    if (!c || dangChay || kq?.dung) return;
    if (luot.current?.chu !== c) luot.current = { chu: c, khoa: `${Date.now().toString(36)}-${Math.random().toString(36).slice(2, 12)}` };
    const khoa = luot.current.khoa;
    lam(async () => {
      try {
        const r = await goi<KetQuaOn>(`con/${id}/on-cau/tra-loi`, { ma: b.ma, id: b.id, traLoi: c, khoa });
        luot.current = null;
        setKq(r);
        if (r.dung) setChu(""); else setSai((x) => x + 1);
        if (coGiong && oMan.current) void (r.dung ? docNgay(id, "phan_hoi") : docNgay(id, "on_mau", { checkpointId: on }));
      } catch (e) {
        if (e instanceof LoiApi && e.ma === "khong_con_cau") return tiep();      // khoá vừa ngừng / câu vừa bị bỏ: sang câu khác
        throw e;
      }
    });
  };
  const nutTiep = cuoi ? "Về báo cáo" : "Câu tiếp theo";
  const day = kq?.dung ? <NutTo chu={nutTiep} ic="phai" bam={tiep} /> : (
    <View style={{ gap: 8 }}>
      <OGo value={chu} doi={setChu} goi="Gõ câu con nói ở đây" gui={nop} nhan="Câu trả lời của con" />
      <View style={{ flexDirection: "row", gap: 8 }}>
        <NutNoi ngonNgu={b.ngonNgu || ngonNguCua(b.mauCau)} xong={(t) => setChu(t.slice(0, 300))} tat={dangChay} style={{ flex: 1 }} />
        <NutTo chu="Trả lời" ic="gui" style={{ flex: 2 }} tat={!chu.trim()} dangChay={dangChay} bam={nop} />
      </View>
      {sai >= 2 ? (
        <View style={{ flexDirection: "row", alignItems: "center", gap: 8 }}>
          <Chu co={12} mau={M.chu2} style={{ flex: 1 }}>Bỏ qua: câu này vẫn ở danh sách nên ôn.</Chu>
          <Nut loai="vien" chu="Bỏ qua" tat={dangChay} bam={tiep} />
        </View>
      ) : null}
    </View>
  );
  return (
    <KeyboardAvoidingView style={{ flex: 1 }} behavior={Platform.OS === "ios" ? "padding" : undefined} keyboardVerticalOffset={Platform.OS === "ios" ? 100 : 0}>
      <Stack.Screen options={{ title: `Ôn câu ${i + 1}/${d.length}` }} />
      <Man day={day}>
        <BaoLoi loi={loiGui} matMang={mmGui} />
        <BaiNoi b={b} conId={id} on={on} />
        <Canh key={`${i}|${sai}|${kq?.dung}`} canh={kq ? undefined : "canh-hoc"} tuThe={kq ? (kq.dung ? "xong" : sai >= 2 ? "nghi" : "trong-loi") : "hoc"} gon
          tieu={kq ? tieuPhanHoi(kq) : "Rob nè!"}
          loi={!kq ? b.loiRob : kq.dung ? kq.khen || "Đúng rồi!" : kq.goiY || kq.moiNoiLai || "Chưa đúng — thử lại nhé, con làm được mà."}>
          {kq && !kq.dung ? <NutNghe chu={b.mauCau} conId={id} nguon="on_mau" checkpointId={on} nhan="Nghe lại câu mẫu" /> : null}
        </Canh>
        {kq ? <PhanHoi kq={kq} /> : null}
      </Man>
    </KeyboardAvoidingView>
  );
}
