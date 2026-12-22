// Đăng ký phụ huynh, bước 2: nhập mã 6 số đã gửi qua email (#293) → tạo tài khoản và vào app.
import { useState } from "react";
import { Platform, TextInput, View } from "react-native";
import { Redirect } from "expo-router";
import { docLuot, xinMa } from "@/lib/dang-ky-email";
import { usePhien } from "@/lib/phien";
import { BaoLoi, Chu, M, Man, Nut, useDemNguoc, useLam } from "@/lib/ui";

const SO = 6;
const WEB = Platform.OS === "web";

/** 6 ô số là hình vẽ; một ô nhập trong suốt phủ lên trên nhận chữ — gõ thì tự nhảy ô, dán hay tự điền cả 6 số đều được. */
function OMa({ ma, doi, xong }: { ma: string; doi: (v: string) => void; xong: () => void }) {
  const [chon, setChon] = useState(false);
  return (
    <View>
      <View style={{ flexDirection: "row", gap: 8 }} accessibilityElementsHidden importantForAccessibility="no-hide-descendants">
        {Array.from({ length: SO }, (_, i) => {
          const dang = chon && i === Math.min(ma.length, SO - 1);
          return (
            <View key={i} style={{ flex: 1, height: 56, borderRadius: 12, borderWidth: dang ? 2 : 1, borderColor: dang ? M.chinh : M.vienO,
              backgroundColor: M.the, alignItems: "center", justifyContent: "center" }}>
              <Chu kieu="b" co={24} style={{ fontVariant: ["tabular-nums"] }}>{ma[i] ?? ""}</Chu>
            </View>
          );
        })}
      </View>
      {/* Không đặt maxLength: dán «123 456» sẽ bị cắt mất số cuối trước khi lọc khoảng trắng. */}
      <TextInput
        value={ma} onChangeText={(v) => doi(v.replace(/[^0-9]/g, "").slice(0, SO))} onFocus={() => setChon(true)} onBlur={() => setChon(false)}
        autoFocus keyboardType="number-pad" autoComplete={WEB ? "off" : "one-time-code"} textContentType="oneTimeCode" caretHidden
        accessibilityLabel="Mã xác nhận 6 số" onSubmitEditing={xong} selectionColor="transparent"
        style={{ position: "absolute", top: 0, left: 0, right: 0, bottom: 0, color: "transparent", backgroundColor: "transparent", fontSize: 16,
          // Web (#305): ẩn hẳn ô thật để khung focus, vùng chọn, nền tự điền trình duyệt vẽ không phủ lên 6 ô. Native giữ nguyên để tự điền mã chạy.
          ...(WEB ? { opacity: 0 } : null) }}
      />
    </View>
  );
}

export default function XacThuc() {
  const { dangKyEmail } = usePhien();
  const [luot, setLuot] = useState(docLuot);
  const [ma, setMa] = useState("");
  const [daGuiLai, setDaGuiLai] = useState(false);
  const con = useDemNguoc(luot?.guiLaiLuc ?? null);
  const xn = useLam();
  const gl = useLam();
  if (!luot) return <Redirect href="/dang-ky" />;
  const xacNhan = () => {
    if (ma.length === SO && !xn.dangChay) { gl.setLoi(null); void xn.lam(() => dangKyEmail(luot.email, ma, luot.mk)); }
  };
  const guiLai = async () => {
    xn.setLoi(null);
    setDaGuiLai(false);
    if (await gl.lam(async () => setLuot(await xinMa(luot.email, luot.mk)))) { setMa(""); setDaGuiLai(true); }
  };
  return (
    <Man nenMem tieu="Nhập mã xác nhận" phu="Nhập 6 số Rob gửi qua email." lv="chi">
      <Chu co={16} mau={M.chu2}>Mã đã gửi tới <Chu kieu="sb" co={16}>{luot.email}</Chu></Chu>
      <OMa ma={ma} doi={setMa} xong={xacNhan} />
      <Chu co={14} mau={M.chu2}>Chưa thấy thư? Xem cả mục thư rác (Spam) nhé.</Chu>
      <BaoLoi loi={xn.loi ?? gl.loi} matMang={xn.loi ? xn.matMang : gl.matMang} />
      {daGuiLai && !xn.loi ? <Chu co={14} mau={M.ok}>Đã gửi mã mới. Mã cũ không dùng được nữa.</Chu> : null}
      <Nut chu="Xác nhận & Bắt đầu" dangChay={xn.dangChay} tat={ma.length < SO || gl.dangChay} bam={xacNhan} />
      <Nut loai="nhat" chu={con > 0 ? `Gửi lại mã sau ${con}s` : "Gửi lại mã"} dangChay={gl.dangChay} tat={con > 0 || xn.dangChay} bam={guiLai} />
    </Man>
  );
}
