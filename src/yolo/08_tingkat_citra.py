"""Mengubah hasil YOLO 6 kelas menjadi label tingkat citra, lalu membandingkannya dengan label MTL
pada 69 citra uji yang sama (data_splits/test.csv).

Aturan (sama dengan aturan pelabelan dataset):
  - Task 1: sakit (1) bila ada minimal satu kotak penyakit (selain Healthy Teeth), selain itu sehat (0).
  - Task 2: kelas penyakit dengan kotak terbanyak. Bila seri, urutan prioritas BDC-BDR, Caries,
    Impacted teeth, Infection, Fractured Teeth. Tanpa kotak penyakit -> Healthy Teeth.
Citra Roboflow (640x640) dikembalikan ke 1280x640 seperti saat menyiapkan data YOLO.

Keluaran per model: outputs/yolo_penyakit/<model>/tingkat_citra.json dan tingkat_citra_per_citra.csv
Pakai: python src/yolo/08_tingkat_citra.py [--model yolo11s yolov8s yolo12s] [--conf 0.25]
"""
import argparse, json, sys
from collections import Counter
from pathlib import Path
import cv2
import numpy as np
import pandas as pd
from sklearn.metrics import accuracy_score, balanced_accuracy_score, precision_recall_fscore_support
from ultralytics import YOLO

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))
import config  # noqa: E402

KELAS = list(config.classes)
PRIORITAS = ["BDC-BDR", "Caries", "Impacted teeth", "Infection", "Fractured Teeth"]


def label_citra(nama_kotak):
    n = Counter(c for c in nama_kotak if c != "Healthy Teeth")
    if not n:
        return 0, KELAS.index("Healthy Teeth")
    top = max(n.values())
    return 1, KELAS.index(next(c for c in PRIORITAS if n.get(c, 0) == top))


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--model", nargs="+", default=None, help="default: semua model di outputs/yolo_penyakit")
    p.add_argument("--conf", type=float, default=0.25)
    a = p.parse_args()
    out = ROOT / "outputs/yolo_penyakit"
    model = a.model or sorted(d.name for d in out.iterdir() if (d / "weights/best.pt").exists())
    uji = pd.read_csv(ROOT / "data_splits/test.csv")
    for m in model:
        yolo = YOLO(str(out / m / "weights/best.pt"))
        baris = []
        for r in uji.itertuples():
            img = cv2.imdecode(np.fromfile(r.filepath, np.uint8), 1)
            if "dental-x-ray-panoramic" in r.filepath:
                img = cv2.resize(img, (1280, 640), interpolation=cv2.INTER_CUBIC)
            h = yolo.predict(img, imgsz=1024, conf=a.conf, verbose=False)[0]
            t1, t2 = label_citra([h.names[int(c)] for c in h.boxes.cls])
            baris.append(dict(kode=r.kode, asal_label=r.asal_label, y1=r.label_binary, p1=t1,
                              y2=r.label_6class, p2=t2, kotak=len(h.boxes)))
        d = pd.DataFrame(baris)
        p1, r1, f1, _ = precision_recall_fscore_support(d.y1, d.p1, average="binary", zero_division=0)
        p2, r2, f2, _ = precision_recall_fscore_support(d.y2, d.p2, labels=range(len(KELAS)), average="macro",
                                                        zero_division=0)
        hasil = {"n_citra": len(d), "conf": a.conf,
                 "task1": {"accuracy": accuracy_score(d.y1, d.p1), "balanced_accuracy": balanced_accuracy_score(d.y1, d.p1),
                           "precision": p1, "recall": r1, "f1": f1},
                 "task2": {"accuracy": accuracy_score(d.y2, d.p2), "precision_macro": p2, "recall_macro": r2,
                           "f1_macro": f2}}
        (out / m / "tingkat_citra.json").write_text(json.dumps(hasil, indent=2))
        d.to_csv(out / m / "tingkat_citra_per_citra.csv", index=False)
        print(m, "T1", {k: round(v, 4) for k, v in hasil["task1"].items()})
        print(m, "T2", {k: round(v, 4) for k, v in hasil["task2"].items()}, flush=True)


if __name__ == "__main__":
    main()
