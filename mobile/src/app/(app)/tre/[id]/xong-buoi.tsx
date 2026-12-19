// #249 Xong buổi / Xong cả khoá của chế độ nói chuyện với Rob — theo bàn aiirob-figma «Con học hằng ngày» (Xong buổi hôm nay · Xong cả khoá).
//   - Xong buổi: điểm buổi (= 10 × mục tiêu), x/y mục tiêu, thời gian nói (CHỈ hiện ở màn này), số lần hỏi Rob, Rob nhận xét 1–2 câu,
//     «Câu hay nhất của con» (câu đúng dài nhất con tự nói thêm; không có thì ẨN thẻ), tên buổi sau.
//   - Xong cả khoá (sau buổi cuối): tổng buổi / mục tiêu / điểm, Rob nhận xét cả khoá, «Chọn khoá tiếp theo».
// Trang học tự mở màn này MỘT lần khi có tổng kết chưa xem (`xongBuoiMoi`); mở là đánh dấu đã xem. Nhận xét cho Ba Mẹ (AI) ở #251: màn này nhờ máy chủ viết sẵn, Ba Mẹ xem ở Hồ sơ con → buổi.
import { useEffect, useRef, useState } from "react";
import { Pressable, View } from "react-native";
import { router, Stack, useLocalSearchParams } from "expo-router";
import { goi, type XongBuoi } from "@/lib/api";
import { NutTo } from "@/lib/bai-tap";
import { Chu, DangTai, Icon, LoiThuLai, M, Man, Nhom, Rob, The, useTai } from "@/lib/ui";

export default function ManXongBuoi() {
  const { id } = useLocalSearchParams<{ id: string }>();
  const { d, loi, matMang, tai } = useTai(() => goi<XongBuoi>(`con/${id}/hoc/xong-buoi`));
  const [xemKhoa, setXemKhoa] = useState(false);
  const daDanh = useRef(false);
  const tk = d?.tongKet ?? null;
  useEffect(() => {                 // mở là đã xem: quay lại trang học không tự mở lần nữa (lỗi mạng thì lần sau mở lại, không sao)
    if (!tk || tk.daXem || daDanh.current) return;
    daDanh.current = true;
    goi(`con/${id}/hoc/xong-buoi`, { buoi: tk.buoi }).catch(() => { daDanh.current = false; });
  }, [tk, id]);
  const daViet = useRef("");
  useEffect(() => {                 // #251: nhờ máy chủ viết sẵn «Rob nhận xét» cho Ba Mẹ ngay khi xong buổi (không chờ, lỗi thì Ba Mẹ mở sẽ viết)
    if (!tk?.ma || daViet.current === tk.ma) return;
    daViet.current = tk.ma;
    goi(`con/${id}/buoi-noi/${tk.ma}`).catch(() => {});
  }, [tk, id]);

  const ve = () => (router.canGoBack() ? router.back() : router.replace(`/tre/${id}/hoc`));
  const dong = (
    <Pressable onPress={ve} accessibilityRole="button" accessibilityLabel="Đóng, về trang học" hitSlop={8}
      style={{ minWidth: 44, minHeight: 44, alignItems: "center", justifyContent: "center" }}>
      <Icon ten="x" mau={M.chu} co={24} />
    </Pressable>
  );

  if (!d || !tk) {
    return (
      <Man>
        <Stack.Screen options={{ title: "" }} />
        {loi ? <LoiThuLai loi={loi} tai={tai} matMang={matMang} /> : d ? <Chu mau={M.chu2}>Con chưa xong buổi nói chuyện nào.</Chu> : <DangTai />}
      </Man>
    );
  }

  // ---------------------------------------------------------------- Xong cả khoá
  if (xemKhoa && d.khoa) {
    const k = d.khoa;
    return (
      <Man day={
        <View style={{ gap: 8 }}>
          <NutTo chu="Chọn khoá tiếp theo" ic="phai" bam={() => router.replace(`/tre/${id}/khoa`)} />
          <NutTo chu="Về trang học" loai="vien" bam={ve} />
        </View>
      }>
        <Stack.Screen options={{ title: "Xong cả khoá!", headerLeft: () => dong }} />
        <Chu co={14} mau={M.chu3}>{k.ten} · {tk.tong}/{tk.tong} buổi</Chu>
        <The style={{ alignItems: "center", gap: 8, paddingVertical: 24, backgroundColor: M.chinhSoft }}>
          <Rob ten="sao" co={112} />
          <Chu kieu="b" co={24} style={{ textAlign: "center" }}>Con học xong cả khoá rồi!</Chu>
          <Chu co={16} mau={M.chu2} style={{ textAlign: "center" }}>{k.buoi} buổi nói chuyện với Rob. Ba Mẹ khen con một tiếng nha!</Chu>
        </The>
        <View style={{ flexDirection: "row", gap: 8 }}>
          <So so={k.buoi} nhan="buổi" />
          <So so={k.mucTieu} nhan="mục tiêu" />
          <So so={k.diem} nhan="điểm" />
        </View>
        <The style={{ gap: 8 }}>
          <Nhom tieu="Rob nhận xét cả khoá" />
          <Chu co={16} style={{ lineHeight: 24 }}>{k.nhanXet}</Chu>
        </The>
      </Man>
    );
  }

  // ---------------------------------------------------------------- Xong buổi
  const sau = tk.buoiSau;
  return (
    <Man day={
      <View style={{ gap: 8 }}>
        {sau ? <Chu co={14} mau={M.chu3} style={{ textAlign: "center" }}>Buổi sau: Buổi {sau.so}{sau.chuDe ? ` · ${sau.chuDe}` : ""}</Chu> : null}
        {d.khoa ? <NutTo chu="Xem cả khoá" ic="phai" bam={() => setXemKhoa(true)} /> : <NutTo chu="Về trang học" ic="phai" bam={ve} />}
      </View>
    }>
      <Stack.Screen options={{ title: `Xong buổi ${tk.buoi} rồi!`, headerLeft: () => dong }} />
      {tk.chuDe ? <Chu co={14} mau={M.chu3}>{tk.chuDe}</Chu> : null}
      <The style={{ flexDirection: "row", alignItems: "center", gap: 12 }}>
        <Rob ten="sao" co={80} />
        <View style={{ flex: 1, gap: 4 }}>
          <Chu kieu="b" co={24}>Giỏi quá!</Chu>
          <Chu co={16} mau={M.chu2}>Hôm nay con được <Chu kieu="b" co={16}>+{tk.diem} điểm</Chu></Chu>
        </View>
      </The>
      <View style={{ flexDirection: "row", gap: 8 }}>
        <So so={`${tk.soXong}/${tk.soMuc}`} nhan="mục tiêu" />
        <So so={`${tk.phut} phút`} nhan="nói chuyện" />
        <So so={tk.hoiRob} nhan="lần hỏi Rob" />
      </View>
      <The style={{ gap: 8 }}>
        <Nhom tieu="Rob nhận xét" />
        <Chu co={16} style={{ lineHeight: 24 }}>{tk.nhanXet}</Chu>
      </The>
      {tk.cauHay ? (
        <The style={{ gap: 4, borderWidth: 1.5, borderColor: M.chinhSang }}>
          <Nhom tieu="Câu hay nhất của con" />
          <Chu kieu="b" co={20} style={{ lineHeight: 28 }}>“{tk.cauHay}”</Chu>
          <Chu co={14} mau={M.chu2}>Con tự nói thêm, Rob chưa dạy câu này</Chu>
        </The>
      ) : null}
    </Man>
  );
}

/** Ô số liệu: số to + nhãn nhỏ. Ba ô chia đều hàng; máy 320 thì chữ số tự co (không cắt). */
function So({ so, nhan }: { so: number | string; nhan: string }) {
  return (
    <The style={{ flex: 1, alignItems: "center", gap: 4, paddingHorizontal: 8, paddingVertical: 12 }}>
      <View accessible accessibilityLabel={`${so} ${nhan}`} style={{ alignItems: "center", gap: 4 }}>
        <Chu kieu="b" co={24} style={{ fontVariant: ["tabular-nums"], textAlign: "center" }}>{so}</Chu>
        <Chu co={14} mau={M.chu2} style={{ textAlign: "center" }}>{nhan}</Chu>
      </View>
    </The>
  );
}
