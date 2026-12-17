# Deteksi YOLO untuk web: kotak gigi bernomor FDI dan kotak temuan restorasi/kelainan.
# Koordinat dikembalikan ternormalisasi (0..1) terhadap citra yang dikirim, agar bisa digambar di atas pratinjau.

import os
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
BOBOT_FDI = Path(os.environ.get("YOLO_FDI", ROOT / "outputs/yolo_regio/yolo12s/weights/best.pt"))


def _pilih_detektor():
    """Detektor 6 kelas (outputs/yolo_penyakit) dengan mAP50 val tertinggi; bila belum ada, detektor restorasi."""
    if os.environ.get("YOLO_TEMUAN"):
        return Path(os.environ["YOLO_TEMUAN"])
    import json
    kandidat = []
    for h in (ROOT / "outputs/yolo_penyakit").glob("*/hasil.json"):
        bobot = h.parent / "weights/best.pt"
        if bobot.exists():
            kandidat.append((json.loads(h.read_text())["val"]["mAP50"], bobot))
    if kandidat:
        return max(kandidat)[1]
    return ROOT / "outputs/yolo_restorasi/yolo11s/weights/best.pt"


BOBOT_TEMUAN = _pilih_detektor()

# Nama kelas detektor -> label Indonesia dan jenis temuan (6 kelas penelitian + kelas Roboflow lama)
TEMUAN = {
    "Healthy Teeth": ("Gigi sehat", "sehat"),
    "Impacted teeth": ("Impaksi", "kelainan"),
    "BDC-BDR": ("BDC-BDR", "kelainan"),
    "Infection": ("Infeksi", "kelainan"),
    "Fractured Teeth": ("Fraktur", "kelainan"),
    "Caries": ("Karies", "kelainan"),
    "Periapical lesion": ("Lesi periapikal", "kelainan"),
    "Root Piece": ("Sisa akar", "kelainan"),
    "Missing teeth": ("Gigi hilang", "gigi_hilang"),
    "Filling": ("Tambalan", "restorasi"),
    "Crown": ("Mahkota tiruan", "restorasi"),
    "Root Canal Treatment": ("Perawatan saluran akar", "restorasi"),
    "Implant": ("Implan", "restorasi"),
}

_MODEL = {}


def _muat(kunci, path):
    if kunci not in _MODEL:
        from ultralytics import YOLO
        _MODEL[kunci] = YOLO(str(path)) if path.exists() else None
    return _MODEL[kunci]


def tersedia():
    return BOBOT_FDI.exists() and BOBOT_TEMUAN.exists()


def _norm(b, w, h):
    x1, y1, x2, y2 = b
    return [round(max(0.0, x1 / w), 4), round(max(0.0, y1 / h), 4), round(min(1.0, x2 / w), 4), round(min(1.0, y2 / h), 4)]


def _overlap(a, b):
    # Luas irisan dibagi luas kotak a (kotak temuan)
    ix = max(0.0, min(a[2], b[2]) - max(a[0], b[0]))
    iy = max(0.0, min(a[3], b[3]) - max(a[1], b[1]))
    luas = max(1e-9, (a[2] - a[0]) * (a[3] - a[1]))
    return ix * iy / luas


def deteksi(img_bgr, conf_fdi=0.25, conf_temuan=0.4):
    """img_bgr: array uint8 HxWx3 (BGR). Mengembalikan dict gigi, temuan, dan nama model."""
    import cv2

    h, w = img_bgr.shape[:2]
    hasil = {"gigi": [], "temuan": [], "model_fdi": BOBOT_FDI.parent.parent.name,
             "model_temuan": BOBOT_TEMUAN.parent.parent.name}

    # 1) Gigi + nomor FDI: sama dengan 05_pseudo_regio.py (imgsz 1024, NMS agnostik, nomor ganda -> paling yakin)
    m = _muat("fdi", BOBOT_FDI)
    if m is not None:
        r = m.predict(img_bgr, imgsz=1024, conf=conf_fdi, agnostic_nms=True, verbose=False)[0]
        terbaik = {}
        for b, c, s in zip(r.boxes.xyxy.tolist(), r.boxes.cls.tolist(), r.boxes.conf.tolist()):
            fdi = r.names[int(c)]
            if fdi not in terbaik or s > terbaik[fdi][1]:
                terbaik[fdi] = (b, s)
        hasil["gigi"] = [{"fdi": k, "box": _norm(b, w, h), "conf": round(float(s), 3)}
                         for k, (b, s) in sorted(terbaik.items())]

    # 2) Temuan. Detektor 6 kelas: citra asli imgsz 1024 (sama dengan pelatihan 07_siapkan_penyakit.py).
    #    Detektor restorasi lama: ditarik ke 640x640 seperti preprocessing Roboflow (06_cek_sehat.py).
    m = _muat("temuan", BOBOT_TEMUAN)
    if m is not None:
        enam_kelas = "Healthy Teeth" in m.names.values()
        if enam_kelas:
            r = m.predict(img_bgr, imgsz=1024, conf=conf_temuan, verbose=False)[0]
            uk = (w, h)
        else:
            kecil = cv2.resize(img_bgr, (640, 640), interpolation=cv2.INTER_AREA)
            r = m.predict(kecil, imgsz=640, conf=conf_temuan, verbose=False)[0]
            uk = (640, 640)
        for b, c, s in zip(r.boxes.xyxy.tolist(), r.boxes.cls.tolist(), r.boxes.conf.tolist()):
            nama = r.names[int(c)]
            label, jenis = TEMUAN.get(nama, (nama, "lainnya"))
            box = _norm(b, *uk)
            # Nomor gigi = kotak gigi yang paling banyak beririsan dengan kotak temuan (minimal 30%)
            fdi, skor = None, 0.3
            if jenis != "gigi_hilang":
                for g in hasil["gigi"]:
                    o = _overlap(box, g["box"])
                    if o > skor:
                        fdi, skor = g["fdi"], o
            hasil["temuan"].append({"kelas": nama, "label": label, "jenis": jenis, "box": box,
                                    "conf": round(float(s), 3), "fdi": fdi})
        hasil["temuan"].sort(key=lambda t: (t["jenis"] != "kelainan", t["jenis"] == "sehat", -t["conf"]))
        hasil["enam_kelas"] = enam_kelas
    return hasil


def dari_pil(pil_image, **kw):
    arr = np.array(pil_image.convert("RGB"))[:, :, ::-1].copy()
    return deteksi(arr, **kw)
