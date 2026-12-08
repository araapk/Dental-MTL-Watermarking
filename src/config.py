# Konfigurasi proyek: Dental MTL Watermarking
from pathlib import Path

# Path direktori
root_dir = Path(__file__).resolve().parent.parent
data_dir = Path(r"D:\Kuliah\Tahun 4\Semester 7\Tugas Akhir\Dataset")
dataset_dir = data_dir / "Dental OPG XRAY Dataset" / "Dental OPG XRAY Dataset" / "Dental OPG (Classification)"
extra_dataset_dir = data_dir / "Data Tambahan Minoritas"

# Mode skenario pembagian dataset ('70_15_15' = baseline tetap, '40_10_50' = skenario tambahan)
split_mode = "70_15_15"
splits_dir = root_dir / "data_splits"
outputs_dir = root_dir / "outputs"
models_dir = outputs_dir / "models"
reports_dir = outputs_dir / "reports"
figures_dir = outputs_dir / "figures"
fractured_aug_dir = extra_dataset_dir / "Fractured Teeth Augmented"


# Atur direktori splits, outputs, dan augmentasi sesuai skenario pembagian dataset
def set_split_mode(mode="70_15_15"):
    global split_mode, splits_dir, outputs_dir, models_dir, reports_dir, figures_dir, fractured_aug_dir
    norm = str(mode or "70_15_15").lower().strip().replace(":", "_").replace("-", "_")
    if norm in ("40_10_50", "50_50"):
        split_mode = "40_10_50"
        splits_dir = root_dir / "data_splits_40_10_50"
        outputs_dir = root_dir / "outputs_40_10_50"
        fractured_aug_dir = extra_dataset_dir / "Fractured Teeth Augmented 40_10_50"
    else:
        split_mode = "70_15_15"
        splits_dir = root_dir / "data_splits"
        outputs_dir = root_dir / "outputs"
        fractured_aug_dir = extra_dataset_dir / "Fractured Teeth Augmented"
    models_dir = outputs_dir / "models"
    reports_dir = outputs_dir / "reports"
    figures_dir = outputs_dir / "figures"
    return split_mode

# Kategori kelas Task 2 (Multi-Class 6 Penyakit Gigi)
classes = [
    "Healthy Teeth",
    "Caries",
    "Impacted teeth",
    "BDC-BDR",
    "Infection",
    "Fractured Teeth"
]
num_classes = len(classes)
class_to_idx = {cls: idx for idx, cls in enumerate(classes)}
idx_to_class = {idx: cls for idx, cls in enumerate(classes)}

# Bobot penalti kelas untuk mengatasi ketimpangan data (inverse sqrt frequency)
class_weights_boost = {
    'Healthy Teeth': 0.70,     # Mayoritas kontrol sehat (156 sampel)
    'Caries': 1.31,            # Karies (83 sampel)
    'Impacted teeth': 1.13,    # Impaksi (96 sampel)
    'BDC-BDR': 1.38,           # Sisa akar (79 sampel)
    'Infection': 0.78,         # Infeksi periapikal (139 sampel)
    'Fractured Teeth': 2.20    # Fraktur gigi (100 sampel)
}

# Dimensi citra panoramik (OPG) rasio 1:2
img_size = (224, 448)  # (H, W)

# Hyperparameter pelatihan
batch_size = 16
epochs = 30
learning_rate = 2e-4
weight_decay = 1e-4
random_seed = 42

# Regulasi modern anti-overfitting
label_smoothing = 0.05
focal_gamma = 2.0
warmup_epochs = 2
lr_backbone = 2e-6
lr_head_warmup = 3e-4
lr_head_ft = 2e-4
patience = 7

# Prapemrosesan Kontras Radiologi Gigi (CLAHE)
use_clahe = False  # Diaktifkan via argumen CLI --clahe
clahe_clip_limit = 2.0
clahe_tile_grid_size = (8, 8)

# Hyperparameter SAM (Sharpness-Aware Minimization) & ASAM (Adaptive SAM)
sam_rho = 0.05
asam_rho = 0.5

# Optimizer Selection (Revisi Pak Gagat: Default LION Google 2023)
optimizer_type = 'adamw'  # Opsi: 'adamw', 'sam', 'radam', 'lion'
lr_backbone_lion = 1e-5
lr_head_warmup_lion = 1e-4
lr_head_ft_lion = 3e-5
weight_decay_lion = 1e-2

# Bobot gabungan loss MTL: rasio seimbang menjaga skala gradien stabil
alpha_bin  = 0.25
beta_multi = 1.00

# Kalibrasi margin keputusan klinis adaptif per model untuk eliminasi bias argmax kelas minoritas
calibrated_class_biases = {
    'convnext_tiny':  [0.10, 0.05, 0.05, 0.00, 0.00, 0.10],
    'convnext_atto':  [0.10, 0.05, 0.05, 0.00, 0.00, 0.10],
    'convnext_femto': [0.10, 0.05, 0.05, 0.00, 0.00, 0.10],
    'resnet50':       [0.10, 0.05, 0.05, 0.00, 0.00, 0.10],
    'vgg16':          [0.10, 0.05, 0.05, 0.00, 0.00, 0.10]
}

# Ambang batas probabilitas klasifikasi biner
binary_threshold = 0.5

# Parameter Digital Watermarking Difference Expansion
watermark_bit_depth = 16
payload_sizes = [64, 256, 1024, 2048, 4096, 8192]
aes_key = b"DentalAES128Key!"  # Kunci enkripsi simetris AES-128 (16 byte = 128 bit) untuk pengamanan metadata RME
