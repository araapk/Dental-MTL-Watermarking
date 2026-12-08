# Modul pemuatan data, preprocessing 224x448 Bicubic (rasio 1:2), dan augmentasi online MTL.

import sys
import numpy as np
import pandas as pd
from pathlib import Path
import cv2
from PIL import Image

import torch
from torch.utils.data import Dataset, DataLoader
from torchvision import transforms

sys.path.append(str(Path(__file__).resolve().parent.parent))
import config


# Preprocessing modern vision (crop proporsional 1:2, opsional CLAHE, dan resize Bicubic 224x448)
class ModernDentalPreprocessing:
    # Inisialisasi ukuran target dan flag CLAHE
    def __init__(self, target_size=config.img_size, use_clahe=None):
        self.target_size = target_size
        self.use_clahe = use_clahe

    # Terapkan penyesuaian kontras lokal CLAHE pada channel luminance LAB
    def apply_clahe(self, img_pil):
        img_np = np.array(img_pil)
        lab = cv2.cvtColor(img_np, cv2.COLOR_RGB2LAB)
        clip_limit = getattr(config, 'clahe_clip_limit', 2.0)
        tile_grid = getattr(config, 'clahe_tile_grid_size', (8, 8))
        clahe = cv2.createCLAHE(clipLimit=clip_limit, tileGridSize=tile_grid)
        lab[:, :, 0] = clahe.apply(lab[:, :, 0])
        rgb = cv2.cvtColor(lab, cv2.COLOR_LAB2RGB)
        return Image.fromarray(rgb)

    # Konversi RGB, opsional CLAHE, crop aspek rasio 2:1, dan resize Bicubic
    def __call__(self, img_pil):
        # Memastikan format citra adalah 3 channel RGB sesuai ekspektasi bobot pre-trained ImageNet
        if img_pil.mode != 'RGB':
            img_pil = img_pil.convert('RGB')

        # Terapkan penguatan kontras CLAHE jika diaktifkan
        should_use_clahe = getattr(config, 'use_clahe', False) if self.use_clahe is None else self.use_clahe
        if should_use_clahe:
            img_pil = self.apply_clahe(img_pil)

        target_h, target_w = self.target_size
        target_ratio = target_w / target_h  # Rasio panoramik 2:1
        w, h = img_pil.size
        img_ratio = w / h

        # Bila aspek rasio input berbeda dari 2:1 (misal foto kamera HP/persegi), terapkan penyesuaian proporsional
        if abs(img_ratio - target_ratio) > 0.15:
            if img_ratio > target_ratio:
                # Terlalu lebar, ambil bagian tengah rahang secara simetris
                new_w = int(h * target_ratio)
                left = (w - new_w) // 2
                img_pil = img_pil.crop((left, 0, left + new_w, h))
            else:
                # Terlalu tinggi, fokuskan pada lengkung rahang tengah
                new_h = int(w / target_ratio)
                top = (h - new_h) // 2
                img_pil = img_pil.crop((0, top, w, top + new_h))

        # Resize akhir ke dimensi target (448 x 224 px) dengan interpolasi Bicubic berkualitas tinggi
        return img_pil.resize(
            (target_w, target_h),
            resample=Image.Resampling.BICUBIC
        )


# Transformasi deterministik untuk validasi dan pengujian tanpa distorsi spasial
clean_transform = transforms.Compose([
    ModernDentalPreprocessing(config.img_size),
    transforms.ToTensor(),
    transforms.Normalize(mean=[0.485, 0.456, 0.406], std=[0.229, 0.224, 0.225])
])

# Augmentasi online umum untuk mencegah overfitting pada data latih
train_general_transform = transforms.Compose([
    ModernDentalPreprocessing(config.img_size),
    transforms.RandomRotation(degrees=8),
    transforms.RandomHorizontalFlip(p=0.5),
    transforms.RandomAffine(degrees=0, translate=(0.05, 0.05), scale=(0.95, 1.05)),
    transforms.ColorJitter(brightness=0.12, contrast=0.12),
    transforms.ToTensor(),
    transforms.Normalize(mean=[0.485, 0.456, 0.406], std=[0.229, 0.224, 0.225]),
    transforms.RandomErasing(p=0.20, scale=(0.02, 0.10), value='random')
])

# Augmentasi online khusus kelas minoritas Fractured Teeth
fractured_train_transform = transforms.Compose([
    ModernDentalPreprocessing(config.img_size),
    transforms.RandomRotation(degrees=8),
    transforms.RandomHorizontalFlip(p=0.5),
    transforms.RandomAffine(degrees=0, translate=(0.05, 0.05), shear=3, scale=(0.95, 1.05)),
    transforms.ColorJitter(brightness=0.15, contrast=0.15),
    transforms.ToTensor(),
    transforms.Normalize(mean=[0.485, 0.456, 0.406], std=[0.229, 0.224, 0.225]),
    transforms.RandomErasing(p=0.15, scale=(0.02, 0.08), value='random')
])

train_transform = train_general_transform
val_test_transform = clean_transform


# Dataset PyTorch untuk membaca CSV dan mengembalikan citra serta label ganda MTL
class DentalDataset(Dataset):
    # Inisialisasi metadata CSV, mode latih, dan daftar label
    def __init__(self, csv_file, transform=None, is_train=False):
        self.df = pd.read_csv(csv_file)
        self.transform = transform
        self.is_train = is_train
        self.fractured_idx = config.class_to_idx.get('Fractured Teeth', 5)
        self.filepaths = [str(p) for p in self.df['filepath'].to_numpy().tolist()]
        self.labels_multi = [int(v) for v in self.df['label_6class'].to_numpy().tolist()]
        self.labels_bin = [float(v) for v in self.df['label_binary'].to_numpy().tolist()]

    # Kembalikan jumlah total sampel dalam dataset
    def __len__(self):
        return len(self.filepaths)

    # Muat citra, terapkan transformasi, dan kembalikan label biner, 6-kelas, dan one-hot
    def __getitem__(self, index):
        img_path = self.filepaths[index]
        img = Image.open(img_path).convert('RGB')
        label_multi = self.labels_multi[index]

        if self.transform is not None:
            img = self.transform(img)
        elif self.is_train:
            if label_multi == self.fractured_idx:
                img = fractured_train_transform(img)
            else:
                img = train_general_transform(img)
        else:
            img = clean_transform(img)

        label_bin = torch.tensor(self.labels_bin[index], dtype=torch.float32)

        label_onehot = torch.zeros(6, dtype=torch.float32)
        label_onehot[label_multi] = 1.0

        return img, label_bin, torch.tensor(label_multi, dtype=torch.long), label_onehot


# Buat objek DataLoader untuk subset train, val, dan test secara serempak
def get_dataloaders(batch_size=config.batch_size):
    train_csv = config.splits_dir / "train.csv"
    val_csv   = config.splits_dir / "val.csv"
    test_csv  = config.splits_dir / "test.csv"

    train_dataset = DentalDataset(train_csv, is_train=True)
    val_dataset   = DentalDataset(val_csv,   is_train=False)
    test_dataset  = DentalDataset(test_csv,  is_train=False)

    train_loader = DataLoader(train_dataset, batch_size=batch_size, shuffle=True)
    val_loader   = DataLoader(val_dataset,   batch_size=batch_size, shuffle=False)
    test_loader  = DataLoader(test_dataset,  batch_size=batch_size, shuffle=False)

    return train_loader, val_loader, test_loader


# =============================================================================
# Self-Test
# =============================================================================

# Pengujian unit mandiri untuk memverifikasi fungsionalitas DataLoader dan dimensi tensor batch
if __name__ == "__main__":
    train_loader, val_loader, test_loader = get_dataloaders()
    imgs, b_lbl, m_lbl, oh_lbl = next(iter(train_loader))

    n_train = len(pd.read_csv(config.splits_dir / "train.csv"))
    n_val = len(pd.read_csv(config.splits_dir / "val.csv"))
    n_test = len(pd.read_csv(config.splits_dir / "test.csv"))

    print("\nInfo DataLoader")
    print(f"  Data Latih    : {n_train} citra ({len(train_loader)} batch)")
    print(f"  Data Validasi : {n_val} citra")
    print(f"  Data Uji      : {n_test} citra")
    print(f"  Ukuran batch  : {imgs.shape[0]} citra @ {imgs.shape[2]}x{imgs.shape[3]} px")
    print(f"  Contoh label biner   : {b_lbl[:4].int().tolist()}  (0=Sehat, 1=Sakit)")
    print(f"  Contoh label 6-kelas : {m_lbl[:4].tolist()}")
