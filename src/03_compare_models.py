# Perbandingan performa 5 arsitektur MTL + Ensemble beserta ekspor laporan CSV.

import sys
import json
import importlib
import argparse
from pathlib import Path

import numpy as np
import pandas as pd
import torch
from sklearn.metrics import (
    accuracy_score, f1_score, precision_score, recall_score, confusion_matrix
)

sys.path.append(str(Path(__file__).resolve().parent))
import config
from dataset.dataloader import get_dataloaders
from models.mtl_models import get_mtl_model

MODELS = ['convnext_tiny', 'convnext_atto', 'convnext_femto', 'resnet50', 'vgg16']
CONVNEXT_MODELS = {'convnext_tiny', 'convnext_atto', 'convnext_femto'}
CLASSIC_MODELS = {'resnet50', 'vgg16'}

MODEL_DISPLAY_NAMES = {
    'convnext_tiny': 'CONVNEXT_TINY',
    'convnext_atto': 'CONVNEXT_ATTO',
    'convnext_femto': 'CONVNEXT_FEMTO',
    'resnet50': 'RESNET50',
    'vgg16': 'VGG16',
}

SEPARATOR = "=" * 95


# Hitung skor klinis (Recall, Precision, F1-Score Task 1 & Task 2) untuk seleksi otomatis ensemble
def _composite_score(row):
    return (
        float(row['Recall T1 (%)']) + float(row['Prec T1 (%)']) + float(row['F1 T1 (%)']) +
        float(row['Recall T2 (%)']) + float(row['Prec T2 (%)']) + float(row['F1 T2 (%)'])
    )


# Pilih otomatis 2 model terbaik lintas famili (1 ConvNeXt V2 + 1 ResNet/VGG)
def select_best_ensemble_pair(results):
    convnext_cands = [r for r in results if r.get('_model_key') in CONVNEXT_MODELS]
    classic_cands = [r for r in results if r.get('_model_key') in CLASSIC_MODELS]

    if convnext_cands and classic_cands:
        best_convnext = max(convnext_cands, key=_composite_score)
        best_classic = max(classic_cands, key=_composite_score)
        return best_convnext.get('_model_key'), best_classic.get('_model_key'), "cross_family"

    sorted_all = sorted(results, key=_composite_score, reverse=True)
    return sorted_all[0].get('_model_key'), sorted_all[1].get('_model_key'), "top2_fallback"


# Konversi nilai metrik ke persentase dua desimal
def _pct(fn, y_true, y_pred, **kw):
    return round(float(fn(y_true, y_pred, **kw) * 100), 2)


# Hitung ringkasan mean probabilitas puncak, margin Top-1/Top-2, dan Entropy Confidence Score
def _compute_confidence_summary(bin_probs, multi_probs):
    eps = 1e-9
    b = np.clip(np.asarray(bin_probs, dtype=np.float64), eps, 1.0 - eps)
    p_bin2 = np.stack([1.0 - b, b], axis=1)
    h_bin = -np.sum(p_bin2 * np.log(p_bin2), axis=1)
    conf_t1 = round(float(np.mean(1.0 - h_bin / np.log(2.0)) * 100.0), 2)

    m = np.clip(np.asarray(multi_probs, dtype=np.float64), eps, 1.0)
    m = m / m.sum(axis=1, keepdims=True)
    h_m = -np.sum(m * np.log(m), axis=1)
    conf_t2 = round(float(np.mean(1.0 - h_m / np.log(m.shape[1])) * 100.0), 2)
    sorted_m = np.sort(m, axis=1)[:, ::-1]
    prob_top1 = round(float(np.mean(sorted_m[:, 0]) * 100.0), 2)
    margin_t2 = round(float(np.mean(sorted_m[:, 0] - sorted_m[:, 1]) * 100.0), 2)
    return conf_t1, prob_top1, conf_t2, margin_t2


# Bangun kamus metrik One-vs-Rest (TP, TN, FP, FN) dan Top-1..Top-6 per kelas penyakit
def _build_class_detail(cm, topk_per_class, class_totals) -> dict[str, dict[str, int | float]]:
    """Build per-class One-vs-Rest counts and cumulative Top-K accuracies."""
    total = int(cm.sum())
    class_detail: dict[str, dict[str, int | float]] = {}
    for i, cls_name in enumerate(config.classes):
        tp_c = int(cm[i, i])
        fp_c = int(cm[:, i].sum() - tp_c)
        fn_c = int(cm[i, :].sum() - tp_c)
        tn_c = total - (tp_c + fp_c + fn_c)
        denom = class_totals[i]
        cls_entry: dict[str, int | float] = {
            'tp': tp_c, 'tn': tn_c, 'fp': fp_c, 'fn': fn_c,
        }
        for k in range(1, config.num_classes + 1):
            cls_entry[f'top{k}'] = round((topk_per_class[i][k] / denom * 100.0), 2) if denom > 0 else 0.0
        class_detail[cls_name] = cls_entry
    return class_detail


# Evaluasi satu model MTL pada dataloader dan kembalikan ringkasan metrik Task 1 & 2
def evaluate_single(model_name, loader, device, optimizer_type=None):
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
        return None

    model = get_mtl_model(model_name, pretrained=False).to(device)
    model.load_state_dict(torch.load(model_path, map_location=device, weights_only=True), strict=False)
    model.eval()

    n_params = sum(p.numel() for p in model.parameters()) / 1e6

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

            out_cal = out_multi + bias_tensor
            probs_m = torch.softmax(out_cal, dim=1)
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

    bt, bp = np.array(bin_targets), np.array(bin_preds)
    mt, mp = np.array(multi_targets), np.array(multi_preds)
    conf_t1, prob_top1, conf_t2, margin_t2 = _compute_confidence_summary(bin_probs, multi_probs)
    display_name = MODEL_DISPLAY_NAMES.get(model_name, model_name.upper())

    # Task 1: Penghitungan TP, TN, FP, dan FN biner
    tn_b, fp_b, fn_b, tp_b = confusion_matrix(bt, bp).ravel()

    # Task 2: Penghitungan TP, TN, FP, dan FN + Top-1..Top-6 per kelas penyakit gigi
    cm = confusion_matrix(mt, mp, labels=list(range(config.num_classes)))
    total = len(mt)
    class_detail = _build_class_detail(cm, topk_per_class, class_totals)

    return {
        'Model': display_name,
        '_model_key': model_name,
        'Params': f"{n_params:.2f}M",
        'TP T1': tp_b, 'TN T1': tn_b,
        'FP T1': fp_b, 'FN T1': fn_b,
        'Acc T1 (%)':    _pct(accuracy_score, bt, bp),
        'F1 T1 (%)':     _pct(f1_score, bt, bp, average='binary', zero_division=0),
        'Prec T1 (%)':   _pct(precision_score, bt, bp, average='binary', zero_division=0),
        'Recall T1 (%)': _pct(recall_score, bt, bp, average='binary', zero_division=0),
        'Acc T2 (%)':    _pct(accuracy_score, mt, mp),
        'Top2 T2 (%)':   round(float(topk_correct[2] / total * 100), 2),
        'Top3 T2 (%)':   round(float(topk_correct[3] / total * 100), 2),
        'Top4 T2 (%)':   round(float(topk_correct[4] / total * 100), 2),
        'Top5 T2 (%)':   round(float(topk_correct[5] / total * 100), 2),
        'Top6 T2 (%)':   round(float(topk_correct[6] / total * 100), 2),
        'F1 T2 (%)':     _pct(f1_score, mt, mp, average='weighted', zero_division=0),
        'Prec T2 (%)':   _pct(precision_score, mt, mp, average='weighted', zero_division=0),
        'Recall T2 (%)': _pct(recall_score, mt, mp, average='weighted', zero_division=0),
        'Conf T1 (%)':   conf_t1,
        'Prob T2 (%)':   prob_top1,
        'Conf T2 (%)':   conf_t2,
        'Margin T2 (%)': margin_t2,
        '_task2_detail': class_detail,
    }


# Hitung presisi, recall, dan F1 secara aman dari nilai TP, FP, dan FN
def _safe_prec_rec(tp, fp, fn):
    p = (tp / (tp + fp) * 100) if (tp + fp) > 0 else 0.0
    r = (tp / (tp + fn) * 100) if (tp + fn) > 0 else 0.0
    f1 = (2 * p * r / (p + r)) if (p + r) > 0 else 0.0
    return round(p, 2), round(r, 2), round(f1, 2)


# Cetak tabel perbandingan metrik Task 1, Task 2, dan rincian per kelas ke terminal
def print_comparison_tables(results, dataset_label):
    tag = dataset_label.upper()

    # Tabel Perbandingan Task 1 (Klasifikasi Biner: Sakit vs Sehat)
    print(f"\n{SEPARATOR}")
    print(f"TABEL REKAPITULASI TASK 1 (BINER: SAKIT VS SEHAT) — DATA {tag}".center(105))
    print(SEPARATOR)
    print(f"{'Model':<16} {'Params':<8} {'TP':<5} {'TN':<5} {'FP':<5} {'FN':<5} "
          f"{'Akurasi':<10} {'Presisi':<10} {'Recall':<10} {'F1-Score':<10} {'Conf Score':<10}")
    print("-" * 105)
    for r in results:
        print(f"{r['Model']:<16} {r['Params']:<8} "
              f"{r['TP T1']:<5} {r['TN T1']:<5} {r['FP T1']:<5} {r['FN T1']:<5} "
              f"{r['Acc T1 (%)']:>6.2f}%    {r['Prec T1 (%)']:>6.2f}%    "
              f"{r['Recall T1 (%)']:>6.2f}%    {r['F1 T1 (%)']:>6.2f}%    {r.get('Conf T1 (%)', 0.0):>6.2f}%")
    print(SEPARATOR)

    # Tabel Perbandingan Task 2 (Klasifikasi 6 Kelas Penyakit Gigi)
    print(f"\n{SEPARATOR}")
    print(f"TABEL REKAPITULASI TASK 2 (KLASIFIKASI 6 PENYAKIT GIGI) — DATA {tag}".center(105))
    print(SEPARATOR)
    print(f"{'Model':<16} {'Params':<8} "
          f"{'Top-1 Acc':<11} {'Top-2 Acc':<11} {'Presisi':<10} {'Recall':<10} {'F1-Score':<10} {'Conf T2':<10}")
    print("-" * 105)
    for r in results:
        print(f"{r['Model']:<16} {r['Params']:<8} "
              f"{r['Acc T2 (%)']:>6.2f}%     {r['Top2 T2 (%)']:>6.2f}%     "
              f"{r['Prec T2 (%)']:>6.2f}%    {r['Recall T2 (%)']:>6.2f}%    "
              f"{r['F1 T2 (%)']:>6.2f}%    {r.get('Conf T2 (%)', 0.0):>6.2f}%")
    print(SEPARATOR)

    # Tabel Akurasi Kumulatif Peringkat Top-1 hingga Top-6
    print(f"\n{SEPARATOR}")
    print(f"AKURASI KUMULATIF PERINGKAT TOP-1 S.D. TOP-6 (TASK 2) — DATA {tag}".center(105))
    print(SEPARATOR)
    print(f"{'Model':<22} {'Top-1':<10} {'Top-2':<10} {'Top-3':<10} {'Top-4':<10} {'Top-5':<10} {'Top-6':<10}")
    print("-" * 105)
    for r in results:
        print(f"{r['Model']:<22} "
              f"{r['Acc T2 (%)']:>6.2f}%   {r['Top2 T2 (%)']:>6.2f}%   "
              f"{r.get('Top3 T2 (%)', 0.0):>6.2f}%   {r.get('Top4 T2 (%)', 0.0):>6.2f}%   "
              f"{r.get('Top5 T2 (%)', 0.0):>6.2f}%   {r.get('Top6 T2 (%)', 100.0):>6.2f}%")
    print(SEPARATOR)

    # Tabel Rincian Detail One-vs-Rest + Top-1..Top-6 Per Kelas Penyakit Gigi
    print(f"\n{SEPARATOR}")
    print(f"RINCIAN DETAIL TP / TN / FP / FN & TOP-1 S.D. TOP-6 PER PENYAKIT (TASK 2) — DATA {tag}".center(115))
    print(SEPARATOR)
    for r in results:
        print(f"\n>> Model: {r['Model']} ({r['Params']})")
        print(f"   {'Kelas Penyakit':<16} | {'TP':<3} | {'TN':<3} | {'FP':<3} | {'FN':<3} "
              f"| {'Prec':<6} | {'Rec':<6} | {'Top1':<6} | {'Top2':<6} | {'Top3':<6} | {'Top4':<6} | {'Top5':<6} | {'Top6'}")
        print("   " + "-" * 108)
        for cls, d in r['_task2_detail'].items():
            p, rec, _ = _safe_prec_rec(d['tp'], d['fp'], d['fn'])
            print(f"   {cls:<16} | {d['tp']:<3} | {d['tn']:<3} | {d['fp']:<3} | {d['fn']:<3} "
                  f"| {p:5.1f}% | {rec:5.1f}% | "
                  f"{d.get('top1', rec):5.1f}% | {d.get('top2', 0.0):5.1f}% | {d.get('top3', 0.0):5.1f}% | "
                  f"{d.get('top4', 0.0):5.1f}% | {d.get('top5', 0.0):5.1f}% | {d.get('top6', 100.0):5.1f}%")
    print(SEPARATOR + "\n")


# Evaluasi Ensemble Probability Blending dari 2 model MTL terbaik lintas famili
def evaluate_ensemble_two_best(m1_name, m2_name, loader, device, optimizer_type=None, dataset_label='test'):
    base_opt = str(optimizer_type).lower() if optimizer_type else "sam"
    opt_name = f"{base_opt}_clahe" if getattr(config, 'use_clahe', False) else base_opt
    opt_p1 = config.models_dir / opt_name / f"{m1_name}_best_model.pth"
    opt_p2 = config.models_dir / opt_name / f"{m2_name}_best_model.pth"
    p1 = opt_p1 if opt_p1.exists() else (config.models_dir / f"{m1_name}_{opt_name}_best_model.pth" if (config.models_dir / f"{m1_name}_{opt_name}_best_model.pth").exists() else config.models_dir / f"{m1_name}_best_model.pth")
    p2 = opt_p2 if opt_p2.exists() else (config.models_dir / f"{m2_name}_{opt_name}_best_model.pth" if (config.models_dir / f"{m2_name}_{opt_name}_best_model.pth").exists() else config.models_dir / f"{m2_name}_best_model.pth")

    if not p1.exists() or not p2.exists():
        return None

    model1 = get_mtl_model(m1_name, pretrained=False).to(device)
    model1.load_state_dict(torch.load(p1, map_location=device, weights_only=False), strict=False)
    model1.eval()

    model2 = get_mtl_model(m2_name, pretrained=False).to(device)
    model2.load_state_dict(torch.load(p2, map_location=device, weights_only=False), strict=False)
    model2.eval()

    n_params = (sum(p.numel() for p in model1.parameters()) + sum(p.numel() for p in model2.parameters())) / 1e6

    bin_preds, bin_targets, bin_probs = [], [], []
    multi_preds, multi_targets, multi_probs = [], [], []
    topk_correct = {k: 0 for k in range(1, config.num_classes + 1)}
    topk_per_class = {c: {k: 0 for k in range(1, config.num_classes + 1)} for c in range(config.num_classes)}
    class_totals = {c: 0 for c in range(config.num_classes)}

    bias1 = torch.tensor(config.calibrated_class_biases.get(m1_name, [0.0]*6), dtype=torch.float32, device=device)
    bias2 = torch.tensor(config.calibrated_class_biases.get(m2_name, [0.0]*6), dtype=torch.float32, device=device)

    with torch.no_grad():
        for images, labels_bin, labels_multi, _ in loader:
            images = images.to(device)
            o1_bin, o1_multi = model1(images)
            o2_bin, o2_multi = model2(images)

            prob_bin = 0.5 * torch.sigmoid(o1_bin) + 0.5 * torch.sigmoid(o2_bin)
            pred_b = (prob_bin.squeeze() >= config.binary_threshold).long().cpu().tolist()
            if isinstance(pred_b, int):
                pred_b = [pred_b]

            prob_multi = 0.5 * torch.softmax(o1_multi + bias1, dim=1) + 0.5 * torch.softmax(o2_multi + bias2, dim=1)
            pred_m = torch.argmax(prob_multi, dim=1).cpu().tolist()

            sorted_batch = torch.argsort(prob_multi, dim=1, descending=True).cpu().tolist()
            lm_list = labels_multi.tolist()
            for true_cls, rank_row in zip(lm_list, sorted_batch):
                true_cls = int(true_cls)
                class_totals[true_cls] += 1
                for k in range(1, config.num_classes + 1):
                    if true_cls in rank_row[:k]:
                        topk_correct[k] += 1
                        topk_per_class[true_cls][k] += 1

            bin_preds.extend(pred_b)
            bin_targets.extend(labels_bin.tolist())
            bin_probs.extend(prob_bin.squeeze().cpu().tolist() if prob_bin.numel() > 1 else [float(prob_bin.item())])
            multi_preds.extend(pred_m)
            multi_targets.extend(labels_multi.tolist())
            multi_probs.extend(prob_multi.cpu().numpy())

    bt, bp = np.array(bin_targets), np.array(bin_preds)
    mt, mp = np.array(multi_targets), np.array(multi_preds)
    conf_t1, prob_top1, conf_t2, margin_t2 = _compute_confidence_summary(bin_probs, multi_probs)
    total = len(mt)

    tn_b = int(np.sum((bt == 0) & (bp == 0)))
    fp_b = int(np.sum((bt == 0) & (bp == 1)))
    fn_b = int(np.sum((bt == 1) & (bp == 0)))
    tp_b = int(np.sum((bt == 1) & (bp == 1)))

    cm6 = confusion_matrix(mt, mp, labels=list(range(config.num_classes)))
    class_detail = _build_class_detail(cm6, topk_per_class, class_totals)

    m1_disp = MODEL_DISPLAY_NAMES.get(m1_name, m1_name.upper())
    m2_disp = MODEL_DISPLAY_NAMES.get(m2_name, m2_name.upper())
    opt_label = f" [{optimizer_type.upper()}]" if optimizer_type else ""

    # Simpan visualisasi Confusion Matrix Ensemble
    try:
        save_confusion_matrix = importlib.import_module("02_evaluate").save_confusion_matrix
        cm_bin_ens = np.array([[tn_b, fp_b], [fn_b, tp_b]])
        ens_metrics = {
            'acc_bin': float(accuracy_score(bt, bp) * 100),
            'f1_bin': float(f1_score(bt, bp, average='binary', zero_division=0) * 100),
            'acc_multi': float(accuracy_score(mt, mp) * 100),
            'acc_top2': float(topk_correct[2] / total * 100),
            'f1_multi': float(f1_score(mt, mp, average='weighted', zero_division=0) * 100)
        }
        save_confusion_matrix(cm_bin_ens, cm6, 'ensemble', f"Ensemble ({m1_disp}+{m2_disp})", dataset_label, ens_metrics, optimizer_type=optimizer_type)
    except Exception as e:
        print(f"Peringatan penyimpanan CM ensemble: {e}")

    return {
        'Model': f"ENSEMBLE ({m1_disp} + {m2_disp}){opt_label}",
        '_model_key': f"ensemble_{m1_name}_{m2_name}",
        'Params': f"{n_params:.2f}M",
        'TP T1': tp_b, 'TN T1': tn_b,
        'FP T1': fp_b, 'FN T1': fn_b,
        'Acc T1 (%)':    _pct(accuracy_score, bt, bp),
        'F1 T1 (%)':     _pct(f1_score, bt, bp, average='binary', zero_division=0),
        'Prec T1 (%)':   _pct(precision_score, bt, bp, average='binary', zero_division=0),
        'Recall T1 (%)': _pct(recall_score, bt, bp, average='binary', zero_division=0),
        'Acc T2 (%)':    _pct(accuracy_score, mt, mp),
        'Top2 T2 (%)':   round(float(topk_correct[2] / total * 100), 2),
        'Top3 T2 (%)':   round(float(topk_correct[3] / total * 100), 2),
        'Top4 T2 (%)':   round(float(topk_correct[4] / total * 100), 2),
        'Top5 T2 (%)':   round(float(topk_correct[5] / total * 100), 2),
        'Top6 T2 (%)':   round(float(topk_correct[6] / total * 100), 2),
        'F1 T2 (%)':     _pct(f1_score, mt, mp, average='weighted', zero_division=0),
        'Prec T2 (%)':   _pct(precision_score, mt, mp, average='weighted', zero_division=0),
        'Recall T2 (%)': _pct(recall_score, mt, mp, average='weighted', zero_division=0),
        'Conf T1 (%)':   conf_t1,
        'Prob T2 (%)':   prob_top1,
        'Conf T2 (%)':   conf_t2,
        'Margin T2 (%)': margin_t2,
        '_task2_detail': class_detail,
    }

# Simpan tabel perbandingan model dan rincian per kelas ke file CSV
def save_reports(results, dataset_label, optimizer_type=None):
    try:
        base_opt = str(optimizer_type).lower() if optimizer_type else "sam"
        opt_name = f"{base_opt}_clahe" if getattr(config, 'use_clahe', False) else base_opt
        opt_folder = config.reports_dir / opt_name
        opt_folder.mkdir(parents=True, exist_ok=True)
        target_dirs = [opt_folder]

        # Menyimpan tabel komparasi utama antar-arsitektur model
        df = pd.DataFrame(results).drop(columns=['_task2_detail', '_model_key'], errors='ignore')
        df = df.rename(columns={'Params': 'Params (M)'})
        
        for tdir in target_dirs:
            df.to_csv(tdir / f"perbandingan_model_{dataset_label}.csv", index=False)

        # Menyimpan rincian diagnostik per kelas penyakit (TP, TN, FP, FN + Top-1..Top-6 per penyakit)
        rows = []
        for r in results:
            for cls, d in r['_task2_detail'].items():
                p, rec, f1 = _safe_prec_rec(d['tp'], d['fp'], d['fn'])
                rows.append({
                    'Model': r['Model'], 'Params': r['Params'], 'Kelas': cls,
                    'TP': d['tp'], 'TN': d['tn'], 'FP': d['fp'], 'FN': d['fn'],
                    'Presisi (%)': p, 'Recall (%)': rec, 'F1 (%)': f1,
                    'Top1 (%)': d.get('top1', rec),
                    'Top2 (%)': d.get('top2', 0.0),
                    'Top3 (%)': d.get('top3', 0.0),
                    'Top4 (%)': d.get('top4', 0.0),
                    'Top5 (%)': d.get('top5', 0.0),
                    'Top6 (%)': d.get('top6', 100.0),
                })
        
        for tdir in target_dirs:
            pd.DataFrame(rows).to_csv(tdir / f"perbandingan_kelas_{dataset_label}.csv", index=False)
    except Exception:
        pass


# Simpan konfigurasi pasangan model ensemble terpilih otomatis ke JSON agar dipakai server.py
def save_ensemble_config(m1_key, m2_key, sel_mode, dataset_label, optimizer_type=None):
    try:
        base_opt = str(optimizer_type).lower() if optimizer_type else "sam"
        opt_name = f"{base_opt}_clahe" if getattr(config, 'use_clahe', False) else base_opt
        opt_folder = config.reports_dir / opt_name
        opt_folder.mkdir(parents=True, exist_ok=True)
        cfg_path = opt_folder / "ensemble_best.json"
        if dataset_label == "test" or not cfg_path.exists():
            payload = {
                "optimizer": opt_name,
                "m1": m1_key,
                "m2": m2_key,
                "selection_mode": sel_mode,
                "criterion": "Recall + Precision + F1 (Task 1 & Task 2)",
                "dataset": dataset_label,
            }
            cfg_path.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    except Exception:
        pass


# Gabungkan hasil uji Tanpa CLAHE vs Dengan CLAHE seluruh optimizer ke CSV dan Markdown
def generate_clahe_comparison():
    optimizers = ["sam", "asam", "lion", "radam", "adamw"]
    rows = []
    for opt in optimizers:
        base_csv = config.reports_dir / opt / "perbandingan_model_test.csv"
        clahe_csv = config.reports_dir / f"{opt}_clahe" / "perbandingan_model_test.csv"
        if not base_csv.exists():
            continue
        df_base = pd.read_csv(base_csv)
        df_clahe = pd.read_csv(clahe_csv) if clahe_csv.exists() else None
        clahe_map = {}
        if df_clahe is not None:
            for _, cr in df_clahe.iterrows():
                key = "ENSEMBLE_BEST2" if str(cr["Model"]).startswith("ENSEMBLE") else str(cr["Model"]).strip()
                clahe_map[key] = cr
        for _, r in df_base.iterrows():
            key = "ENSEMBLE_BEST2" if str(r["Model"]).startswith("ENSEMBLE") else str(r["Model"]).strip()
            c = clahe_map.get(key)
            rows.append({
                "Optimizer": opt.upper(),
                "Model": r["Model"],
                "Params (M)": r.get("Params (M)", ""),
                "NoCLAHE Acc T1 (%)": r["Acc T1 (%)"],
                "NoCLAHE Acc T2 (%)": r["Acc T2 (%)"],
                "NoCLAHE Top2 T2 (%)": r["Top2 T2 (%)"],
                "NoCLAHE F1 T2 (%)": r["F1 T2 (%)"],
                "CLAHE Acc T1 (%)": c["Acc T1 (%)"] if c is not None else None,
                "CLAHE Acc T2 (%)": c["Acc T2 (%)"] if c is not None else None,
                "CLAHE Top2 T2 (%)": c["Top2 T2 (%)"] if c is not None else None,
                "CLAHE F1 T2 (%)": c["F1 T2 (%)"] if c is not None else None,
                "Delta Acc T2 (%)": round(float(c["Acc T2 (%)"]) - float(r["Acc T2 (%)"]), 2) if c is not None else None,
                "Delta F1 T2 (%)": round(float(c["F1 T2 (%)"]) - float(r["F1 T2 (%)"]), 2) if c is not None else None,
            })
    out_df = pd.DataFrame(rows)
    out_csv = config.reports_dir / "perbandingan_clahe_vs_tanpa_clahe.csv"
    out_md = config.reports_dir / "perbandingan_clahe_vs_tanpa_clahe.md"
    out_df.to_csv(out_csv, index=False)
    lines = [
        "# Perbandingan Semua Model & Optimizer: Tanpa CLAHE vs. Dengan CLAHE (Data Uji 122 OPG)",
        "",
        "| Optimizer | Model | Tanpa CLAHE (T1 / T2 / Top2 / F1 T2) | Dengan CLAHE (T1 / T2 / Top2 / F1 T2) | Delta T2 | Delta F1 T2 |",
        "| :--- | :--- | :---: | :---: | :---: | :---: |",
    ]
    for _, r in out_df.iterrows():
        no_str = f"{r['NoCLAHE Acc T1 (%)']}% / {r['NoCLAHE Acc T2 (%)']}% / {r['NoCLAHE Top2 T2 (%)']}% / {r['NoCLAHE F1 T2 (%)']}%"
        if pd.notna(r["CLAHE Acc T2 (%)"]):
            cl_str = f"{r['CLAHE Acc T1 (%)']}% / {r['CLAHE Acc T2 (%)']}% / {r['CLAHE Top2 T2 (%)']}% / {r['CLAHE F1 T2 (%)']}%"
            dt2, df1 = f"{r['Delta Acc T2 (%)']:+.2f}%", f"{r['Delta F1 T2 (%)']:+.2f}%"
        else:
            cl_str, dt2, df1 = "*Belum Dijalankan*", "-", "-"
        lines.append(f"| **{r['Optimizer']}** | {r['Model']} | {no_str} | {cl_str} | {dt2} | {df1} |")
    out_md.write_text("\n".join(lines), encoding="utf-8")
    print(f"[+] Tabel perbandingan CLAHE vs Tanpa CLAHE disimpan ke:\n    - {out_csv}\n    - {out_md}")

# Bandingkan hasil skenario split 70:15:15 vs 40:10:50 (khususnya recall kelas minoritas Fractured Teeth & Caries)
def generate_split_comparison():
    base_reports = config.root_dir / "outputs" / "reports"
    alt_reports = config.root_dir / "outputs_40_10_50" / "reports"
    opt_tags = ["sam", "sam_clahe", "asam", "asam_clahe", "lion", "lion_clahe", "radam", "radam_clahe", "adamw", "adamw_clahe"]

    rows = []
    for opt in opt_tags:
        f_base_cls = base_reports / opt / "perbandingan_kelas_test.csv"
        f_alt_cls = alt_reports / opt / "perbandingan_kelas_test.csv"
        f_base_mod = base_reports / opt / "perbandingan_model_test.csv"
        f_alt_mod = alt_reports / opt / "perbandingan_model_test.csv"
        if not (f_base_cls.exists() and f_alt_cls.exists()):
            continue

        df_b_cls = pd.read_csv(f_base_cls)
        df_a_cls = pd.read_csv(f_alt_cls)
        df_b_mod = pd.read_csv(f_base_mod) if f_base_mod.exists() else None
        df_a_mod = pd.read_csv(f_alt_mod) if f_alt_mod.exists() else None

        norm_key = lambda m: "ENSEMBLE" if str(m).startswith("ENSEMBLE") else str(m).strip()
        mod_b_map = {norm_key(r["Model"]): r for _, r in df_b_mod.iterrows()} if df_b_mod is not None else {}
        mod_a_map = {norm_key(r["Model"]): r for _, r in df_a_mod.iterrows()} if df_a_mod is not None else {}

        for cls_name in ("Fractured Teeth", "Caries"):
            sub_b = df_b_cls[df_b_cls["Kelas"] == cls_name]
            sub_a = df_a_cls[df_a_cls["Kelas"] == cls_name]
            a_map = {norm_key(r["Model"]): r for _, r in sub_a.iterrows()}
            for _, rb in sub_b.iterrows():
                k = norm_key(rb["Model"])
                ra = a_map.get(k)
                if ra is None:
                    continue
                mb, ma = mod_b_map.get(k), mod_a_map.get(k)
                rows.append({
                    "Optimizer": opt.upper(),
                    "Model": rb["Model"],
                    "Kelas": cls_name,
                    "70_15_15 TP": int(rb["TP"]),
                    "70_15_15 FN": int(rb["FN"]),
                    "70_15_15 Recall (%)": float(rb["Recall (%)"]),
                    "40_10_50 TP": int(ra["TP"]),
                    "40_10_50 FN": int(ra["FN"]),
                    "40_10_50 Recall (%)": float(ra["Recall (%)"]),
                    "Delta Recall (%)": round(float(ra["Recall (%)"]) - float(rb["Recall (%)"]), 2),
                    "70_15_15 Acc T2 (%)": float(mb["Acc T2 (%)"]) if mb is not None else None,
                    "40_10_50 Acc T2 (%)": float(ma["Acc T2 (%)"]) if ma is not None else None,
                })

    if not rows:
        print("[!] Belum ditemukan hasil perbandingan kelas untuk skenario 40:10:50 di outputs_40_10_50/reports/.")
        return

    out_df = pd.DataFrame(rows)
    base_reports.mkdir(parents=True, exist_ok=True)
    out_csv = base_reports / "perbandingan_split_70_15_15_vs_40_10_50.csv"
    out_df.to_csv(out_csv, index=False)
    print(f"[+] Tabel perbandingan Split 70:15:15 vs 40:10:50 disimpan ke: {out_csv}")
    print(out_df.to_string(index=False))


# Baca argumen CLI dan jalankan komparasi model MTL serta ensemble
def main():
    parser = argparse.ArgumentParser(description="Tabel perbandingan semua model MTL")
    parser.add_argument('--dataset', type=str, default='test',
                        choices=['val', 'test', 'both'])
    parser.add_argument('--optimizer', type=str, default=None,
                        choices=['adamw', 'radam', 'lion', 'sam', 'sam_adamw', 'asam'],
                        help="Filter model spesifik optimizer")
    parser.add_argument('--clahe', action='store_true', help='Gunakan CLAHE')
    parser.add_argument('--split-mode', type=str, default='70_15_15',
                        choices=['70_15_15', '40_10_50'],
                        help="Skenario split dataset: 70_15_15 (default tetap) atau 40_10_50 (skenario baru)")
    parser.add_argument('--compare-clahe', action='store_true', help='Gabungkan tabel CLAHE vs Tanpa CLAHE semua optimizer')
    parser.add_argument('--compare-splits', action='store_true', help='Bandingkan performa 70:15:15 vs 40:10:50')
    args = parser.parse_args()

    if args.compare_splits:
        generate_split_comparison()
        return

    config.set_split_mode(args.split_mode)
    if args.compare_clahe:
        generate_clahe_comparison()
        return

    if args.clahe:
        config.use_clahe = True

    device = torch.device('cuda' if torch.cuda.is_available() else 'cpu')
    _, val_loader, test_loader = get_dataloaders()

    splits = ['val', 'test'] if args.dataset == 'both' else [args.dataset]

    for dset in splits:
        loader = test_loader if dset == 'test' else val_loader
        results = []

        for name in MODELS:
            res = evaluate_single(name, loader, device, optimizer_type=args.optimizer)
            if res:
                results.append(res)
            else:
                disp = MODEL_DISPLAY_NAMES.get(name, name.upper())
                print(f"  {disp:16s}: checkpoint belum ada, skip.")

        # Evaluasi Model ke-6: Auto-Ensemble 2 Model Terbaik (1 ConvNeXt + 1 ResNet/VGG)
        if len(results) >= 2:
            top1_key, top2_key, sel_mode = select_best_ensemble_pair(results)
            if top1_key and top2_key:
                d1 = MODEL_DISPLAY_NAMES.get(top1_key, top1_key.upper())
                d2 = MODEL_DISPLAY_NAMES.get(top2_key, top2_key.upper())
                print(f"[Auto-Ensemble | {dset.upper()}] Memilih 1 ConvNeXt ({d1}) + 1 ResNet/VGG ({d2}) [{sel_mode}]")
                ens_res = evaluate_ensemble_two_best(
                    top1_key, top2_key, loader, device, optimizer_type=args.optimizer, dataset_label=dset
                )
                if ens_res:
                    results.append(ens_res)
                    save_ensemble_config(top1_key, top2_key, sel_mode, dset, optimizer_type=args.optimizer)

        if results:
            print_comparison_tables(results, dset)
            save_reports(results, dset, optimizer_type=args.optimizer)
        else:
            print(f"\nBelum ada model yang selesai dilatih untuk data {dset}.\n")


if __name__ == "__main__":
    main()
