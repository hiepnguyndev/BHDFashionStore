"""Nạp danh mục, sản phẩm, biến thể (size, màu, SKU) và ảnh theo màu vào ThoiTrang_SanPham.

Nguồn: các file CSV trong database/data/<Danh mục cha>/<Danh mục con>/*.csv.
CSV chỉ có tên, giá, ảnh đại diện, nên biến thể được lấy từ trang product_url của từng sản phẩm
(trang nhúng sẵn JSON gồm variants: size, màu, mã màu, SKU, ảnh theo màu).

Quy ước (khớp README, mục "Dữ liệu sản phẩm"):
  - Thư mục cấp 1 = danh mục cha, cấp 2 = danh mục con; sản phẩm gắn vào danh mục con.
  - GiaGoc = original_price_vnd (trống thì lấy current_price_vnd); GiaBan = GiaGoc (chưa giảm giá).
  - Ảnh đại diện lấy từ image_url; ảnh theo màu lấy từ variants.
  - Tồn kho giả định = 20 mỗi biến thể (có ghi LichSuTonKho loại NhapKho).

Chạy lại nhiều lần vẫn an toàn: sản phẩm đã có (trùng DuongDan) sẽ bị bỏ qua.
Trang đã tải được lưu ở thư mục .cache_trang/ nên lần sau không phải tải lại.

Cách chạy (SQL Server trong docker compose):
    docker compose run --rm csdl_khoi_tao python seed_products.py
    docker compose run --rm csdl_khoi_tao python seed_products.py --gioi-han 20     # thử 20 sản phẩm
Chạy trên máy (cần mở cổng 1433, xem docker-compose.yml):
    set DB_HOST=localhost & set MSSQL_SA_PASSWORD=... & python seed_products.py
"""
import argparse
import csv
import json
import os
import re
import sys
import time
import unicodedata
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path


GOC = Path(__file__).resolve().parent
THU_MUC_DU_LIEU = GOC / "data"
THU_MUC_CACHE = GOC / ".cache_trang"
TEP_SNAPSHOT = THU_MUC_DU_LIEU / "bien_the.json"   # ảnh chụp biến thể, commit vào git để máy nào cũng nạp giống hệt
HOST = os.environ.get("DB_HOST", "sqlserver")
PORT = int(os.environ.get("DB_PORT", "1433"))
TON_MAC_DINH = 20
THUONG_HIEU = "YODY"
UA = "Mozilla/5.0 (compatible; BHDFashionStore-seed/1.0)"


# ---------- tiện ích (giống TienIch trong productservice/Utils.cs) ----------
def bo_dau(s):
    d = unicodedata.normalize("NFD", s)
    out = "".join(c for c in d if unicodedata.category(c) != "Mn")
    return unicodedata.normalize("NFC", out.replace("đ", "d").replace("Đ", "D")).lower()


def slug(s, toi_da=100):
    x = re.sub(r"[^a-z0-9]+", "-", bo_dau(s)).strip("-") or "muc"
    return x[:toi_da].strip("-") if len(x) > toi_da else x


def ma_mau_hop_le(hex_):
    h = (hex_ or "").strip()
    if re.fullmatch(r"#[0-9a-fA-F]{3}", h):
        h = "#" + "".join(c * 2 for c in h[1:])
    return h.upper() if re.fullmatch(r"#[0-9a-fA-F]{6}", h) else None


# ---------- đọc CSV ----------
def doc_csv():
    """Trả về danh sách (cha, con, dòng CSV) theo đúng thứ tự thư mục/tệp."""
    ket_qua = []
    for cha in sorted(p for p in THU_MUC_DU_LIEU.iterdir() if p.is_dir()):
        for con in sorted(p for p in cha.iterdir() if p.is_dir()):
            for tep in sorted(con.glob("*.csv")):
                with open(tep, encoding="utf-8-sig", newline="") as f:
                    for dong in csv.DictReader(f):
                        if (dong.get("name") or "").strip():
                            ket_qua.append((cha.name, con.name, dong))
    return ket_qua


# ---------- tải và đọc trang sản phẩm ----------
def tai_trang(url):
    THU_MUC_CACHE.mkdir(exist_ok=True)
    tep = THU_MUC_CACHE / (slug(url.rstrip("/").rsplit("/", 1)[-1], 150) + ".html")
    if tep.exists() and tep.stat().st_size > 1000:
        return tep.read_text(encoding="utf-8")
    loi = None
    for lan in range(4):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept-Language": "vi"})
            with urllib.request.urlopen(req, timeout=30) as r:
                html = r.read().decode("utf-8", "replace")
            tep.write_text(html, encoding="utf-8")
            return html
        except Exception as e:  # noqa: BLE001
            loi = e
            time.sleep(2 * (lan + 1))
    raise RuntimeError(f"không tải được {url}: {loi}")


def doc_bien_the(html):
    """Lấy mảng variants và mô tả từ JSON nhúng trong trang (chuỗi JSON bị thoát dấu nháy)."""
    x = html.replace('\\"', '"')
    i = x.find('"variants":[')
    if i < 0:
        return [], None
    mang, _ = json.JSONDecoder().raw_decode(x[i + len('"variants":'):])
    mo_ta = None
    m = re.search(r'"seo_description":"((?:[^"\\]|\\.)*)"', x)
    if m:
        try:
            mo_ta = json.loads('"' + m.group(1) + '"').strip() or None
        except ValueError:
            mo_ta = m.group(1).strip() or None
    return mang, mo_ta


_SNAPSHOT = None


def snapshot():
    global _SNAPSHOT
    if _SNAPSHOT is None:
        _SNAPSHOT = json.loads(TEP_SNAPSHOT.read_text(encoding="utf-8")) if TEP_SNAPSHOT.exists() else {}
    return _SNAPSHOT


def gon(v):
    """Giữ đúng các trường nap_san_pham cần, để file snapshot nhỏ gọn."""
    return {"status": v.get("status"), "sku": v.get("sku"), "size": {"name": (v.get("size") or {}).get("name")},
            "color": {"name": (v.get("color") or {}).get("name"), "hex": (v.get("color") or {}).get("hex")},
            "images": [{"image_url": i.get("image_url"), "position": i.get("position")} for i in v.get("images") or []]}


def lay_san_pham(dong):
    url = dong["product_url"].strip()
    try:
        if url in snapshot():  # ưu tiên snapshot trong repo, không cần mạng
            b = snapshot()[url]
            return dong, b["bienThe"], b.get("moTa"), None
        bien_the, mo_ta = doc_bien_the(tai_trang(url))
        return dong, [gon(v) for v in bien_the], mo_ta, None
    except Exception as e:  # noqa: BLE001
        return dong, [], None, str(e)


# ---------- ghi CSDL ----------
def ket_noi():
    import pymssql

    return pymssql.connect(server=HOST, port=PORT, user="sa", password=os.environ["MSSQL_SA_PASSWORD"],
                           database="ThoiTrang_SanPham", autocommit=False, login_timeout=10, charset="UTF-8")


def lay_hoac_tao_danh_muc(cur, ten, cha_id, thu_tu):
    ds = slug(ten, 120)
    cur.execute("SELECT MaDanhMuc FROM dbo.DanhMuc WHERE DuongDan = %s", (ds,))
    r = cur.fetchone()
    if r:
        return r[0]
    cur.execute("INSERT INTO dbo.DanhMuc (MaDanhMucCha, TenDanhMuc, TenKhongDau, DuongDan, ThuTu, HienThi) "
                "OUTPUT INSERTED.MaDanhMuc VALUES (%s, %s, %s, %s, %s, 1)", (cha_id, ten, bo_dau(ten), ds, thu_tu))
    return cur.fetchone()[0]


def nap_san_pham(cur, ma_dm, dong, ds_slug, bien_the, mo_ta):
    ten = dong["name"].strip()
    goc = int(float(dong["original_price_vnd"] or dong["current_price_vnd"]))
    # Gom biến thể: bỏ trùng (size, màu) và trùng SKU để không vi phạm ràng buộc UNIQUE
    cac_bt, thay_kc, thay_sku = [], set(), set()
    for v in bien_the:
        if v.get("status") is False:
            continue
        kc = str((v.get("size") or {}).get("name") or "").strip()[:10]
        mau = str((v.get("color") or {}).get("name") or "").strip()[:50]
        sku = str(v.get("sku") or "").strip()[:50]
        if not kc or not mau or not sku or (kc, mau.lower()) in thay_kc or sku.lower() in thay_sku:
            continue
        thay_kc.add((kc, mau.lower()))
        thay_sku.add(sku.lower())
        cac_bt.append((kc, mau, ma_mau_hop_le((v.get("color") or {}).get("hex")), sku, v.get("images") or []))
    if not cac_bt:
        return 0
    cur.execute(
        "INSERT INTO dbo.SanPham (MaDanhMuc, TenSanPham, TenKhongDau, DuongDan, ThuongHieu, MoTaNgan, MoTa, GiaGoc, GiaBan, TrangThai) "
        "OUTPUT INSERTED.MaSanPham VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, 'DangBan')",
        (ma_dm, ten[:200], bo_dau(ten)[:250], ds_slug, THUONG_HIEU, (mo_ta or "")[:500] or None, mo_ta, goc, goc))
    ma = cur.fetchone()[0]

    cur.executemany(
        "INSERT INTO dbo.BienTheSanPham (MaSanPham, MaHang, KichCo, MauSac, MaMau, SoLuongTon) VALUES (%s, %s, %s, %s, %s, %s)",
        [(ma, sku, kc, mau, hex_, TON_MAC_DINH) for kc, mau, hex_, sku, _ in cac_bt])
    cur.execute(
        "INSERT INTO dbo.LichSuTonKho (MaBienThe, LoaiBienDong, ThayDoiTon, GhiChu) "
        "SELECT MaBienThe, 'NhapKho', SoLuongTon, N'Nạp dữ liệu ban đầu' FROM dbo.BienTheSanPham WHERE MaSanPham = %s", (ma,))

    # Ảnh: ảnh đại diện từ CSV + ảnh theo từng màu (mỗi màu chỉ ghi một lần)
    anh, thay = [(ma, None, dong["image_url"].strip(), 1, 0)], set()
    for _, mau, _, _, hinh in cac_bt:
        if mau in thay:
            continue
        thay.add(mau)
        for k, h in enumerate(sorted(hinh, key=lambda a: a.get("position") or 0)):
            u = (h.get("image_url") or "").strip()
            if u and len(u) <= 300:
                anh.append((ma, mau, u, 0, k))
    if not anh[0][2] or len(anh[0][2]) > 300:  # không có ảnh CSV hợp lệ: lấy ảnh màu đầu làm ảnh chính
        anh = [(a[0], a[1], a[2], 1 if i == 1 else 0, a[4]) for i, a in enumerate(anh)][1:]
    cur.executemany("INSERT INTO dbo.HinhAnhSanPham (MaSanPham, MauSac, DuongDanAnh, LaAnhChinh, ThuTu) VALUES (%s, %s, %s, %s, %s)", anh)
    return len(cac_bt)


def xuat_snapshot(luong):
    """Tải mọi trang product_url rồi ghi database/data/bien_the.json (chạy 1 lần trên máy gốc, rồi commit)."""
    ket_qua = {}
    dong_csv = [d for _, _, d in doc_csv()]
    with ThreadPoolExecutor(max_workers=max(1, luong)) as pool:
        for dong, bien_the, mo_ta, e in pool.map(lay_san_pham, dong_csv):
            if e or not bien_the:
                print(f"BỎ QUA {dong['name']}: {e or 'không có biến thể'}", flush=True)
                continue
            ket_qua[dong["product_url"].strip()] = {"bienThe": [gon(v) for v in bien_the], "moTa": mo_ta}
    TEP_SNAPSHOT.write_text(json.dumps(ket_qua, ensure_ascii=False, separators=(",", ":"), sort_keys=True), encoding="utf-8")
    print(f"Đã ghi {len(ket_qua)}/{len(dong_csv)} sản phẩm vào {TEP_SNAPSHOT}", flush=True)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--gioi-han", type=int, default=0, help="chỉ nạp N sản phẩm đầu tiên (0 = tất cả)")
    ap.add_argument("--luong", type=int, default=6, help="số luồng tải trang song song")
    ap.add_argument("--xuat-snapshot", action="store_true", help="tải mọi trang yody.vn và ghi data/bien_the.json")
    args = ap.parse_args(argv)
    if args.xuat_snapshot:
        return xuat_snapshot(args.luong)
    if "MSSQL_SA_PASSWORD" not in os.environ:
        sys.exit("Thiếu biến môi trường MSSQL_SA_PASSWORD")

    dong_csv = doc_csv()
    if args.gioi_han:
        dong_csv = dong_csv[:args.gioi_han]
    print(f"Đọc {len(dong_csv)} dòng CSV", flush=True)

    # Gán slug cố định cho từng dòng (trùng tên trong cùng lần chạy thì thêm -2, -3...)
    da_dung, muc = set(), []
    for cha, con, dong in dong_csv:
        goc = slug(dong["name"], 200)
        ds, i = goc, 2
        while ds in da_dung:
            ds, i = f"{goc}-{i}"[:220], i + 1
        da_dung.add(ds)
        muc.append((cha, con, dong, ds))

    con_db = ket_noi()
    cur = con_db.cursor()
    cur.execute("SELECT DuongDan FROM dbo.SanPham")
    co_san = {r[0] for r in cur.fetchall()}
    can_nap = [m for m in muc if m[3] not in co_san]
    print(f"Đã có {len(muc) - len(can_nap)} sản phẩm, cần nạp {len(can_nap)}", flush=True)

    ma_dm, thu_tu = {}, {}
    nap = loi = 0
    with ThreadPoolExecutor(max_workers=max(1, args.luong)) as pool:
        for stt, (kq, (cha, con, _, ds)) in enumerate(zip(pool.map(lay_san_pham, [m[2] for m in can_nap]), can_nap), 1):
            dong, bien_the, mo_ta, e = kq
            if e or not bien_the:
                loi += 1
                print(f"[{stt}/{len(can_nap)}] BỎ QUA {dong['name']}: {e or 'trang không có biến thể'}", flush=True)
                continue
            try:
                if cha not in ma_dm:
                    thu_tu[cha] = len(thu_tu)
                    ma_dm[cha] = lay_hoac_tao_danh_muc(cur, cha, None, thu_tu[cha] * 10)
                if (cha, con) not in ma_dm:
                    ma_dm[(cha, con)] = lay_hoac_tao_danh_muc(cur, con, ma_dm[cha], len(ma_dm))
                so_bt = nap_san_pham(cur, ma_dm[(cha, con)], dong, ds, bien_the, mo_ta)
                con_db.commit()
                if so_bt:
                    nap += 1
                    print(f"[{stt}/{len(can_nap)}] {dong['name']} ({so_bt} biến thể)", flush=True)
                else:
                    loi += 1
                    print(f"[{stt}/{len(can_nap)}] BỎ QUA {dong['name']}: không có biến thể hợp lệ", flush=True)
            except Exception as ex:  # noqa: BLE001
                con_db.rollback()
                loi += 1
                print(f"[{stt}/{len(can_nap)}] LỖI {dong['name']}: {ex}", flush=True)
    con_db.close()
    print(f"Xong: nạp {nap} sản phẩm, bỏ qua/lỗi {loi}. Chạy lại script để thử lại các sản phẩm lỗi.", flush=True)


if __name__ == "__main__":
    main()
