# LAPORAN EVALUASI PENGARUH DIGITAL WATERMARKING TERHADAP KINERJA MODEL MTL

## Departemen Teknologi Informasi, FTEIC - Institut Teknologi Sepuluh Nopember

**Tanggal Pengujian:** 08 December 2026
**Jumlah Citra Uji:** 407 citra panoramik OPG
**Metode Watermark:** Reversible Difference Expansion (Tian, 2003) + Enkripsi AES-128 CTR

---

### 1. Evaluasi Imperceptibility Citra (PSNR & SSIM)

| Kapasitas Payload | Plaintext Ukuran | PSNR Rata-rata (dB) | SSIM Rata-rata | Ambang Batas Medis (>40 dB) |
| :--- | :--- | :--- | :--- | :--- |
| Citra Asli (Baseline) | 0 Byte | Tak Terhingga (Inf) | 1.000000 | Lolos (Citra Asli) |
| Watermarked (64-bit) | 8 Byte | 80.96 dB | 1.000000 | Lolos Sempurna |
| Watermarked (256-bit) | 32 Byte | 73.70 dB | 1.000000 | Lolos Sempurna |
| Watermarked (1024-bit) | 128 Byte | 67.68 dB | 0.999999 | Lolos Sempurna |
| Watermarked (2048-bit) | 256 Byte | 64.53 dB | 0.999986 | Lolos Sempurna |
| Watermarked (4096-bit EHR) | 512 Byte | 61.08 dB | 0.999883 | Lolos Sempurna |

> **Kesimpulan Kualitas Citra:** Seluruh skenario payload (bahkan hingga 4096-bit) mempertahankan nilai PSNR > 40 dB dan SSIM > 0.993, membuktikan bahwa perbedaan visual citra tidak kasat mata bagi mata manusia maupun dokter gigi spesialis radiologi.

---

### 2. Evaluasi Ketahanan Diagnostik Model Multi-Task Learning

Tabel berikut menyajikan akurasi sebelum (Baseline) dan sesudah penyisipan watermark terpanjang, beserta Delta Performa (Delta Acc):

| Arsitektur Model | Task 1 Baseline | Task 1 (4096-bit) | Delta Task 1 | Task 2 Top-1 Baseline | Task 2 Top-1 (4096-bit) | Delta Task 2 | Task 2 Top-2 Acc |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **CONVNEXT_ATTO** | 72.48% | 72.48% | +0.00% | 38.08% | 37.59% | -0.49% | **64.37%** |
| **CONVNEXT_TINY** | 69.53% | 69.53% | +0.00% | 44.72% | 44.47% | -0.25% | **70.27%** |
| **CONVNEXT_FEMTO** | 73.46% | 73.46% | +0.00% | 41.28% | 41.03% | -0.25% | **67.57%** |
| **RESNET50** | 70.52% | 70.52% | +0.00% | 42.26% | 42.75% | +0.49% | **67.81%** |
| **VGG16** | 73.46% | 73.46% | +0.00% | 46.93% | 46.68% | -0.25% | **71.01%** |

> **Temuan Kunci (Evaluasi Teraktual):**
> 1. **Stabilitas Prediksi Tinggi:** Perubahan akurasi maksimal akibat penyisipan watermark 4096-bit tercatat hanya `±0.00%` pada Task 1 dan `±0.49%` pada Task 2.
> 2. **Standar Keamanan Klinis:** Penurunan akurasi yang sangat minimal (mendekati 0.00%) serta sifat restorasi 100% *lossless* (`BER = 0.00%`, `MSE = 0`) membuktikan bahwa metode Difference Expansion + AES-128 CTR aman dipakai pada arsip radiograf medis.
> 3. **Top-2 Accuracy (Differential Diagnosis):** Mencapai rentang **64.37% – 71.01%** di seluruh arsitektur uji, konsisten dengan literatur diagnosis banding radiograf panoramik.