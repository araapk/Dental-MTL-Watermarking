# Implementasi Reversible Watermarking Difference Expansion (Tian, 2003) untuk citra OPG.

import sys
import math
from pathlib import Path

import cv2
import numpy as np
import pandas as pd
from PIL import Image

sys.path.append(str(Path(__file__).resolve().parent.parent))
import config
from watermarking.aes_cipher import encrypt_payload, decrypt_payload

SEPARATOR = "=" * 65


# Cek apakah pasangan piksel (x, y) dapat diekspansi tanpa overflow/underflow
def is_expandable(x, y):
    a = (int(x) + int(y)) // 2
    d = int(x) - int(y)
    for w in (0, 1):
        d_prime = 2 * d + w
        x_prime = a + (d_prime + 1) // 2
        y_prime = a - d_prime // 2
        if not (0 <= x_prime <= 255 and 0 <= y_prime <= 255):
            return False
    return True


# Hitung total kapasitas pasangan piksel expandable pada citra
def get_image_de_capacity(img_np):
    if len(img_np.shape) == 3:
        img_np = cv2.cvtColor(img_np, cv2.COLOR_RGB2GRAY)
    H, W = img_np.shape
    count = 0
    for r in range(H):
        for c in range(W // 2):
            if is_expandable(img_np[r, 2 * c], img_np[r, 2 * c + 1]):
                count += 1
    return count


# Sisipkan bitstream watermark ke citra grayscale dengan metode Difference Expansion
def embed_de(img_np, bits):
    H, W = img_np.shape
    wm_img = img_np.copy().astype(np.int32)
    coords = []
    bit_idx = 0
    total_bits = len(bits)

    for r in range(H):
        for c in range(W // 2):
            if bit_idx >= total_bits:
                break

            x, y = wm_img[r, 2 * c], wm_img[r, 2 * c + 1]

            if is_expandable(x, y):
                a = (x + y) // 2
                d_prime = 2 * (x - y) + bits[bit_idx]

                wm_img[r, 2 * c] = a + (d_prime + 1) // 2
                wm_img[r, 2 * c + 1] = a - d_prime // 2
                coords.append((r, c))
                bit_idx += 1

        if bit_idx >= total_bits:
            break

    if bit_idx < total_bits:
        raise ValueError(
            f"Kapasitas citra tidak mencukupi: hanya {bit_idx} pasangan expandable "
            f"ditemukan dari {total_bits} bit yang dibutuhkan."
        )

    return wm_img.astype(np.uint8), coords


# Ekstrak bit watermark dan pulihkan citra asli secara lossless (MSE = 0)
def extract_and_restore_de(wm_img_np, coords):
    restored_img = wm_img_np.copy().astype(np.int32)
    extracted_bits = []

    for r, c in coords:
        x_p = int(wm_img_np[r, 2 * c])
        y_p = int(wm_img_np[r, 2 * c + 1])

        a = (x_p + y_p) // 2
        d_p = x_p - y_p

        extracted_bits.append(d_p % 2)

        d = d_p // 2
        restored_img[r, 2 * c] = a + (d + 1) // 2
        restored_img[r, 2 * c + 1] = a - d // 2

    return extracted_bits, restored_img.astype(np.uint8)


# Hitung nilai Peak Signal-to-Noise Ratio (PSNR) dalam dB antara citra asli dan watermarked
def calculate_psnr(orig, wm):
    mse = np.mean((orig.astype(np.float64) - wm.astype(np.float64)) ** 2)
    if mse == 0:
        return float('inf')
    return 10.0 * math.log10((255.0 ** 2) / mse)


# Hitung Structural Similarity Index (SSIM) dengan window Gaussian 11x11
def calculate_ssim(orig, wm):
    if len(orig.shape) == 3:
        orig = cv2.cvtColor(orig, cv2.COLOR_RGB2GRAY)
    if len(wm.shape) == 3:
        wm = cv2.cvtColor(wm, cv2.COLOR_RGB2GRAY)

    I1, I2 = orig.astype(np.float64), wm.astype(np.float64)

    C1 = (0.01 * 255.0) ** 2
    C2 = (0.03 * 255.0) ** 2

    kernel = cv2.getGaussianKernel(11, 1.5)
    window = np.outer(kernel, kernel.T)

    mu1 = cv2.filter2D(I1, -1, window)[5:-5, 5:-5]
    mu2 = cv2.filter2D(I2, -1, window)[5:-5, 5:-5]

    mu1_sq, mu2_sq, mu1_mu2 = mu1 ** 2, mu2 ** 2, mu1 * mu2

    sigma1_sq = cv2.filter2D(I1 ** 2, -1, window)[5:-5, 5:-5] - mu1_sq
    sigma2_sq = cv2.filter2D(I2 ** 2, -1, window)[5:-5, 5:-5] - mu2_sq
    sigma12 = cv2.filter2D(I1 * I2, -1, window)[5:-5, 5:-5] - mu1_mu2

    numerator = (2.0 * mu1_mu2 + C1) * (2.0 * sigma12 + C2)
    denominator = (mu1_sq + mu2_sq + C1) * (sigma1_sq + sigma2_sq + C2)

    return float(np.clip((numerator / denominator).mean(), 0.0, 1.0))


# Jalankan pipeline lengkap enkripsi AES-128, penyisipan DE, verifikasi restorasi, dan metrik PSNR/SSIM
def process_image_watermarking(pil_img, payload_bits_count=64, custom_text=None):
    orig_np = np.array(pil_img.convert('L'))

    # Melakukan enkripsi AES-128 dan penyisipan Difference Expansion
    enc_bits, _, pt = encrypt_payload(payload_bits_count, custom_text=custom_text)
    wm_np, coords = embed_de(orig_np, enc_bits)

    # Menjalankan verifikasi pemulihan lossless dan dekripsi payload
    ext_bits, restored_np = extract_and_restore_de(wm_np, coords)
    decrypted_text = decrypt_payload(ext_bits)

    return {
        'watermarked_pil': Image.fromarray(wm_np).convert('RGB'),
        'watermarked_np': wm_np,
        'payload_bits': payload_bits_count,
        'psnr': calculate_psnr(orig_np, wm_np),
        'ssim': calculate_ssim(orig_np, wm_np),
        'bit_accuracy': np.mean(np.array(enc_bits) == np.array(ext_bits)) * 100.0,
        'is_lossless': np.array_equal(orig_np, restored_np),
        'plaintext': pt.decode('utf-8', errors='ignore'),
        'decrypted_text': decrypted_text,
    }


# =============================================================================
# Self-Test
# =============================================================================

if __name__ == "__main__":
    df_test = pd.read_csv(config.splits_dir / "test.csv")
    sample_path = str(df_test.loc[0, 'filepath'])
    sample_img = Image.open(sample_path)
    cap = get_image_de_capacity(np.array(sample_img.convert('L')))

    print("\n" + "=" * 86)
    print(f"UJI DIFFERENCE EXPANSION | Sampel: {Path(sample_path).name} | Kapasitas: {cap} bit")
    print("=" * 86)
    print(f"{'Payload':<10} | {'Byte':<6} | {'PSNR (dB)':<11} | {'SSIM':<10} | {'BER / Bit Acc':<14} | {'Restorasi'}")
    print("-" * 86)

    for p_size in config.payload_sizes:
        res = process_image_watermarking(sample_img, payload_bits_count=p_size)
        lossless_str = "Lossless (MSE=0)" if res['is_lossless'] else "GAGAL"
        bit_acc_str = f"{res['bit_accuracy']:.1f}%"
        p_str = f"{p_size} bit"
        print(f"{p_str:<10} | {p_size // 8:<6} | {res['psnr']:<11.2f} | {res['ssim']:<10.6f} | {bit_acc_str:<14} | {lossless_str}")

    print("=" * 86)
