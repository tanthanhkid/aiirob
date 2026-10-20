// Deep link aiirob://oauth?ma=… — openAuthSessionAsync đã đọc mã; màn này chỉ đỡ trường hợp hệ điều hành mở app bằng link.
import { Redirect } from "expo-router";
export default function OAuth() {
  return <Redirect href="/" />;
}
