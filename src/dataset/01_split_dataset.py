# Pembagian dataset OPG terstratifikasi: baseline tetap 70:15:15 dan skenario tambahan 40:10:50.

import os
import sys
import argparse
import pandas as pd
from pathlib import Path
from sklearn.model_selection import train_test_split

# Tambahkan direktori src ke sys.path untuk akses config
sys.path.append(str(Path(__file__).resolve().parent.parent))
import config


# Kumpulkan seluruh filepath citra dari folder primer dan folder tambahan minoritas
def collect_dataset():
    filepaths, labels_6class, labels_binary = [], [], []
    search_dirs = [config.dataset_dir]
    if hasattr(config, 'extra_dataset_dir') and config.extra_dataset_dir.exists():
        search_dirs.append(config.extra_dataset_dir)

    for target_base in search_dirs:
        for c in config.classes:
            folder = target_base / c
            if folder.exists():
                for f in os.listdir(folder):
                    if f.lower().endswith(('.png', '.jpg', '.jpeg')):
                        filepaths.append(str(folder / f))
                        labels_6class.append(config.class_to_idx[c])
                        labels_binary.append(0 if c == 'Healthy Teeth' else 1)

    return pd.DataFrame({
        'filepath': filepaths,
        'label_binary': labels_binary,
        'label_6class': labels_6class
    })


# Jalankan pembagian terstratifikasi untuk skenario '70_15_15' atau '40_10_50'
def run_split(df, split_mode="70_15_15"):
    active_mode = config.set_split_mode(split_mode)
    if active_mode == "40_10_50":
        ratios = ("40%", "10%", "50%")
        header = "SKENARIO TAMBAHAN: STRATIFIED SPLIT 40:10:50 (50% LATIH+VAL : 50% UJI)"
        train_val_df, test_df = train_test_split(
            df, test_size=0.50, random_state=config.random_seed, stratify=df['label_6class']
        )
        train_df, val_df = train_test_split(
            train_val_df, test_size=0.20, random_state=config.random_seed, stratify=train_val_df['label_6class']
        )
    else:
        ratios = ("70%", "15%", "15%")
        header = "BASELINE TETAP: STRATIFIED SPLIT 70:15:15"
        train_df, temp_df = train_test_split(
            df, test_size=0.30, random_state=config.random_seed, stratify=df['label_6class']
        )
        val_df, test_df = train_test_split(
            temp_df, test_size=0.50, random_state=config.random_seed, stratify=temp_df['label_6class']
        )

    config.splits_dir.mkdir(parents=True, exist_ok=True)
    train_df.to_csv(config.splits_dir / "train.csv", index=False)
    val_df.to_csv(config.splits_dir / "val.csv", index=False)
    test_df.to_csv(config.splits_dir / "test.csv", index=False)

    total_all = len(train_df) + len(val_df) + len(test_df)
    print("\n" + "=" * 72)
    print(header)
    print(f"Folder Output: {config.splits_dir}")
    print("=" * 72)
    print(f"{'Subset':<18} | {'Jumlah':<8} | {'Rasio':<8} | {'File Output'}")
    print("-" * 72)
    print(f"{'Train (Latih)':<18} | {len(train_df):<8} | {ratios[0]:<8} | train.csv")
    print(f"{'Val (Validasi)':<18} | {len(val_df):<8} | {ratios[1]:<8} | val.csv")
    print(f"{'Test (Uji)':<18} | {len(test_df):<8} | {ratios[2]:<8} | test.csv")
    print("-" * 72)
    print(f"{'Total':<18} | {total_all:<8} | {'100%':<8} | {config.splits_dir.name}/")
    print("=" * 72)

    print(f"\n{'Kelas Penyakit':<18} | {'Train':<7} | {'Val':<7} | {'Test':<7} | {'Total'}")
    print("-" * 58)
    for idx, cls_name in enumerate(config.classes):
        n_tr = int((train_df['label_6class'] == idx).sum())
        n_va = int((val_df['label_6class'] == idx).sum())
        n_te = int((test_df['label_6class'] == idx).sum())
        print(f"{cls_name:<18} | {n_tr:<7} | {n_va:<7} | {n_te:<7} | {n_tr + n_va + n_te}")
    print("=" * 58)


# Baca argumen CLI dan eksekusi skenario split dataset terpilih
def main():
    parser = argparse.ArgumentParser(description="Pembagian dataset OPG terstratifikasi")
    parser.add_argument(
        '--split-mode', type=str, default='70_15_15',
        choices=['70_15_15', '40_10_50', 'both'],
        help="Skenario split: 70_15_15 (default tetap), 40_10_50 (skenario baru), atau both"
    )
    args = parser.parse_args()

    print("Membaca data primer dari   :", config.dataset_dir)
    print("Membaca data tambahan dari :", config.extra_dataset_dir)
    df = collect_dataset()
    print(f"Total citra berhasil dibaca: {len(df)} file")

    modes = ['70_15_15', '40_10_50'] if args.split_mode == 'both' else [args.split_mode]
    for mode in modes:
        run_split(df, split_mode=mode)


if __name__ == "__main__":
    main()
