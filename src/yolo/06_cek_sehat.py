"""Saring foto berlabel 'Healthy Teeth' dengan detektor restorasi/kelainan (dilatih di Roboflow).

Foto Mendeley diubah ke 640x640 (ditarik, seperti preprocessing Roboflow) lalu diprediksi.
Foto yang punya temuan kelainan (Caries, Periapical lesion, Root Piece) atau Missing teeth ditandai
untuk dicek visual. Ini bukan diagnosis dokter, hanya penyaring.
Keluaran: validasi_dataset/cek_sehat.csv dan gambar beranotasi di outputs/yolo_restorasi/cek_sehat/
"""
import csv
from collections import Counter
from pathlib import Path
import cv2
import numpy as np
from ultralytics import YOLO

ROOT = Path(__file__).resolve().parents[2]
V = ROOT / "validasi_dataset"
OUT = ROOT / "outputs/yolo_restorasi/cek_sehat"
KELAINAN = {"Caries", "Periapical lesion", "Root Piece"}


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    model = YOLO(str(ROOT / "outputs/yolo_restorasi/yolo11s/weights/best.pt"))
    sehat = [r["kode"] for r in csv.DictReader(open(V / "label_final.csv", encoding="utf-8-sig"))
             if r["label"] == "Healthy Teeth"]
    hasil = []
    for k in sehat:
        img = cv2.imdecode(np.fromfile(str(V / "untuk_validator/foto" / f"{k}.jpg"), np.uint8), 1)
        img = cv2.resize(img, (640, 640), interpolation=cv2.INTER_AREA)
        r = model.predict(img, imgsz=640, conf=0.4, verbose=False)[0]
        c = Counter(r.names[int(i)] for i in r.boxes.cls.tolist())
        kel = sum(v for n, v in c.items() if n in KELAINAN)
        status = "curiga_sakit" if kel else ("ada_restorasi" if c else "bersih")
        hasil.append((k, status, kel, "; ".join(f"{n}:{v}" for n, v in sorted(c.items()))))
        cv2.imwrite(str(OUT / f"{k}_{status}.jpg"), r.plot(line_width=1, font_size=8))
    with open(V / "cek_sehat.csv", "w", newline="", encoding="utf-8-sig") as f:
        csv.writer(f).writerows([("kode", "status", "jumlah_kelainan", "temuan"), *hasil])
    print(Counter(h[1] for h in hasil))
    for h in hasil:
        print(*h)


if __name__ == "__main__":
    main()
