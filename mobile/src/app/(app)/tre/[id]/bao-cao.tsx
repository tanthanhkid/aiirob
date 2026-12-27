// Báo cáo học tập tuần của một con (#285, #328, Bàn them-5pz70dea): số buổi, ba ô số, câu con nên ôn, từng buổi của mỗi khoá đang học,
// AI nhận xét tuần (Premium), nút học tiếp. Số liệu do máy chủ cộng (bao_cao.py), không gọi AI, mọi nhà xem được.
import { useState } from "react";
import { View } from "react-native";
import { router, useLocalSearchParams } from "expo-router";
import { goi, LoiApi, tiLe, tienDo, type BaoCao, type CauOn, type Con, type DanhGia } from "@/lib/api";
import { usePhien } from "@/lib/phien";
import { ThanhTienDo } from "@/lib/the-khoa";
import { BaoLoi, Chu, DangTai, dauThangSau, Icon, LoiThuLai, M, Man, moc, Nhan, Nhom, Nut, The, TinhTrang, TrongRong, useLam, useTai } from "@/lib/ui";
import { KetLuanBuoi } from "@/lib/xong-buoi-manh";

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

function OSo({ so, donVi, nhan, phu, mauPhu = M.chu3 }: { so: string; donVi?: string; nhan: string; phu: string; mauPhu?: string }) {
  return (
    <The style={{ flex: 1, minWidth: 0, paddingHorizontal: 8, paddingVertical: 12, alignItems: "center", gap: 2 }}>
      <View accessible accessibilityLabel={`${nhan}: ${so}${donVi ? ` ${donVi}` : ""}${phu ? `, ${phu}` : ""}`} style={{ alignItems: "center", gap: 2, alignSelf: "stretch" }}>
        <Chu kieu="b" co={20} dong={1} mau={M.chinhDam} style={{ fontVariant: ["tabular-nums"] }}>{so}{donVi ? <Chu kieu="sb" co={12} mau={M.chinhDam}> {donVi}</Chu> : null}</Chu>
        <Chu co={12} style={{ textAlign: "center" }}>{nhan}</Chu>
        {phu ? <Chu co={12} mau={mauPhu} style={{ textAlign: "center", fontVariant: ["tabular-nums"] }}>{phu}</Chu> : null}
      </View>
    </The>
  );
}

/** #328 Câu con nên ôn trong tuần: câu dài thì xuống dòng, nhãn «sai N lần» luôn nằm trọn ở bên phải. */
function CauNenOn({ ds, on }: { ds: CauOn[]; /** Mở lượt ôn; không có = máy chủ chưa có đường ôn, không hiện nút. */ on?: () => void }) {
  return (
    <The thu={1} style={{ paddingVertical: 16 }}>
      <Chu kieu="b" co={16}>Câu con nên ôn</Chu>
      {ds.map((c, i) => {
        const nhan = c.noiLai ? `sai ${c.noiLai} lần` : "cần ôn thêm";
        return (
          <View key={`${c.ma}|${c.id}|${i}`} accessible accessibilityLabel={`${c.cau} ${nhan}`}
            style={{ flexDirection: "row", alignItems: "center", gap: 12, paddingVertical: 12, borderTopWidth: i ? 1 : 0, borderTopColor: M.vien }}>
            <Chu style={{ flex: 1, minWidth: 0 }}>{c.cau}</Chu>
            <View style={{ flexShrink: 0 }}><Nhan chu={nhan} loai="canh" /></View>
          </View>
        );
      })}
      {on ? <View style={{ marginTop: 8 }}><Nut loai="vienTim" chu={`Ôn ${ds.length} câu này`} bam={on} /></View> : null}
    </The>
  );
}

function KhoiKhoa({ k, thu }: { k: BaoCao["khoa"][number]; thu: number }) {
  const ds = k.buoiCuaKhoa;
  const xong = ds?.filter((b) => b.trangThai === "xong").length ?? 0;
  const dang = ds?.find((b) => b.trangThai === "sap-hoc");
  const pt = Math.round((ds ? xong / Math.max(1, ds.length) : tiLe(k)) * 100);
  return (
    <The thu={thu} style={{ paddingVertical: 16, gap: 12 }}>
      <View style={{ gap: 4 }}>
        <Chu kieu="b" co={16} dong={2}>{k.ten}</Chu>
        <Chu co={14} mau={M.chu2} style={{ fontVariant: ["tabular-nums"] }}>
          {ds ? (dang ? `Buổi ${dang.so}/${ds.length}` : `Xong ${ds.length}/${ds.length}`) : tienDo(k)} · {pt}%
        </Chu>
      </View>
      <ThanhTienDo k={ds ? { ...k, ngayXong: xong, soNgay: ds.length } : k} nhan={`Tiến độ khoá ${k.ten}`} />
      {ds?.map((b) => (
        <View key={b.so} accessible style={{ flexDirection: "row", alignItems: "center", gap: 8, minHeight: 28 }}>
          <View style={{ width: 20 }}>{b.trangThai === "xong" ? <Icon ten="tick" mau={M.ok} co={18} /> : null}</View>
          <Chu co={14} dong={1} mau={b.trangThai === "chua-mo" ? M.chu3 : M.chu} style={{ flex: 1 }}>Buổi {b.so}{b.chuDe ? `: ${b.chuDe}` : ""}</Chu>
          <Chu co={12} kieu={b.trangThai === "sap-hoc" ? "sb" : undefined} mau={b.trangThai === "sap-hoc" ? M.chinhDam : M.chu3} style={{ fontVariant: ["tabular-nums"] }}>
            {b.trangThai === "xong" ? `Xong${b.diem === null ? "" : ` · ${b.diem} điểm`}` : b.trangThai === "sap-hoc" ? "Sắp học" : "Chưa mở"}
          </Chu>
        </View>
      ))}
    </The>
  );
}

export default function BaoCaoHocTap() {
  const { id } = useLocalSearchParams<{ id: string }>();
  const { cauHinh } = usePhien();
  const { d, loi, matMang, tai, dangTai } = useTai(async () => {
    const [bc, gd] = await Promise.all([goi<BaoCao>(`con/${id}/bao-cao`), goi<{ con: Con[] }>("gia-dinh")]);
    return { bc, con: gd.con.find((x) => x.id === id) };
  });
  if (!d) return <Man>{loi ? <LoiThuLai loi={loi} tai={tai} matMang={matMang} /> : <DangTai />}</Man>;
  const { bc, con } = d;
  if (!con) return <Man><BaoLoi loi="Không thấy hồ sơ này." /></Man>;
  const t = bc.tuan, nx = bc.nhanXet;
  const khongPhut = t.soBuoi > 0 && t.buoiThieuPhut === t.soBuoi, khongDiem = t.soBuoi > 0 && t.buoiThieuDiem === t.soBuoi;   // #307: không đo được ≠ 0
  const moi = t.dungLanDau != null, on = t.cauOn ?? [];                             // #328; máy chủ cũ: giữ ô «Đúng câu mẫu» và thẻ nhận xét
  const gan = bc.khoa.find((k) => k.ma === bc.chon) ?? bc.khoa[0];
  const ke = gan?.buoiCuaKhoa?.find((b) => b.trangThai === "sap-hoc");
  const xong = !!gan && (gan.buoiCuaKhoa ? !ke : gan.xong);
  const nut = xong ? "Ôn lại" : ke ? `Cùng con học Buổi ${ke.so}` : "Cùng con học tiếp";
  const dong = nx ? [
    ["Điểm tốt:", nx.diemTot.length ? `Nhớ nhanh ${nx.diemTot.map((c) => `«${c}»`).join(", ")}` : ""],
    ["Cần rèn thêm:", nx.canRen.map((c) => `«${c}»`).join(", ")],
    ["Phụ huynh thử:", nx.baMeThu],
  ].filter(([, chu]) => chu) : [];
  return (
    <Man tai={tai} dangTai={dangTai} tieu="Báo cáo học tập" phu={[con.ten, ...con.lop.map((l) => l.ten)].join(" · ")}
      day={gan ? <Nut chu={nut} bam={() => router.push(`/tre/${id}/hoc?khoa=${encodeURIComponent(gan.ma)}`)} /> : undefined}>
      <View style={{ flexDirection: "row", flexWrap: "wrap", justifyContent: "space-between", alignItems: "center", gap: 8 }}>
        <Chu kieu="sb" co={16}>Tuần này (Thứ 2 — CN)</Chu>
        <Chu kieu="b" co={16} mau={M.chinhDam} style={{ fontVariant: ["tabular-nums"] }}>{t.soBuoi} buổi xong</Chu>
      </View>
      <View style={{ flexDirection: "row", gap: 8, alignItems: "stretch" }}>
        <OSo so={`${t.diemTong}`} nhan="Điểm thưởng" phu={khongDiem ? "Tuần này: —" : `+${t.diem} tuần này`} />
        {moi ? (
          <OSo so={t.soMuc ? `${t.dungLanDau}/${t.soMuc}` : "–"} nhan="Đúng lần đầu" phu={on.length ? `Cần ôn ${on.length} câu` : t.tuTin ?? "Chưa có"}
            mauPhu={on.length ? M.canh : t.tuTin ? M.ok : undefined} />
        ) : <OSo so={t.soMuc ? `${Math.round((t.soXong / t.soMuc) * 100)}%` : "–"} nhan="Đúng câu mẫu" phu={t.tuTin ?? "Chưa có"} />}
        <OSo so={khongPhut ? "—" : `${t.phut}`} donVi={khongPhut ? undefined : "phút"} nhan="Thời gian học" phu={t.buoi ? `Buổi ${t.buoi}` : `${t.soBuoi} buổi`} />
      </View>
      {moi && nx?.ketLuan ? (
        <The thu={1} style={{ paddingVertical: 16, gap: 8 }}>
          <Chu kieu="b" co={16}>Nói chuyện với Rob · Buổi {nx.buoi}{bc.khoa.length > 1 ? ` · ${nx.khoa}` : ""}</Chu>
          <KetLuanBuoi kl={nx.ketLuan} />
        </The>
      ) : null}
      {moi && on.length ? <CauNenOn ds={on} on={t.onDuoc
        ? () => router.push({ pathname: "/tre/[id]/on-cau", params: { id, cau: JSON.stringify(on.map(({ ma, id: cau }) => ({ ma, id: cau }))) } }) : undefined} /> : moi && t.soMuc && t.dungLanDau === t.soMuc && nx?.ketLuan?.ketQua !== "can_on" ? (
        <The thu={1} style={{ paddingVertical: 16 }}><Chu>Tuần này con nói đúng hết ngay lần đầu.</Chu></The>
      ) : nx && !moi ? (
        <The thu={1} style={{ paddingVertical: 16, gap: 8 }}>
          <Chu kieu="b" co={16}>Nhận xét từ Rob · Sau Buổi {nx.buoi}{bc.khoa.length > 1 ? ` · ${nx.khoa}` : ""}</Chu>
          <Chu co={16} style={{ lineHeight: 22 }}>“{nx.chu}”</Chu>
          {dong.map(([dau, chu]) => (
            <Chu key={dau} co={14} mau={M.chu2}><Chu kieu="sb" co={14}>{dau}</Chu> {chu}</Chu>
          ))}
        </The>
      ) : gan && !t.soBuoi ? (
        <The style={{ paddingVertical: 16 }}>
          <Chu co={16} mau={M.chu2}>Tuần này {con.ten} chưa xong buổi nào. Bấm «{nut}» để bắt đầu.</Chu>
        </The>
      ) : null}
      {bc.khoa.length ? <Nhom tieu="Tiến độ khoá" /> : (
        <TrongRong chu={`${con.ten} chưa chọn khoá. Chọn khoá để bắt đầu học.`}>
          <Nut chu="Chọn khoá" bam={() => router.push(`/tre/${id}/khoa`)} />
        </TrongRong>
      )}
      {bc.khoa.map((k, i) => <KhoiKhoa key={k.ma} k={k} thu={i + 2} />)}
      {cauHinh?.aiDanhGia ? <AiNhanXet id={con.id} ten={con.ten} /> : null}
    </Man>
  );
}
