// Hồ sơ một con: thẻ «<con> đang học N khoá» (#276 — mỗi khoá một dòng tiến độ + nút «Học», ô «+ Thêm khoá học»), các buổi nói chuyện với Rob (#251),
// AI nhận xét tuần (Premium), các khoá đã học,
// lớp + nhập mã lớp. Câu học để dán vào ChatGPT/Claude là tuỳ chọn phụ, gập dưới «Học cùng ChatGPT/Claude».
import { useState } from "react";
import { View } from "react-native";
import { router, useLocalSearchParams } from "expo-router";
import { buoiCua, dangHocCua, goi, LoiApi, tienDo, truoc, type BuoiNoiTom, type Con, type DanhGia } from "@/lib/api";
import { DongKhoa, OThem } from "@/lib/the-khoa";
import { khiVui } from "@/lib/ho-tro";
import { usePhien } from "@/lib/phien";
import { NutChep } from "@/lib/chep";
import { BaoLoi, Chu, DangTai, Dong, LoiThuLai, M, Man, Nhan, Nhom, Nut, ONhap, The, useLam, useTai, dauThangSau, moc, TinhTrang } from "@/lib/ui";

/** Liên kết AiiGrow (app thưởng của Ba Mẹ): dán mã «<mã gia đình>.<mã con>» lấy ở hồ sơ Con trong AiiGrow ⇒ con học đạt
 * một buổi / phần / ngày thì máy chủ tự báo AiiGrow cộng điểm thưởng (aiigrow_webhook.py). Lỗi tải thì ẩn cả mục. */
function LienKetAiiGrow({ id, ten }: { id: string; ten: string }) {
  const { d, tai } = useTai(() => goi<{ ma: string | null }>(`con/${id}/aiigrow`));
  const [ma, setMa] = useState("");
  const { lam, loi, dangChay } = useLam();
  if (!d) return null;
  const luu = (gt: string) => lam(async () => { await goi(`con/${id}/aiigrow`, { ma: gt }); setMa(""); await tai(); });
  return (
    <>
      <Nhom tieu="Liên kết AiiGrow" />
      <The thu={4} style={{ paddingVertical: 16, gap: 12 }}>
        {d.ma ? (
          <>
            <Nhan chu="Đã liên kết" />
            <Chu co={14} mau={M.chu2}>Mỗi buổi {ten} học đạt, AiiGrow tự cộng điểm thưởng cho {ten}.</Chu>
            <Chu co={12} mau={M.chu3} style={{ fontVariant: ["tabular-nums"] }}>{d.ma}</Chu>
          </>
        ) : (
          <Chu co={14} mau={M.chu2}>Nhà dùng app AiiGrow? Dán mã liên kết ở hồ sơ {ten} trong AiiGrow (mục «Liên kết AiiRob») để bài học đạt tự cộng điểm thưởng.</Chu>
        )}
        <ONhap nhan={d.ma ? "Đổi mã liên kết AiiGrow" : "Mã liên kết AiiGrow"} value={ma} onChangeText={setMa} autoCapitalize="none" autoCorrect={false} maxLength={90} placeholder="VD: 3f9a1c….c1d2e3…" />
        <BaoLoi loi={loi} />
        <Nut loai="vien" chu={d.ma ? "Lưu mã mới" : "Liên kết"} tat={!/^[^.\s]+\.[^.\s]+$/.test(ma.trim())} dangChay={dangChay} bam={() => luu(ma.trim())} />
        {d.ma ? <Nut loai="nhat" chu="Bỏ liên kết" bam={() => luu("")} /> : null}
      </The>
    </>
  );
}

/** #251 Các buổi con nói chuyện với Rob — bấm một buổi xem câu con nói + Rob nhận xét. Không có buổi nào / lỗi tải thì ẩn cả mục. */
function BuoiNoiChuyen({ id }: { id: string }) {
  const { d } = useTai(() => goi<{ khoa: string | null; buoi: BuoiNoiTom[] }>(`con/${id}/buoi-noi`));
  if (!d?.buoi.length) return null;
  const ds = d.buoi.slice(0, 10);
  return (
    <>
      <Nhom tieu="Con nói chuyện với Rob" />
      <The thu={1}>
        {ds.map((b, i) => (
          <Dong key={b.ma} ic="chat" tieu={`Buổi ${b.buoi}${b.chuDe ? ` · ${b.chuDe}` : ""}`}
            phu={`${truoc(b.luc)} · ${b.phut} phút · nói được ${b.soXong}/${b.soMuc}`} bam={() => router.push(`/tre/${id}/buoi/${b.ma}`)} cuoi={i === ds.length - 1} />
        ))}
      </The>
    </>
  );
}

/** Chỉ gọi khi phụ huynh bấm (mỗi lần tạo mới tốn một lượt/tháng); trong tuần bấm lại trả bản đã lưu. */
function AiNhanXet({ id, ten }: { id: string; ten: string }) {
  const [dg, setDg] = useState<DanhGia | null>(null);
  const [canGoi, setCanGoi] = useState(false);
  const { lam, loi, dangChay } = useLam();
  const xem = (lamMoi: boolean) => lam(async () => {
    try {
      setDg(await goi<DanhGia>(`con/${id}/danh-gia`, lamMoi ? { lamMoi } : undefined));
    } catch (e) {
      if (e instanceof LoiApi && e.ma === "can_premium") setCanGoi(true);
      throw e;
    }
  });
  return (
    <>
      <Nhom tieu="AI nhận xét tuần" />
      <The thu={1} style={{ paddingVertical: 16, gap: 12 }}>
        {dg ? (
          <>
            <Chu co={16} style={{ lineHeight: 22 }}>{dg.vanBan}</Chu>
            <Chu co={12} mau={M.chu3}>Tuần {dg.tuan.split("-W")[1]}</Chu>
            {dg.luotCon <= 0 ? (
              <TinhTrang lv="cho" so={dg.luotThang ? `0/${dg.luotThang} lượt` : "0 lượt còn lại"} chu="Đã dùng hết lượt AI viết lại nhận xét tháng này — nhận xét trên vẫn xem được." ngay={`Làm mới ${moc(dg.lamMoi ?? dauThangSau())}`} />
            ) : <Chu co={12} mau={M.chu3} style={{ fontVariant: ["tabular-nums"] }}>Còn {dg.luotCon} lượt viết lại · làm mới {moc(dg.lamMoi ?? dauThangSau())}</Chu>}
          </>
        ) : (
          <Chu co={14} mau={M.chu2}>AI đọc số liệu học tuần này của {ten} rồi gợi ý việc bố mẹ làm được. Gói Premium.</Chu>
        )}
        <BaoLoi loi={loi} />
        {canGoi ? <Nut loai="vien" chu="Xem gói Premium" bam={() => router.push("/goi")} />
          : <Nut loai="vien" chu={dg ? "Viết lại nhận xét" : "Xem nhận xét tuần này"} tat={!!dg && dg.luotCon <= 0} dangChay={dangChay} bam={() => xem(!!dg)} />}
      </The>
    </>
  );
}

export default function HoSoCon() {
  const { id } = useLocalSearchParams<{ id: string }>();
  const { d, loi, matMang, tai, dangTai } = useTai(() => goi<{ con: Con[] }>("gia-dinh"));
  const [maLop, setMaLop] = useState("");
  const [daVao, setDaVao] = useState(false);
  const [moAi, setMoAi] = useState(false);
  const { lam, loi: loiLop, dangChay } = useLam();
  const { cauHinh } = usePhien();
  if (!d) return <Man>{loi ? <LoiThuLai loi={loi} tai={tai} matMang={matMang} /> : <DangTai />}</Man>;
  const c = d.con.find((x) => x.id === id);
  if (!c) return <Man><BaoLoi loi="Không thấy hồ sơ này." /></Man>;
  const dang = dangHocCua(c);
  const xong = dang.length > 0 && dang.every((k) => k.xong);
  const khac = c.khoa.filter((k) => k.daHoc && !dang.some((x) => x.ma === k.ma));
  const nhanTen = [...c.lop.map((l) => l.ten), dang.length ? `Đang học ${dang.length} khoá` : ""].filter(Boolean).join(" · ");
  const hoc = (ma: string) => router.push(`/tre/${id}/hoc?khoa=${encodeURIComponent(ma)}`);
  return (
    <Man tai={tai} dangTai={dangTai} lv={xong ? "sao" : "hoc"} canh={xong ? "canh-diem" : "canh-tien-do"} tieu={c.ten}
      phu={nhanTen || (c.lanCuoi ? `Học lần cuối ${truoc(c.lanCuoi)}` : "Chưa học buổi nào")}>
      <Nut loai="vien" chu="Sửa hồ sơ" nhanDoc={`Sửa hồ sơ ${c.ten}`} ic="nguoi" bam={() => router.push(`/tre/${id}/sua`)} />
      {dang.length ? (
        <The thu={0} style={{ paddingVertical: 16, gap: 16 }}>
          <Nhom tieu={`${c.ten} đang học ${dang.length} khoá`} />
          {dang.map((k) => (
            <DongKhoa key={k.ma} k={k} phu={k.xong ? buoiCua(k) : `${buoiCua(k)} · ${k.daHoc ? (k.buoi ? "15 phút/buổi" : "đang học") : "mới thêm"}`}
              phai={<Nut chu={k.xong ? "Ôn" : "Học"} nhanDoc={`${c.ten} học ${k.ten}`} bam={() => hoc(k.ma)} />} />
          ))}
          <OThem chu="Thêm khoá học" bam={() => router.push(`/tre/${id}/khoa`)} />
        </The>
      ) : (
        <>
          <The style={{ paddingVertical: 16 }}>
            <Chu co={16} mau={M.chu2}>{c.khoa.length ? `${c.ten} chưa chọn khoá. Chọn một khoá để bắt đầu.` : "Chưa có khoá. Nhập mã lớp thầy cô đưa, hoặc nhắn AiiLab."}</Chu>
          </The>
          {c.khoa.length ? <Nut chu={`Chọn khoá cho ${c.ten}`} bam={() => router.push(`/tre/${id}/khoa`)} /> : null}
        </>
      )}
      <BuoiNoiChuyen id={c.id} />
      {cauHinh?.aiDanhGia ? <AiNhanXet id={c.id} ten={c.ten} /> : null}
      {khac.length ? (
        <>
          <Nhom tieu="Đã học" />
          <The thu={1}>
            {khac.map((k, i) => <Dong key={k.ma} ic="sach" tieu={k.ten} phu={tienDo(k)} cuoi={i === khac.length - 1} />)}
          </The>
        </>
      ) : null}
      {c.cauHoc ? (
        <>
          <Nhom tieu="Học cùng ChatGPT/Claude" />
          <The thu={2} style={{ paddingVertical: 16, gap: 12 }}>
            {moAi ? (
              <>
                <NutChep chu={c.cauHoc} nhan={`Chép câu học cho ${c.ten}`} hien chiaSe />
                <Chu co={12} mau={M.chu3}>Nhà đã dùng ChatGPT hoặc Claude thì dán câu này vào đó — con học tiếp đúng bài, tiến độ vẫn chung với app.</Chu>
                <Nut loai="nhat" chu="Cách kết nối ChatGPT/Claude" bam={() => router.push("/ket-noi")} />
              </>
            ) : (
              <Dong ic="lap_lanh" tieu="Tuỳ chọn thêm" phu="Con có thể học tiếp trong ChatGPT hoặc Claude của gia đình" bam={() => setMoAi(true)} cuoi />
            )}
          </The>
        </>
      ) : null}
      <Nhom tieu="Lớp" />
      <The thu={3} style={{ paddingVertical: 16, gap: 12 }}>
        {c.lop.length ? <Chu kieu="sb">{c.lop.map((l) => l.ten).join(" · ")}</Chu> : <Chu co={14} mau={M.chu3}>Chưa vào lớp nào.</Chu>}
        <ONhap nhan={`Mã lớp thầy cô đưa cho ${c.ten}`} value={maLop} onChangeText={(t) => { setMaLop(t.toUpperCase()); setDaVao(false); }} autoCapitalize="characters" autoCorrect={false} maxLength={20} placeholder="VD: ABCD-EFGH" />
        <BaoLoi loi={loiLop} />
        {daVao ? <Nhan chu="Đã vào lớp — giáo viên lớp sẽ thấy tiến độ" /> : null}
        <Nut loai="vien" chu="Vào lớp" tat={maLop.trim().length < 4} dangChay={dangChay}
          bam={() => lam(async () => { await goi(`con/${id}/lop`, { maLop: maLop.trim() }); setMaLop(""); setDaVao(true); void tai(); void khiVui(); })} />
      </The>
      <LienKetAiiGrow id={c.id} ten={c.ten} />
    </Man>
  );
}
