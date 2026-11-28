"""Xuất / nạp toàn bộ dữ liệu sản phẩm (đủ cột, giữ nguyên ID) ra một file JSON duy nhất.

Gồm các bảng của ThoiTrang_SanPham: DanhMuc, BoSuuTap, SanPham, BienTheSanPham, HinhAnhSanPham,
BoSuuTapSanPham, LichSuTonKho. Không gồm dữ liệu người dùng (đánh giá, yêu thích) và Banner.

Xuất (khi docker compose đang chạy, chạy ở thư mục gốc dự án):
    docker compose run --rm --no-deps -v "<đường dẫn tuyệt đối tới ./database>:/sql" csdl_khoi_tao python san_pham_io.py xuat
Nạp (init_db.py tự gọi khi ThoiTrang_SanPham còn trống và có file data/san_pham.json):
    python san_pham_io.py nap
"""
import datetime as dt
import decimal
import json
import os
import sys
from pathlib import Path

TEP = Path(__file__).resolve().parent / "data" / "san_pham.json"
# Thứ tự nạp: bảng cha trước bảng con (khóa ngoại)
BANG = ["DanhMuc", "BoSuuTap", "SanPham", "BienTheSanPham", "HinhAnhSanPham", "BoSuuTapSanPham", "LichSuTonKho"]


def ket_noi(autocommit=False):
    import pymssql
    return pymssql.connect(server=os.environ.get("DB_HOST", "sqlserver"), port=int(os.environ.get("DB_PORT", "1433")),
                           user="sa", password=os.environ["MSSQL_SA_PASSWORD"], database=os.environ.get("DB_NAME", "ThoiTrang_SanPham"),
                           autocommit=autocommit, login_timeout=10, charset="UTF-8")


def sang_json(v):
    if isinstance(v, decimal.Decimal):
        return int(v) if v == v.to_integral_value() else str(v)
    if isinstance(v, (dt.datetime, dt.date)):
        return v.isoformat()
    return v


def xuat():
    con = ket_noi(autocommit=True)
    cur = con.cursor()
    kq = {"phienBan": 1, "bang": {}}
    for b in BANG:
        cur.execute(f"SELECT * FROM dbo.{b} ORDER BY 1" + (", 2" if b in ("BoSuuTapSanPham",) else ""))
        cot = [c[0] for c in cur.description]
        dong = [[sang_json(v) for v in r] for r in cur.fetchall()]
        kq["bang"][b] = {"cot": cot, "dong": dong}
        print(f"{b}: {len(dong)} dòng", flush=True)
    con.close()
    TEP.write_text(json.dumps(kq, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    print(f"Đã ghi {TEP} ({TEP.stat().st_size // 1024} KB)", flush=True)


def xuat_csv():
    """Một dòng = một biến thể, kèm đủ cột sản phẩm + danh mục + ảnh. Mở được bằng Excel (UTF-8 có BOM)."""
    import csv
    con = ket_noi(autocommit=True)
    cur = con.cursor()
    cur.execute("""
        SELECT s.MaSanPham, cha.TenDanhMuc AS DanhMucCha, c.TenDanhMuc AS DanhMuc, c.DuongDan AS DuongDanDanhMuc,
               s.TenSanPham, s.DuongDan, s.ThuongHieu, s.ChatLieu, s.MoTaNgan, s.MoTa, s.GiaGoc, s.GiaBan, s.TrangThai,
               s.NoiBat, s.SoLuongDaBan, s.DiemDanhGiaTB, s.SoLuotDanhGia, s.NgayTao, s.NgayCapNhat,
               b.MaBienThe, b.MaHang, b.KichCo, b.MauSac, b.MaMau, b.GiaRieng, b.SoLuongTon, b.SoLuongGiuCho, b.HienThi,
               (SELECT TOP 1 h.DuongDanAnh FROM dbo.HinhAnhSanPham h WHERE h.MaSanPham = s.MaSanPham AND h.LaAnhChinh = 1) AS AnhChinh,
               STUFF((SELECT '|' + h.DuongDanAnh FROM dbo.HinhAnhSanPham h WHERE h.MaSanPham = s.MaSanPham AND h.MauSac = b.MauSac
                      ORDER BY h.ThuTu, h.MaHinhAnh FOR XML PATH(''), TYPE).value('.', 'nvarchar(max)'), 1, 1, '') AS AnhTheoMau
        FROM dbo.SanPham s
        JOIN dbo.DanhMuc c ON c.MaDanhMuc = s.MaDanhMuc
        LEFT JOIN dbo.DanhMuc cha ON cha.MaDanhMuc = c.MaDanhMucCha
        LEFT JOIN dbo.BienTheSanPham b ON b.MaSanPham = s.MaSanPham
        ORDER BY s.MaSanPham, b.MaBienThe""")
    cot = [c[0] for c in cur.description]
    dong = cur.fetchall()
    con.close()
    dich = TEP.with_name("san_pham_day_du.csv")
    with open(dich, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f)
        w.writerow(cot)
        for r in dong:
            w.writerow(["" if v is None else (1 if v is True else 0 if v is False else sang_json(v)) for v in r])
    print(f"Đã ghi {dich}: {len(dong)} dòng (mỗi dòng một biến thể)", flush=True)


def tu_json(v, kieu):
    if v is None:
        return None
    if kieu in ("datetime2", "datetime", "smalldatetime"):
        return dt.datetime.fromisoformat(v)
    if kieu == "date":
        return dt.date.fromisoformat(v)
    if kieu in ("decimal", "numeric", "money"):
        return decimal.Decimal(str(v))
    return v


def sap_xep_danh_muc(cot, dong):
    """Danh mục cha phải vào trước danh mục con."""
    i_ma, i_cha = cot.index("MaDanhMuc"), cot.index("MaDanhMucCha")
    da, ra, con_lai = set(), [], list(dong)
    while con_lai:
        tiep = [r for r in con_lai if r[i_cha] is None or r[i_cha] in da]
        if not tiep:
            raise RuntimeError("Danh mục có vòng tham chiếu cha/con")
        for r in tiep:
            da.add(r[i_ma])
            ra.append(r)
        con_lai = [r for r in con_lai if r not in tiep]
    return ra


def nap():
    du_lieu = json.loads(TEP.read_text(encoding="utf-8"))["bang"]
    con = ket_noi()
    cur = con.cursor()
    cur.execute("SELECT COUNT(*) FROM dbo.SanPham")
    if cur.fetchone()[0] > 0:
        sys.exit("ThoiTrang_SanPham đã có sản phẩm, không nạp đè.")
    try:
        for b in BANG:
            cot, dong = du_lieu[b]["cot"], du_lieu[b]["dong"]
            if not dong:
                continue
            cur.execute("SELECT COLUMN_NAME, DATA_TYPE FROM INFORMATION_SCHEMA.COLUMNS WHERE TABLE_SCHEMA='dbo' AND TABLE_NAME=%s", (b,))
            kieu = dict(cur.fetchall())
            if b == "DanhMuc":
                dong = sap_xep_danh_muc(cot, dong)
            cur.execute(f"SELECT COUNT(*) FROM sys.identity_columns WHERE object_id = OBJECT_ID('dbo.{b}')")
            co_identity = cur.fetchone()[0] > 0
            if co_identity:
                cur.execute(f"SET IDENTITY_INSERT dbo.{b} ON")
            sql = f"INSERT INTO dbo.{b} ({', '.join(cot)}) VALUES ({', '.join(['%s'] * len(cot))})"
            cur.executemany(sql, [tuple(tu_json(v, kieu[c]) for c, v in zip(cot, r)) for r in dong])
            if co_identity:
                cur.execute(f"SET IDENTITY_INSERT dbo.{b} OFF")
            print(f"Đã nạp {b}: {len(dong)} dòng", flush=True)
        con.commit()
    except Exception:
        con.rollback()
        raise
    con.close()


if __name__ == "__main__":
    if len(sys.argv) != 2 or sys.argv[1] not in ("xuat", "nap", "csv"):
        sys.exit("Dùng: python san_pham_io.py xuat|nap|csv")
    {"xuat": xuat, "nap": nap, "csv": xuat_csv}[sys.argv[1]]()
