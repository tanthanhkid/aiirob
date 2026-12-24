// #333 Ngăn xếp màn sau khi thêm khoá: phần thuần, tính danh sách màn mới. Kiểm: node --test src/lib/ngan-xep.test.mjs
export type ManXep = { name: string; params?: object };

const HO_SO = "tre/[id]/index";
const cuaCon = (r: ManXep, id: string) => r.name.startsWith("tre/[id]/") && (r.params as { id?: string } | undefined)?.id === id;

/** Về hồ sơ con `id`, gỡ mọi màn chồng trên nó (Khóa của con, Đã thêm khoá, Trang học cũ). Hồ sơ chưa mở (vào từ tab Các con / Trang học)
 *  thì gỡ các màn của con rồi đặt hồ sơ vào. Có `khoa` ⇒ mở thêm màn học đúng khoá đó: bấm quay lại là về hồ sơ. */
export function xepVeHoSo(ds: ManXep[], id: string, khoa?: string): ManXep[] {
  let i = ds.length - 1;
  while (i >= 0 && !(ds[i].name === HO_SO && cuaCon(ds[i], id))) i--;
  const goc = i >= 0 ? ds.slice(0, i + 1) : [...ds.filter((r) => !cuaCon(r, id)), { name: HO_SO, params: { id } }];
  return khoa ? [...goc, { name: "tre/[id]/hoc", params: { id, khoa } }] : goc;
}
