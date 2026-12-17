"""Contoh prediksi nomor gigi pada foto uji DENTEX dan rontgen Mendeley.

Pakai: python src/yolo/03_contoh.py yolo11s
"""
import sys
from pathlib import Path
import cv2
import numpy as np
from ultralytics import YOLO
ROOT = Path(__file__).resolve().parents[2]
nama = sys.argv[1]
m = YOLO(str(ROOT / "outputs/yolo_regio" / nama / "weights/best.pt"))
uji = sorted((ROOT / "data/yolo_regio/images/test").iterdir())
md = sorted((ROOT.parent / "Dataset/Dental OPG XRAY Dataset/Dental OPG XRAY Dataset/Dental OPG (Object Detection)/Original Dataset").rglob("*.jpg"))
out = ROOT / "outputs/yolo_regio/contoh" / nama
out.mkdir(parents=True, exist_ok=True)
for grup, fs in (("dentex_uji", uji), ("mendeley", md)):
    J, G, C = [], [], []
    for i, p in enumerate(fs):
        img = cv2.imdecode(np.fromfile(str(p), np.uint8), 1)
        r = m.predict(img, imgsz=1024, conf=.25, verbose=False)[0]
        n = [r.names[int(c)] for c in r.boxes.cls]
        J.append(len(n)); G.append(len(n) - len(set(n))); C += r.boxes.conf.tolist()
        if i % (len(fs) // 2) == 0 and i // (len(fs) // 2) < 2:
            cv2.imencode(".jpg", cv2.resize(r.plot(conf=False, line_width=3), (1400, 700)))[1].tofile(str(out / f"{grup}_{i}.jpg"))
    print(nama, grup, len(fs), "| gigi/foto median", np.median(J), "| foto <20 gigi", sum(x < 20 for x in J),
          "| foto bernomor ganda", sum(g > 0 for g in G), "| total ganda", sum(G), "| rata conf", round(float(np.mean(C)), 3))
