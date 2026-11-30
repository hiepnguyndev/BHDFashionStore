#!/usr/bin/env python3
"""Lọc ảnh sản phẩm KHÔNG có người mẫu trong archive/styles.csv -> no_model_images.txt (mỗi dòng một id).

Giữ lại:
  - Giày (subCategory = Shoes): toàn bộ.
  - Áo / quần / váy: chỉ ảnh chụp phẳng, loại bằng
      1) YOLOv8n (lớp 'person', ngưỡng 0.15) -> có người thì bỏ,
      2) tỉ lệ điểm ảnh màu da > 3% -> bỏ (bắt ảnh người mẫu bị cắt mất mặt).
Ảnh gốc chỉ 60x80 px nên bộ lọc không hoàn hảo: vẫn có thể lọt vài ảnh có người.

Cần:  pip install ultralytics opencv-python-headless numpy
Dùng:  python filter_no_model_images.py
"""
import csv, os, sys
import cv2

A = os.path.join(os.path.dirname(os.path.abspath(__file__)), "archive")
LOAI_AO_QUAN_VAY = {"Tshirts", "Tops", "Shirts", "Sweatshirts", "Sweaters", "Jackets", "Tunics",
                    "Shorts", "Capris", "Track Pants", "Jeans", "Trousers", "Skirts", "Dresses"}
NGUONG_NGUOI, NGUONG_DA = 0.15, 0.03


def ti_le_da(duong_dan):
    import numpy as np  # noqa: F401  (cv2 cần numpy)
    im = cv2.imread(duong_dan)
    ycc = cv2.cvtColor(im, cv2.COLOR_BGR2YCrCb)
    hsv = cv2.cvtColor(im, cv2.COLOR_BGR2HSV)
    m = ((ycc[..., 1] >= 135) & (ycc[..., 1] <= 173) & (ycc[..., 2] >= 85) & (ycc[..., 2] <= 127)
         & (hsv[..., 0] <= 25) & (hsv[..., 1] >= 30) & (hsv[..., 1] <= 170) & (hsv[..., 2] >= 80))
    return float(m.mean())


def main():
    from ultralytics import YOLO
    with open(os.path.join(A, "styles.csv"), encoding="utf-8", errors="replace", newline="") as f:
        dong = [r for r in csv.DictReader(f) if os.path.isfile(os.path.join(A, "images", r["id"] + ".jpg"))]
    giay = [r["id"] for r in dong if r["subCategory"] == "Shoes"]
    ung_vien = [r["id"] for r in dong
                if r["subCategory"] in ("Topwear", "Bottomwear", "Dress") and r["articleType"] in LOAI_AO_QUAN_VAY]
    m = YOLO("yolov8n.pt")
    dat = []
    for i in range(0, len(ung_vien), 64):
        lo = ung_vien[i:i + 64]
        kq = m([os.path.join(A, "images", x + ".jpg") for x in lo], imgsz=320, classes=[0], conf=NGUONG_NGUOI, verbose=False)
        for x, r in zip(lo, kq):
            if len(r.boxes) == 0 and ti_le_da(os.path.join(A, "images", x + ".jpg")) <= NGUONG_DA:
                dat.append(x)
        print(f"{min(i + 64, len(ung_vien))}/{len(ung_vien)}", file=sys.stderr, flush=True)
    with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "no_model_images.txt"), "w") as f:
        f.write("\n".join(giay + dat) + "\n")
    print(f"Giay: {len(giay)}, ao/quan/vay khong nguoi: {len(dat)}")


if __name__ == "__main__":
    main()
