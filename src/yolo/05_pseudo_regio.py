"""Pseudo-label nomor gigi (FDI) untuk foto tanpa label nomor: DENTEX-penyakit, Mendeley, Roboflow.

1. Model YOLO11s (dilatih di DENTEX berlabel FDI) memprediksi gigi + nomor dengan NMS agnostik
   (satu kotak per gigi).
2. Pembersihan: nomor ganda -> simpan yang paling yakin; foto ditolak bila urutan gigi dalam
   kuadran tidak masuk akal atau gigi terdeteksi < 20.
3. Ketepatan pseudo-label diukur pada DENTEX-penyakit: gigi sakit di sana punya nomor FDI asli.
4. Foto yang mirip dengan foto val/test DENTEX dibuang agar tidak bocor.

Keluaran: data/yolo_regio_plus (train = train DENTEX + pseudo; val/test = sama dengan data/yolo_regio).
Pakai: python src/yolo/05_pseudo_regio.py
"""
import csv, json, random, re, shutil
from collections import Counter, defaultdict
from pathlib import Path
import cv2
import numpy as np
import yaml
from ultralytics import YOLO

ROOT = Path(__file__).resolve().parents[2]
DS = ROOT.parent / "Dataset"
BASE = ROOT / "data/yolo_regio"
OUT = ROOT / "data/yolo_regio_plus"
MODEL = ROOT / "outputs/yolo_regio/yolo11s/weights/best.pt"
DIS = DS / "DENTEX (MICCAI) - Training/training_data/quadrant-enumeration-disease"
MEND = DS / "Dental OPG XRAY Dataset/Dental OPG XRAY Dataset/Dental OPG (Object Detection)/Original Dataset"
RF = DS / "dental-x-ray-panoramic.v2i.yolov8"
N_RF = 600
MIN_GIGI, MIN_URUT = 20, 0.9


def baca(p, warna=1):
    return cv2.imdecode(np.fromfile(str(p), np.uint8), warna)


def dhash(g):
    k = cv2.resize(g, (33, 16), interpolation=cv2.INTER_AREA)
    return (k[:, 1:] > k[:, :-1]).ravel()


def urutan_ok(det):
    """Proporsi pasangan gigi sekuadran yang urutan x-nya sesuai nomor FDI.
    Panoramik: sisi kanan pasien ada di kiri citra, jadi kuadran 1 dan 4 makin ke kiri makin besar nomornya."""
    benar = total = 0
    for q in range(1, 5):
        g = sorted((n % 10, x) for n, x, _ in det if n // 10 == q)
        for i in range(len(g)):
            for j in range(i + 1, len(g)):
                total += 1
                dx = g[j][1] - g[i][1]
                benar += (dx < 0) if q in (1, 4) else (dx > 0)
    return benar / total if total else 0


def prediksi(model, img):
    r = model.predict(img, imgsz=1024, conf=0.25, agnostic_nms=True, verbose=False)[0]
    H, W = img.shape[:2]
    terbaik = {}
    for b, c, s in zip(r.boxes.xyxy.tolist(), r.boxes.cls.tolist(), r.boxes.conf.tolist()):
        n = int(r.names[int(c)])
        if n not in terbaik or s > terbaik[n][1]:
            terbaik[n] = (b, s)
    det = [(n, (b[0] + b[2]) / 2 / W, b) for n, (b, s) in terbaik.items()]
    return det, len(r.boxes) - len(terbaik), (W, H)


def main():
    random.seed(42)
    model = YOLO(str(MODEL))
    nama = yaml.safe_load(open(BASE / "data.yaml"))["names"]
    idx = {int(v): k for k, v in nama.items()}
    tes = np.array([dhash(baca(p, 0)) for s in ("val", "test") for p in (BASE / "images" / s).iterdir()])
    sudah = np.array([dhash(baca(p, 0)) for p in (BASE / "images/train").iterdir()])

    # kandidat: (sumber, path, fdi_asli{(x1,y1,x2,y2): fdi} atau None)
    kand = []
    j = json.load(open(next(DIS.glob("*.json")), encoding="utf-8"))
    an = defaultdict(list)
    for a in j["annotations"]:
        an[a["image_id"]].append(a)
    for im in j["images"]:
        asli = [((a["bbox"][0], a["bbox"][1], a["bbox"][0] + a["bbox"][2], a["bbox"][1] + a["bbox"][3]),
                 (a["category_id_1"] + 1) * 10 + a["category_id_2"] + 1) for a in an[im["id"]]]
        kand.append(("dentex_penyakit", DIS / "xrays" / im["file_name"], asli))
    kand += [("mendeley", p, None) for p in sorted(MEND.rglob("*.jpg"))]
    rf = defaultdict(list)
    for p in sorted(RF.glob("*/images/*.jpg")):
        rf[re.split(r"\.rf\.", p.name)[0]].append(p)
    kand += [("roboflow", rf[k][0], None) for k in random.sample(sorted(rf), N_RF)]

    if OUT.exists():
        shutil.rmtree(OUT)
    for s in ("train", "val", "test"):
        for d in ("images", "labels"):
            (OUT / d / s).mkdir(parents=True)
            for f in (BASE / d / s).iterdir():
                (OUT / d / s / f.name).hardlink_to(f)

    log, stat, cocok = [], Counter(), Counter()
    for sumber, p, asli in kand:
        img = baca(p)
        h = dhash(cv2.cvtColor(img, cv2.COLOR_BGR2GRAY))
        if (tes != h).sum(1).min() <= 12:
            stat[sumber, "bocor_dibuang"] += 1; continue
        if (sudah != h).sum(1).min() <= 12:
            stat[sumber, "sudah_ada"] += 1; continue
        det, ganda, (W, H) = prediksi(model, img)
        ur = urutan_ok(det)
        if asli:
            for (x1, y1, x2, y2), fdi in asli:
                iou = []
                for n, _, b in det:
                    ix = max(0, min(x2, b[2]) - max(x1, b[0])) * max(0, min(y2, b[3]) - max(y1, b[1]))
                    iou.append((ix / ((x2 - x1) * (y2 - y1) + (b[2] - b[0]) * (b[3] - b[1]) - ix + 1e-9), n))
                if iou and max(iou)[0] >= 0.5:
                    cocok["benar" if max(iou)[1] == fdi else "salah"] += 1
                else:
                    cocok["tak_terdeteksi"] += 1
        terima = len(det) >= MIN_GIGI and ur >= MIN_URUT
        stat[sumber, "diterima" if terima else "ditolak"] += 1
        log.append((sumber, p.name, len(det), ganda, round(ur, 3), terima))
        if not terima:
            continue
        stem = f"{sumber}_{p.stem}"
        cv2.imencode(".jpg", img, [cv2.IMWRITE_JPEG_QUALITY, 95])[1].tofile(str(OUT / "images/train" / f"{stem}.jpg"))
        baris = [f"{idx[n]} {(b[0]+b[2])/2/W:.6f} {(b[1]+b[3])/2/H:.6f} {(b[2]-b[0])/W:.6f} {(b[3]-b[1])/H:.6f}"
                 for n, _, b in det]
        (OUT / "labels/train" / f"{stem}.txt").write_text("\n".join(baris))

    yaml.safe_dump({"path": OUT.as_posix(), "train": "images/train", "val": "images/val", "test": "images/test",
                    "names": nama}, open(OUT / "data.yaml", "w"), sort_keys=False)
    with open(OUT / "pseudo_log.csv", "w", newline="") as f:
        csv.writer(f).writerows([("sumber", "file", "gigi", "nomor_ganda_dibuang", "urutan_benar", "diterima"), *log])
    for k in sorted(stat):
        print(k, stat[k])
    n = sum(cocok.values())
    print("cek nomor vs label asli DENTEX-penyakit:", dict(cocok),
          "| akurasi nomor (yang terdeteksi):", round(cocok["benar"] / max(1, cocok["benar"] + cocok["salah"]), 4), "| n", n)
    print("train total:", len(list((OUT / "images/train").iterdir())))


if __name__ == "__main__":
    main()
