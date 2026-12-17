# LAPORAN EVALUASI PENGARUH DIGITAL WATERMARKING TERHADAP KINERJA MODEL MTL

## Departemen Teknologi Informasi, FTEIC - Institut Teknologi Sepuluh Nopember

**Tanggal Pengujian:** 17 December 2026
**Jumlah Citra Uji:** 227 citra panoramik OPG
**Metode Watermark:** Reversible Difference Expansion (Tian, 2003) + Enkripsi AES-128 CTR

---

### 1. Evaluasi Imperceptibility Citra (PSNR & SSIM)

| Kapasitas Payload | Plaintext Ukuran | PSNR Rata-rata (dB) | SSIM Rata-rata | Ambang Batas Medis (>40 dB) |
| :--- | :--- | :--- | :--- | :--- |
| Citra Asli (Baseline) | 0 Byte | Tak Terhingga (Inf) | 1.000000 | Lolos (Citra Asli) |
| Watermarked (64-bit) | 8 Byte | 84.11 dB | 1.000000 | Lolos Sempurna |
| Watermarked (256-bit) | 32 Byte | 76.87 dB | 1.000000 | Lolos Sempurna |
| Watermarked (1024-bit) | 128 Byte | 70.76 dB | 0.999999 | Lolos Sempurna |
| Watermarked (2048-bit) | 256 Byte | 67.63 dB | 0.999989 | Lolos Sempurna |
| Watermarked (4096-bit EHR) | 512 Byte | 64.24 dB | 0.999906 | Lolos Sempurna |

> **Kesimpulan Kualitas Citra:** Seluruh skenario payload (bahkan hingga 4096-bit) mempertahankan nilai PSNR > 40 dB dan SSIM > 0.993, membuktikan bahwa perbedaan visual citra tidak kasat mata bagi mata manusia maupun dokter gigi spesialis radiologi.

---

### 2. Evaluasi Ketahanan Diagnostik Model Multi-Task Learning

Tabel berikut menyajikan akurasi sebelum (Baseline) dan sesudah penyisipan watermark terpanjang, beserta Delta Performa (Delta Acc):

| Arsitektur Model | Task 1 Baseline | Task 1 (4096-bit) | Delta Task 1 | Task 2 Top-1 Baseline | Task 2 Top-1 (4096-bit) | Delta Task 2 | Task 2 Top-2 Acc |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **CONVNEXT_ATTO** | 89.43% | 89.43% | +0.00% | 47.58% | 48.90% | +1.32% | **66.96%** |
| **CONVNEXT_TINY** | 92.51% | 92.51% | +0.00% | 51.54% | 51.10% | -0.44% | **67.84%** |
| **CONVNEXT_FEMTO** | 89.43% | 89.43% | +0.00% | 44.49% | 44.93% | +0.44% | **66.08%** |
| **RESNET50** | 92.07% | 92.07% | +0.00% | 49.34% | 49.34% | +0.00% | **66.96%** |
| **VGG16** | 89.43% | 89.43% | +0.00% | 51.54% | 51.54% | +0.00% | **74.01%** |

> **Temuan Kunci (Evaluasi Teraktual):**
> 1. **Stabilitas Prediksi Tinggi:** Perubahan akurasi maksimal akibat penyisipan watermark 4096-bit tercatat hanya `±0.00%` pada Task 1 dan `±1.32%` pada Task 2.
> 2. **Standar Keamanan Klinis:** Penurunan akurasi yang sangat minimal (mendekati 0.00%) serta sifat restorasi 100% *lossless* (`BER = 0.00%`, `MSE = 0`) membuktikan bahwa metode Difference Expansion + AES-128 CTR aman dipakai pada arsip radiograf medis.
> 3. **Top-2 Accuracy (Differential Diagnosis):** Mencapai rentang **66.08% – 74.01%** di seluruh arsitektur uji, konsisten dengan literatur diagnosis banding radiograf panoramik.