#!/usr/bin/env python3
"""Sinh SQL + thư mục ảnh để nạp sản phẩm mẫu từ bộ Myntra (archive/styles.csv).

Chỉ gồm: áo, quần, váy, giày; chỉ dùng ảnh KHÔNG có người mẫu (danh sách trong no_model_images.txt,
tạo bằng filter_no_model_images.py). Các mẫu cùng tên khác màu được gom thành MỘT sản phẩm, mỗi màu một ảnh.

Dữ liệu gốc KHÔNG có giá, size, tồn kho: những giá trị này là MẪU sinh ngẫu nhiên (cố định theo --seed)
để chạy thử. Hãy sửa lại trong trang quản trị trước khi bán thật.

Dùng:  python seed_sample_data.py --out <thư_mục_trống> [--so-luong 800] [--seed 1]
Tạo trong <thư_mục_trống>: nap.sql (UTF-8) và anh/ (ảnh đã chọn, tên <id>.jpg)
"""
import argparse, csv, os, random, re, shutil, unicodedata
from collections import defaultdict

LOAI = {  # articleType -> (danh mục con, khoảng giá nghìn VND, bộ size)
    **{t: ("Áo", (199, 690), "AO") for t in ("Tshirts", "Tops", "Shirts", "Sweatshirts", "Sweaters", "Jackets", "Tunics")},
    **{t: ("Quần", (249, 890), "QUAN") for t in ("Jeans", "Trousers")},
    **{t: ("Quần", (199, 590), "AO") for t in ("Shorts", "Capris", "Track Pants")},
    **{t: ("Váy", (299, 1190), "AO") for t in ("Skirts", "Dresses")},
}
SHOES = ("Giày", (399, 1990), "GIAY")
CHA = {"Áo": "Quần áo", "Quần": "Quần áo", "Váy": "Quần áo", "Giày": "Giày dép"}
SIZE = {"AO": ["S", "M", "L", "XL"], "QUAN": ["28", "30", "32", "34"], "GIAY": ["38", "39", "40", "41", "42", "43"]}
MAU = {"Black": "#000000", "White": "#FFFFFF", "Blue": "#1E5AA8", "Navy Blue": "#1F2A5A", "Red": "#D32F2F",
       "Grey": "#808080", "Green": "#2E7D32", "Brown": "#6D4C41", "Pink": "#EC87B0", "Yellow": "#FDD835",
       "Orange": "#F57C00", "Purple": "#7B1FA2", "Beige": "#E4D5B7", "Maroon": "#800000", "Olive": "#808000",
       "Cream": "#FFF8DC", "Teal": "#008080", "Burgundy": "#800020", "Mustard": "#E1AD01", "Khaki": "#C3B091",
       "Silver": "#C0C0C0", "Gold": "#D4AF37", "Tan": "#D2B48C", "Turquoise Blue": "#30D5C8", "Lavender": "#B57EDC",
       "Rust": "#B7410E", "Off White": "#F5F5EB", "Charcoal": "#36454F", "Magenta": "#C2185B", "Peach": "#FFCBA4",
       "Coffee Brown": "#4B3621", "Sea Green": "#2E8B57", "Lime Green": "#9ACD32", "Rose": "#E75480"}
TOI_DA_MAU = 6  # số màu tối đa của một sản phẩm


def khong_dau(s):
    s = unicodedata.normalize("NFD", s.replace("đ", "d").replace("Đ", "D"))
    return "".join(c for c in s if unicodedata.category(c) != "Mn")


def slug(s):
    return re.sub(r"[^a-z0-9]+", "-", khong_dau(s).lower()).strip("-")[:180]


def q(s):  # chuỗi Unicode cho T-SQL
    return "N'" + s.replace("'", "''") + "'"


def bo_mau(ten, mau):
    if mau:
        ten = re.sub(r"\b" + re.escape(mau) + r"\b", " ", ten, flags=re.I)
    return re.sub(r"\s+", " ", ten).strip()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    ap.add_argument("--so-luong", type=int, default=800)
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--nguon", default=os.path.join(os.path.dirname(os.path.abspath(__file__)), "archive"))
    ap.add_argument("--ds-anh", default=os.path.join(os.path.dirname(os.path.abspath(__file__)), "no_model_images.txt"))
    a = ap.parse_args()
    rnd = random.Random(a.seed)

    with open(a.ds_anh) as f:
        hop_le = {l.strip() for l in f if l.strip()}
    with open(os.path.join(a.nguon, "styles.csv"), encoding="utf-8", errors="replace", newline="") as f:
        dong = [r for r in csv.DictReader(f) if r["id"] in hop_le and r["productDisplayName"].strip()
                and os.path.isfile(os.path.join(a.nguon, "images", r["id"] + ".jpg"))]

    # gom theo (giới tính, loại, tên bỏ màu): cùng nhóm = cùng mẫu khác màu
    nhom = defaultdict(list)
    for r in sorted(dong, key=lambda r: int(r["id"])):
        loai = SHOES if r["subCategory"] == "Shoes" else LOAI.get(r["articleType"])
        if not loai:
            continue
        mau = (r["baseColour"] or "").strip()
        mau = "Khác" if mau in ("", "NA") else mau
        ten = bo_mau(re.sub(r"\s+", " ", r["productDisplayName"]).strip(), "" if mau == "Khác" else mau)
        nhom[(r["gender"], r["articleType"], ten.lower())].append((r, loai, ten, mau))

    sp_ds = defaultdict(list)  # danh mục con -> các sản phẩm
    for k, ds in nhom.items():
        theo_mau = {}
        for r, loai, ten, mau in ds:
            theo_mau.setdefault(mau, (r, loai, ten))  # mỗi màu một ảnh (id nhỏ nhất)
        mau_ds = list(theo_mau.items())[:TOI_DA_MAU]
        r0, loai0, ten0 = mau_ds[0][1]
        sp_ds[loai0[0]].append({"ten": ten0, "loai": loai0, "r": r0, "mau": mau_ds})

    # chọn số lượng: váy lấy hết (hiếm), quần/áo theo hạn mức, giày lấp đầy; ưu tiên sản phẩm nhiều màu
    han = {"Váy": 100, "Quần": round(a.so_luong * 0.22), "Áo": round(a.so_luong * 0.38)}
    chon = []
    for dm in ("Váy", "Quần", "Áo"):
        ds = sp_ds[dm]
        rnd.shuffle(ds)
        ds.sort(key=lambda s: -(len(s["mau"]) > 1))
        chon += ds[:han[dm]]
    ds = sp_ds["Giày"]
    rnd.shuffle(ds)
    ds.sort(key=lambda s: -(len(s["mau"]) > 1))
    chon += ds[:max(0, a.so_luong - len(chon))]
    rnd.shuffle(chon)

    cha = {"Quần áo": 1, "Giày dép": 2}
    con = {"Áo": 3, "Quần": 4, "Váy": 5, "Giày": 6}
    sql = ["SET NOCOUNT ON;", "SET QUOTED_IDENTIFIER ON;", "USE ThoiTrang_SanPham;", "GO",
           "IF EXISTS (SELECT 1 FROM dbo.SanPham) BEGIN RAISERROR(N'Bang SanPham da co du lieu, dung nap.', 16, 1); SET NOEXEC ON; END",
           "GO", "BEGIN TRAN;", "SET IDENTITY_INSERT dbo.DanhMuc ON;"]
    for ten, i in cha.items():
        sql.append(f"INSERT dbo.DanhMuc (MaDanhMuc, MaDanhMucCha, TenDanhMuc, TenKhongDau, DuongDan, ThuTu) VALUES "
                   f"({i}, NULL, {q(ten)}, '{khong_dau(ten).lower()}', '{slug(ten)}', {i});")
    for ten, i in con.items():
        sql.append(f"INSERT dbo.DanhMuc (MaDanhMuc, MaDanhMucCha, TenDanhMuc, TenKhongDau, DuongDan, ThuTu) VALUES "
                   f"({i}, {cha[CHA[ten]]}, {q(ten)}, '{khong_dau(ten).lower()}', '{slug(ten)}', {i});")
    sql.append("SET IDENTITY_INSERT dbo.DanhMuc OFF;")

    thu_muc_anh = os.path.join(a.out, "anh")
    os.makedirs(thu_muc_anh, exist_ok=True)
    sp, bt, ha = [], [], []
    for n, s in enumerate(chon, 1):
        dm, (lo, hi), bo = s["loai"]
        r0 = s["r"]
        goc = rnd.randint(lo, hi) * 1000
        goc = round(goc / 10000) * 10000 if goc >= 100000 else goc
        ban = goc if rnd.random() > 0.3 else round(goc * rnd.uniform(0.7, 0.9) / 1000) * 1000
        mota = " · ".join(x for x in (r0["gender"], r0["articleType"], r0["usage"] if r0["usage"] != "NA" else "") if x)
        ten = s["ten"][:200]
        sp.append(f"({n}, {con[dm]}, {q(ten)}, '{khong_dau(ten).lower().replace(chr(39), '')}', "
                  f"'{slug(ten)}-{r0['id']}', {q(mota[:500])}, {goc}, {ban}, 'DangBan', {1 if n <= 12 else 0})")
        for t, (mau, (r, _, _)) in enumerate(s["mau"]):
            hex_ = f"'{MAU[mau]}'" if mau in MAU else "NULL"
            for size in SIZE[bo]:
                bt.append(f"({n}, 'BHD-{r['id']}-{size}', '{size}', {q(mau)}, {hex_}, {rnd.randint(10, 50)})")
            ha.append(f"({n}, {q(mau)}, '/anh/{r['id']}.jpg', {q(ten + ' - ' + mau)}, {1 if t == 0 else 0}, {t})")
            shutil.copyfile(os.path.join(a.nguon, "images", r["id"] + ".jpg"), os.path.join(thu_muc_anh, r["id"] + ".jpg"))

    def lo_(bang, cot, hang):
        for i in range(0, len(hang), 500):
            sql.append(f"INSERT dbo.{bang} ({cot}) VALUES\n" + ",\n".join(hang[i:i + 500]) + ";")

    sql.append("SET IDENTITY_INSERT dbo.SanPham ON;")
    lo_("SanPham", "MaSanPham, MaDanhMuc, TenSanPham, TenKhongDau, DuongDan, MoTaNgan, GiaGoc, GiaBan, TrangThai, NoiBat", sp)
    sql.append("SET IDENTITY_INSERT dbo.SanPham OFF;")
    lo_("BienTheSanPham", "MaSanPham, MaHang, KichCo, MauSac, MaMau, SoLuongTon", bt)
    lo_("HinhAnhSanPham", "MaSanPham, MauSac, DuongDanAnh, ChuThich, LaAnhChinh, ThuTu", ha)
    sql.append("INSERT dbo.LichSuTonKho (MaBienThe, LoaiBienDong, ThayDoiTon, MaThamChieu, GhiChu) "
               "SELECT MaBienThe, 'NhapKho', SoLuongTon, 'NAPMAU', N'Nạp dữ liệu mẫu' FROM dbo.BienTheSanPham;")
    sql += ["COMMIT;", "SET NOEXEC OFF;", "GO",
            "SELECT (SELECT COUNT(*) FROM dbo.DanhMuc) AS DanhMuc, (SELECT COUNT(*) FROM dbo.SanPham) AS SanPham, "
            "(SELECT COUNT(*) FROM dbo.BienTheSanPham) AS BienThe, (SELECT COUNT(*) FROM dbo.HinhAnhSanPham) AS HinhAnh;", "GO"]
    with open(os.path.join(a.out, "nap.sql"), "w", encoding="utf-8") as f:
        f.write("\n".join(sql) + "\n")
    dem = {khong_dau(d): sum(1 for s in chon if s["loai"][0] == d) for d in con}
    print(f"Da chon {len(chon)} san pham {dem}; {len(bt)} bien the; {len(ha)} anh; "
          f"{sum(len(s['mau']) > 1 for s in chon)} san pham nhieu mau -> {a.out}")


if __name__ == "__main__":
    main()
