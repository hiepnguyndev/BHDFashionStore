#!/usr/bin/env python3
"""Sinh nap_san_pham.sql từ thư mục data/ (Thời Trang Nam|Nữ / <danh mục con> / *.csv).

- Danh mục cha  = thư mục cấp 1 (Thời Trang Nam, Thời Trang Nữ).
- Danh mục con  = thư mục cấp 2 (Áo Nam, Quần Nam, Áo Nữ, Quần Nữ, Váy Nữ).
- Giá: GiaGoc = original_price_vnd (nếu trống thì dùng current_price_vnd); GiaBan = GiaGoc (không giảm giá).
- Ảnh: dùng thẳng image_url (trang quản trị cho phép URL https://).
- CSV không có tên size/màu (chỉ có id), nên mỗi sản phẩm được tạo size mặc định + màu "Mặc định", tồn kho 20: sửa trong trang quản trị.
- Chạy lại an toàn: script XÓA sạch danh mục/sản phẩm hiện có rồi nạp lại.

Dùng:  python seed_from_csv.py [--out nap_san_pham.sql]
Nạp:   sqlcmd -S <host> -U sa -P <mk> -I -f 65001 -i nap_san_pham.sql
"""
import argparse, csv, os, re, unicodedata

GOC = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data")
TON = 20


def khong_dau(s):
    s = unicodedata.normalize("NFD", s.replace("đ", "d").replace("Đ", "D"))
    return "".join(c for c in s if unicodedata.category(c) != "Mn")


def slug(s, toi_da=180):
    return re.sub(r"[^a-z0-9]+", "-", khong_dau(s).lower()).strip("-")[:toi_da].strip("-") or "muc"


def q(s):
    return "N'" + s.replace("'", "''") + "'"


def bo_size(ten_dm):
    return ["28", "30", "32", "34"] if ten_dm.startswith("Quần") else ["S", "M", "L", "XL"]


def loai_tu_tep(ten_tep, ten_dm):
    return os.path.splitext(ten_tep)[0].replace("_", " ").title()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=os.path.join(os.path.dirname(os.path.abspath(__file__)), "nap_san_pham.sql"))
    a = ap.parse_args()

    cha_ds = sorted(d for d in os.listdir(GOC) if os.path.isdir(os.path.join(GOC, d)))
    # Nam trước Nữ
    cha_ds.sort(key=lambda d: (0 if "Nam" in d else 1, d))
    sql = ["SET NOCOUNT ON;", "SET QUOTED_IDENTIFIER ON;", "USE ThoiTrang_SanPham;", "GO", "BEGIN TRAN;",
           "DELETE FROM dbo.LichSuTonKho;", "DELETE FROM dbo.BoSuuTapSanPham;", "DELETE FROM dbo.SanPham;",
           "UPDATE dbo.DanhMuc SET MaDanhMucCha = NULL;", "DELETE FROM dbo.DanhMuc;",
           "DBCC CHECKIDENT ('dbo.SanPham', RESEED, 0) WITH NO_INFOMSGS;",
           "DBCC CHECKIDENT ('dbo.DanhMuc', RESEED, 0) WITH NO_INFOMSGS;",
           "DBCC CHECKIDENT ('dbo.BienTheSanPham', RESEED, 0) WITH NO_INFOMSGS;",
           "DBCC CHECKIDENT ('dbo.HinhAnhSanPham', RESEED, 0) WITH NO_INFOMSGS;",
           "SET IDENTITY_INSERT dbo.DanhMuc ON;"]

    dm_id, thu_tu = 0, 0
    danh_muc, san_pham = [], []  # san_pham: (ma_dm, ten_dm, loai, row)
    for cha in cha_ds:
        dm_id += 1; thu_tu += 1
        cha_id = dm_id
        sql.append(f"INSERT dbo.DanhMuc (MaDanhMuc, MaDanhMucCha, TenDanhMuc, TenKhongDau, DuongDan, ThuTu) VALUES "
                   f"({cha_id}, NULL, {q(cha)}, '{khong_dau(cha).lower()}', '{slug(cha)}', {thu_tu});")
        for con in sorted(d for d in os.listdir(os.path.join(GOC, cha)) if os.path.isdir(os.path.join(GOC, cha, d))):
            dm_id += 1; thu_tu += 1
            sql.append(f"INSERT dbo.DanhMuc (MaDanhMuc, MaDanhMucCha, TenDanhMuc, TenKhongDau, DuongDan, ThuTu) VALUES "
                       f"({dm_id}, {cha_id}, {q(con)}, '{khong_dau(con).lower()}', '{slug(con)}', {thu_tu});")
            thu_muc = os.path.join(GOC, cha, con)
            for tep in sorted(f for f in os.listdir(thu_muc) if f.lower().endswith(".csv")):
                with open(os.path.join(thu_muc, tep), encoding="utf-8-sig", newline="") as f:
                    for r in csv.DictReader(f):
                        san_pham.append((dm_id, con, loai_tu_tep(tep, con), r))
    sql.append("SET IDENTITY_INSERT dbo.DanhMuc OFF;")

    sp, bt, ha, da_co = [], [], [], set()
    for n, (ma_dm, ten_dm, loai, r) in enumerate(san_pham, 1):
        ten = re.sub(r"\s+", " ", r["name"]).strip()[:200]
        goc = int(float(r["original_price_vnd"] or r["current_price_vnd"]))
        ds = slug(ten, 200)
        ds = f"{ds}-{n}" if ds in da_co else ds
        da_co.add(ds)
        mo_ta = ten_dm
        sp.append(f"({n}, {ma_dm}, {q(ten)}, '{khong_dau(ten).lower().replace(chr(39), '')}', '{ds}', {q(mo_ta)}, "
                  f"{goc}, {goc}, 'DangBan', {1 if n <= 12 else 0})")
        for size in bo_size(ten_dm):
            bt.append(f"({n}, 'BHD-{n:04d}-{size}', '{size}', N'Mặc định', NULL, {TON})")
        ha.append(f"({n}, NULL, '{r['image_url']}', {q(ten)}, 1, 0)")

    def lo(bang, cot, hang):
        for i in range(0, len(hang), 500):
            sql.append(f"INSERT dbo.{bang} ({cot}) VALUES\n" + ",\n".join(hang[i:i + 500]) + ";")

    sql.append("SET IDENTITY_INSERT dbo.SanPham ON;")
    lo("SanPham", "MaSanPham, MaDanhMuc, TenSanPham, TenKhongDau, DuongDan, MoTaNgan, GiaGoc, GiaBan, TrangThai, NoiBat", sp)
    sql.append("SET IDENTITY_INSERT dbo.SanPham OFF;")
    lo("BienTheSanPham", "MaSanPham, MaHang, KichCo, MauSac, MaMau, SoLuongTon", bt)
    lo("HinhAnhSanPham", "MaSanPham, MauSac, DuongDanAnh, ChuThich, LaAnhChinh, ThuTu", ha)
    sql.append("INSERT dbo.LichSuTonKho (MaBienThe, LoaiBienDong, ThayDoiTon, MaThamChieu, GhiChu) "
               "SELECT MaBienThe, 'NhapKho', SoLuongTon, 'NAPCSV', N'Nạp từ CSV' FROM dbo.BienTheSanPham;")
    sql += ["COMMIT;", "GO",
            "SELECT (SELECT COUNT(*) FROM dbo.DanhMuc) AS DanhMuc, (SELECT COUNT(*) FROM dbo.SanPham) AS SanPham, "
            "(SELECT COUNT(*) FROM dbo.BienTheSanPham) AS BienThe, (SELECT COUNT(*) FROM dbo.HinhAnhSanPham) AS HinhAnh;", "GO"]
    with open(a.out, "w", encoding="utf-8-sig") as f:
        f.write("\n".join(sql) + "\n")
    print(f"{dm_id} danh muc, {len(sp)} san pham, {len(bt)} bien the, {len(ha)} anh -> {a.out}")


if __name__ == "__main__":
    main()
