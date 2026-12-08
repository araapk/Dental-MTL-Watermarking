# Augmentasi offline kelas minoritas Fractured Teeth pada data latih sesuai split_mode.

import sys
import argparse
from pathlib import Path
from PIL import Image
import pandas as pd
import torchvision.transforms as T

# Tambahkan direktori src ke sys.path untuk akses config
current_file = Path(__file__).resolve()
src_dir = current_file.parent.parent
sys.path.append(str(src_dir))
import config


# Bangkitkan citra augmentasi fisik kelas Fractured Teeth dan perbarui train.csv
def generate_offline_fractured_augmentation(target_count=100, split_mode="70_15_15"):
    config.set_split_mode(split_mode)
    train_csv_path = config.splits_dir / "train.csv"
    df_train = pd.read_csv(train_csv_path)

    # Ambil hanya sampel asli Fractured Teeth (abaikan hasil augmentasi sebelumnya bila ada)
    fractured_mask = (df_train['label_6class'] == 5) & (~df_train['filepath'].astype(str).str.contains('Fractured Teeth Augmented'))
    fractured_rows = df_train[fractured_mask].copy()
    n_original = len(fractured_rows)
    print(f"[*] Skenario Split: {config.split_mode} | Ditemukan {n_original} citra asli Fractured Teeth di {train_csv_path}.")

    if n_original == 0:
        print("[!] Tidak ada data Fractured Teeth ditemukan.")
        return

    # Gunakan direktori augmentasi terpisah per skenario agar tidak saling menimpa
    output_dir = getattr(config, 'fractured_aug_dir', config.extra_dataset_dir / "Fractured Teeth Augmented")
    output_dir.mkdir(parents=True, exist_ok=True)

    # Menghitung alokasi variasi sintetis yang perlu dibangkitkan per citra asli
    needed_total = target_count - n_original    # 100 - 16 = 84 citra baru
    variations_per_img = needed_total // n_original # 84 // 16 = 5
    remainder = needed_total % n_original   # 84 % 16 = 4

    print(f"[*] Target jumlah: {target_count} citra.")
    print(f"[*] Akan digenerate {needed_total} file augmentasi baru (setiap citra menghasilkan ~{variations_per_img} variasi).")

    # Pipeline transformasi variasi visual terkontrol yang aman secara diagnostik
    aug_pipeline = T.Compose([
        T.RandomRotation(degrees=(-7, 7)),
        T.RandomAffine(degrees=0, translate=(0.03, 0.03), shear=(-3, 3)),
        T.ColorJitter(brightness=0.15, contrast=0.15),
    ])

    new_rows = []
    generated_count = 0

    for idx, (_, row) in enumerate(fractured_rows.iterrows()):
        src_path = Path(row['filepath'])
        if not src_path.exists():
            print(f"[!] File sumber tidak ditemukan: {src_path}")
            continue

        img_orig = Image.open(src_path).convert('RGB')

        # Menentukan jumlah variasi yang dibangkitkan untuk citra ini
        n_var = variations_per_img + (1 if idx < remainder else 0)

        for v in range(1, n_var + 1):
            aug_img = aug_pipeline(img_orig)

            # Memformat nama file luaran augmentasi secara konsisten
            out_filename = f"aug_{src_path.stem}_v{v}.jpg"
            out_filepath = output_dir / out_filename

            aug_img.save(out_filepath, "JPEG", quality=95)

            new_rows.append({
                'filepath': str(out_filepath),
                'label_binary': 1,
                'label_6class': 5
            })
            generated_count += 1

    print(f"[OK] Berhasil membuat {generated_count} file fisik citra baru di:\n     {output_dir}")

    # Membuat file cadangan (backup) train.csv sebelum memperbarui dataset
    backup_path = config.splits_dir / "train_before_offline_aug.csv"
    if not backup_path.exists():
        df_train.to_csv(backup_path, index=False)
        print(f"[*] Backup file dibuat: {backup_path.name}")

    # Menggabungkan data baru dan memperbarui berkas train.csv
    df_new = pd.DataFrame(new_rows)
    df_train_updated = pd.concat([df_train, df_new], ignore_index=True)
    df_train_updated.to_csv(train_csv_path, index=False)

    n_after_frac = len(df_train_updated[df_train_updated['label_6class'] == 5])
    print("\n" + "=" * 62)
    print(f"{'Metrik Dataset':<32} | {'Sebelum':<10} | {'Sesudah'}")
    print("-" * 62)
    print(f"{'Total Data Latih (train.csv)':<32} | {len(df_train):<10} | {len(df_train_updated)}")
    print(f"{'Sampel Fractured Teeth':<32} | {n_original:<10} | {n_after_frac}")
    print(f"{'Citra Sintetis Dibangkitkan':<32} | {0:<10} | {generated_count}")
    print("=" * 62)
    print(f"Lokasi output: {output_dir}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Augmentasi offline Fractured Teeth pada train.csv")
    parser.add_argument(
        '--split-mode', type=str, default='70_15_15',
        choices=['70_15_15', '40_10_50'],
        help="Skenario split yang diaugmentasi (default: 70_15_15)"
    )
    parser.add_argument('--target-count', type=int, default=100)
    args = parser.parse_args()
    generate_offline_fractured_augmentation(target_count=args.target_count, split_mode=args.split_mode)
