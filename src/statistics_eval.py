"""Modul Evaluasi Statistik Berpasangan, Validasi Tata Letak, & Ablasi Fallback
Strict Classical PCD (NumPy, SciPy, Scikit-Image, Pandas — tanpa Deep Learning).

Fungsi:
1. Uji Wilcoxon signed-rank eksak dua sisi + koreksi Holm + interval kepercayaan
   bootstrap berstratifikasi 95% atas n=36 tata letak unik (C, s).
2. Sapuan parameter diperluas (39 konfigurasi) & validasi silang Leave-One-Layout-Out
   (LOLO) serta pemisahan tetap s01-s03 (latih) vs s04-s06 (uji).
3. Ablasi mekanisme penjaminan marker per komponen pada 144 citra dan subset 36 F1.
"""

from itertools import combinations
from pathlib import Path
from typing import Dict, List, Tuple
import numpy as np
import pandas as pd
import scipy.ndimage as ndi
from scipy.stats import wilcoxon
from skimage.feature import peak_local_max
from skimage.morphology import h_maxima

from src.baseline import morphological_cleanup, otsu_thresholding
from src.dataset import load_image, parse_filename_metadata
from src.markers import (
    compute_distance_transform,
    marker_strategy_m1_local_maxima,
    marker_strategy_m2_h_maxima,
    marker_strategy_m3_morphological_erosion,
)
from src.metrics import calculate_counting_metrics
from src.preprocessing import preprocess_pipeline
from src.watershed import apply_marker_controlled_watershed


def holm_bonferroni(p_values: List[float]) -> List[float]:
    """Menghitung p-value terkoreksi metode Holm-Bonferroni (step-down)."""
    m = len(p_values)
    order = np.argsort(p_values)
    adjusted = np.zeros(m, dtype=np.float64)
    running_max = 0.0
    for rank, idx in enumerate(order):
        val = min(1.0, p_values[idx] * (m - rank))
        running_max = max(running_max, val)
        adjusted[idx] = running_max
    return adjusted.tolist()


def evaluate_paired_statistics(
    df_detailed: pd.DataFrame,
    n_boot: int = 50000,
    seed: int = 20261203,
) -> pd.DataFrame:
    """Uji Wilcoxon berpasangan + Holm + bootstrap 95% CI pada unit tata letak (C, s).

    Setiap tata letak (C, s) dirata-ratakan atas seluruh tingkat defokus F
    sehingga unit analisis berpasangan adalah tata letak unik (n=36 pada BBBC005).
    """
    layout_mae = (
        df_detailed.groupby(["cell_count", "sample_id", "method"], as_index=False)["abs_error"]
        .mean()
        .pivot(index=["cell_count", "sample_id"], columns="method", values="abs_error")
        .sort_index()
    )
    methods = list(layout_mae.columns)
    preferred = ["Baseline (Otsu)", "M1 (Local Maxima)", "M2 (h-Maxima)", "M3 (Erosion)"]
    ordered = [m for m in preferred if m in methods] + [m for m in methods if m not in preferred]

    c_levels = layout_mae.index.get_level_values("cell_count").to_numpy()
    unique_c = sorted(np.unique(c_levels).tolist())
    strata_indices = [np.where(c_levels == c)[0] for c in unique_c]

    rng = np.random.default_rng(seed)
    boot_indices = np.hstack([
        rng.choice(idxs, size=(n_boot, len(idxs)), replace=True)
        for idxs in strata_indices
    ])

    rows = []
    raw_p = []
    for m_left, m_right in combinations(ordered, 2):
        diff = (layout_mae[m_left] - layout_mae[m_right]).to_numpy(dtype=np.float64)
        nonzero = diff[diff != 0.0]
        if len(nonzero) == 0:
            stat_val, p_val = 0.0, 1.0
        else:
            res = wilcoxon(nonzero, zero_method="wilcox", alternative="two-sided", method="exact")
            stat_val, p_val = float(res.statistic), float(res.pvalue)

        boot_means = diff[boot_indices].mean(axis=1)
        ci_low, ci_high = np.percentile(boot_means, [2.5, 97.5])
        raw_p.append(p_val)
        rows.append({
            "contrast": f"{m_left} - {m_right}",
            "n_layouts": len(diff),
            "n_nonzero": int(len(nonzero)),
            "delta_mae": round(float(diff.mean()), 4),
            "ci95_low": round(float(ci_low), 4),
            "ci95_high": round(float(ci_high), 4),
            "wilcoxon_stat": round(stat_val, 2),
            "p_wilcoxon": p_val,
        })

    adj_p = holm_bonferroni(raw_p)
    for row, p_adj in zip(rows, adj_p):
        row["p_holm"] = p_adj

    return pd.DataFrame(rows)


def run_extended_sweep_and_validation(
    image_files: List[Path],
    sigma: float = 1.0,
    min_area: int = 15,
) -> Tuple[pd.DataFrame, pd.DataFrame]:
    """Menjalankan sapuan parameter diperluas (H1) dan validasi tata letak LOLO/split (H2)."""
    configs: List[Tuple[str, str, tuple]] = [
        ("Baseline (Otsu)", "base", ()),
    ]
    for r in (2, 3, 4, 5, 6, 8, 12):
        configs.append(("M1 (Local Maxima)", "m1", (r,)))
    for h in (0.25, 0.5, 1.0, 2.0, 3.0, 5.0):
        configs.append(("M2 (h-Maxima)", "m2", (h,)))
    for d_thr in (3.0, 4.0, 6.0, 8.0, 10.0):
        for n_it in (0, 1, 3, 6, 10):
            configs.append(("M3 (Erosion)", "m3", (d_thr, n_it)))

    preds: Dict[Tuple[str, str, tuple], List[int]] = {cfg: [] for cfg in configs}
    meta_rows = []

    for img_path in image_files:
        meta = parse_filename_metadata(img_path.name)
        meta_rows.append(meta)
        img = load_image(img_path, as_float=True)
        prep_img = preprocess_pipeline(img, sigma=sigma, apply_stretching=False)
        bin_mask, _ = otsu_thresholding(prep_img)
        cleaned_mask = morphological_cleanup(bin_mask, opening_radius=2, closing_radius=0, min_area=min_area)
        dist_map = compute_distance_transform(cleaned_mask)

        _, count_base = ndi.label(cleaned_mask)
        preds[configs[0]].append(int(count_base))

        for cfg in configs[1:]:
            _, kind, params = cfg
            if kind == "m1":
                mk, _ = marker_strategy_m1_local_maxima(dist_map, min_distance=int(params[0]), mask=cleaned_mask)
            elif kind == "m2":
                mk, _ = marker_strategy_m2_h_maxima(dist_map, h=float(params[0]), mask=cleaned_mask)
            else:
                mk, _ = marker_strategy_m3_morphological_erosion(
                    cleaned_mask, distance_map=dist_map, distance_threshold=float(params[0]), n_iter=int(params[1])
                )
            _, cnt = apply_marker_controlled_watershed(dist_map, mk, cleaned_mask, min_area=min_area)
            preds[cfg].append(cnt)

    gt = np.array([m["cell_count"] for m in meta_rows], dtype=np.int32)
    layouts = [(m["cell_count"], m["sample_id"]) for m in meta_rows]
    sample_ids = np.array([m["sample_id"] for m in meta_rows], dtype=np.int32)

    sweep_rows = []
    for cfg in configs:
        method_name, kind, params = cfg
        m = calculate_counting_metrics(gt, preds[cfg])
        if kind == "base":
            p_label = "default"
        elif kind == "m1":
            p_label = f"r_min={params[0]}"
        elif kind == "m2":
            p_label = f"h={params[0]}"
        else:
            p_label = f"D>={params[0]:.0f},n_iter={params[1]}"
        sweep_rows.append({
            "method": method_name,
            "parameter": p_label,
            "mae": round(m["mae"], 3),
            "mape": round(m["mape"], 2),
            "rmse": round(m["rmse"], 3),
            "pearson_r": round(m["pearson_r"], 4),
            "osr": round(m["osr"], 4),
            "usr": round(m["usr"], 4),
        })
    sweep_df = pd.DataFrame(sweep_rows)

    orig_grid = {
        "Baseline (Otsu)": [c for c in configs if c[1] == "base"],
        "M1 (Local Maxima)": [c for c in configs if c[1] == "m1" and c[2][0] in (5, 8, 12)],
        "M2 (h-Maxima)": [c for c in configs if c[1] == "m2" and c[2][0] in (1.0, 3.0, 5.0)],
        "M3 (Erosion)": [c for c in configs if c[1] == "m3" and c[2][0] == 10.0 and c[2][1] in (3, 6, 10)],
    }
    ext_grid = {
        "Baseline (Otsu)": [c for c in configs if c[1] == "base"],
        "M1 (Local Maxima)": [c for c in configs if c[1] == "m1" and c[2][0] in (2, 3, 4, 5, 6, 8)],
        "M2 (h-Maxima)": [c for c in configs if c[1] == "m2"],
        "M3 (Erosion)": [c for c in configs if c[1] == "m3"],
    }

    unique_layouts = sorted(set((m["cell_count"], m["sample_id"]) for m in meta_rows))
    val_rows = []
    for grid_name, grid_map in (("Asli (10 konfigurasi)", orig_grid), ("Diperluas (38 konfigurasi)", ext_grid)):
        for method_name, cand_cfgs in grid_map.items():
            # LOLO CV
            lolo_errors = []
            for lay in unique_layouts:
                val_mask = np.array([l == lay for l in layouts])
                tr_mask = ~val_mask
                best_cfg = min(
                    cand_cfgs,
                    key=lambda c: float(np.mean(np.abs(np.array(preds[c])[tr_mask] - gt[tr_mask]))),
                )
                lolo_errors.extend(np.abs(np.array(preds[best_cfg])[val_mask] - gt[val_mask]).tolist())
            # Fixed split s01-s03 train -> s04-s06 test
            tr_split = sample_ids <= 3
            te_split = sample_ids >= 4
            best_split_cfg = min(
                cand_cfgs,
                key=lambda c: float(np.mean(np.abs(np.array(preds[c])[tr_split] - gt[tr_split]))),
            )
            tr_mae = float(np.mean(np.abs(np.array(preds[best_split_cfg])[tr_split] - gt[tr_split])))
            te_mae = float(np.mean(np.abs(np.array(preds[best_split_cfg])[te_split] - gt[te_split])))
            app_best = min(
                cand_cfgs,
                key=lambda c: float(np.mean(np.abs(np.array(preds[c]) - gt))),
            )
            app_mae = float(np.mean(np.abs(np.array(preds[app_best]) - gt)))
            val_rows.append({
                "grid": grid_name,
                "method": method_name,
                "apparent_mae": round(app_mae, 4),
                "lolo_mae": round(float(np.mean(lolo_errors)), 4),
                "split_train_s01_s03_mae": round(tr_mae, 4),
                "split_test_s04_s06_mae": round(te_mae, 4),
                "selected_on_full": str(app_best[2]),
            })

    return sweep_df, pd.DataFrame(val_rows)


def evaluate_fallback_ablation(
    image_files: List[Path],
    sigma: float = 1.0,
    min_area: int = 15,
) -> pd.DataFrame:
    """Mengukur kontribusi mekanisme penjaminan marker per komponen pada setelan baku."""
    stats = {
        m: {"components_total": 0, "strategy_markers": 0, "fallback_markers": 0, "uncovered_fg_px_without_fallback": 0}
        for m in ("M1 (Local Maxima)", "M2 (h-Maxima)", "M3 (Erosion)")
    }
    stats_f1 = {
        m: {"components_total": 0, "strategy_markers": 0, "fallback_markers": 0, "uncovered_fg_px_without_fallback": 0}
        for m in ("M1 (Local Maxima)", "M2 (h-Maxima)", "M3 (Erosion)")
    }

    for img_path in image_files:
        meta = parse_filename_metadata(img_path.name)
        is_f1 = meta["blur"] == 1
        img = load_image(img_path, as_float=True)
        prep_img = preprocess_pipeline(img, sigma=sigma, apply_stretching=False)
        bin_mask, _ = otsu_thresholding(prep_img)
        cleaned_mask = morphological_cleanup(bin_mask, opening_radius=2, closing_radius=0, min_area=min_area)
        fg = cleaned_mask > 0
        dist_map = compute_distance_transform(cleaned_mask)
        cc, num_cc = ndi.label(fg)

        # Raw markers BEFORE fallback
        coords = peak_local_max(
            dist_map, min_distance=8, threshold_abs=2.0, exclude_border=False, labels=fg.astype(np.int32)
        )
        raw_m1 = np.zeros(dist_map.shape, dtype=np.int32)
        for i, (r, c) in enumerate(coords, start=1):
            raw_m1[r, c] = i

        raw_m2, _ = ndi.label(h_maxima(dist_map, h=3.0), structure=np.ones((3, 3), dtype=int))
        core = fg & (dist_map >= 10.0)
        eroded = ndi.binary_erosion(core, iterations=6)
        raw_m3, _ = ndi.label(eroded, structure=np.ones((3, 3), dtype=int))

        for name, raw_mk in (("M1 (Local Maxima)", raw_m1), ("M2 (h-Maxima)", raw_m2), ("M3 (Erosion)", raw_m3)):
            n_strat = int(np.sum(np.unique(raw_mk) != 0))
            n_fb = 0
            uncovered_px = 0
            for cid in range(1, num_cc + 1):
                cmask = cc == cid
                if not np.any(raw_mk[cmask] > 0):
                    n_fb += 1
                    uncovered_px += int(cmask.sum())

            for target in (stats[name], stats_f1[name]) if is_f1 else (stats[name],):
                target["components_total"] += int(num_cc)
                target["strategy_markers"] += n_strat
                target["fallback_markers"] += n_fb
                target["uncovered_fg_px_without_fallback"] += uncovered_px

    rows = []
    for subset_label, bucket in (("Semua 144 citra", stats), ("Subset F=1 (36 citra)", stats_f1)):
        for name, d in bucket.items():
            total_mk = d["strategy_markers"] + d["fallback_markers"]
            rows.append({
                "subset": subset_label,
                "method": name,
                "components_total": d["components_total"],
                "strategy_markers": d["strategy_markers"],
                "fallback_markers": d["fallback_markers"],
                "pct_components_fallback": round(100.0 * d["fallback_markers"] / max(1, d["components_total"]), 3),
                "pct_markers_fallback": round(100.0 * d["fallback_markers"] / max(1, total_mk), 3),
                "uncovered_fg_px_without_fallback": d["uncovered_fg_px_without_fallback"],
            })
    return pd.DataFrame(rows)
