# Dental MTL Watermarking

Kode penelitian Tugas Akhir:
**"Klasifikasi Penyakit Gigi pada Citra Radiograf Menggunakan Multi-Task Learning dan Evaluasi Pengaruh Watermarking terhadap Kinerja Model"**

**Peneliti:** Rafika Az Zahra Kusumastuti (NRP 5027231050)
**Departemen:** Teknologi Informasi, FTEIC, Institut Teknologi Sepuluh Nopember (ITS)
**Dosen Pembimbing:**
1. Hafara Firdausi, S.Kom., M.Kom.
2. Gagatsatya Adiatmaja, S.T., M.Kom.

**Aplikasi web (DentalScan):** https://huggingface.co/spaces/araapk/dental-mtl-watermarking

---

## Ringkasan Penelitian

1. **Klasifikasi Multi-Task Learning (MTL)** pada citra radiograf panoramik gigi (OPG), dengan dua tugas sekaligus:
   - **Task 1:** sehat atau sakit.
   - **Task 2:** enam kondisi gigi, yaitu *Healthy Teeth*, *Caries*, *Impacted Teeth*, BDC-BDR, *Infection*, dan *Fractured Teeth*.

   Backbone yang diuji adalah ConvNeXt V2 (Atto, Femto, Tiny), ResNet-50, dan VGG-16 BN. Optimizer yang diuji adalah AdamW, RAdam, Lion, SAM, dan ASAM. Setiap kombinasi dilatih tanpa dan dengan CLAHE, pada split utama 70:15:15 dan split pembanding 40:10:50.
2. **Model pembanding YOLO** (YOLO11s, YOLOv8s, YOLO12s) untuk deteksi enam kondisi gigi dan penomoran gigi FDI. Hasil deteksi juga diubah menjadi label tingkat citra agar bisa dibandingkan langsung dengan MTL.
3. **Watermarking reversibel**: metadata pasien dienkripsi dengan AES-128 (mode CTR), lalu disisipkan dengan metode *Difference Expansion* pada payload 64, 256, 1024, 2048, dan 4096 bit. Setelah itu diukur pengaruhnya terhadap kualitas citra dan kinerja model.

## Ringkasan Hasil (data uji 70:15:15, 69 citra)

| Model | Acc Task 1 | F1 Task 1 | Acc Task 2 | F1 makro Task 2 |
|---|---|---|---|---|
| MTL ResNet-50 (Lion + CLAHE), terbaik | 94,20% | 96,88% | 59,42% | 41,26% |
| YOLOv8s, diubah ke label citra | 89,86% | 94,31% | 63,77% | 42,98% |

- Pada deteksi kotak di 988 citra uji, ketiga versi YOLO hampir sama: mAP50 0,452 sampai 0,465. YOLOv8s dipakai di web karena mAP50 validasinya tertinggi.
- Watermarking: PSNR rata-rata 63,06 sampai 82,65 dB, BER 0%, dan seluruh metadata dapat dipulihkan pada semua payload. Akurasi Task 1 tidak berubah, sedangkan akurasi Task 2 berubah paling banyak 1,45 poin, setara 1 dari 69 citra.

Rincian lengkap per model, optimizer, dan CLAHE ada di `outputs/reports/` dan `outputs_40_10_50/reports/`.

---

## Struktur Direktori

```text
Dental-MTL-Watermarking/
├── data_splits/                 # Split utama 70:15:15 (train/val/test.csv)
├── data_splits_40_10_50/        # Split pembanding 40:10:50
├── notebooks/                   # Notebook rekap hasil
├── outputs/                     # Hasil split 70:15:15
│   ├── figures/                 # Kurva training dan confusion matrix per optimizer
│   ├── reports/                 # Metrik CSV/JSON per optimizer, ensemble, watermark
│   ├── yolo_regio/              # YOLO penomoran gigi FDI (metrik, kurva, bobot best.pt)
│   ├── yolo_penyakit/           # YOLO deteksi 6 kondisi gigi + perbandingan tingkat citra
│   └── yolo_restorasi/          # Detektor restorasi dan hasil cek citra berlabel sehat
├── outputs_40_10_50/            # Hasil split 40:10:50 (figures, reports)
├── src/
│   ├── config.py                # Hyperparameter, path, parameter watermark
│   ├── 01_train.py              # Training MTL dua fase
│   ├── 02_evaluate.py           # Evaluasi dan confusion matrix
│   ├── 03_compare_models.py     # Perbandingan model, ensemble, CLAHE, dan antar-split
│   ├── 04_run_all_models.py     # Menjalankan semua backbone x optimizer
│   ├── dataset/                 # Split dataset, augmentasi offline, dataloader + CLAHE
│   ├── models/mtl_models.py     # Arsitektur MTL dua head
│   ├── watermarking/            # AES-128, Difference Expansion, evaluasi dampak watermark
│   ├── yolo/                    # Pipeline YOLO (01 sampai 08)
│   └── yolo_web.py              # Deteksi YOLO untuk aplikasi web
├── web/                         # Frontend React + Vite
├── server.py                    # Backend: inferensi MTL, YOLO, dan watermarking
├── app.py                       # Prototipe lama berbasis Streamlit (tidak dipakai lagi)
├── Dockerfile                   # Image backend untuk deployment
├── requirements.txt             # Dependensi training
└── requirements-deploy.txt      # Dependensi backend (CPU)
```

**Tidak ada di repositori:**
- Dataset citra (`data/`, folder dataset asli).
- Bobot model MTL (`*.pth`). Ukurannya sekitar 2,9 GB per split, dan beberapa file melebihi batas 100 MB per file di GitHub.
- Folder `validasi_dataset/`, karena berisi data pasien.

---

## Cara Menjalankan

```bash
git clone https://github.com/araapk/Dental-MTL-Watermarking.git
cd Dental-MTL-Watermarking
pip install -r requirements.txt
```

**1. Pembagian dataset** (label hasil validasi, foto mirip dikelompokkan agar tidak bocor antar-split)
```bash
python src/dataset/01_split_dataset.py --split-mode both
```

**2. Training MTL**, 5 backbone x 5 optimizer, tanpa dan dengan CLAHE
```bash
python src/04_run_all_models.py --optimizer all --split-mode 70_15_15
python src/04_run_all_models.py --optimizer all --split-mode 70_15_15 --clahe
python src/04_run_all_models.py --optimizer all --split-mode 40_10_50
python src/04_run_all_models.py --optimizer all --split-mode 40_10_50 --clahe
python src/03_compare_models.py --compare-splits
```
Melatih satu model saja: `python src/01_train.py --model resnet50 --optimizer lion`

**3. YOLO penomoran gigi FDI**
```bash
python src/yolo/01_siapkan_regio.py
python src/yolo/02_latih.py --model yolo11s yolov8s yolo12s
python src/yolo/05_pseudo_regio.py
python src/yolo/02_latih.py --model yolo11s yolov8s yolo12s --data yolo_regio_plus --nama _plus
python src/yolo/03_contoh.py
```

**4. YOLO deteksi 6 kondisi gigi**, lalu perbandingan dengan MTL pada tingkat citra
```bash
python src/yolo/07_siapkan_penyakit.py
python src/yolo/02_latih.py --data yolo_penyakit --out yolo_penyakit --epoch 30
python src/yolo/08_tingkat_citra.py
```
Kalau training terputus, misalnya karena memori GPU penuh, lanjutkan dengan `--lanjut`. Opsi `--batch` bisa diturunkan bila perlu.

**5. Detektor restorasi dan cek citra berlabel sehat**
```bash
python -c "import importlib.util as u; s=u.spec_from_file_location('m','src/yolo/04_detektor_restorasi.py'); m=u.module_from_spec(s); s.loader.exec_module(m); m.latih()"
python src/yolo/06_cek_sehat.py
```

**6. Watermarking**
```bash
python src/watermarking/aes_cipher.py
python src/watermarking/05_evaluate_watermark_impact.py --split-mode 70_15_15
python src/watermarking/05_evaluate_watermark_impact.py --split-mode 40_10_50
```

**7. Aplikasi web lokal**
```bash
cd web && npm install && npm run build && cd ..
python server.py
```
Buka `http://localhost:8000`. Server menyajikan frontend dari `web/dist/` sekaligus API `/predict`.

---

## Deployment

- **Frontend:** build statis `web/dist/` di Hugging Face Space `araapk/dental-mtl-watermarking`.
- **Backend:** image dari `Dockerfile` di Azure Container Apps (port 7860, CPU). Image ini berisi:
  - ensemble MTL ConvNeXt V2 Tiny + ResNet-50 (SAM)
  - YOLO12s untuk penomoran gigi
  - YOLOv8s untuk deteksi kondisi gigi
