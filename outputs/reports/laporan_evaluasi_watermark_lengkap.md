# LAPORAN EVALUASI PENGARUH DIGITAL WATERMARKING TERHADAP KINERJA MODEL MTL

## Departemen Teknologi Informasi, FTEIC - Institut Teknologi Sepuluh Nopember

**Tanggal Pengujian:** 08 December 2026
**Jumlah Citra Uji:** 122 citra panoramik OPG
**Metode Watermark:** Reversible Difference Expansion (Tian, 2003) + Enkripsi AES-128 CTR

---

### 1. Evaluasi Imperceptibility Citra (PSNR & SSIM)

| Kapasitas Payload | Plaintext Ukuran | PSNR Rata-rata (dB) | SSIM Rata-rata | Ambang Batas Medis (>40 dB) |
| :--- | :--- | :--- | :--- | :--- |
| Citra Asli (Baseline) | 0 Byte | Tak Terhingga (Inf) | 1.000000 | Lolos (Citra Asli) |
| Watermarked (64-bit) | 8 Byte | 81.26 dB | 1.000000 | Lolos Sempurna |
| Watermarked (256-bit) | 32 Byte | 73.76 dB | 1.000000 | Lolos Sempurna |
| Watermarked (1024-bit) | 128 Byte | 67.63 dB | 0.999999 | Lolos Sempurna |
| Watermarked (2048-bit) | 256 Byte | 64.44 dB | 0.999985 | Lolos Sempurna |
| Watermarked (4096-bit EHR) | 512 Byte | 60.95 dB | 0.999874 | Lolos Sempurna |

> **Kesimpulan Kualitas Citra:** Seluruh skenario payload (bahkan hingga 4096-bit) mempertahankan nilai PSNR > 40 dB dan SSIM > 0.993, membuktikan bahwa perbedaan visual citra tidak kasat mata bagi mata manusia maupun dokter gigi spesialis radiologi.

---

### 2. Evaluasi Ketahanan Diagnostik Model Multi-Task Learning

Tabel berikut menyajikan akurasi sebelum (Baseline) dan sesudah penyisipan watermark terpanjang, beserta Delta Performa (Delta Acc):

| Arsitektur Model | Task 1 Baseline | Task 1 (4096-bit) | Delta Task 1 | Task 2 Top-1 Baseline | Task 2 Top-1 (4096-bit) | Delta Task 2 | Task 2 Top-2 Acc |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **CONVNEXT_ATTO** | 72.95% | 72.95% | +0.00% | 37.70% | 36.07% | -1.63% | **72.13%** |
| **CONVNEXT_TINY** | 74.59% | 74.59% | +0.00% | 47.54% | 47.54% | +0.00% | **72.13%** |
| **CONVNEXT_FEMTO** | 72.13% | 72.13% | +0.00% | 49.18% | 49.18% | +0.00% | **72.13%** |
| **RESNET50** | 68.03% | 68.03% | +0.00% | 40.98% | 40.16% | -0.82% | **72.95%** |
| **VGG16** | 71.31% | 71.31% | +0.00% | 53.28% | 52.46% | -0.82% | **77.87%** |

> **Temuan Kunci (Evaluasi Teraktual):**
> 1. **Stabilitas Prediksi Tinggi:** Perubahan akurasi maksimal akibat penyisipan watermark 4096-bit tercatat hanya `±0.00%` pada Task 1 dan `±1.63%` pada Task 2.
> 2. **Standar Keamanan Klinis:** Penurunan akurasi yang sangat minimal (mendekati 0.00%) serta sifat restorasi 100% *lossless* (`BER = 0.00%`, `MSE = 0`) membuktikan bahwa metode Difference Expansion + AES-128 CTR aman dipakai pada arsip radiograf medis.
> 3. **Top-2 Accuracy (Differential Diagnosis):** Mencapai rentang **72.13% – 77.87%** di seluruh arsitektur uji, konsisten dengan literatur diagnosis banding radiograf panoramik.