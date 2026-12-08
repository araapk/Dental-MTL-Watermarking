# Evaluasi performa model MTL pada data validasi/uji beserta plot confusion matrix.

import sys
import argparse
from pathlib import Path

import numpy as np
import matplotlib.pyplot as plt
import torch
from sklearn.metrics import (
    confusion_matrix, ConfusionMatrixDisplay,
    classification_report, accuracy_score, f1_score, precision_score, recall_score
)

sys.path.append(str(Path(__file__).resolve().parent))
import config
from dataset.dataloader import get_dataloaders
from models.mtl_models import get_mtl_model

MODELS = ['convnext_femto', 'convnext_tiny', 'convnext_atto', 'resnet50', 'vgg16']

MODEL_DISPLAY_NAMES = {
    'convnext_tiny': 'CONVNEXT_TINY',
    'convnext_atto': 'CONVNEXT_ATTO',
    'convnext_femto': 'CONVNEXT_FEMTO',
    'resnet50': 'RESNET50',
    'vgg16': 'VGG16',
}


# Hitung rata-rata Confidence Score berbasis Shannon Entropy dari distribusi probabilitas
def _entropy_confidence_pct(probs, eps=1e-9):
    probs = np.clip(probs, eps, 1.0)
    probs = probs / probs.sum(axis=-1, keepdims=True)
    n_classes = probs.shape[-1]
    h = -np.sum(probs * np.log(probs), axis=-1)
    return float(np.mean(1.0 - (h / np.log(n_classes))) * 100.0)


# Jalankan inferensi model pada seluruh batch dan terapkan kalibrasi bias Task 2
def run_inference(model, loader, device, model_name):
    bias_arr = np.array(config.calibrated_class_biases.get(model_name, [0.0] * 6))
    bias_tensor = torch.tensor(bias_arr, dtype=torch.float32, device=device)

    bin_preds, bin_targets, bin_probs = [], [], []
    multi_preds, multi_targets, multi_probs = [], [], []
    topk_correct = {k: 0 for k in range(1, config.num_classes + 1)}
    topk_per_class = {c: {k: 0 for k in range(1, config.num_classes + 1)} for c in range(config.num_classes)}
    class_totals = {c: 0 for c in range(config.num_classes)}

    with torch.no_grad():
        for images, labels_bin, labels_multi, _ in loader:
            images = images.to(device)
            out_bin, out_multi = model(images)

            prob_sakit = torch.sigmoid(out_bin)
            p_bin = (prob_sakit > config.binary_threshold).float()

            out_multi_cal = out_multi + bias_tensor
            probs_m = torch.softmax(out_multi_cal, dim=1)
            p_multi = torch.argmax(probs_m, dim=1)

            sorted_indices = torch.argsort(probs_m, dim=1, descending=True)
            for i in range(len(labels_multi)):
                true_cls = int(labels_multi[i])
                class_totals[true_cls] += 1
                for k in range(1, config.num_classes + 1):
                    if true_cls in sorted_indices[i, :k]:
                        topk_correct[k] += 1
                        topk_per_class[true_cls][k] += 1

            bin_preds.extend(p_bin.cpu().numpy())
            bin_targets.extend(labels_bin.numpy())
            bin_probs.extend(prob_sakit.cpu().numpy())
            multi_preds.extend(p_multi.cpu().numpy())
            multi_targets.extend(labels_multi.numpy())
            multi_probs.extend(probs_m.cpu().numpy())

    topk_per_class_pct = {}
    for c_idx, cls_name in enumerate(config.classes):
        denom = class_totals[c_idx]
        topk_per_class_pct[cls_name] = {
            k: round((topk_per_class[c_idx][k] / denom * 100.0), 2) if denom > 0 else 0.0
            for k in range(1, config.num_classes + 1)
        }

    return {
        'bin_preds': np.array(bin_preds),
        'bin_targets': np.array(bin_targets),
        'bin_probs': np.array(bin_probs),
        'multi_preds': np.array(multi_preds),
        'multi_targets': np.array(multi_targets),
        'multi_probs': np.array(multi_probs),
        'top2_correct': topk_correct[2],
        'topk_correct': topk_correct,
        'topk_per_class_pct': topk_per_class_pct,
    }


# Hitung ringkasan metrik evaluasi Task 1 (biner), Task 2 (6-kelas), dan Confidence Score
def compute_metrics(results):
    bt, bp = results['bin_targets'], results['bin_preds']
    mt, mp = results['multi_targets'], results['multi_preds']
    bprobs = results['bin_probs']
    mprobs = results['multi_probs']

    p_bin_2 = np.stack([1.0 - bprobs, bprobs], axis=1)
    conf_t1 = _entropy_confidence_pct(p_bin_2)
    conf_t2 = _entropy_confidence_pct(mprobs)
    prob_top1 = float(np.mean(np.max(mprobs, axis=1)) * 100.0)
    sorted_m = np.sort(mprobs, axis=1)[:, ::-1]
    margin_t2 = float(np.mean(sorted_m[:, 0] - sorted_m[:, 1]) * 100.0)
    n_total = len(mt)
    topk_accs = {k: (v / n_total) * 100.0 for k, v in results.get('topk_correct', {2: results['top2_correct']}).items()}

    return {
        'acc_bin': accuracy_score(bt, bp) * 100,
        'f1_bin': f1_score(bt, bp, average='binary', zero_division=0) * 100,
        'conf_bin': conf_t1,
        'acc_multi': accuracy_score(mt, mp) * 100,
        'acc_top2': (results['top2_correct'] / n_total) * 100,
        'topk_accs': topk_accs,
        'f1_multi': f1_score(mt, mp, average='weighted', zero_division=0) * 100,
        'prec_multi': precision_score(mt, mp, average='weighted', zero_division=0) * 100,
        'rec_multi': recall_score(mt, mp, average='weighted', zero_division=0) * 100,
        'prob_top1': prob_top1,
        'conf_multi': conf_t2,
        'margin_multi': margin_t2,
    }


# Cetak ringkasan metrik utama Task 1 dan Task 2 beserta Confidence Score dan urutan Top-1..Top-6 ke terminal
def print_summary(disp_name, tag, metrics, n_samples):
    topk_str = " | ".join([f"Top-{k}: {v:.2f}%" for k, v in sorted(metrics.get('topk_accs', {}).items())])
    print(f"\nEvaluasi [{disp_name}] - Data {tag} ({n_samples} citra)")
    print(f"  Task 1 (Biner)  : Acc = {metrics['acc_bin']:.2f}%  |  "
          f"F1 = {metrics['f1_bin']:.2f}%  |  Conf Score = {metrics['conf_bin']:.2f}% (Threshold: {config.binary_threshold})")
    print(f"  Task 2 (6-Kelas): Top-1 Acc = {metrics['acc_multi']:.2f}%  |  "
          f"Top-2 Acc = {metrics['acc_top2']:.2f}%  |  F1 = {metrics['f1_multi']:.2f}%  |  "
          f"Mean Prob = {metrics['prob_top1']:.2f}%  |  Conf Score = {metrics['conf_multi']:.2f}% (Margin: {metrics['margin_multi']:.2f}%)")
    if topk_str:
        print(f"  Urutan Top-K T2 : {topk_str}")


# Cetak laporan evaluasi detail (TP/TN/FP/FN Task 1 dan One-vs-Rest Task 2)
def print_detail_report(disp_name, tag, results, metrics):
    bt, bp = results['bin_targets'], results['bin_preds']
    mt, mp = results['multi_targets'], results['multi_preds']

    cm_bin = confusion_matrix(bt, bp)
    cm_multi = confusion_matrix(mt, mp)

    # Evaluasi Task 1: Klasifikasi Biner (Sehat vs Sakit)
    tn, fp, fn, tp = cm_bin.ravel()
    prec_bin = (tp / (tp + fp) * 100) if (tp + fp) > 0 else 0
    rec_bin = (tp / (tp + fn) * 100) if (tp + fn) > 0 else 0

    print(classification_report(mt, mp, target_names=config.classes, zero_division=0))

    print("=" * 80)
    print(f"  HASIL EVALUASI EKSPLISIT [{disp_name}] - DATA {tag}")
    print("=" * 80)

    print("\n1. TASK 1 (KLASIFIKASI BINER: SAKIT VS SEHAT)")
    print(f"   {'TP':<5} | {'TN':<5} | {'FP':<5} | {'FN':<5} | {'Acc (%)':<9} | {'Prec (%)':<9} | {'Recall (%)':<11} | {'F1 (%)'}")
    print("   " + "-" * 72)
    print(f"   {tp:<5} | {tn:<5} | {fp:<5} | {fn:<5} | {metrics['acc_bin']:<9.2f} | {prec_bin:<9.2f} | {rec_bin:<11.2f} | {metrics['f1_bin']:.2f}")

    # Evaluasi Task 2: Klasifikasi 6 Kelas Penyakit Gigi (One-vs-Rest + Top-1..Top-6 per penyakit)
    total = len(mt)
    topk_cls_pct = results.get('topk_per_class_pct', {})
    print("\n2. TASK 2 (KLASIFIKASI 6 KELAS PENYAKIT GIGI - ONE-VS-REST & TOP-1 S.D. TOP-6 PER PENYAKIT):")
    print(f"   {'Kelas Penyakit':<16} | {'TP':<3} | {'TN':<3} | {'FP':<3} | {'FN':<3} "
          f"| {'Prec':<6} | {'Recall':<6} | {'F1':<6} | {'Top1':<6} | {'Top2':<6} | {'Top3':<6} | {'Top4':<6} | {'Top5':<6} | {'Top6'}")
    print("   " + "-" * 116)

    for i, cls_name in enumerate(config.classes):
        tp_c = cm_multi[i, i]
        fp_c = cm_multi[:, i].sum() - tp_c
        fn_c = cm_multi[i, :].sum() - tp_c
        tn_c = total - (tp_c + fp_c + fn_c)

        p = (tp_c / (tp_c + fp_c) * 100) if (tp_c + fp_c) > 0 else 0.0
        r = (tp_c / (tp_c + fn_c) * 100) if (tp_c + fn_c) > 0 else 0.0
        f1 = (2 * p * r / (p + r)) if (p + r) > 0 else 0.0
        tk = topk_cls_pct.get(cls_name, {})

        print(f"   {cls_name:<16} | {tp_c:<3} | {tn_c:<3} | {fp_c:<3} | {fn_c:<3} "
              f"| {p:5.1f}% | {r:5.1f}% | {f1:5.1f}% | "
              f"{tk.get(1, r):5.1f}% | {tk.get(2, 0.0):5.1f}% | {tk.get(3, 0.0):5.1f}% | "
              f"{tk.get(4, 0.0):5.1f}% | {tk.get(5, 0.0):5.1f}% | {tk.get(6, 100.0):5.1f}%")

    print("=" * 120 + "\n")

    return cm_bin, cm_multi


# Simpan laporan CSV per-kelas (TP, TN, FP, FN + Top-1..Top-6) untuk model yang baru dilatih/dievaluasi
def save_single_model_class_report(results, metrics, cm_bin, cm_multi, model_name, disp_name, dataset_type, optimizer_type=None):
    import csv
    base_opt = str(optimizer_type).lower() if optimizer_type else "sam"
    opt_name = f"{base_opt}_clahe" if getattr(config, 'use_clahe', False) else base_opt
    rep_dir = config.reports_dir / opt_name
    rep_dir.mkdir(parents=True, exist_ok=True)

    total = len(results['multi_targets'])
    topk_cls_pct = results.get('topk_per_class_pct', {})
    tn_b, fp_b, fn_b, tp_b = cm_bin.ravel()
    out_csv = rep_dir / f"{model_name}_kelas_{dataset_type}.csv"
    fieldnames = [
        'Model', 'Task', 'Kelas', 'TP', 'TN', 'FP', 'FN',
        'Presisi (%)', 'Recall (%)', 'F1 (%)',
        'Top1 (%)', 'Top2 (%)', 'Top3 (%)', 'Top4 (%)', 'Top5 (%)', 'Top6 (%)'
    ]
    with out_csv.open('w', newline='', encoding='utf-8') as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        p_b = round((tp_b / (tp_b + fp_b) * 100) if (tp_b + fp_b) > 0 else 0.0, 2)
        r_b = round((tp_b / (tp_b + fn_b) * 100) if (tp_b + fn_b) > 0 else 0.0, 2)
        writer.writerow({
            'Model': disp_name, 'Task': 'Task 1 (Biner)', 'Kelas': 'Sakit vs Sehat',
            'TP': int(tp_b), 'TN': int(tn_b), 'FP': int(fp_b), 'FN': int(fn_b),
            'Presisi (%)': p_b, 'Recall (%)': r_b, 'F1 (%)': round(float(metrics['f1_bin']), 2),
            'Top1 (%)': round(float(metrics['acc_bin']), 2), 'Top2 (%)': 100.0,
            'Top3 (%)': '', 'Top4 (%)': '', 'Top5 (%)': '', 'Top6 (%)': '',
        })
        for i, cls_name in enumerate(config.classes):
            tp_c = int(cm_multi[i, i])
            fp_c = int(cm_multi[:, i].sum() - tp_c)
            fn_c = int(cm_multi[i, :].sum() - tp_c)
            tn_c = total - (tp_c + fp_c + fn_c)
            p = round((tp_c / (tp_c + fp_c) * 100) if (tp_c + fp_c) > 0 else 0.0, 2)
            r = round((tp_c / (tp_c + fn_c) * 100) if (tp_c + fn_c) > 0 else 0.0, 2)
            f1 = round((2 * p * r / (p + r)) if (p + r) > 0 else 0.0, 2)
            tk = topk_cls_pct.get(cls_name, {})
            writer.writerow({
                'Model': disp_name, 'Task': 'Task 2 (6-Kelas)', 'Kelas': cls_name,
                'TP': tp_c, 'TN': tn_c, 'FP': fp_c, 'FN': fn_c,
                'Presisi (%)': p, 'Recall (%)': r, 'F1 (%)': f1,
                'Top1 (%)': tk.get(1, r), 'Top2 (%)': tk.get(2, 0.0),
                'Top3 (%)': tk.get(3, 0.0), 'Top4 (%)': tk.get(4, 0.0),
                'Top5 (%)': tk.get(5, 0.0), 'Top6 (%)': tk.get(6, 100.0),
            })
    print(f"Laporan per-kelas model disimpan: {out_csv}")


# Visualisasikan dan simpan confusion matrix Task 1 dan Task 2 ke disk
def save_confusion_matrix(cm_bin, cm_multi, model_name, disp_name, dataset_type, metrics, optimizer_type=None):
    base_opt = str(optimizer_type).lower() if optimizer_type else "sam"
    opt_name = f"{base_opt}_clahe" if getattr(config, 'use_clahe', False) else base_opt
    opt_label = f" [{opt_name.upper()}]"

    # Direktori target penyimpanan: HANYA di folder optimizer dan subfolder model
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

    # 1. Simpan Gambar Satuan Task 1 (Biner 2x2)
    try:
        fig_b, ax_b = plt.subplots(figsize=(6, 5))
        cm_norm_b = cm_bin.astype('float') / cm_bin.sum(axis=1)[:, np.newaxis]
        cm_norm_b = np.nan_to_num(cm_norm_b)
        im_b = ax_b.imshow(cm_bin, interpolation='nearest', cmap=plt.cm.Blues)
        plt.colorbar(im_b, ax=ax_b, fraction=0.046, pad=0.04)

        thresh_b = cm_bin.max() / 2.0
        for i in range(2):
            for j in range(2):
                val = cm_bin[i, j]
                pct = cm_norm_b[i, j] * 100
                col = "white" if val > thresh_b else "black"
                ax_b.text(j, i, f"{val}\n({pct:.1f}%)", ha="center", va="center", color=col, fontsize=13, fontweight='bold')

        ax_b.set_xticks([0, 1])
        ax_b.set_yticks([0, 1])
        ax_b.set_xticklabels(['Sehat', 'Sakit'], fontsize=11, fontweight='bold')
        ax_b.set_yticklabels(['Sehat', 'Sakit'], fontsize=11, fontweight='bold')

        recall_sakit = (cm_bin[1, 1] / cm_bin[1, :].sum() * 100) if cm_bin[1, :].sum() > 0 else 0.0
        ax_b.set_title(f"Task 1: Skrining Biner (Sehat vs Sakit)\n{disp_name}{opt_label}\nAkurasi: {metrics['acc_bin']:.2f}% | Recall Sakit: {recall_sakit:.2f}% | F1: {metrics['f1_bin']:.2f}%", 
                       fontsize=11, fontweight='bold', pad=12)
        ax_b.set_xlabel('Prediksi Model', fontsize=11, fontweight='bold')
        ax_b.set_ylabel('Diagnosis Sebenarnya (Ground Truth)', fontsize=11, fontweight='bold')
        plt.tight_layout()

        for tdir in target_dirs:
            save_path = tdir / f"{model_name}_cm_task1.png"
            try:
                fig_b.savefig(save_path, dpi=200)
                print(f"CM Task 1 disimpan: {save_path}")
            except Exception:
                pass
        plt.close(fig_b)
    except Exception as e:
        print(f"Peringatan plot CM Task 1: {e}")
        plt.close()

    # 2. Simpan Gambar Satuan Task 2 (6-Kelas 6x6)
    try:
        fig_m, ax_m = plt.subplots(figsize=(8.5, 7.5))
        cm_norm_m = cm_multi.astype('float') / cm_multi.sum(axis=1)[:, np.newaxis]
        cm_norm_m = np.nan_to_num(cm_norm_m)
        im_m = ax_m.imshow(cm_multi, interpolation='nearest', cmap=plt.cm.YlGnBu)
        plt.colorbar(im_m, ax=ax_m, fraction=0.046, pad=0.04)

        thresh_m = cm_multi.max() / 2.0
        for i in range(len(config.classes)):
            for j in range(len(config.classes)):
                val = cm_multi[i, j]
                pct = cm_norm_m[i, j] * 100
                col = "white" if val > thresh_m else "black"
                text_str = f"{val}\n({pct:.0f}%)" if val > 0 else "0"
                ax_m.text(j, i, text_str, ha="center", va="center", color=col, fontsize=10, fontweight='bold' if val > 0 else 'normal')

        ax_m.set_xticks(range(len(config.classes)))
        ax_m.set_yticks(range(len(config.classes)))
        ax_m.set_xticklabels(config.classes, rotation=35, ha='right', fontsize=10, fontweight='bold')
        ax_m.set_yticklabels(config.classes, fontsize=10, fontweight='bold')

        ax_m.set_title(f"Task 2: Klasifikasi 6 Penyakit Gigi (Multikelas)\n{disp_name}{opt_label}\nTop-1: {metrics['acc_multi']:.2f}% | Top-2: {metrics['acc_top2']:.2f}% | F1: {metrics['f1_multi']:.2f}%", 
                       fontsize=11, fontweight='bold', pad=12)
        ax_m.set_xlabel('Prediksi Model', fontsize=11, fontweight='bold')
        ax_m.set_ylabel('Diagnosis Sebenarnya (Ground Truth)', fontsize=11, fontweight='bold')
        plt.tight_layout()

        for tdir in target_dirs:
            save_path = tdir / f"{model_name}_cm_task2.png"
            try:
                fig_m.savefig(save_path, dpi=200)
                print(f"CM Task 2 disimpan: {save_path}")
            except Exception:
                pass
        plt.close(fig_m)
    except Exception as e:
        print(f"Peringatan plot CM Task 2: {e}")
        plt.close()

    # 3. Simpan Gambar Gabungan (Side-by-Side)
    try:
        fig, axes = plt.subplots(1, 2, figsize=(16, 6))

        ConfusionMatrixDisplay(cm_bin, display_labels=['Sehat', 'Sakit']).plot(
            ax=axes[0], cmap='Blues', colorbar=False, values_format='d'
        )
        axes[0].set_title(f"{disp_name}{opt_label} - Task 1 Biner (Acc: {metrics['acc_bin']:.1f}%)", fontsize=11)
        axes[0].set_xlabel('Prediksi')
        axes[0].set_ylabel('Label Asli')

        ConfusionMatrixDisplay(cm_multi, display_labels=config.classes).plot(
            ax=axes[1], cmap='Blues', colorbar=False, values_format='d'
        )
        axes[1].set_title(f"{disp_name}{opt_label} - Task 2 6-Kelas (Acc: {metrics['acc_multi']:.1f}%)", fontsize=11)
        axes[1].set_xlabel('Prediksi')
        axes[1].set_ylabel('Label Asli')
        axes[1].tick_params(axis='x', rotation=30)

        plt.tight_layout()
        for tdir in target_dirs:
            save_path = tdir / f"{model_name}_cm_{dataset_type}.png"
            try:
                fig.savefig(save_path, dpi=150)
            except Exception:
                pass
        plt.close(fig)
    except Exception:
        plt.close()


# Muat checkpoint model terbaik, jalankan inferensi, cetak metrik, dan simpan plot
def evaluate_and_plot(model_name="convnext", dataset_type="test", show_detail=False, save_plot=True, optimizer_type=None):
    device = torch.device('cuda' if torch.cuda.is_available() else 'cpu')
    disp_name = MODEL_DISPLAY_NAMES.get(model_name, model_name.upper())

    # Cek model checkpoint spesifik optimizer terlebih dahulu (di folder optimizer)
    base_opt = str(optimizer_type).lower() if optimizer_type else "sam"
    opt_name = f"{base_opt}_clahe" if getattr(config, 'use_clahe', False) else base_opt
    opt_folder_path = config.models_dir / opt_name / f"{model_name}_best_model.pth"
    opt_tag_path = config.models_dir / f"{model_name}_{opt_name}_best_model.pth"
    default_path = config.models_dir / f"{model_name}_best_model.pth"

    if opt_folder_path.exists():
        model_path = opt_folder_path
    elif opt_tag_path.exists():
        model_path = opt_tag_path
    elif default_path.exists():
        model_path = default_path
    else:
        model_path = opt_folder_path

    if not model_path.exists():
        print(f"  [!] Checkpoint {disp_name} ({model_path.name}) tidak ditemukan, skip.")
        return

    # Memuat loader data validasi atau data uji
    _, val_loader, test_loader = get_dataloaders()
    loader = test_loader if dataset_type == "test" else val_loader

    model = get_mtl_model(model_name, pretrained=False).to(device)
    model.load_state_dict(torch.load(model_path, map_location=device, weights_only=True), strict=False)
    model.eval()

    # Menjalankan inferensi dan penghitungan metrik
    results = run_inference(model, loader, device, model_name)
    metrics = compute_metrics(results)
    tag = dataset_type.upper()

    # Mencetak laporan hasil evaluasi
    opt_suffix = f" [{optimizer_type.upper()}]" if optimizer_type else ""
    if show_detail:
        print_summary(f"{disp_name}{opt_suffix}", tag, metrics, len(results['bin_targets']))
        cm_bin, cm_multi = print_detail_report(f"{disp_name}{opt_suffix}", tag, results, metrics)
    else:
        print(f"  [OK] {disp_name:<15}{opt_suffix} [{tag:4s}] "
              f"Acc T1: {metrics['acc_bin']:.1f}% | F1 T1: {metrics['f1_bin']:.1f}% | "
              f"Acc T2: {metrics['acc_multi']:.1f}% | F1 T2: {metrics['f1_multi']:.1f}%")
        cm_bin = confusion_matrix(results['bin_targets'], results['bin_preds'])
        cm_multi = confusion_matrix(results['multi_targets'], results['multi_preds'])

    # Simpan laporan TP/TN/FP/FN + Top-1..Top-6 per kelas secara otomatis untuk model ini
    save_single_model_class_report(results, metrics, cm_bin, cm_multi, model_name, disp_name, dataset_type, optimizer_type=optimizer_type)

    # Menyimpan visualisasi confusion matrix (satuan dan gabungan)
    if save_plot:
        save_confusion_matrix(cm_bin, cm_multi, model_name, disp_name, dataset_type, metrics, optimizer_type=optimizer_type)


# =============================================================================
# Entry Point
# =============================================================================

# Titik masuk utama eksekusi skrip melalui Command Line Interface (CLI).
if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Evaluasi model MTL + confusion matrix satuan dan gabungan")
    parser.add_argument('--model', type=str, default='all',
                        choices=['all'] + MODELS)
    parser.add_argument('--split', type=str, default='test',
                        choices=['val', 'test', 'both'])
    parser.add_argument('--optimizer', type=str, default=None,
                        choices=['adamw', 'radam', 'lion', 'sam', 'sam_adamw', 'asam'],
                        help="Pilih model spesifik optimizer yang ingin dievaluasi (default: checkpoint aktif)")
    parser.add_argument('--detail', action='store_true', default=True)
    parser.add_argument('--no-plot', action='store_true')
    parser.add_argument('--clahe', action='store_true', help='Gunakan CLAHE')
    parser.add_argument(
        '--split-mode', type=str, default='70_15_15',
        choices=['70_15_15', '40_10_50'],
        help="Skenario split dataset: 70_15_15 (default tetap) atau 40_10_50 (skenario baru)"
    )
    args = parser.parse_args()

    config.set_split_mode(args.split_mode)

    if args.clahe:
        config.use_clahe = True

    models_to_eval = MODELS if args.model == 'all' else [args.model]
    splits = ['val', 'test'] if args.split == 'both' else [args.split]

    for m in models_to_eval:
        for s in splits:
            evaluate_and_plot(m, dataset_type=s, show_detail=args.detail, save_plot=not args.no_plot, optimizer_type=args.optimizer)
