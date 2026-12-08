# Orkestrator pipeline otomatis 5 model MTL (pelatihan, evaluasi, dan perbandingan).

import sys
import argparse
import subprocess
from pathlib import Path

# Tambahkan direktori src ke sys.path untuk akses modul lokal
sys.path.append(str(Path(__file__).resolve().parent))

# Daftar 5 arsitektur backbone yang diuji
MODELS = ['convnext_tiny', 'convnext_atto', 'convnext_femto', 'resnet50', 'vgg16']

# Pemetaan nama teknis model ke label kapital untuk log
MODEL_DISPLAY_NAMES = {
    'convnext_tiny': 'CONVNEXT_TINY',
    'convnext_atto': 'CONVNEXT_ATTO',
    'convnext_femto': 'CONVNEXT_FEMTO',
    'resnet50': 'RESNET50',
    'vgg16': 'VGG16',
}

SRC_DIR = Path(__file__).resolve().parent
SEPARATOR = "=" * 75


# Jalankan perintah pada subproses Python terpisah untuk menjaga kebersihan VRAM GPU
def run(cmd, label):
    print(f"\n{SEPARATOR}")
    print(f">> {label}")
    print(SEPARATOR)

    result = subprocess.run(cmd)
    if result.returncode != 0:
        print(f"[!] Peringatan: Tahap {label} selesai dengan kode keluar {result.returncode}")
    return result.returncode


# Baca argumen CLI dan eksekusi fase training, evaluasi, serta komparasi model
def main():
    # Menyiapkan argumen terminal untuk fleksibilitas eksperimen
    parser = argparse.ArgumentParser(description="Orkestrator Otomatis Pipeline 5 Model MTL")
    parser.add_argument('--eval-only', action='store_true',
                        help="Hanya jalankan evaluasi tanpa melatih ulang model dari awal")
    parser.add_argument('--optimizer', type=str, default='sam',
                        choices=['all', 'adamw', 'radam', 'lion', 'sam', 'sam_adamw', 'asam'],
                        help="Pilihan optimizer (default: sam, opsi: all, adamw, radam, lion, sam, asam)")
    parser.add_argument('--clahe', action='store_true',
                        help="Aktifkan prapemrosesan CLAHE (Contrast Limited Adaptive Histogram Equalization)")
    parser.add_argument('--split-mode', type=str, default='70_15_15',
                        choices=['70_15_15', '40_10_50'],
                        help="Skenario split dataset: 70_15_15 (default tetap) atau 40_10_50 (skenario baru)")
    args = parser.parse_args()

    out_root = "outputs_40_10_50" if args.split_mode == "40_10_50" else "outputs"
    python = sys.executable
    names_str = ', '.join(MODEL_DISPLAY_NAMES[m] for m in MODELS)
    optimizers_to_run = ['sam', 'asam', 'lion', 'radam', 'adamw'] if args.optimizer == 'all' else [args.optimizer]

    for opt in optimizers_to_run:
        out_tag = f"{opt.lower()}_clahe" if args.clahe else opt.lower()
        print(f"\n{SEPARATOR}")
        print("PIPELINE OTOMATIS MULTI-TASK LEARNING RADIOGRAF GIGI")
        print(f"Split Mode      : {args.split_mode}")
        print(f"Model yang diuji: {names_str}")
        print(f"Optimizer       : {opt.upper()}")
        print(f"Prapemrosesan   : {'CLAHE (Contrast Limited Adaptive Histogram Equalization)' if args.clahe else 'Standard Bicubic (Modern Vision)'}")
        print(SEPARATOR)

        # FASE 1: Pelatihan Model (Dilewati secara otomatis jika argumen --eval-only digunakan)
        if args.eval_only:
            print("\n[*] Mode --eval-only aktif: Melewati tahap pelatihan dan langsung menuju evaluasi.\n")
        else:
            for name in MODELS:
                cmd = [python, str(SRC_DIR / "01_train.py"), "--model", name, "--optimizer", opt, "--split-mode", args.split_mode]
                if args.clahe:
                    cmd.append("--clahe")
                run(cmd, f"Pelatihan Model {MODEL_DISPLAY_NAMES[name]} [{opt.upper()} | {args.split_mode}]")

        # FASE 2: Evaluasi Metrik Klinis dan Pembuatan Confusion Matrix
        print(f"\n{'-' * 75}")
        print(f"Memproses Evaluasi Kinerja dan Pembuatan Confusion Matrix [{opt.upper()} | {args.split_mode}]:")
        print("-" * 75)

        for name in MODELS:
            cmd = [python, str(SRC_DIR / "02_evaluate.py"), "--model", name, "--optimizer", opt, "--split-mode", args.split_mode, "--detail"]
            if args.clahe:
                cmd.append("--clahe")
            subprocess.run(cmd)

        # FASE 3: Komparasi Performa Menyeluruh Antar-Model
        print(f"\n{'-' * 75}")
        print(f"Menghasilkan Tabel Perbandingan Akhir Antar-Arsitektur Model [{opt.upper()} | {args.split_mode}]:")
        print("-" * 75)
        cmd_compare = [python, str(SRC_DIR / "03_compare_models.py"), "--dataset", "both", "--optimizer", opt, "--split-mode", args.split_mode]
        if args.clahe:
            cmd_compare.append("--clahe")
        subprocess.run(cmd_compare)

        print(f"\n{SEPARATOR}")
        print(f"Tahapan pipeline [{opt.upper()} | {args.split_mode}] selesai!")
        print(f"  Folder Gambar Figures : {out_root}/figures/{out_tag}/")
        print(f"  Folder Bobot Model    : {out_root}/models/{out_tag}/")
        print(f"  Folder Laporan CSV    : {out_root}/reports/{out_tag}/")
        print(f"{SEPARATOR}\n")

    if args.clahe:
        print("\n[*] Menghasilkan tabel perbandingan otomatis CLAHE vs Tanpa CLAHE...")
        subprocess.run([python, str(SRC_DIR / "03_compare_models.py"), "--compare-clahe", "--split-mode", args.split_mode])

    if args.split_mode == "40_10_50":
        print("\n[*] Menghasilkan tabel perbandingan Split 70:15:15 vs Split 40:10:50 (khusus cek Recall Fractured Teeth)...")
        subprocess.run([python, str(SRC_DIR / "03_compare_models.py"), "--compare-splits"])


if __name__ == "__main__":
    main()
