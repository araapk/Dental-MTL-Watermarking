"""Detektor restorasi & kelainan (Roboflow) untuk menyaring foto 'Sehat'.

Kriteria sehat dari validator FKG: gigi utuh, tanpa radiolusen, fraktur, tambalan,
mahkota, perawatan saluran akar, atau gigi hilang. Detektor ini mencari tanda-tanda itu.
Satu foto per gambar asli Roboflow (salinan augmentasi dibuang); split 85/15 per gambar asli.
"""
import random, re, shutil, sys
from collections import defaultdict
from pathlib import Path
import yaml
from ultralytics import YOLO, settings

ROOT = Path(__file__).resolve().parents[2]
RF = ROOT.parent / "Dataset/dental-x-ray-panoramic.v2i.yolov8"
OUT = ROOT / "data/yolo_restorasi"
KELAS = ["Filling", "Crown", "Root Canal Treatment", "Implant", "Missing teeth",
         "Caries", "Periapical lesion", "Root Piece"]
GABUNG = {"Retained root": "Root Piece", "post - core": "Root Canal Treatment", "abutment": "Implant"}


def siapkan():
    nama = yaml.safe_load(open(RF / "data.yaml"))["names"]
    asli = defaultdict(list)
    for s in ("train", "valid", "test"):
        for f in sorted((RF / s / "labels").glob("*.txt")):
            asli[re.split(r"\.rf\.", f.name)[0]].append(f)
    kunci = sorted(asli); random.Random(42).shuffle(kunci)
    nval = int(.15 * len(kunci))
    if OUT.exists(): shutil.rmtree(OUT)
    for i, k in enumerate(kunci):
        s = "val" if i < nval else "train"
        f = asli[k][0]; img = f.parent.parent / "images" / (f.stem + ".jpg")
        if not img.exists(): continue
        out = []
        for l in f.read_text().split("\n"):
            v = l.split()
            if len(v) < 5: continue
            n = GABUNG.get(nama[int(v[0])], nama[int(v[0])])
            if n not in KELAS: continue
            p = list(map(float, v[1:]))
            if len(p) > 4:
                x1, x2, y1, y2 = min(p[::2]), max(p[::2]), min(p[1::2]), max(p[1::2])
                p = [(x1 + x2) / 2, (y1 + y2) / 2, x2 - x1, y2 - y1]
            out.append(f"{KELAS.index(n)} " + " ".join(f"{x:.6f}" for x in p[:4]))
        for d in ("images", "labels"): (OUT / d / s).mkdir(parents=True, exist_ok=True)
        try: (OUT / "images" / s / img.name).hardlink_to(img)
        except OSError: shutil.copy2(img, OUT / "images" / s / img.name)
        (OUT / "labels" / s / (img.stem + ".txt")).write_text("\n".join(out))
    yaml.safe_dump({"path": OUT.as_posix(), "train": "images/train", "val": "images/val",
                    "names": dict(enumerate(KELAS))}, open(OUT / "data.yaml", "w"), sort_keys=False)
    print("gambar asli:", len(kunci), "| val:", nval)


def latih():
    settings.update({"sync": False})
    YOLO(str(ROOT / "data/bobot_awal/yolo11s.pt")).train(
        data=str(OUT / "data.yaml"), epochs=40, patience=10, imgsz=640, batch=16, workers=4, seed=42,
        project=str(ROOT / "outputs/yolo_restorasi"), name="yolo11s", exist_ok=True, plots=True)


if __name__ == "__main__":
    siapkan()
    if "--latih" in sys.argv: latih()
