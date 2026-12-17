# Pembagian dataset OPG terstratifikasi: baseline tetap 70:15:15 dan skenario tambahan 40:10:50.
# Default memakai label_final.csv (label dokter + aturan) dan split per grup foto mirip (dHash) agar tidak bocor.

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


# Label hasil validasi (dokter + aturan) dari validasi_dataset/label_final.csv
def collect_dataset_label_final():
    v = config.root_dir / "validasi_dataset"
    lab = pd.read_csv(v / "label_final.csv", encoding="utf-8-sig")
    kunci = pd.read_csv(v / "internal_jangan_dibagikan" / "kunci_kode_foto.csv", encoding="utf-8-sig")
    df = lab.merge(kunci[['kode', 'file_asli']], on='kode', how='left')
    df = df[df['label'].isin(config.classes)].copy()            # buang 'Tidak layak' dan 'Keluarkan'
    hilang = df['file_asli'].isna() | ~df['file_asli'].map(lambda p: Path(str(p)).exists())
    if hilang.any():
        print(f"[!] {int(hilang.sum())} file tidak ditemukan, dilewati:", df.loc[hilang, 'kode'].tolist())
    df = df[~hilang]
    return pd.DataFrame({
        'filepath': df['file_asli'].values,
        'label_binary': (df['label'] != 'Healthy Teeth').astype(int).values,
        'label_6class': df['label'].map(config.class_to_idx).values,
        'kode': df['kode'].values,
        'asal_label': df['asal'].values,
    })


# Kelompokkan foto yang hampir sama (dHash 512 bit, beda <= 12 bit) agar tidak terpisah ke train dan test
def group_duplicates(df, threshold=12):
    import cv2
    import numpy as np

    def dhash(p):
        g = cv2.imdecode(np.fromfile(p, np.uint8), cv2.IMREAD_GRAYSCALE)
        k = cv2.resize(g, (33, 16), interpolation=cv2.INTER_AREA)
        return (k[:, 1:] > k[:, :-1]).ravel()

    h = np.array([dhash(p) for p in df['filepath']])
    parent = list(range(len(h)))

    def find(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i

    for i in range(len(h)):
        for j in np.where((h[i + 1:] != h[i]).sum(1) <= threshold)[0] + i + 1:
            parent[find(i)] = find(int(j))
    df = df.copy()
    df['grup'] = [find(i) for i in range(len(h))]
    n_dup = int((df.groupby('grup').size() > 1).sum())
    print(f"[*] Dedup: {len(df)} foto -> {df['grup'].nunique()} grup ({n_dup} grup berisi foto mirip)")
    return df


# Split per grup, terstratifikasi per kelas (label grup = label terbanyak di grup)
def group_split(df, ratios, seed):
    import numpy as np
    rng = np.random.default_rng(seed)
    g = df.groupby('grup')['label_6class'].agg(lambda s: s.mode().iloc[0])
    bagian = {0: [], 1: [], 2: []}
    for c in sorted(g.unique()):
        grup = g[g == c].index.to_numpy().copy()
        rng.shuffle(grup)
        n = len(grup)
        n_tr = int(round(n * ratios[0]))
        n_va = int(round(n * ratios[1]))
        if n >= 3:
            n_va = max(1, n_va)
            n_tr = min(n_tr, n - n_va - 1)
        bagian[0] += list(grup[:n_tr])
        bagian[1] += list(grup[n_tr:n_tr + n_va])
        bagian[2] += list(grup[n_tr + n_va:])
    return [df[df['grup'].isin(bagian[i])].reset_index(drop=True) for i in range(3)]


# Jalankan pembagian terstratifikasi untuk skenario '70_15_15' atau '40_10_50'
def run_split(df, split_mode="70_15_15"):
    active_mode = config.set_split_mode(split_mode)
    if 'grup' in df.columns:
        r = (0.40, 0.10, 0.50) if active_mode == "40_10_50" else (0.70, 0.15, 0.15)
        ratios = tuple(f"{int(x * 100)}%" for x in r)
        header = f"SPLIT {active_mode} PER GRUP DUPLIKAT (label_final, terstratifikasi)"
        train_df, val_df, test_df = group_split(df, r, config.random_seed)
    elif active_mode == "40_10_50":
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
    parser.add_argument(
        '--sumber', type=str, default='label_final', choices=['label_final', 'folder_lama'],
        help="label_final = label hasil validasi + dedup (default); folder_lama = folder kelas Mendeley lama"
    )
    args = parser.parse_args()

    if args.sumber == 'label_final':
        print("Membaca label dari: validasi_dataset/label_final.csv")
        df = group_duplicates(collect_dataset_label_final())
    else:
        print("Membaca data primer dari   :", config.dataset_dir)
        print("Membaca data tambahan dari :", config.extra_dataset_dir)
        df = collect_dataset()
    print(f"Total citra berhasil dibaca: {len(df)} file")

    modes = ['70_15_15', '40_10_50'] if args.split_mode == 'both' else [args.split_mode]
    for mode in modes:
        run_split(df, split_mode=mode)


if __name__ == "__main__":
    main()
