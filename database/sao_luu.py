"""Sao lưu toàn bộ dữ liệu đang chạy vào database/backup/ để mang sang máy khác.

Gồm: 6 CSDL (ThoiTrang_*.bak: sản phẩm, tài khoản, đơn hàng, giỏ hàng, thanh toán, thông báo)
và ảnh sản phẩm upload (anh_san_pham.tar.gz).

Chạy ở thư mục gốc dự án, khi `docker compose up` đang chạy:
    python database/sao_luu.py

Trên máy mới: copy repo (kèm database/backup/) rồi `docker compose up -d --build`.
csdl_khoi_tao và khoi_phuc_anh tự khôi phục khi CSDL/volume còn trống.
CẢNH BÁO: backup chứa email, số điện thoại, địa chỉ, mã băm mật khẩu và đơn hàng thật.
Chỉ đưa lên repo PRIVATE, hoặc copy tay thư mục database/backup/ sang máy kia.
"""
import re
import subprocess
import sys
from pathlib import Path

GOC = Path(__file__).resolve().parent.parent
DICH = GOC / "database" / "backup"
CSDL = ["NguoiDung", "SanPham", "GioHang", "DonHang", "ThanhToan", "ThongBao"]


def mat_khau_sa():
    for dong in (GOC / ".env").read_text(encoding="utf-8").splitlines():
        m = re.match(r"\s*MSSQL_SA_PASSWORD\s*=\s*(.*)$", dong)
        if m:
            return m.group(1).strip().strip("'\"")
    sys.exit("Không thấy MSSQL_SA_PASSWORD trong .env")


def dc(*args, **kw):
    return subprocess.run(["docker", "compose", *args], cwd=GOC, check=True, **kw)


def main():
    DICH.mkdir(parents=True, exist_ok=True)
    mk = mat_khau_sa()
    for t in CSDL:
        ten = f"ThoiTrang_{t}"
        sql = f"BACKUP DATABASE [{ten}] TO DISK = N'/var/opt/mssql/backup/{ten}.bak' WITH INIT, COMPRESSION"
        # sqlcmd nằm ở mssql-tools18 (image mới) hoặc mssql-tools (image cũ)
        sh = ("mkdir -p /var/opt/mssql/backup; T=/opt/mssql-tools18/bin/sqlcmd; [ -x $T ] || T=/opt/mssql-tools/bin/sqlcmd; "
              f"$T -C -S localhost -U sa -P \"$MSSQL_SA_PASSWORD\" -b -Q \"{sql}\"")
        dc("exec", "-T", "-e", f"MSSQL_SA_PASSWORD={mk}", "sqlserver", "sh", "-c", sh)
        dc("cp", f"sqlserver:/var/opt/mssql/backup/{ten}.bak", str(DICH / f"{ten}.bak"))
        print(f"OK {ten}", flush=True)
    with open(DICH / "anh_san_pham.tar.gz", "wb") as f:
        dc("exec", "-T", "sanpham", "tar", "czf", "-", "-C", "/du-lieu/anh", ".", stdout=f)
    print(f"OK anh_san_pham.tar.gz. Xong, bản sao lưu nằm ở {DICH}")


if __name__ == "__main__":
    main()
