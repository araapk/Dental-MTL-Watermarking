# dental-mtl-watermarking

Repositori ini memuat implementasi resmi untuk penelitian Tugas Akhir:
**"Klasifikasi Penyakit Gigi pada Citra Radiograf Menggunakan Multi-Task Learning dan Evaluasi Pengaruh Watermarking terhadap Kinerja Model"**

**Peneliti:** Rafika Az Zahra Kusumastuti (NRP 5027231050)  
**Departemen:** Teknologi Informasi, FTEIC - Institut Teknologi Sepuluh Nopember (ITS)  
**Dosen Pembimbing:**  
1. Hafara Firdausi, S.Kom., M.Kom.  
2. Gagatsatya Adiatmaja, S.T., M.Kom.  

---

## 📌 Ringkasan Penelitian
Penelitian ini bertujuan untuk:
1. Mengembangkan model **Multi-Task Learning (MTL)** berbasis arsitektur SOTA **ConvNeXt V2** untuk mendiagnosis citra radiograf panoramik gigi (OPG) dalam dua tingkatan tugas secara simultan:
   - **Task 1 (Deteksi Biner):** Mengklasifikasikan kondisi Sehat (*Healthy*) vs Terindikasi Penyakit (*Diseased*).
   - **Task 2 (Klasifikasi Multi-Kelas):** Mengklasifikasikan 6 kategori kondisi gigi (*Healthy Teeth, Caries, Impacted Teeth, BDC-BDR, Infection, Fractured Teeth*).
2. Mengevaluasi ketahanan (*robustness*) model terhadap penyisipan **Digital Watermarking** terenkripsi **AES-128** menggunakan metode *Difference Expansion* (DE) dengan variasi muatan payload **64-bit, 256-bit, dan 1024-bit** (mengacu regulasi Permenkes No. 24 Tahun 2022 tentang Rekam Medis Elektronik).

---

## Struktur Direktori Proyek

```text
dental-mtl-watermarking/
├── data_splits/                        # Metadata split train.csv, val.csv, test.csv
├── notebooks/                          # Notebook dokumentasi & laporan eksperimen (.ipynb)
├── outputs/
│   ├── figures/                        # Kurva training & confusion matrix per optimizer
│   ├── models/                         # Bobot model terbaik (.pth, di-ignore oleh git)
│   └── reports/                        # Rekapitulasi metrik CSV & laporan evaluasi
├── src/
│   ├── dataset/
│   │   ├── 01_split_dataset.py         # Pembagian dataset train/val/test (70/15/15)
│   │   ├── 02_augment_fractured_offline.py  # Augmentasi offline kelas minoritas
│   │   └── dataloader.py               # Transformasi citra, CLAHE, & DataLoader PyTorch
│   ├── models/
│   │   └── mtl_models.py               # Arsitektur Dual-Head MTL (ConvNeXt V2, ResNet-50, VGG-16)
│   ├── watermarking/
│   │   ├── aes_cipher.py               # Enkripsi/dekripsi metadata pasien AES-128 GCM
│   │   ├── difference_expansion.py     # Penyisipan watermark Difference Expansion (PSNR/SSIM)
│   │   └── 05_evaluate_watermark_impact.py # Evaluasi dampak watermarking terhadap model MTL
│   ├── config.py                       # Konfigurasi hyperparameter, path, & parameter watermark
│   ├── 01_train.py                     # Pipeline training 2-fase (SAM, ASAM, Lion, RAdam, AdamW)
│   ├── 02_evaluate.py                  # Evaluasi metrik klinis & confusion matrix per model
│   ├── 03_compare_models.py            # Komparasi semua model, ensemble, & CLAHE vs non-CLAHE
│   └── 04_run_all_models.py            # Orkestrator otomatis seluruh model & optimizer
├── web/                                # Frontend React + Vite + Tailwind CSS (UI Klinis Utama)
│   └── dist/                           # Build statis siap layan oleh server.py / static host
├── server.py                           # Backend HTTP PyTorch Inference, Watermarking, & UAT API
├── app.py                              # Prototipe lokal lama berbasis Streamlit (opsional/legacy)
├── Dockerfile                          # Image container produksi (menjalankan server.py di port 7860)
├── requirements.txt                    # Daftar dependensi lengkap (training & eksperimen lokal)
├── requirements-deploy.txt             # Dependensi ringan CPU untuk deployment web backend
└── README.md
```

---

## Cara Menjalankan

### 1. Kloning Repositori & Install Dependensi
```bash
git clone https://github.com/araapk/Dental-MTL-Watermarking.git
cd Dental-MTL-Watermarking
pip install -r requirements.txt
```

### 2. Preprocessing & Split Dataset
```bash
python src/dataset/01_split_dataset.py
python src/dataset/02_augment_fractured_offline.py
```

### 3. Pelatihan & Evaluasi Model Multi-Task
* **Latih satu model** (contoh: `vgg16` dengan optimizer `sam`):
  ```bash
  python src/01_train.py --model vgg16 --optimizer sam
  ```
* **Jalankan seluruh model & semua optimizer otomatis**:
  ```bash
  python src/04_run_all_models.py --optimizer all
  ```
* **Jalankan seluruh model dengan CLAHE**:
  ```bash
  python src/04_run_all_models.py --optimizer all --clahe
  ```

### 4. Evaluasi Pengaruh Digital Watermarking
```bash
python src/watermarking/05_evaluate_watermark_impact.py
```

### 5. Menjalankan Aplikasi Web Klinis (UAT Offline Lokal & Cloud)
* **UAT Offline (Lokal + GPU):**
  ```bash
  python server.py
  ```
  Buka **`http://localhost:8000`** pada browser (`server.py` menyajikan frontend React `web/dist/` sekaligus API PyTorch & watermarking).
* **Rebuild Frontend (jika mengubah `web/src/`):**
  ```bash
  cd web
  npm install
  npm run build
  ```
