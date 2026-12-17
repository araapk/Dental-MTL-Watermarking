"""Melatih YOLO11s (utama), YOLOv8s dan YOLO12s (pembanding) untuk gigi + nomor FDI.

Pengaturan semua model sama: maks 30 epoch, berhenti lebih awal bila mAP val tidak naik 10 epoch.
Model dipilih dari data VAL, TEST hanya untuk angka akhir.
Pakai: python src/yolo/02_latih.py [--epoch 30] [--patience 10] [--model yolo11s yolov8s yolo12s] [--data yolo_regio_plus --nama _plus]
Deteksi 6 kelas: python src/yolo/02_latih.py --data yolo_penyakit --out yolo_penyakit --epoch 30
"""
import argparse, json
from pathlib import Path
from ultralytics import YOLO, settings

ROOT = Path(__file__).resolve().parents[2]
BOBOT = ROOT / "data/bobot_awal"


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--epoch", type=int, default=50, help="batas maksimum epoch")
    p.add_argument("--model", nargs="+", default=["yolo11s", "yolov8s", "yolo12s"])
    p.add_argument("--batch", type=int, default=8)
    p.add_argument("--patience", type=int, default=10, help="berhenti bila mAP val tidak naik selama N epoch")
    p.add_argument("--nama", default="")
    p.add_argument("--data", default="yolo_regio", help="folder di data/, mis. yolo_regio_plus (DENTEX + pseudo-label)")
    p.add_argument("--out", default="yolo_regio", help="folder di outputs/, mis. yolo_penyakit untuk detektor 6 kelas")
    p.add_argument("--workers", type=int, default=4)
    p.add_argument("--lanjut", action="store_true",
                   help="lanjutkan training yang terputus dari weights/last.pt (epoch, optimizer, best tetap)")
    a = p.parse_args()
    settings.update({"sync": False})  # jangan kirim statistik pemakaian
    BOBOT.mkdir(parents=True, exist_ok=True)
    data, out = str(ROOT / "data" / a.data / "data.yaml"), ROOT / "outputs" / a.out
    for m in a.model:
        nama = m + a.nama
        last = out / nama / "weights/last.pt"
        if a.lanjut and last.exists():
            # semua pengaturan diambil dari checkpoint; hanya batch & workers boleh diubah untuk hemat memori
            YOLO(str(last)).train(resume=True, batch=a.batch, workers=a.workers)
        else:
            YOLO(str(BOBOT / f"{m}.pt")).train(
                data=data, epochs=a.epoch, patience=a.patience, imgsz=1024, batch=a.batch, workers=a.workers,
                seed=42, deterministic=True, project=str(out), name=nama, exist_ok=True,
                fliplr=0.0, flipud=0.0,          # flip menukar gigi kiri dan kanan
                mosaic=0.0, mixup=0.0,           # posisi gigi dalam rahang harus utuh
                degrees=3.0, translate=0.05, scale=0.15, hsv_h=0.0, hsv_s=0.0, hsv_v=0.3, erasing=0.0,
                plots=True)
        terbaik = YOLO(str(out / nama / "weights/best.pt"))
        hasil = {}
        for s in ("val", "test"):
            r = terbaik.val(data=data, split=s, imgsz=1024, batch=a.batch, workers=a.workers,
                            project=str(out / nama), name=f"eval_{s}", exist_ok=True)
            b = r.box
            hasil[s] = {"precision": float(b.mp), "recall": float(b.mr), "mAP50": float(b.map50),
                        "mAP50_95": float(b.map), "ms_per_citra": float(r.speed["inference"]),
                        "AP50_per_FDI": {r.names[int(c)]: float(v) for c, v in zip(b.ap_class_index, b.ap50)}}
        (out / nama / "hasil.json").write_text(json.dumps(hasil, indent=2))
        for s, h in hasil.items():
            print("HASIL", nama, s, {k: round(v, 4) for k, v in h.items() if k != "AP50_per_FDI"}, flush=True)


if __name__ == "__main__":
    main()
