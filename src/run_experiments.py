"""Orkestrator Eksperimen & Pipeline Runner
Penanggung Jawab: Anggota 1 (A1 - Project Lead & Data Engineer)

Fungsi:
Menjalankan pipeline evaluasi secara batch deterministik pada subset BBBC005,
mengumpulkan metrik kuantitatif (MAE, MAPE, RMSE, Pearson r, OSR, USR, IoU, Dice,
runtime), menjalankan parameter sensitivity sweep & pembanding CellProfiler,
mengekspor tabel CSV, mencatat log lingkungan/runtime, dan menghasilkan seluruh
grafik publikasi ilmiah pada skala cetak 1:1 IEEE.
"""

import argparse
import json
from pathlib import Path
import platform
import sys
import time
from typing import Dict, List, Optional
import cv2
import matplotlib
import numpy as np
import pandas as pd
import scipy
import scipy.ndimage as ndi
import skimage

from src.dataset import (
    load_metadata_csv,
    filter_stratified_subset,
    parse_filename_metadata,
    load_image,
    load_mask,
)
from src.preprocessing import preprocess_pipeline
from src.baseline import otsu_thresholding, morphological_cleanup
from src.markers import (
    compute_distance_transform,
    marker_strategy_m1_local_maxima,
    marker_strategy_m2_h_maxima,
    marker_strategy_m3_morphological_erosion,
)
from src.watershed import apply_marker_controlled_watershed
from src.metrics import calculate_counting_metrics, calculate_spatial_metrics
from src.statistics_eval import (
    evaluate_fallback_ablation,
    evaluate_paired_statistics,
    run_extended_sweep_and_validation,
)
from src.visualizer import (
    plot_method_comparison_bar,
    plot_density_analysis_line,
    plot_blur_degradation_line,
    plot_pipeline_stages,
    plot_method_comparison_visual,
    plot_pipeline_flowchart,
)


def run_single_image_pipeline(
    image_path: Path | str,
    gt_count: int,
    sigma: float = 1.0,
    m1_r_min: int = 8,
    m2_h: float = 3.0,
    m3_dist_thresh: float = 10.0,
    m3_n_iter: int = 6,
    min_area: int = 15,
) -> dict:
    """Menjalankan Baseline dan ketiga strategi marker pada satu citra."""
    img = load_image(image_path, as_float=True)

    t0 = time.perf_counter()
    prep_img = preprocess_pipeline(img, sigma=sigma, apply_stretching=False)
    bin_mask, _ = otsu_thresholding(prep_img)
    cleaned_mask = morphological_cleanup(bin_mask, opening_radius=2, closing_radius=0, min_area=min_area)
    t_prep = time.perf_counter() - t0

    # 1. Baseline: Otsu + Connected Components
    tb0 = time.perf_counter()
    labels_base, count_base = ndi.label(cleaned_mask)
    t_base = t_prep + (time.perf_counter() - tb0)

    # EDT (Euclidean Distance Transform) bersama untuk M1, M2, M3
    te0 = time.perf_counter()
    dist_map = compute_distance_transform(cleaned_mask)
    t_edt = time.perf_counter() - te0

    # 2. Strategi M1: Local Maxima Peak Finding
    tm1 = time.perf_counter()
    markers_m1, _ = marker_strategy_m1_local_maxima(
        dist_map, min_distance=m1_r_min, mask=cleaned_mask
    )
    labels_m1, count_m1 = apply_marker_controlled_watershed(
        dist_map, markers_m1, cleaned_mask, min_area=min_area
    )
    t_m1 = t_prep + t_edt + (time.perf_counter() - tm1)

    # 3. Strategi M2: h-Maxima Transform
    tm2 = time.perf_counter()
    markers_m2, _ = marker_strategy_m2_h_maxima(
        dist_map, h=m2_h, mask=cleaned_mask
    )
    labels_m2, count_m2 = apply_marker_controlled_watershed(
        dist_map, markers_m2, cleaned_mask, min_area=min_area
    )
    t_m2 = t_prep + t_edt + (time.perf_counter() - tm2)

    # 4. Strategi M3: Distance Thresholding + Morphological Erosion
    tm3 = time.perf_counter()
    markers_m3, _ = marker_strategy_m3_morphological_erosion(
        cleaned_mask,
        distance_map=dist_map,
        distance_threshold=m3_dist_thresh,
        n_iter=m3_n_iter,
    )
    labels_m3, count_m3 = apply_marker_controlled_watershed(
        dist_map, markers_m3, cleaned_mask, min_area=min_area
    )
    t_m3 = t_prep + t_edt + (time.perf_counter() - tm3)

    return {
        "gt_count": gt_count,
        "pred_baseline": int(count_base),
        "pred_m1": count_m1,
        "pred_m2": count_m2,
        "pred_m3": count_m3,
        "runtime_ms": {
            "Baseline (Otsu)": t_base * 1000.0,
            "M1 (Local Maxima)": t_m1 * 1000.0,
            "M2 (h-Maxima)": t_m2 * 1000.0,
            "M3 (Erosion)": t_m3 * 1000.0,
        },
        "cleaned_mask": cleaned_mask,
        "labels_base": labels_base,
        "labels_m1": labels_m1,
        "labels_m2": labels_m2,
        "labels_m3": labels_m3,
        "raw_img": img,
        "dist_map": dist_map,
        "markers_m1": markers_m1,
        "markers_m2": markers_m2,
    }


def run_parameter_sweep(
    image_files: List[Path],
    sigma: float = 1.0,
    min_area: int = 15,
) -> pd.DataFrame:
    """Menjalankan parameter sensitivity sweep sesuai matriks desain (10 konfigurasi)."""
    configs = [
        ("Baseline (Otsu)", "base", None),
        ("M1 (Local Maxima)", "m1", 5),
        ("M1 (Local Maxima)", "m1", 8),
        ("M1 (Local Maxima)", "m1", 12),
        ("M2 (h-Maxima)", "m2", 1.0),
        ("M2 (h-Maxima)", "m2", 3.0),
        ("M2 (h-Maxima)", "m2", 5.0),
        ("M3 (Erosion)", "m3", 3),
        ("M3 (Erosion)", "m3", 6),
        ("M3 (Erosion)", "m3", 10),
    ]
    preds: Dict[tuple, List[int]] = {cfg: [] for cfg in configs}
    gt_list: List[int] = []

    for img_path in image_files:
        meta = parse_filename_metadata(img_path.name)
        gt_list.append(meta["cell_count"])

        img = load_image(img_path, as_float=True)
        prep_img = preprocess_pipeline(img, sigma=sigma, apply_stretching=False)
        bin_mask, _ = otsu_thresholding(prep_img)
        cleaned_mask = morphological_cleanup(bin_mask, opening_radius=2, closing_radius=0, min_area=min_area)
        dist_map = compute_distance_transform(cleaned_mask)

        _, count_base = ndi.label(cleaned_mask)
        preds[configs[0]].append(int(count_base))

        for cfg in configs[1:]:
            _, kind, param = cfg
            if kind == "m1":
                mk, _ = marker_strategy_m1_local_maxima(dist_map, min_distance=int(param), mask=cleaned_mask)
            elif kind == "m2":
                mk, _ = marker_strategy_m2_h_maxima(dist_map, h=float(param), mask=cleaned_mask)
            else:
                mk, _ = marker_strategy_m3_morphological_erosion(
                    cleaned_mask, distance_map=dist_map, distance_threshold=10.0, n_iter=int(param)
                )
            _, cnt = apply_marker_controlled_watershed(dist_map, mk, cleaned_mask, min_area=min_area)
            preds[cfg].append(cnt)

    rows = []
    for cfg in configs:
        method_name, kind, param = cfg
        m = calculate_counting_metrics(gt_list, preds[cfg])
        param_label = "default" if param is None else f"{'r_min' if kind=='m1' else ('h' if kind=='m2' else 'n_iter')}={param}"
        rows.append({
            "method": method_name,
            "parameter": param_label,
            "mae": round(m["mae"], 3),
            "mape": round(m["mape"], 2),
            "rmse": round(m["rmse"], 3),
            "pearson_r": round(m["pearson_r"], 4),
            "osr": round(m["osr"], 4),
            "usr": round(m["usr"], 4),
        })
    return pd.DataFrame(rows)


def run_experiments(
    data_dir: Path | str = "data",
    output_dir: Path | str = "results",
    metadata_csv: Path | str = "research/dataset/BBBC005_results_bray.csv",
    run_sweep: bool = True,
    run_extended: bool = False,
    flowchart_path: Optional[Path | str] = None,
) -> Dict[str, pd.DataFrame]:
    """Menjalankan seluruh eksperimen batch dan menyimpan CSV + grafik ke output_dir."""
    print("=" * 65)
    print("== [A1] Menjalankan Pipeline Batch Eksperimen Cell Counting BBBC005 ==")
    print("=" * 65)

    data_path = Path(data_dir)
    images_dir = data_path / "images"
    masks_dir = data_path / "masks"
    out_path = Path(output_dir)
    figures_dir = out_path / "figures"
    out_path.mkdir(parents=True, exist_ok=True)
    figures_dir.mkdir(parents=True, exist_ok=True)

    image_files = sorted(list(images_dir.glob("*.TIF")))
    total_images = len(image_files)
    if total_images == 0:
        raise FileNotFoundError(
            f"Tidak ada citra di folder {images_dir}. Jalankan src.download_subset dulu."
        )

    # Validasi kelengkapan manifest subset terhadap BBBC005_results_bray.csv jika tersedia
    bray_subset: Optional[pd.DataFrame] = None
    meta_path = Path(metadata_csv)
    if meta_path.exists():
        bray_df = load_metadata_csv(meta_path)
        bray_subset = filter_stratified_subset(bray_df, channel="w2")
        expected_names = set(bray_subset["Image_FileName_Nuclei"].tolist())
        actual_names = {p.name for p in image_files}
        missing = sorted(expected_names - actual_names)
        extra = sorted(actual_names - expected_names)
        if missing or extra:
            print(f"[PERINGATAN MANIFEST] Missing: {len(missing)}, Extra: {len(extra)}")
        else:
            print(f"Manifest terverifikasi: 100% cocok dengan {len(expected_names)} citra target.")

    print(f"Total citra terdeteksi: {total_images} citra.")

    records = []
    spatial_records = []
    failed_files = []
    representative_sample = None

    start_time = time.time()

    for idx, img_path in enumerate(image_files, start=1):
        try:
            meta = parse_filename_metadata(img_path.name)
            cell_count = meta["cell_count"]
            blur = meta["blur"]
            sample_id = meta["sample_id"]

            res = run_single_image_pipeline(img_path, gt_count=cell_count)
        except Exception as exc:
            failed_files.append((img_path.name, str(exc)))
            print(f"[ERROR] Gagal memproses {img_path.name}: {exc}")
            continue

        if blur == 1 and cell_count in [27, 53] and sample_id == 1 and representative_sample is None:
            representative_sample = res

        methods = {
            "Baseline (Otsu)": res["pred_baseline"],
            "M1 (Local Maxima)": res["pred_m1"],
            "M2 (h-Maxima)": res["pred_m2"],
            "M3 (Erosion)": res["pred_m3"],
        }

        for method_name, pred_val in methods.items():
            err = pred_val - cell_count
            abs_err = abs(err)
            records.append({
                "filename": img_path.name,
                "cell_count": cell_count,
                "blur": blur,
                "sample_id": sample_id,
                "method": method_name,
                "gt_count": cell_count,
                "pred_count": pred_val,
                "error": err,
                "abs_error": abs_err,
                "runtime_ms": round(res["runtime_ms"][method_name], 3),
            })

        mask_path = masks_dir / img_path.name
        if mask_path.exists():
            gt_mask = load_mask(mask_path)
            sp_base = calculate_spatial_metrics(res["cleaned_mask"], gt_mask)
            sp_m1 = calculate_spatial_metrics(res["labels_m1"] > 0, gt_mask)
            sp_m2 = calculate_spatial_metrics(res["labels_m2"] > 0, gt_mask)
            sp_m3 = calculate_spatial_metrics(res["labels_m3"] > 0, gt_mask)

            spatial_records.append({
                "filename": img_path.name,
                "cell_count": cell_count,
                "sample_id": sample_id,
                "iou_baseline": sp_base["iou"],
                "dice_baseline": sp_base["dice"],
                "iou_m1": sp_m1["iou"],
                "dice_m1": sp_m1["dice"],
                "iou_m2": sp_m2["iou"],
                "dice_m2": sp_m2["dice"],
                "iou_m3": sp_m3["iou"],
                "dice_m3": sp_m3["dice"],
            })

        if idx % 24 == 0 or idx == total_images:
            elapsed = time.time() - start_time
            print(f"[{idx:3d}/{total_images:3d}] citra diproses ({elapsed:.1f}s)...")

    if failed_files:
        raise RuntimeError(f"Terdapat {len(failed_files)} citra gagal diproses: {failed_files[:5]}")

    df_long = pd.DataFrame(records)
    df_spatial = pd.DataFrame(spatial_records)

    summary_rows = []
    for method_name, grp in df_long.groupby("method", sort=False):
        metrics = calculate_counting_metrics(grp["gt_count"].values, grp["pred_count"].values)
        summary_rows.append({
            "method": method_name,
            "mae": round(metrics["mae"], 3),
            "mape": round(metrics["mape"], 2),
            "rmse": round(metrics["rmse"], 3),
            "pearson_r": round(metrics["pearson_r"], 4),
            "osr": round(metrics["osr"], 4),
            "usr": round(metrics["usr"], 4),
            "mean_runtime_ms": round(float(grp["runtime_ms"].mean()), 2),
        })

    summary_df = pd.DataFrame(summary_rows)
    df_long.to_csv(out_path / "metrics_detailed.csv", index=False)
    summary_df.to_csv(out_path / "metrics_summary.csv", index=False)
    if not df_spatial.empty:
        df_spatial.to_csv(out_path / "metrics_spatial_f1.csv", index=False)

    print("\n" + "=" * 65)
    print("HASIL EVALUASI GLOBAL (Eksperimen 1: Komparasi Metode)")
    print("=" * 65)
    print(summary_df.to_string(index=False))

    benchmark_df = summary_df.copy()
    if bray_subset is not None and not bray_subset.empty:
        processed_names = set(df_long["filename"].unique())
        matched_bray = bray_subset[bray_subset["Image_FileName_Nuclei"].isin(processed_names)]
        if len(matched_bray) == len(processed_names):
            cp_metrics = calculate_counting_metrics(
                matched_bray["Image_Metadata_ActualCellCount"].values,
                matched_bray["Image_Count_DetectedNuclei"].values,
            )
            cp_row = pd.DataFrame([{
                "method": "CellProfiler (Bray Ref)",
                "mae": round(cp_metrics["mae"], 3),
                "mape": round(cp_metrics["mape"], 2),
                "rmse": round(cp_metrics["rmse"], 3),
                "pearson_r": round(cp_metrics["pearson_r"], 4),
                "osr": round(cp_metrics["osr"], 4),
                "usr": round(cp_metrics["usr"], 4),
                "mean_runtime_ms": np.nan,
            }])
            benchmark_df = pd.concat([summary_df, cp_row], ignore_index=True)
            benchmark_df.to_csv(out_path / "benchmark_comparison.csv", index=False)

    spatial_summary = pd.DataFrame()
    if not df_spatial.empty:
        print(f"\nMask F1 terverifikasi: {len(df_spatial)} citra dievaluasi secara spasial.")
        print("\n" + "=" * 65)
        print("HASIL EVALUASI SPASIAL F1 (Eksperimen 4: Foreground IoU & Dice)")
        print("=" * 65)
        spatial_summary = pd.DataFrame([
            {"method": "Baseline (Otsu)", "mean_iou": round(df_spatial["iou_baseline"].mean(), 4), "mean_dice": round(df_spatial["dice_baseline"].mean(), 4)},
            {"method": "M1 (Local Maxima)", "mean_iou": round(df_spatial["iou_m1"].mean(), 4), "mean_dice": round(df_spatial["dice_m1"].mean(), 4)},
            {"method": "M2 (h-Maxima)", "mean_iou": round(df_spatial["iou_m2"].mean(), 4), "mean_dice": round(df_spatial["dice_m2"].mean(), 4)},
            {"method": "M3 (Erosion)", "mean_iou": round(df_spatial["iou_m3"].mean(), 4), "mean_dice": round(df_spatial["dice_m3"].mean(), 4)},
        ])
        print(spatial_summary.to_string(index=False))
        spatial_summary.to_csv(out_path / "spatial_summary.csv", index=False)

    sweep_df = pd.DataFrame()
    if run_sweep:
        print("\nMenjalankan Parameter Sensitivity Sweep (10 konfigurasi)...")
        sweep_df = run_parameter_sweep(image_files)
        sweep_df.to_csv(out_path / "parameter_sweep.csv", index=False)
        print(sweep_df.to_string(index=False))

    # Visualisasi Grafik (skala cetak 1:1 IEEE)
    print("\nMenghasilkan visualisasi grafik dan kolase tahapan (skala cetak 1:1 IEEE)...")
    plot_method_comparison_bar(summary_df, figures_dir / "fig1_method_comparison_bar.png")
    plot_density_analysis_line(df_long, figures_dir / "fig2_density_analysis.png")
    plot_blur_degradation_line(df_long, figures_dir / "fig3_blur_degradation.png")

    if representative_sample is not None:
        plot_pipeline_stages(
            raw_img=representative_sample["raw_img"],
            distance_map=representative_sample["dist_map"],
            markers=representative_sample["markers_m1"],
            ws_labels=representative_sample["labels_m1"],
            output_path=figures_dir / "fig4_segmentation_examples.png",
        )
        plot_method_comparison_visual(
            raw_img=representative_sample["raw_img"],
            labels_dict={
                "Baseline (Otsu)": representative_sample["labels_base"],
                "M1 (Local Maxima)": representative_sample["labels_m1"],
                "M2 (h-Maxima)": representative_sample["labels_m2"],
                "M3 (Erosion)": representative_sample["labels_m3"],
            },
            gt_count=representative_sample["gt_count"],
            output_path=figures_dir / "fig5_method_comparison_visual.png",
        )

    if flowchart_path is not None:
        plot_pipeline_flowchart(flowchart_path)

    core_elapsed = time.time() - start_time

    stat_df = pd.DataFrame()
    ext_sweep_df = pd.DataFrame()
    val_df = pd.DataFrame()
    fallback_df = pd.DataFrame()
    if run_extended:
        print("\nMenjalankan analisis lanjutan (uji Wilcoxon/bootstrap, sapuan diperluas, LOLO CV, ablasi fallback)...")
        stat_df = evaluate_paired_statistics(df_long)
        stat_df.to_csv(out_path / "statistical_tests.csv", index=False)
        ext_sweep_df, val_df = run_extended_sweep_and_validation(image_files)
        ext_sweep_df.to_csv(out_path / "extended_sweep.csv", index=False)
        val_df.to_csv(out_path / "validation_lolo.csv", index=False)
        fallback_df = evaluate_fallback_ablation(image_files)
        fallback_df.to_csv(out_path / "fallback_ablation.csv", index=False)

    total_time = time.time() - start_time
    env_record = {
        "python_version": platform.python_version(),
        "platform": platform.platform(),
        "processor": platform.processor(),
        "libraries": {
            "numpy": np.__version__,
            "scipy": scipy.__version__,
            "scikit-image": skimage.__version__,
            "opencv-python": cv2.__version__,
            "pandas": pd.__version__,
            "matplotlib": matplotlib.__version__,
        },
        "timer_scope": {
            "per_method_ms": "Dimulai setelah pembacaan TIFF; Baseline mencakup Gaussian+Otsu+morfologi+CC; M1-M3 masing-masing mencakup Gaussian+Otsu+morfologi+EDT+marker+watershed+filter luas (tahap bersama tidak aditif).",
            "core_elapsed_sec": round(core_elapsed, 2),
            "total_elapsed_sec": round(total_time, 2),
            "run_sweep": run_sweep,
            "run_extended": run_extended,
        },
        "mean_runtime_ms": {
            row["method"]: row["mean_runtime_ms"] for row in summary_rows
        },
    }
    (out_path / "runtime_environment.json").write_text(
        json.dumps(env_record, indent=2, ensure_ascii=False), encoding="utf-8"
    )

    print(f"\n[SUKSES] Seluruh eksperimen selesai dieksekusi dalam {total_time:.2f} detik (inti: {core_elapsed:.2f}s)!")
    print(f"Hasil kuantitatif tersimpan di: {out_path / 'metrics_summary.csv'}")
    print(f"Log lingkungan & runtime di: {out_path / 'runtime_environment.json'}")
    print(f"Grafik tersimpan di: {figures_dir}/")

    return {
        "detailed": df_long,
        "summary": summary_df,
        "spatial": df_spatial,
        "spatial_summary": spatial_summary,
        "sweep": sweep_df,
        "benchmark": benchmark_df,
        "statistics": stat_df,
        "extended_sweep": ext_sweep_df,
        "validation": val_df,
        "fallback_ablation": fallback_df,
    }


def main():
    parser = argparse.ArgumentParser(description="Runner Eksperimen Cell Counting BBBC005")
    parser.add_argument("--data-dir", default="data", help="Direktori input images/ dan masks/")
    parser.add_argument("--output-dir", default="results", help="Direktori output CSV dan figures/")
    parser.add_argument("--metadata-csv", default="research/dataset/BBBC005_results_bray.csv", help="Path CSV benchmark Bray")
    parser.add_argument("--no-sweep", action="store_true", help="Lewati parameter sensitivity sweep")
    parser.add_argument("--extended", action="store_true", help="Jalankan uji statistik, sapuan diperluas, LOLO CV, dan ablasi fallback")
    parser.add_argument("--flowchart", default=None, help="Path opsional untuk meregenerasi diagram alir pipeline (mis. paper/fig0_pipeline_flowchart.png)")
    args = parser.parse_args()

    run_experiments(
        data_dir=args.data_dir,
        output_dir=args.output_dir,
        metadata_csv=args.metadata_csv,
        run_sweep=not args.no_sweep,
        run_extended=args.extended,
        flowchart_path=args.flowchart,
    )


if __name__ == "__main__":
    main()
