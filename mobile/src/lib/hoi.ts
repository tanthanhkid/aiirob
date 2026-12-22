// Hộp hỏi xác nhận / báo tin dùng chung (#309): iOS, Android giữ `Alert.alert`; web dùng hộp thoại trình duyệt. Đừng gọi thẳng Alert.alert ở màn.
import { Alert, Platform } from "react-native";
import { taoHoi } from "./hoi-goc";

export const { hoiXacNhan, baoTin } = taoHoi({ web: Platform.OS === "web", alert: (...a) => Alert.alert(...a), trang: globalThis });
