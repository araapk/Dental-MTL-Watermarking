"""Menyiapkan data YOLO deteksi kondisi gigi 6 kelas (sama dengan kelas MTL) dari semua dataset.

Sumber kotak:
  Mendeley  : anotasi asli, id 0 Caries, 1 Infection, 2 Impacted, 3 Fractured, 4 BDC-BDR, 5 Healthy
              (arti id dicek dengan mencocokkan ke folder klasifikasi Mendeley).
  DENTEX    : quadrant-enumeration-disease, Caries + Deep Caries -> Caries, Impacted -> Impacted,
              Periapical Lesion -> Infection.
  Roboflow  : 1 salinan per gambar asli (salinan augmentasi dibuang), hanya gambar yang punya minimal
              1 kotak penyakit. Caries, impacted tooth, Periapical lesion, Fracture teeth,
              Root Piece + Retained root -> BDC-BDR. Citra Roboflow (640x640 ditarik) dikembalikan ke rasio 2:1.
Kelas Healthy Teeth: anotasi Mendeley tidak memberi kotak pada semua gigi sehat, dan DENTEX/Roboflow tidak
punya kelas sehat. Karena itu gigi yang dideteksi YOLO penomoran (yolo12s) dan tidak beririsan dengan kotak
anotasi mana pun (termasuk tambalan/mahkota Roboflow) diberi label Healthy Teeth (pseudo-label).

Split: foto yang dipakai MTL (data_splits/*.csv) masuk split yang sama dengan MTL. Foto lain dibagi 70/15/15
per kelompok foto mirip (dHash), dan kelompok yang berisi foto MTL ikut split foto MTL tersebut agar tidak bocor.
Foto berlabel 'Tidak layak' atau 'Keluarkan' dari validasi dokter dibuang.

Keluaran: data/yolo_penyakit/{images,labels}/{train,val,test}, data.yaml, sumber.csv
Pakai: python src/yolo/07_siapkan_penyakit.py
"""
import csv, json, random, re, shutil, sys
from collections import Counter, defaultdict
from pathlib import Path
import cv2
import numpy as np
import pandas as pd
import yaml
from ultralytics import YOLO

SEED = 42
BATAS_KEMBAR = 12
ROOT = Path(__file__).resolve().parents[2]
DS = ROOT.parent / "Dataset"
OUT = ROOT / "data/yolo_penyakit"
MEND = DS / "Dental OPG XRAY Dataset/Dental OPG XRAY Dataset/Dental OPG (Object Detection)/Original Dataset"
DIS = DS / "DENTEX (MICCAI) - Training/training_data/quadrant-enumeration-disease"
RF = DS / "dental-x-ray-panoramic.v2i.yolov8"
FDI = ROOT / "outputs/yolo_regio/yolo12s/weights/best.pt"

sys.path.insert(0, str(ROOT / "src"))
import config  # noqa: E402

KELAS = list(config.classes)  # Healthy Teeth, Caries, Impacted teeth, BDC-BDR, Infection, Fractured Teeth
K = {n: i for i, n in enumerate(KELAS)}
MEND_ID = {0: "Caries", 1: "Infection", 2: "Impacted teeth", 3: "Fractured Teeth", 4: "BDC-BDR", 5: "Healthy Teeth"}
DENTEX_NAMA = {"Caries": "Caries", "Deep Caries": "Caries", "Impacted": "Impacted teeth", "Periapical Lesion": "Infection"}
RF_NAMA = {"Caries": "Caries", "impacted tooth": "Impacted teeth", "Periapical lesion": "Infection",
           "Fracture teeth": "Fractured Teeth", "Root Piece": "BDC-BDR", "Retained root": "BDC-BDR"}
IRISAN_SEHAT = 0.2  # gigi dianggap tidak sehat bila >20% luasnya tertutup kotak anotasi lain


def baca(p, warna=1):
    return cv2.imdecode(np.fromfile(str(p), np.uint8), warna)


def dhash(img):
    g = img if img.ndim == 2 else cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    k = cv2.resize(g, (33, 16), interpolation=cv2.INTER_AREA)
    return (k[:, 1:] > k[:, :-1]).ravel()


def norm_path(p):
    return str(Path(p).resolve()).lower()


def kumpulkan(mtl):
    """Daftar foto: dict(sumber, path, kotak=[(kelas, x1,y1,x2,y2 ternormalisasi)], nama)."""
    foto = []
    # Mendeley
    for p in sorted(MEND.glob("*.jpg")):
        t = p.with_suffix(".txt")
        kotak = []
        if t.exists():
            for l in t.read_text().split("\n"):
                s = l.split()
                if len(s) == 5:
                    c, x, y, w, h = int(s[0]), *map(float, s[1:])
                    kotak.append((MEND_ID[c], x - w / 2, y - h / 2, x + w / 2, y + h / 2))
        foto.append(dict(sumber="mendeley", path=p, kotak=kotak, nama=f"mendeley_{p.stem}"))
    # DENTEX penyakit
    j = json.load(open(next(DIS.glob("*.json")), encoding="utf-8"))
    cat3 = {c["id"]: c["name"] for c in j["categories_3"]}
    an = defaultdict(list)
    for a in j["annotations"]:
        an[a["image_id"]].append(a)
    for im in j["images"]:
        W, H = im["width"], im["height"]
        kotak = [(DENTEX_NAMA[cat3[a["category_id_3"]]], a["bbox"][0] / W, a["bbox"][1] / H,
                  (a["bbox"][0] + a["bbox"][2]) / W, (a["bbox"][1] + a["bbox"][3]) / H)
                 for a in an[im["id"]] if cat3[a["category_id_3"]] in DENTEX_NAMA]
        foto.append(dict(sumber="dentex", path=DIS / "xrays" / im["file_name"], kotak=kotak,
                         nama=f"dentex_{Path(im['file_name']).stem}"))
    # Roboflow: satu salinan per gambar asli, hanya yang punya kotak penyakit
    nama_rf = yaml.safe_load(open(RF / "data.yaml"))["names"]
    asli = defaultdict(list)
    for p in sorted(RF.glob("*/images/*.jpg")):
        asli[re.split(r"\.rf\.", p.name)[0]].append(p)
    for k, ps in sorted(asli.items()):
        p = ps[0]
        t = p.parent.parent / "labels" / (p.stem + ".txt")
        kotak, lain = [], []
        if t.exists():
            for l in t.read_text().split("\n"):
                s = l.split()
                if len(s) < 5:
                    continue
                n = nama_rf[int(s[0])]
                v = list(map(float, s[1:]))
                if len(v) == 4:  # format kotak YOLO
                    x, y, w, h = v
                    b = (x - w / 2, y - h / 2, x + w / 2, y + h / 2)
                else:  # format poligon (sebagian besar label Roboflow) -> kotak pembatas
                    xs, ys = v[0::2], v[1::2]
                    b = (min(xs), min(ys), max(xs), max(ys))
                (kotak if n in RF_NAMA else lain).append((RF_NAMA.get(n, n), *b))
        if kotak or any(norm_path(q) in mtl for q in ps):
            foto.append(dict(sumber="roboflow", path=p, kotak=kotak, lain=lain, nama=f"roboflow_{k[:60]}",
                             semua_rf=ps))
    return foto


def baca_mtl():
    """Split MTL per file. Foto MTL dari folder minoritas DENTEX (dentex_train_N.png) dipetakan ke train_N.png."""
    mtl = {}
    for s in ("train", "val", "test"):
        for p in pd.read_csv(ROOT / "data_splits" / f"{s}.csv")["filepath"]:
            mtl[norm_path(p)] = s
            m = re.match(r"dentex_(train_\d+)\.png$", Path(p).name)
            if m:
                mtl[norm_path(DIS / "xrays" / f"{m.group(1)}.png")] = s
    return mtl


def petakan_mtl(foto, mtl):
    buang = set()
    v = ROOT / "validasi_dataset"
    lab = pd.read_csv(v / "label_final.csv", encoding="utf-8-sig")
    kunci = pd.read_csv(v / "internal_jangan_dibagikan" / "kunci_kode_foto.csv", encoding="utf-8-sig")
    df = lab.merge(kunci[["kode", "file_asli"]], on="kode", how="left")
    for p in df.loc[df["label"].isin(["Tidak layak", "Keluarkan"]), "file_asli"].dropna():
        buang.add(norm_path(p))
        m = re.match(r"dentex_(train_\d+)\.png$", Path(p).name)
        if m:
            buang.add(norm_path(DIS / "xrays" / f"{m.group(1)}.png"))
    for f in foto:
        kandidat = [f["path"]] + f.get("semua_rf", [])
        f["mtl"] = next((mtl[norm_path(q)] for q in kandidat if norm_path(q) in mtl), None)
        f["buang"] = any(norm_path(q) in buang for q in kandidat)
    return foto


def bagi(foto):
    h = np.array([f["hash"] for f in foto])
    induk = list(range(len(foto)))

    def cari(i):
        while induk[i] != i:
            induk[i] = induk[induk[i]]
            i = induk[i]
        return i

    for i in range(len(foto)):
        for j in np.where((h[i + 1:] != h[i]).sum(1) <= BATAS_KEMBAR)[0] + i + 1:
            induk[cari(i)] = cari(int(j))
    grup = defaultdict(list)
    for i in range(len(foto)):
        grup[cari(i)].append(i)
    rng = random.Random(SEED)
    frek = Counter(k[0] for f in foto for k in f["kotak"])
    bebas = defaultdict(list)  # per kelas penyakit paling langka di kelompok, untuk stratifikasi
    for g, anggota in grup.items():
        s_mtl = [foto[i]["mtl"] for i in anggota if foto[i]["mtl"]]
        if s_mtl:
            # bila satu kelompok berisi foto dari beberapa split MTL, ambil yang paling "ketat" (test > val > train)
            s = "test" if "test" in s_mtl else ("val" if "val" in s_mtl else "train")
            for i in anggota:
                foto[i]["split"] = s
        else:
            ada = {k[0] for i in anggota for k in foto[i]["kotak"] if k[0] != "Healthy Teeth"}
            bebas[min(ada, key=lambda n: frek[n]) if ada else "Healthy Teeth"].append(g)
    for kls, gs in sorted(bebas.items()):
        rng.shuffle(gs)
        n = len(gs)
        for r, g in enumerate(gs):
            s = "train" if r < round(.7 * n) else ("val" if r < round(.85 * n) else "test")
            for i in grup[g]:
                foto[i]["split"] = s
    return len(grup)


def irisan(a, b):
    ix = max(0.0, min(a[2], b[2]) - max(a[0], b[0]))
    iy = max(0.0, min(a[3], b[3]) - max(a[1], b[1]))
    return ix * iy / max(1e-9, (a[2] - a[0]) * (a[3] - a[1]))


def main():
    mtl = baca_mtl()
    foto = petakan_mtl(kumpulkan(mtl), mtl)
    n_buang = sum(f["buang"] for f in foto)
    foto = [f for f in foto if not f["buang"]]
    print(f"[*] {len(foto)} foto ({dict(Counter(f['sumber'] for f in foto))}), {n_buang} dibuang dari validasi dokter")
    print(f"[*] foto MTL yang ikut: {sum(bool(f['mtl']) for f in foto)} "
          f"(MTL total {sum(len(pd.read_csv(ROOT / 'data_splits' / f'{s}.csv')) for s in ('train', 'val', 'test'))})")

    for f in foto:
        f["hash"] = dhash(baca(f["path"], 0))
    n_grup = bagi(foto)
    print(f"[*] {n_grup} kelompok foto mirip")

    model = YOLO(str(FDI))
    if OUT.exists():
        shutil.rmtree(OUT)
    for s in ("train", "val", "test"):
        for d in ("images", "labels"):
            (OUT / d / s).mkdir(parents=True)

    stat, log = Counter(), []
    for n, f in enumerate(foto):
        img = baca(f["path"])
        if f["sumber"] == "roboflow":
            img = cv2.resize(img, (1280, 640), interpolation=cv2.INTER_CUBIC)  # kembalikan ke rasio panoramik 2:1
        H, W = img.shape[:2]
        kotak = list(f["kotak"])
        penghalang = [k[1:] for k in kotak] + [k[1:] for k in f.get("lain", [])]
        # pseudo-label gigi sehat dari YOLO penomoran
        r = model.predict(img, imgsz=1024, conf=0.25, agnostic_nms=True, verbose=False)[0]
        tambah = 0
        for b in r.boxes.xyxyn.tolist():
            if all(irisan(b, p) <= IRISAN_SEHAT and irisan(p, b) <= IRISAN_SEHAT for p in penghalang):
                kotak.append(("Healthy Teeth", *b))
                tambah += 1
        nama = f["nama"]
        cv2.imencode(".jpg", img, [cv2.IMWRITE_JPEG_QUALITY, 95])[1].tofile(str(OUT / "images" / f["split"] / f"{nama}.jpg"))
        baris = []
        for c, x1, y1, x2, y2 in kotak:
            x1, y1, x2, y2 = max(0, x1), max(0, y1), min(1, x2), min(1, y2)
            if x2 - x1 > 1e-4 and y2 - y1 > 1e-4:
                baris.append(f"{K[c]} {(x1+x2)/2:.6f} {(y1+y2)/2:.6f} {x2-x1:.6f} {y2-y1:.6f}")
                stat[f["split"], c] += 1
        (OUT / "labels" / f["split"] / f"{nama}.txt").write_text("\n".join(baris))
        log.append((f["sumber"], f["path"].name, f["split"], f["mtl"] or "", len(f["kotak"]), tambah))
        if n % 200 == 0:
            print(f"    {n}/{len(foto)}", flush=True)

    yaml.safe_dump({"path": OUT.as_posix(), "train": "images/train", "val": "images/val", "test": "images/test",
                    "names": {i: n for i, n in enumerate(KELAS)}}, open(OUT / "data.yaml", "w"), sort_keys=False)
    with open(OUT / "sumber.csv", "w", newline="", encoding="utf-8") as fh:
        csv.writer(fh).writerows([("sumber", "file", "split", "split_mtl", "kotak_asli", "gigi_sehat_pseudo"), *log])
    print("\nJumlah foto per split dan sumber:")
    print(pd.DataFrame(log, columns=["sumber", "file", "split", "mtl", "a", "b"]).pivot_table(
        index="sumber", columns="split", values="file", aggfunc="count", fill_value=0).to_string())
    print("\nJumlah kotak per kelas:")
    print(pd.Series(stat).unstack(0).reindex(KELAS).fillna(0).astype(int).to_string())


if __name__ == "__main__":
    main()
