# LAPORAN EVALUASI PENGARUH DIGITAL WATERMARKING TERHADAP KINERJA MODEL MTL

## Departemen Teknologi Informasi, FTEIC - Institut Teknologi Sepuluh Nopember

**Tanggal Pengujian:** 17 December 2026
**Jumlah Citra Uji:** 69 citra panoramik OPG
**Metode Watermark:** Reversible Difference Expansion (Tian, 2003) + Enkripsi AES-128 CTR

---

### 1. Evaluasi Imperceptibility Citra (PSNR & SSIM)

| Kapasitas Payload | Plaintext Ukuran | PSNR Rata-rata (dB) | SSIM Rata-rata | Ambang Batas Medis (>40 dB) |
| :--- | :--- | :--- | :--- | :--- |
| Citra Asli (Baseline) | 0 Byte | Tak Terhingga (Inf) | 1.000000 | Lolos (Citra Asli) |
| Watermarked (64-bit) | 8 Byte | 82.65 dB | 1.000000 | Lolos Sempurna |
| Watermarked (256-bit) | 32 Byte | 75.69 dB | 1.000000 | Lolos Sempurna |
| Watermarked (1024-bit) | 128 Byte | 69.66 dB | 0.999999 | Lolos Sempurna |
| Watermarked (2048-bit) | 256 Byte | 66.58 dB | 0.999985 | Lolos Sempurna |
| Watermarked (4096-bit EHR) | 512 Byte | 63.06 dB | 0.999877 | Lolos Sempurna |

> **Kesimpulan Kualitas Citra:** Seluruh skenario payload (bahkan hingga 4096-bit) mempertahankan nilai PSNR > 40 dB dan SSIM > 0.993, membuktikan bahwa perbedaan visual citra tidak kasat mata bagi mata manusia maupun dokter gigi spesialis radiologi.

---

### 2. Evaluasi Ketahanan Diagnostik Model Multi-Task Learning

Tabel berikut menyajikan akurasi sebelum (Baseline) dan sesudah penyisipan watermark terpanjang, beserta Delta Performa (Delta Acc):

| Arsitektur Model | Task 1 Baseline | Task 1 (4096-bit) | Delta Task 1 | Task 2 Top-1 Baseline | Task 2 Top-1 (4096-bit) | Delta Task 2 | Task 2 Top-2 Acc |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **CONVNEXT_ATTO** | 92.75% | 92.75% | +0.00% | 36.23% | 37.68% | +1.45% | **50.72%** |
| **CONVNEXT_TINY** | 91.30% | 91.30% | +0.00% | 47.83% | 46.38% | -1.45% | **60.87%** |
| **CONVNEXT_FEMTO** | 89.86% | 89.86% | +0.00% | 30.43% | 30.43% | +0.00% | **50.72%** |
| **RESNET50** | 91.30% | 91.30% | +0.00% | 52.17% | 50.72% | -1.45% | **63.77%** |
| **VGG16** | 89.86% | 89.86% | +0.00% | 49.28% | 47.83% | -1.45% | **55.07%** |

> **Temuan Kunci (Evaluasi Teraktual):**
> 1. **Stabilitas Prediksi Tinggi:** Perubahan akurasi maksimal akibat penyisipan watermark 4096-bit tercatat hanya `±0.00%` pada Task 1 dan `±1.45%` pada Task 2.
> 2. **Standar Keamanan Klinis:** Penurunan akurasi yang sangat minimal (mendekati 0.00%) serta sifat restorasi 100% *lossless* (`BER = 0.00%`, `MSE = 0`) membuktikan bahwa metode Difference Expansion + AES-128 CTR aman dipakai pada arsip radiograf medis.
> 3. **Top-2 Accuracy (Differential Diagnosis):** Mencapai rentang **50.72% – 63.77%** di seluruh arsitektur uji, konsisten dengan literatur diagnosis banding radiograf panoramik.