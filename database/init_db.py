"""Khởi tạo CSDL: chạy 1 lần khi docker compose up.
- Tạo 6 CSDL + bảng từ 01_create_fashion_db.sql (chỉ cấu trúc, KHÔNG nạp dữ liệu).
- Tạo tài khoản quyền tối thiểu cho từng dịch vụ từ 02_service_accounts.sql.
Chạy lại nhiều lần vẫn an toàn: nếu đã đủ 6 CSDL thì bỏ qua bước 1.
"""
import os
import re
import sys
import time

import pymssql

HOST = os.environ.get("DB_HOST", "sqlserver")
PORT = int(os.environ.get("DB_PORT", "1433"))
MAT_KHAU_SA = os.environ["MSSQL_SA_PASSWORD"]
THU_MUC_BACKUP = "/backup"          # bind mount ./database/backup, cả sqlserver và csdl_khoi_tao cùng thấy
DANH_SACH_CSDL = ["NguoiDung", "SanPham", "GioHang", "DonHang", "ThanhToan", "ThongBao"]
BIEN_MK = ["MK_NGUOIDUNG", "MK_SANPHAM", "MK_GIOHANG", "MK_DONHANG", "MK_THANHTOAN", "MK_THONGBAO"]


def ket_noi():
    return pymssql.connect(server=HOST, port=PORT, user="sa", password=MAT_KHAU_SA,
                           database="master", autocommit=True, login_timeout=10, charset="UTF-8")


def cho_san_sang():
    for lan in range(1, 61):
        try:
            ket_noi().close()
            print("SQL Server đã sẵn sàng", flush=True)
            return
        except Exception as loi:  # noqa: BLE001
            print(f"Đợi SQL Server ({lan}/60): {str(loi)[:80]}", flush=True)
            time.sleep(3)
    sys.exit("Không kết nối được SQL Server")


def chay_tep(duong_dan, thay_the=None):
    noi_dung = open(duong_dan, encoding="utf-8-sig").read()
    for ten, gia_tri in (thay_the or {}).items():
        noi_dung = noi_dung.replace(f"$({ten})", gia_tri)
    con = ket_noi()
    cur = con.cursor()
    so_batch = 0
    for batch in re.split(r"^\s*GO\s*$", noi_dung, flags=re.M | re.I):
        if batch.strip():
            cur.execute(batch)
            so_batch += 1
    con.close()
    print(f"Đã chạy {duong_dan}: {so_batch} khối lệnh", flush=True)


def co_du_backup():
    return all(os.path.exists(f"{THU_MUC_BACKUP}/ThoiTrang_{t}.bak") for t in DANH_SACH_CSDL)


def khoi_phuc_tu_backup():
    """RESTORE 6 CSDL từ database/backup/ThoiTrang_*.bak (do sao_luu.py tạo)."""
    con = ket_noi()
    cur = con.cursor()
    for t in DANH_SACH_CSDL:
        ten, tep = f"ThoiTrang_{t}", f"{THU_MUC_BACKUP}/ThoiTrang_{t}.bak"
        cur.execute(f"RESTORE FILELISTONLY FROM DISK = N'{tep}'")
        move = []
        for h in cur.fetchall():  # h[0] = tên logic, h[2] = loại (D dữ liệu, L log)
            duoi = ".ldf" if h[2] == "L" else ".mdf"
            move.append(f"MOVE N'{h[0]}' TO N'/var/opt/mssql/data/{ten}_{h[0]}{duoi}'")
        cur.execute(f"RESTORE DATABASE [{ten}] FROM DISK = N'{tep}' WITH {', '.join(move)}")
        print(f"Đã khôi phục {ten} từ {tep}", flush=True)
    con.close()


def noi_lai_tai_khoan_dich_vu():
    """Sau RESTORE, user trong CSDL mất liên kết với login mới tạo: nối lại bằng ALTER USER ... WITH LOGIN."""
    con = ket_noi()
    cur = con.cursor()
    for t in DANH_SACH_CSDL:
        tk = f"dv_{t.lower()}"
        cur.execute(f"USE [ThoiTrang_{t}]")
        cur.execute(f"IF EXISTS (SELECT 1 FROM sys.database_principals WHERE name = N'{tk}') ALTER USER [{tk}] WITH LOGIN = [{tk}]")
    con.close()
    print("Đã nối lại tài khoản dịch vụ với CSDL vừa khôi phục", flush=True)


def nap_du_lieu_san_pham():
    """CSDL sản phẩm còn trống thì nạp danh mục, sản phẩm, biến thể từ data/ (đặt NAP_DU_LIEU=0 để tắt)."""
    if os.environ.get("NAP_DU_LIEU", "1") == "0":
        return
    con = pymssql.connect(server=HOST, port=PORT, user="sa", password=MAT_KHAU_SA, database="ThoiTrang_SanPham", autocommit=True, charset="UTF-8")
    cur = con.cursor()
    cur.execute("SELECT COUNT(*) FROM dbo.SanPham")
    so_sp = cur.fetchone()[0]
    con.close()
    if so_sp > 0:
        print(f"ThoiTrang_SanPham đã có {so_sp} sản phẩm, bỏ qua bước nạp dữ liệu", flush=True)
        return
    if os.path.exists("data/san_pham.json"):  # ưu tiên file xuất đủ cột (san_pham_io.py), nạp 1 lần
        import san_pham_io
        san_pham_io.nap()
        return
    import seed_products
    seed_products.main([])


def main():
    cho_san_sang()
    da_khoi_phuc = False
    con = ket_noi()
    cur = con.cursor()
    cur.execute("SELECT COUNT(*) FROM sys.databases WHERE name LIKE 'ThoiTrang[_]%'")
    so_csdl = cur.fetchone()[0]
    con.close()
    if so_csdl >= 6:
        print("Đã có đủ 6 CSDL, bỏ qua bước tạo cấu trúc", flush=True)
    elif so_csdl == 0:
        if co_du_backup():
            khoi_phuc_tu_backup()
            da_khoi_phuc = True
        else:
            chay_tep("01_create_fashion_db.sql")
    else:
        sys.exit(f"Chỉ có {so_csdl}/6 CSDL: trạng thái dở dang. Xóa volume sqlserver_du_lieu rồi chạy lại.")
    thieu = [b for b in BIEN_MK if not os.environ.get(b)]
    if thieu:
        sys.exit(f"Thiếu biến môi trường: {', '.join(thieu)}")
    chay_tep("02_service_accounts.sql", {b: os.environ[b].replace("'", "''") for b in BIEN_MK})
    if da_khoi_phuc:
        noi_lai_tai_khoan_dich_vu()
    chay_tep("03_body_measurements.sql")  # tự bỏ qua nếu bảng đã có
    chay_tep("04_tin_tuc.sql")  # tự bỏ qua nếu bảng đã có
    nap_du_lieu_san_pham()


if __name__ == "__main__":
    main()
