// Sửa hồ sơ con (#284, Bàn them-g1uiw4e0): hình đại diện vui + tên Rob gọi con. Chưa bấm «Lưu thay đổi» thì không có gì đổi.
// Ô 📷 «ảnh thật» trên Bàn CHƯA làm (chờ quyết việc lưu ảnh của trẻ); chỗ đó là ô chữ cái đầu để bỏ hình đã chọn.
import { useEffect, useState } from "react";
import { Alert, KeyboardAvoidingView, Platform, Pressable, View } from "react-native";
import { router, useLocalSearchParams, usePreventRemove } from "expo-router";
import { goi, type Con } from "@/lib/api";
import { mauCon } from "@/lib/the-con";
import { Avt, BaoLoi, Chu, DangTai, LoiThuLai, M, Man, Nhom, Nut, ONhap, useLam, useTai } from "@/lib/ui";

/** Khớp `kho.AVATAR_CON`. */
const HINH = [["", "Chữ cái đầu"], ["👧", "Bạn gái"], ["🐱", "Mèo"], ["🐰", "Thỏ"], ["⭐", "Ngôi sao"]] as const;

/** Rời màn khi chưa lưu — web không có Alert nhiều nút ⇒ window.confirm. */
function hoiBo(bo: () => void) {
  if (Platform.OS === "web") { if (globalThis.confirm?.("Bỏ thay đổi chưa lưu?")) bo(); return; }
  Alert.alert("Bỏ thay đổi chưa lưu?", undefined, [{ text: "Sửa tiếp", style: "cancel" }, { text: "Bỏ", style: "destructive", onPress: bo }]);
}

function Form({ c, mau }: { c: Con; mau: string }) {
  const [ten, setTen] = useState(c.ten);
  const [avatar, setAvatar] = useState(c.avatar ?? "");
  const [daLuu, setDaLuu] = useState(false);
  const { lam, loi, matMang, dangChay, setLoi } = useLam();
  const gon = ten.trim().replace(/\s+/g, " ");
  const doi = gon !== c.ten || avatar !== (c.avatar ?? "");
  usePreventRemove(doi && !daLuu, ({ repeat }) => hoiBo(repeat));
  useEffect(() => { if (daLuu) { if (router.canGoBack()) router.back(); else router.replace(`/tre/${c.id}`); } }, [daLuu, c.id]);
  const luu = () => {
    if (!gon || !doi || dangChay) return;
    void lam(async () => {
      await goi(`con/${c.id}/ho-so`, { ...(gon !== c.ten ? { ten: gon } : {}), ...(avatar !== (c.avatar ?? "") ? { avatar } : {}) });
      setDaLuu(true);
    });
  };
  return (
    <KeyboardAvoidingView style={{ flex: 1 }} behavior={Platform.OS === "ios" ? "padding" : undefined} keyboardVerticalOffset={Platform.OS === "ios" ? 100 : 0}>
      <Man tieu={`Sửa hồ sơ ${c.ten}`} day={<Nut chu="Lưu thay đổi" tat={!gon || !doi} dangChay={dangChay} bam={luu} />}>
        <View style={{ alignItems: "center", paddingVertical: 8 }}><Avt ten={gon || c.ten} mau={mau} co={96} avatar={avatar} /></View>
        <Nhom tieu="Chọn hình đại diện vui nhộn" />
        <View style={{ flexDirection: "row", justifyContent: "space-between", maxWidth: 360 }} accessibilityRole="radiogroup">
          {HINH.map(([h, ten_]) => {
            const chon = h === avatar;
            return (
              <Pressable key={ten_} onPress={() => setAvatar(h)} accessibilityRole="radio" accessibilityLabel={ten_} accessibilityState={{ checked: chon, selected: chon }}
                style={({ pressed }) => [{ width: 52, height: 52, borderRadius: 26, borderWidth: chon ? 3 : 1, borderColor: chon ? M.chinh : M.vien2, backgroundColor: M.the,
                  alignItems: "center", justifyContent: "center" }, pressed && { opacity: 0.7 }]}>
                <Avt ten={gon || c.ten} mau={mau} co={40} avatar={h} />
              </Pressable>
            );
          })}
        </View>
        <ONhap nhan="Tên hiển thị của con" value={ten} onChangeText={(t) => { setTen(t); setLoi(null); }} maxLength={60} onSubmitEditing={luu} />
        {gon ? <Chu co={14} mau={M.chu3}>Tên thân mật giúp Rob gọi con thân thiện trong từng buổi học.</Chu> : <BaoLoi loi="Cần nhập tên con." />}
        <BaoLoi loi={loi} matMang={matMang} />
      </Man>
    </KeyboardAvoidingView>
  );
}

export default function SuaHoSo() {
  const { id } = useLocalSearchParams<{ id: string }>();
  const { d, loi, matMang, tai } = useTai(() => goi<{ con: Con[] }>("gia-dinh"));
  if (!d) return <Man>{loi ? <LoiThuLai loi={loi} tai={tai} matMang={matMang} /> : <DangTai />}</Man>;
  const i = d.con.findIndex((x) => x.id === id);
  if (i < 0) return <Man><BaoLoi loi="Không thấy hồ sơ này." /></Man>;
  return <Form key={id} c={d.con[i]} mau={mauCon(i)} />;
}
