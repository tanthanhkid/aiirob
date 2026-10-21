// Học cùng ChatGPT/Claude — đường PHỤ (từ 20/10 con học chính ngay trong app, con/[id]/hoc.tsx). Mở từ Cài đặt / hồ sơ con.
// Trạng thái + các bước thêm AiiRob vào ChatGPT/Claude (cùng câu chữ trang_onboard.CONG_CU) + câu chào để thử.
import { useState } from "react";
import { View } from "react-native";
import { goi, type Toi } from "@/lib/api";
import { NutChep } from "@/lib/chep";
import { CanGiup } from "@/lib/nut-ho-tro";
import { usePhien } from "@/lib/phien";
import { ChonMot, Chu, DangTai, LoiThuLai, M, Man, Nhan, Nhom, The, useTai } from "@/lib/ui";

type CongCu = "chatgpt" | "claude";
const TEN: Record<CongCu, string> = { chatgpt: "ChatGPT", claude: "Claude" };
const CAU_CHAO: Record<CongCu, string> = {
  chatgpt: "Dùng AiiRob giúp mình: chào AiiRob, kiểm tra xem mình đã kết nối được chưa và cho mình biết mình đang học khoá nào.",
  claude: "Dùng công cụ AiiRob giúp mình: chào AiiRob, kiểm tra xem mình đã kết nối được chưa và cho mình biết mình đang học khoá nào.",
};
const BUOC: Record<CongCu, { tieu: string; chu: string; chep?: "mcp" | "chao" }[]> = {
  chatgpt: [
    { tieu: "Mở cài đặt ứng dụng", chu: "Trên máy tính, mở chatgpt.com → bấm tên bạn (góc dưới trái) → Cài đặt → Ứng dụng (Settings → Apps). Không thấy nút Tạo thì bật Developer mode ở mục Nâng cao." },
    { tieu: "Tạo ứng dụng AiiRob", chu: "Bấm Tạo (Create). Tên: AiiRob. Ô địa chỉ máy chủ (MCP Server URL) dán địa chỉ dưới đây. Xác thực chọn OAuth, tích ô «Tôi hiểu…» rồi bấm Tạo.", chep: "mcp" },
    { tieu: "Đăng nhập AiiRob", chu: "ChatGPT mở trang đăng nhập AiiRob: gõ tên đăng nhập + mật khẩu của anh chị → Tiếp tục. Quay về ChatGPT, mở chat mới, bấm + → chọn AiiRob, rồi dán câu này:", chep: "chao" },
  ],
  claude: [
    { tieu: "Mở Connectors", chu: "Mở claude.ai → Cài đặt (Settings) → Connectors → bấm Add custom connector." },
    { tieu: "Thêm AiiRob", chu: "Tên: AiiRob. Ô URL dán địa chỉ dưới đây, rồi bấm Add.", chep: "mcp" },
    { tieu: "Đăng nhập AiiRob", chu: "Bấm Connect cạnh AiiRob → trang đăng nhập AiiRob hiện ra: gõ tên đăng nhập + mật khẩu. Rồi mở chat mới và dán câu này:", chep: "chao" },
  ],
};

export default function KetNoi() {
  const { cauHinh } = usePhien();
  const { d, loi, matMang, tai, dangTai } = useTai(() => goi<Toi>("toi"));
  const [cc, setCc] = useState<CongCu>("chatgpt");
  const mcp = cauHinh?.mcp ?? "https://aiirob.aiilab.vn/mcp";
  const kn = d?.ketNoi;
  return (
    <Man tieu="Học cùng ChatGPT hoặc Claude" phu="Tuỳ chọn thêm: nhà đã dùng ChatGPT hoặc Claude thì con học tiếp ở đó được — giáo trình và tiến độ vẫn là một." lv={kn?.daKetNoi ? "xong" : "chi"} tai={tai} dangTai={dangTai}>
      <LoiThuLai loi={loi} tai={tai} matMang={matMang} />
      {d ? (
        <The thu={0} style={{ paddingVertical: 16, flexDirection: "row", alignItems: "center", gap: 12 }}>
          <View style={{ width: 12, height: 12, borderRadius: 6, backgroundColor: kn?.daKetNoi ? M.ok : M.vien2 }} />
          <Chu kieu="sb" style={{ flex: 1 }}>{kn?.daKetNoi ? `Đã kết nối${kn.client ? ` với ${kn.client}` : ""}` : "Chưa kết nối AI nào"}</Chu>
          {kn?.daKetNoi ? <Nhan chu="Sẵn sàng" /> : <Nhan chu="Làm 3 bước dưới" loai="xam" />}
        </The>
      ) : !loi ? <DangTai /> : null}
      <ChonMot ds={(Object.keys(TEN) as CongCu[]).map((k) => ({ gia: k, chu: TEN[k] }))} gia={cc} doi={setCc} />
      {BUOC[cc].map((b, i) => (
        <The key={`${cc}-${i}`} thu={i + 1} style={{ paddingVertical: 16, gap: 12 }}>
          <View style={{ flexDirection: "row", alignItems: "center", gap: 12 }}>
            <View style={{ width: 28, height: 28, borderRadius: 14, backgroundColor: M.chinhSoft, alignItems: "center", justifyContent: "center" }}>
              <Chu kieu="b" mau={M.chinhDam} style={{ fontVariant: ["tabular-nums"] }}>{i + 1}</Chu>
            </View>
            <Chu kieu="b" co={16} style={{ flex: 1 }}>{b.tieu}</Chu>
          </View>
          <Chu mau={M.chu2}>{b.chu}</Chu>
          {b.chep === "mcp" ? <NutChep chu={mcp} nhan="Chép địa chỉ máy chủ" hien /> : null}
          {b.chep === "chao" ? <NutChep chu={CAU_CHAO[cc]} nhan={`Chép câu dán vào ${TEN[cc]}`} hien chiaSe /> : null}
        </The>
      ))}
      <Nhom tieu="Mẹo" />
      <Chu co={14} mau={M.chu3}>Không bắt buộc — con học ngay trong app AiiRob là đủ. Làm trên máy tính dễ nhất; kết nối một lần là cả nhà dùng chung.</Chu>
      {!kn?.daKetNoi ? <CanGiup /> : null}
    </Man>
  );
}
