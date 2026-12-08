# Pelatihan 2-fase model MTL (Warmup Head & Fine-Tuning Backbone) dengan evaluasi otomatis.

import argparse
import time
from pathlib import Path
import sys

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import torch
import torch.nn as nn
from sklearn.metrics import (
    accuracy_score, f1_score, balanced_accuracy_score, recall_score
)

# Tambahkan direktori src ke sys.path untuk akses modul lokal
sys.path.append(str(Path(__file__).resolve().parent))
import importlib
import config
from dataset.dataloader import get_dataloaders
from models.mtl_models import get_mtl_model
evaluate_and_plot = importlib.import_module("02_evaluate").evaluate_and_plot


# Optimizer SAM (adaptive=False) & ASAM (adaptive=True) untuk mencari flat minima
class SAM(torch.optim.Optimizer):
    # Inisialisasi base optimizer, radius rho, dan mode adaptif ASAM
    def __init__(self, params, base_optimizer_cls, rho=0.05, adaptive=False, **kwargs):
        assert rho >= 0.0, f"Invalid rho, should be non-negative: {rho}"
        self.base_optimizer = base_optimizer_cls(params, **kwargs)
        self.param_groups = self.base_optimizer.param_groups
        self.defaults = dict(rho=rho, adaptive=adaptive, **self.base_optimizer.defaults)
        super(SAM, self).__init__(self.param_groups, self.defaults)

    # Langkah 1: simpan bobot asli dan geser bobot sementara ke titik terburuk
    @torch.no_grad()
    def first_step(self, zero_grad=False):
        grad_norm = self._grad_norm()
        for group in self.param_groups:
            scale = group["rho"] / (grad_norm + 1e-12)
            for p in group["params"]:
                if p.grad is None:
                    continue
                self.state[p]["old_p"] = p.data.clone()
                e_w = (torch.pow(p, 2) if group["adaptive"] else 1.0) * p.grad * scale.to(p)
                p.add_(e_w)
        if zero_grad:
            self.zero_grad()

    # Langkah 2: pulihkan bobot asli dan perbarui bobot menggunakan gradien titik terburuk
    @torch.no_grad()
    def second_step(self, zero_grad=False):
        for group in self.param_groups:
            for p in group["params"]:
                if p.grad is None:
                    continue
                p.data = self.state[p]["old_p"]
        self.base_optimizer.step()
        if zero_grad:
            self.zero_grad()

    # Hitung norma L2 gradien seluruh parameter untuk penskalaan langkah SAM
    @torch.no_grad()
    def _grad_norm(self):
        shared_device = self.param_groups[0]["params"][0].device
        stack = []
        for group in self.param_groups:
            for p in group["params"]:
                if p.grad is not None:
                    g = (torch.abs(p) if group["adaptive"] else 1.0) * p.grad
                    stack.append(g.norm(p=2).to(shared_device))
        if not stack:
            return torch.tensor(0.0, device=shared_device)
        return torch.norm(torch.stack(stack), p=2)


# Jalankan satu epoch pelatihan (forward, loss gabungan MTL, backward, dan update bobot)
def train_one_epoch(model, dataloader, criterion_bin, criterion_multi, optimizer, device):
    model.train()
    total_loss = 0.0
    bin_preds, bin_targets = [], []
    multi_preds, multi_targets = [], []

    is_sam = isinstance(optimizer, SAM)

    for images, labels_bin, labels_multi, _ in dataloader:
        images = images.to(device)
        labels_bin = labels_bin.to(device)
        labels_multi = labels_multi.to(device)

        optimizer.zero_grad()

        # Forward pass melalui shared backbone dan dual-head klasifikasi
        out_bin, out_multi = model(images)

        # Menghitung loss gabungan: Total Loss = alpha * Loss Biner + beta * Loss Multi-Kelas
        loss_bin = criterion_bin(out_bin, labels_bin)
        loss_multi = criterion_multi(out_multi, labels_multi)
        loss = (config.alpha_bin * loss_bin) + (config.beta_multi * loss_multi)

        # Backward pass pertama & pembatasan gradien (gradient clipping)
        loss.backward()
        torch.nn.utils.clip_grad_norm_(model.parameters(), max_norm=1.0)

        # Percabangan update bobot berdasarkan jenis optimizer
        if is_sam:
            # SAM/ASAM: double forward-backward pada bobot tergeser untuk flat minima
            optimizer.first_step(zero_grad=True)

            out_bin2, out_multi2 = model(images)
            loss_bin2 = criterion_bin(out_bin2, labels_bin)
            loss_multi2 = criterion_multi(out_multi2, labels_multi)
            loss2 = (config.alpha_bin * loss_bin2) + (config.beta_multi * loss_multi2)
            loss2.backward()
            torch.nn.utils.clip_grad_norm_(model.parameters(), max_norm=1.0)
            optimizer.second_step(zero_grad=True)
        else:
            # AdamW/RAdam/Lion: update bobot langsung satu langkah
            optimizer.step()

        total_loss += loss.item()

        # Mengambil hasil prediksi biner menggunakan ambang batas probabilitas 0.50
        pred_bin = (torch.sigmoid(out_bin) > config.binary_threshold).float()
        pred_multi = torch.argmax(out_multi, dim=1)

        bin_preds.extend(pred_bin.cpu().numpy())
        bin_targets.extend(labels_bin.cpu().numpy())
        multi_preds.extend(pred_multi.cpu().numpy())
        multi_targets.extend(labels_multi.cpu().numpy())

    avg_loss = total_loss / len(dataloader)
    acc_bin = accuracy_score(bin_targets, bin_preds) * 100
    acc_multi = accuracy_score(multi_targets, multi_preds) * 100

    return avg_loss, acc_bin, acc_multi


# Evaluasi performa model pada data validasi tanpa perhitungan gradien
def validate(model, dataloader, criterion_bin, criterion_multi, device):
    model.eval()
    total_loss = 0.0
    bin_preds, bin_targets = [], []
    multi_preds, multi_targets = [], []

    with torch.no_grad():
        for images, labels_bin, labels_multi, _ in dataloader:
            images = images.to(device)
            labels_bin = labels_bin.to(device)
            labels_multi = labels_multi.to(device)

            out_bin, out_multi = model(images)

            loss_bin = criterion_bin(out_bin, labels_bin)
            loss_multi = criterion_multi(out_multi, labels_multi)
            loss = (config.alpha_bin * loss_bin) + (config.beta_multi * loss_multi)

            total_loss += loss.item()

            pred_bin = (torch.sigmoid(out_bin) > config.binary_threshold).float()
            pred_multi = torch.argmax(out_multi, dim=1)

            bin_preds.extend(pred_bin.cpu().numpy())
            bin_targets.extend(labels_bin.cpu().numpy())
            multi_preds.extend(pred_multi.cpu().numpy())
            multi_targets.extend(labels_multi.cpu().numpy())

    avg_loss = total_loss / len(dataloader)
    acc_bin = accuracy_score(bin_targets, bin_preds) * 100
    bal_acc_bin = balanced_accuracy_score(bin_targets, bin_preds) * 100
    acc_multi = accuracy_score(multi_targets, multi_preds) * 100
    f1_weighted = f1_score(multi_targets, multi_preds, average='weighted', zero_division=0) * 100
    f1_macro = f1_score(multi_targets, multi_preds, average='macro', zero_division=0) * 100

    # Menghitung nilai recall per kelas untuk mendeteksi apakah ada kelas yang gagal dikenali sama sekali (TP = 0)
    recalls_raw = recall_score(
        multi_targets, multi_preds,
        average=None, labels=list(range(len(config.classes))), zero_division=0
    )
    recalls = np.asarray(recalls_raw) * 100.0
    zero_count = int(np.sum(recalls == 0.0))

    return avg_loss, acc_bin, bal_acc_bin, acc_multi, f1_weighted, f1_macro, zero_count, recalls


# Focal Loss (Lin et al., 2017) untuk memfokuskan pembelajaran pada sampel sulit
class FocalLoss(nn.Module):
    # Inisialisasi bobot kelas, gamma fokus, dan label smoothing
    def __init__(self, weight=None, gamma=2.0, label_smoothing=0.05, reduction='mean'):
        super().__init__()
        self.weight = weight
        self.gamma = gamma
        self.label_smoothing = label_smoothing
        self.reduction = reduction

    # Hitung nilai Focal Loss dari logits prediksi dan target kelas
    def forward(self, inputs, targets):
        ce_loss = nn.functional.cross_entropy(
            inputs, targets, weight=self.weight,
            reduction='none', label_smoothing=self.label_smoothing
        )
        probs = torch.softmax(inputs, dim=1)
        p_t = probs.gather(1, targets.unsqueeze(1)).squeeze(1)
        p_t = torch.clamp(p_t, min=1e-7, max=1.0 - 1e-7)

        focal_weight = torch.pow(1.0 - p_t, self.gamma)
        loss = focal_weight * ce_loss

        if self.reduction == 'mean':
            return loss.mean()
        elif self.reduction == 'sum':
            return loss.sum()
        else:
            return loss


# Bangun loss biner BCE dan Focal Loss multi-kelas dengan bobot invers frekuensi
def build_loss_functions(train_df, device):
    labels_arr = np.array(train_df['label_6class'].tolist(), dtype=np.int64)
    counts = np.bincount(labels_arr).astype(float)
    mean_count = np.mean(counts)

    # Bobot invers frekuensi: kelas dengan jumlah sedikit secara otomatis memiliki bobot loss yang lebih tinggi
    weights = [float(mean_count / c) for c in counts]

    # Memberikan penguatan ekstra minimal 2.20x khusus untuk kelas Fractured Teeth agar model tidak mengabaikan kelas langka ini
    fractured_idx = config.class_to_idx.get('Fractured Teeth', 5)
    weights[fractured_idx] = max(weights[fractured_idx], 2.20)

    # Task 1 menggunakan Binary Cross Entropy dengan logits
    criterion_bin = nn.BCEWithLogitsLoss()

    # Task 2 menggunakan Focal Loss dengan bobot kelas terhitung dan label smoothing untuk mencegah overconfidence
    criterion_multi = FocalLoss(
        weight=torch.tensor(weights, dtype=torch.float32).to(device),
        gamma=getattr(config, 'focal_gamma', 2.0),
        label_smoothing=config.label_smoothing
    )

    return criterion_bin, criterion_multi, weights


# Pisahkan parameter head klasifikasi dan backbone untuk differential learning rate
def get_param_groups(model):
    head_params = (
        list(model.head_binary.parameters()) +
        list(model.head_multiclass.parameters()) +
        (list(model.spatial_attention.parameters()) if hasattr(model, 'spatial_attention') else [])
    )
    head_ids = set(map(id, head_params))
    backbone_params = [p for p in model.parameters() if id(p) not in head_ids]

    return head_params, backbone_params


# Buka layer semantik akhir backbone pada Fase 2 (Fine-Tuning adaptif)
def unfreeze_backbone_layers(model, backbone_params):
    # Untuk arsitektur ConvNeXt V2: hanya buka Stage 3 (stage semantik akhir) agar tidak menghafal 653 citra
    if hasattr(model, 'backbone') and hasattr(model.backbone, 'stages'):
        trainable = []
        for stage in model.backbone.stages[3:]:
            for p in stage.parameters():
                p.requires_grad = True
                trainable.append(p)
        return trainable

    # Untuk arsitektur ResNet-50: hanya buka blok residual paling atas (Layer 4)
    if hasattr(model, 'backbone') and hasattr(model.backbone, 'layer4'):
        trainable = []
        for p in model.backbone.layer4.parameters():
            p.requires_grad = True
            trainable.append(p)
        return trainable

    # Untuk arsitektur VGG-16: hanya buka blok konvolusi ke-5 paling atas (layer ke-24 ke atas)
    if hasattr(model, 'backbone') and hasattr(model.backbone, 'features'):
        trainable = []
        for p in model.backbone.features[24:].parameters():
            p.requires_grad = True
            trainable.append(p)
        return trainable

    # Pilihan fallback jika jenis backbone lainnya digunakan: buka seluruh parameter backbone
    for p in backbone_params:
        p.requires_grad = True
    return backbone_params


# Gambar dan simpan kurva loss serta metrik validasi ke folder figures
def plot_training_history(history, model_name, optimizer_type=None):
    fig, axes = plt.subplots(1, 2, figsize=(12, 4))
    opt_label = f" - {optimizer_type.upper()}" if optimizer_type else ""
    base_opt = str(optimizer_type).lower() if optimizer_type else ""
    opt_name = f"{base_opt}_clahe" if (base_opt and getattr(config, 'use_clahe', False)) else base_opt

    # Grafik sebelah kiri: perbandingan kurva loss training vs loss validasi
    axes[0].plot(history['train_loss'], label='Train', color='steelblue')
    axes[0].plot(history['val_loss'], label='Val', color='tomato')
    axes[0].set_title(f'Loss ({model_name.upper()}{opt_label})')
    axes[0].set_xlabel('Epoch')
    axes[0].set_ylabel('Loss')
    axes[0].legend()
    axes[0].grid(alpha=0.3)

    # Grafik sebelah kanan: perkembangan akurasi biner, akurasi 6-kelas, dan Macro-F1
    axes[1].plot(history['val_acc_bin'], label='Acc Biner', color='steelblue')
    axes[1].plot(history['val_acc_multi'], label='Acc 6-Kelas', color='tomato')
    axes[1].plot(history['val_f1'], label='F1 (T2)', color='seagreen', linestyle='--')
    axes[1].set_title(f'Metrik Validasi ({model_name.upper()}{opt_label})')
    axes[1].set_xlabel('Epoch')
    axes[1].set_ylabel('Skor (%)')
    axes[1].legend()
    axes[1].grid(alpha=0.3)

    plt.tight_layout()
    opt_folder = config.figures_dir / opt_name
    model_subfolder = opt_folder / model_name
    try:
        opt_folder.mkdir(parents=True, exist_ok=True)
        model_subfolder.mkdir(parents=True, exist_ok=True)
        target_dirs = [model_subfolder, opt_folder]
    except Exception:
        target_dirs = [opt_folder]

    artifact_base = Path(r"C:\Users\Pengguna\.gemini\antigravity\brain\b17a31b5-02a9-406c-9306-9b017fb25097\figures")
    artifact_dir = (artifact_base / f"split_{config.split_mode}") if getattr(config, 'split_mode', '70_15_15') != '70_15_15' else artifact_base
    if artifact_base.exists():
        artifact_dir.mkdir(parents=True, exist_ok=True)
        target_dirs.append(artifact_dir)

    for tdir in target_dirs:
        try:
            plt.savefig(tdir / f"{model_name}_training_history.png", dpi=150)
            print(f"Kurva training disimpan: {tdir / f'{model_name}_training_history.png'}")
        except Exception:
            pass
    plt.close()


# Jalankan pelatihan 2-fase, simpan checkpoint terbaik, dan evaluasi pada data uji
def train_and_evaluate_model(model_name="convnext", optimizer_type=None):

    # Mengatur seed acak agar hasil eksperimen bersifat deterministik dan dapat direproduksi persis
    torch.manual_seed(config.random_seed)
    if torch.cuda.is_available():
        torch.cuda.manual_seed_all(config.random_seed)
    np.random.seed(config.random_seed)

    device = torch.device('cuda' if torch.cuda.is_available() else 'cpu')
    gpu_info = torch.cuda.get_device_name(0) if device.type == 'cuda' else 'CPU'

    print(f"\nTraining Model: {model_name.upper()}")
    print(f"Device        : {gpu_info}")

    # Memuat data latih dan validasi dari modul dataloader
    train_loader, val_loader, _ = get_dataloaders()
    train_df = pd.read_csv(config.splits_dir / "train.csv")
    val_df = pd.read_csv(config.splits_dir / "val.csv")
    print(f"Data Latih    : {len(train_df)} citra | Data Validasi: {len(val_df)} citra")

    # Menginisialisasi arsitektur model dengan bobot pre-trained ImageNet dan dropout 0.40
    model = get_mtl_model(model_name, pretrained=True, dropout_rate=0.40).to(device)

    # Menampilkan distribusi kelas pada data latih ke layar terminal
    n_sehat = len(train_df[train_df['label_binary'] == 0])
    n_sakit = len(train_df[train_df['label_binary'] == 1])
    counts = np.bincount(train_df['label_6class'].to_numpy(dtype=np.int64))

    # Bangun fungsi loss dan tampilkan tabel distribusi serta bobot kelas
    criterion_bin, criterion_multi, weights = build_loss_functions(train_df, device)
    print(f"\nDistribusi Biner: Sehat={n_sehat} | Sakit={n_sakit}")
    print(f"{'Kelas Penyakit':<18} | {'Jumlah':<8} | {'Bobot Loss'}")
    print("-" * 42)
    for i in range(len(counts)):
        print(f"{config.classes[i]:<18} | {counts[i]:<8} | {weights[i]:.2f}")
    print("-" * 42)

    # Memisahkan grup parameter antara backbone dan head klasifikasi
    if optimizer_type is None:
        optimizer_type = getattr(config, 'optimizer_type', 'lion')
    opt_name = str(optimizer_type).lower()

    head_params, backbone_params = get_param_groups(model)
    print(f"Params Backbone : {sum(p.numel() for p in backbone_params):,}")
    print(f"Params Head     : {sum(p.numel() for p in head_params):,}")
    print(f"Optimizer       : {opt_name.upper()}")

    # FASE 1: Membekukan seluruh parameter backbone dan hanya mengoptimasi parameter head klasifikasi
    for p in backbone_params:
        p.requires_grad = False

    # -------------------------------------------------------------------------
    # Pemilihan Optimizer untuk Fase 1 (Warmup: Hanya melatih Head Klasifikasi)
    # -------------------------------------------------------------------------
    if opt_name == 'lion':
        # 1. LION (EvoLved Sign Momentum): Update seragam memakai sign() momentum; butuh LR lebih kecil & WD lebih besar
        import timm.optim
        optimizer = timm.optim.Lion(head_params, lr=config.lr_head_warmup_lion, weight_decay=config.weight_decay_lion)
    elif opt_name == 'radam':
        # 2. RAdam (Rectified Adam): Menstabilkan variansi adaptive learning rate pada epoch awal pelatihan
        optimizer = torch.optim.RAdam(head_params, lr=config.lr_head_warmup, weight_decay=config.weight_decay)
    elif opt_name in ['sam', 'sam_adamw']:
        # 3. SAM (Sharpness-Aware Minimization): Membungkus AdamW untuk mencari flat minima (rho=0.05)
        optimizer = SAM(head_params, torch.optim.AdamW, lr=config.lr_head_warmup, weight_decay=config.weight_decay, rho=getattr(config, 'sam_rho', 0.05), adaptive=False)
    elif opt_name == 'asam':
        # 4. ASAM (Adaptive SAM): Varian SAM dengan skala radius adaptif terhadap bobot layer (rho=0.50)
        optimizer = SAM(head_params, torch.optim.AdamW, lr=config.lr_head_warmup, weight_decay=config.weight_decay, rho=getattr(config, 'asam_rho', 0.5), adaptive=True)
    else:
        # 5. AdamW (Decoupled Weight Decay): Optimizer baseline standar dengan regularisasi weight decay terpisah
        optimizer = torch.optim.AdamW(head_params, lr=config.lr_head_warmup, weight_decay=config.weight_decay)
    scheduler = None

    run_dir_name = f"{opt_name}_clahe" if getattr(config, 'use_clahe', False) else opt_name
    opt_model_dir = config.models_dir / run_dir_name
    opt_model_dir.mkdir(parents=True, exist_ok=True)
    config.figures_dir.mkdir(parents=True, exist_ok=True)
    save_path = opt_model_dir / f"{model_name}_best_model.pth"

    # Variabel pelacak performa model terbaik dan penampung riwayat metrik
    best_val_score = -1e9
    best_epoch = 1
    patience_counter = 0
    best_metrics = {}
    history = {
        'train_loss': [], 'val_loss': [],
        'train_acc_bin': [], 'val_acc_bin': [],
        'train_acc_multi': [], 'val_acc_multi': [],
        'val_f1': []
    }

    # Menampilkan baris header tabel hasil training per epoch
    print(f"\n{'Epoch':<8} {'Fase':<8} {'Loss Train':<12} {'Loss Val':<10} "
          f"{'Acc Biner':<12} {'Acc 6-Cls':<12} {'Macro-F1':<10} {'0-Cls':<8} {'Ket'}")
    print("-" * 95)

    start_time = time.time()

    # Loop utama iterasi epoch pelatihan
    for epoch in range(1, config.epochs + 1):

        # Transisi dari Fase Warmup ke Fase 2 (Fine-Tuning gabungan dengan laju belajar diferensial)
        if epoch == config.warmup_epochs + 1:
            print("\n[Fase 2] Unfreeze backbone (deep layers) untuk fine-tuning adaptif...")

            trainable_bb = unfreeze_backbone_layers(model, backbone_params)

            # -----------------------------------------------------------------
            # Pemilihan Optimizer untuk Fase 2 (Fine-Tuning Backbone + Head) menggunakan Differential Learning Rate: LR backbone jauh lebih kecil daripada LR head agar fitur pretrained tidak rusak.
            # -----------------------------------------------------------------
            if opt_name == 'lion':
                # 1. LION: lr_backbone=1e-5, lr_head=3e-5, weight_decay=1e-2
                import timm.optim
                optimizer = timm.optim.Lion([
                    {'params': trainable_bb, 'lr': config.lr_backbone_lion},
                    {'params': head_params, 'lr': config.lr_head_ft_lion}
                ], weight_decay=config.weight_decay_lion)
                opt_for_scheduler = optimizer
            elif opt_name == 'radam':
                # 2. RAdam: lr_backbone=2e-6, lr_head=2e-4, weight_decay=1e-4
                optimizer = torch.optim.RAdam([
                    {'params': trainable_bb, 'lr': config.lr_backbone},
                    {'params': head_params, 'lr': config.lr_head_ft}
                ], weight_decay=config.weight_decay)
                opt_for_scheduler = optimizer
            elif opt_name in ['sam', 'sam_adamw']:
                # 3. SAM (base=AdamW, rho=0.05, adaptive=False): Scheduler Cosine dipasang ke base_optimizer
                optimizer = SAM([
                    {'params': trainable_bb, 'lr': config.lr_backbone},
                    {'params': head_params, 'lr': config.lr_head_ft}
                ], torch.optim.AdamW, weight_decay=config.weight_decay, rho=getattr(config, 'sam_rho', 0.05), adaptive=False)
                opt_for_scheduler = optimizer.base_optimizer
            elif opt_name == 'asam':
                # 4. ASAM (base=AdamW, rho=0.50, adaptive=True): Scheduler Cosine dipasang ke base_optimizer
                optimizer = SAM([
                    {'params': trainable_bb, 'lr': config.lr_backbone},
                    {'params': head_params, 'lr': config.lr_head_ft}
                ], torch.optim.AdamW, weight_decay=config.weight_decay, rho=getattr(config, 'asam_rho', 0.5), adaptive=True)
                opt_for_scheduler = optimizer.base_optimizer
            else:
                # 5. AdamW (Baseline): lr_backbone=2e-6, lr_head=2e-4, weight_decay=1e-4
                optimizer = torch.optim.AdamW([
                    {'params': trainable_bb, 'lr': config.lr_backbone},
                    {'params': head_params, 'lr': config.lr_head_ft}
                ], weight_decay=config.weight_decay)
                opt_for_scheduler = optimizer

            # Scheduler peluruhan learning rate berbasis Cosine Annealing hingga batas akhir epoch
            scheduler = torch.optim.lr_scheduler.CosineAnnealingLR(
                opt_for_scheduler, T_max=(config.epochs - config.warmup_epochs), eta_min=1e-7
            )

            best_val_score = -1e9
            patience_counter = 0
            best_epoch = epoch
            print("-" * 95)

        # Menjalankan proses training satu epoch dan evaluasi validasi
        t_loss, t_acc_bin, t_acc_multi = train_one_epoch(
            model, train_loader, criterion_bin, criterion_multi, optimizer, device
        )
        v_loss, v_acc_bin, v_bal_acc, v_acc_multi, _, v_f1_macro, zero_count, _ = validate(
            model, val_loader, criterion_bin, criterion_multi, device
        )

        if scheduler:
            scheduler.step()

        # Mencatat riwayat evaluasi epoch ke dalam dictionary history
        history['train_loss'].append(t_loss)
        history['val_loss'].append(v_loss)
        history['train_acc_bin'].append(t_acc_bin)
        history['val_acc_bin'].append(v_acc_bin)
        history['train_acc_multi'].append(t_acc_multi)
        history['val_acc_multi'].append(v_acc_multi)
        history['val_f1'].append(v_f1_macro)

        # Menghitung skor komposit validasi: 70% diprioritaskan untuk Task 2 (Multi-Class 6 Penyakit)
        zero_penalty = zero_count * 15.0
        val_score = (
            (0.15 * v_acc_bin) +
            (0.15 * v_bal_acc) +
            (0.35 * v_acc_multi) +
            (0.35 * v_f1_macro) -
            zero_penalty
        )

        # Menyimpan checkpoint model terbaik hanya pada fase fine-tuning jika skor komposit meningkat
        ket = ""
        if epoch > config.warmup_epochs and val_score > best_val_score:
            best_val_score = val_score
            best_epoch = epoch
            patience_counter = 0
            best_metrics = {
                'val_loss': v_loss, 'val_acc_bin': v_acc_bin,
                'val_bal_acc_bin': v_bal_acc,
                'val_acc_multi': v_acc_multi, 'val_f1': v_f1_macro,
                'zero_count': zero_count
            }
            opt_model_dir = config.models_dir / run_dir_name
            opt_model_dir.mkdir(parents=True, exist_ok=True)
            save_path = opt_model_dir / f"{model_name}_best_model.pth"

            try:
                torch.save(model.state_dict(), str(save_path))
            except Exception:
                tmp_p = opt_model_dir / f"{model_name}_best_model_tmp.pth"
                try:
                    torch.save(model.state_dict(), str(tmp_p))
                    import shutil
                    shutil.move(str(tmp_p), str(save_path))
                except Exception:
                    pass
            ket = f"<-- best (0-cls: {zero_count})"
        elif epoch > config.warmup_epochs:
            patience_counter += 1

        fase = "Warmup" if epoch <= config.warmup_epochs else "FT"
        print(
            f"{epoch:>3}/{config.epochs:<4} {fase:<8} {t_loss:<12.4f} {v_loss:<10.4f} "
            f"{v_acc_bin:<12.1f} {v_acc_multi:<12.1f} {v_f1_macro:<10.1f} "
            f"{zero_count:<8} {ket}", flush=True
        )

        # Menghentikan pelatihan lebih awal (Early Stopping) jika performa validasi stagnan selama waktu toleransi
        if patience_counter >= config.patience and epoch > config.warmup_epochs:
            print(f"\nEarly stopping di epoch {epoch} "
                  f"(tidak ada peningkatan selama {config.patience} epoch di Fase FT)")
            break

    # Tampilkan tabel ringkasan akhir model terbaik
    duration = (time.time() - start_time) / 60
    print("\n" + "=" * 65)
    print(f"RINGKASAN TRAINING [{model_name.upper()} - {opt_name.upper()}]")
    print("=" * 65)
    print(f"{'Metrik':<24} | {'Nilai'}")
    print("-" * 65)
    print(f"{'Durasi Pelatihan':<24} | {duration:.1f} menit")
    print(f"{'Epoch Terbaik':<24} | Epoch {best_epoch} (Fase FT)")
    print(f"{'Val Loss':<24} | {best_metrics.get('val_loss', 0):.4f}")
    print(f"{'Acc Biner (Task 1)':<24} | {best_metrics.get('val_acc_bin', 0):.2f}%")
    print(f"{'Acc 6-Kelas (Task 2)':<24} | {best_metrics.get('val_acc_multi', 0):.2f}%")
    print(f"{'F1-Macro (Task 2)':<24} | {best_metrics.get('val_f1', 0):.2f}%")
    print(f"{'Zero-Class Count':<24} | {best_metrics.get('zero_count', 0)} kelas")
    print(f"{'Checkpoint':<24} | {save_path}")
    print("=" * 65)

    # Menyimpan gambar grafik riwayat pelatihan dengan identitas optimizer
    plot_training_history(history, model_name, optimizer_type=opt_name)

    # Mengevaluasi model terbaik langsung pada data uji (test set) dan mencetak matriks evaluasi detail
    print("\n" + "=" * 70)
    print(f"  EVALUASI OTOMATIS DATA UJI [{model_name.upper()} - {opt_name.upper()}] DENGAN TP / TN / FP / FN")
    print("=" * 70)
    evaluate_and_plot(model_name, dataset_type="test", show_detail=True, save_plot=True, optimizer_type=opt_name)

    if device.type == 'cuda':
        del model
        torch.cuda.empty_cache()


# Baca argumen CLI dan jalankan pelatihan model MTL secara sekuensial
def main():
    parser = argparse.ArgumentParser(description="Training model MTL klasifikasi radiograf gigi")
    parser.add_argument(
        '--model', type=str, default='all',
        choices=['all', 'convnext_tiny', 'convnext_atto', 'convnext_femto', 'resnet50', 'vgg16'],
        help="Pilih backbone model (default: all)"
    )
    parser.add_argument(
        '--optimizer', type=str, default=getattr(config, 'optimizer_type', 'adamw'),
        choices=['lion', 'adamw', 'radam', 'sam', 'sam_adamw', 'asam'],
        help="Pilihan optimizer (default: adamw, opsi: lion, radam, sam, asam)"
    )
    parser.add_argument(
        '--clahe', action='store_true',
        help="Aktifkan prapemrosesan CLAHE (Contrast Limited Adaptive Histogram Equalization)"
    )
    parser.add_argument(
        '--split-mode', type=str, default='70_15_15',
        choices=['70_15_15', '40_10_50'],
        help="Skenario split dataset: 70_15_15 (default tetap) atau 40_10_50 (skenario baru)"
    )
    args = parser.parse_args()

    config.set_split_mode(args.split_mode)
    print(f"[SPLIT MODE] Aktif: {config.split_mode} | splits={config.splits_dir.name}/ | outputs={config.outputs_dir.name}/")

    if args.clahe:
        config.use_clahe = True
        print("[CLAHE] Prapemrosesan kontras adaptif radiologi diaktifkan (clipLimit=2.0).")

    if args.model == 'all':
        models = ['convnext_femto', 'convnext_tiny', 'convnext_atto', 'resnet50', 'vgg16']
    else:
        models = [args.model]

    # Iterasi pelatihan model secara sekuensial
    for m in models:
        train_and_evaluate_model(m, optimizer_type=args.optimizer)


if __name__ == "__main__":
    main()
