"""Menyiapkan data YOLO untuk deteksi gigi + nomor FDI (32 kelas) dari DENTEX.

Keluaran : data/yolo_regio/{images,labels}/{train,val,test}, data.yaml, split.csv
Split    : 70/15/15 per KELOMPOK foto, foto kembar selalu berada di split yang sama.
"""
import csv, json, os, random, shutil
from collections import Counter, defaultdict
from pathlib import Path
import cv2
import numpy as np
import yaml

SEED = 42
BATAS_KEMBAR = 12  # selisih bit dHash dari 512 bit
ROOT = Path(__file__).resolve().parents[2]
SRC = ROOT.parent / "Dataset/DENTEX (MICCAI) - Training/training_data/quadrant_enumeration"
OUT = ROOT / "data/yolo_regio"
FDI = [f"{k}{g}" for k in range(1, 5) for g in range(1, 9)]


def dhash(img):
    k = cv2.resize(img, (33, 16), interpolation=cv2.INTER_AREA)
    return (k[:, 1:] > k[:, :-1]).ravel()


def baca(p):
    return cv2.imdecode(np.fromfile(str(p), np.uint8), cv2.IMREAD_GRAYSCALE)


def main():
    j = json.load(open(SRC / "train_quadrant_enumeration.json", encoding="utf-8"))
    anot = defaultdict(list)
    for a in j["annotations"]:
        anot[a["image_id"]].append(a)
    imgs = sorted(j["images"], key=lambda i: i["file_name"])

    H, salah_ukuran = [], 0
    for im in imgs:
        g = baca(SRC / "xrays" / im["file_name"])
        salah_ukuran += g.shape != (im["height"], im["width"])
        H.append(dhash(g))
    H = np.array(H)

    induk = list(range(len(imgs)))
    def cari(x):
        while induk[x] != x:
            x = induk[x]
        return x
    jarak_min = []
    for a in range(len(imgs)):
        d = (H[a] != H).sum(1)
        d[a] = 999
        jarak_min.append(int(d.min()))
        for b in np.where(d <= BATAS_KEMBAR)[0]:
            induk[cari(int(b))] = cari(a)
    kel = defaultdict(list)
    for a in range(len(imgs)):
        kel[cari(a)].append(a)
    kel = list(kel.values())
    print("jarak dHash terdekat (10 terkecil):", sorted(jarak_min)[:10])
    print("kelompok:", len(kel), "| anggota >1:", sum(len(k) > 1 for k in kel), "| ukuran tak cocok:", salah_ukuran)

    random.Random(SEED).shuffle(kel)
    n, jml = len(imgs), Counter()
    bagian = {}
    for k in kel:
        s = "train" if jml["train"] < .7 * n else "val" if jml["val"] < .15 * n else "test"
        jml[s] += len(k)
        for a in k:
            bagian[a] = s

    if OUT.exists():
        shutil.rmtree(OUT)
    buang, ganda, kls = 0, 0, defaultdict(Counter)
    baris = []
    for a, im in enumerate(imgs):
        s, W, T = bagian[a], im["width"], im["height"]
        di, dl = OUT / "images" / s, OUT / "labels" / s
        di.mkdir(parents=True, exist_ok=True); dl.mkdir(parents=True, exist_ok=True)
        try:
            os.link(SRC / "xrays" / im["file_name"], di / im["file_name"])
        except OSError:
            shutil.copy2(SRC / "xrays" / im["file_name"], di / im["file_name"])
        out, cek = [], Counter()
        for q in anot[im["id"]]:
            x, y, w, h = q["bbox"]
            x1, y1, x2, y2 = max(0, x), max(0, y), min(W, x + w), min(T, y + h)
            if x2 - x1 < 3 or y2 - y1 < 3:
                buang += 1; continue
            c = q["category_id_1"] * 8 + q["category_id_2"]
            cek[c] += 1; kls[s][c] += 1
            out.append(f"{c} {(x1+x2)/2/W:.6f} {(y1+y2)/2/T:.6f} {(x2-x1)/W:.6f} {(y2-y1)/T:.6f}")
        ganda += sum(v - 1 for v in cek.values())
        (dl / (Path(im["file_name"]).stem + ".txt")).write_text("\n".join(out))
        baris.append((im["file_name"], s, len(out)))
    with open(OUT / "split.csv", "w", newline="") as f:
        csv.writer(f).writerows([("file", "split", "jumlah_gigi"), *baris])
    yaml.safe_dump({"path": OUT.as_posix(), "train": "images/train", "val": "images/val", "test": "images/test",
                    "names": dict(enumerate(FDI))}, open(OUT / "data.yaml", "w"), sort_keys=False)
    print(dict(jml), "| kotak dibuang:", buang, "| nomor FDI ganda dalam satu foto:", ganda)
    for s in ("train", "val", "test"):
        print(s, "kotak", sum(kls[s].values()), "| kelas terkecil", min(kls[s].values()), "| kelas", len(kls[s]))


if __name__ == "__main__":
    main()
