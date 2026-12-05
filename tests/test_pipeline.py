"""Unit & regression tests for classical PCD cell counting pipeline."""

from pathlib import Path
import tempfile
import unittest
import numpy as np
import pandas as pd
from PIL import Image
from skimage.morphology import h_maxima, local_maxima, reconstruction

from src.baseline import morphological_cleanup, baseline_otsu_counting, otsu_thresholding
from src.dataset import parse_filename_metadata
from src.markers import (
    compute_distance_transform,
    marker_strategy_m1_local_maxima,
    marker_strategy_m2_h_maxima,
    marker_strategy_m3_morphological_erosion,
)
from src.watershed import apply_marker_controlled_watershed
from src.metrics import calculate_counting_metrics, calculate_spatial_metrics
from src.preprocessing import contrast_stretching
from src.run_experiments import run_single_image_pipeline
from src.statistics_eval import evaluate_paired_statistics
from src.visualizer import plot_method_comparison_bar, plot_pipeline_flowchart


def make_disk_mask(shape, centers_radii):
    """Create a binary mask with filled disks at (row, col, radius)."""
    yy, xx = np.ogrid[: shape[0], : shape[1]]
    mask = np.zeros(shape, dtype=np.uint8)
    for r0, c0, rad in centers_radii:
        mask[((yy - r0) ** 2 + (xx - c0) ** 2) <= rad ** 2] = 1
    return mask


class TestPipelineBugs(unittest.TestCase):
    def test_m1_preserves_small_isolated_cell_beside_large_clump(self):
        mask = make_disk_mask((200, 250), [(80, 80, 55), (160, 210, 8)])
        dist = compute_distance_transform(mask)
        markers, _ = marker_strategy_m1_local_maxima(dist, min_distance=8)
        labels, count = apply_marker_controlled_watershed(dist, markers, mask)

        self.assertGreater(labels[160, 210], 0)
        self.assertGreaterEqual(count, 2)

    def test_m1_detects_border_touching_cell(self):
        mask = make_disk_mask((100, 100), [(3, 3, 10), (60, 60, 15)])
        dist = compute_distance_transform(mask)
        markers, _ = marker_strategy_m1_local_maxima(dist, min_distance=8)
        labels, count = apply_marker_controlled_watershed(dist, markers, mask)

        self.assertGreater(labels[3, 3], 0)
        self.assertGreaterEqual(count, 2)

    def test_m2_preserves_small_component_when_h_exceeds_peak(self):
        mask = make_disk_mask((80, 80), [(20, 20, 2), (55, 55, 15)])
        dist = compute_distance_transform(mask)
        markers, num_markers = marker_strategy_m2_h_maxima(dist, h=3.0, mask=mask)
        labels, count = apply_marker_controlled_watershed(dist, markers, mask)

        self.assertGreater(labels[20, 20], 0)
        self.assertGreaterEqual(num_markers, 2)
        self.assertGreaterEqual(count, 2)

    def test_m2_matches_exact_thresholded_reconstruction_formula(self):
        # Verify skimage h_maxima matches B_h(p) = 1[D(p) - R_D^delta(D - h - eps_D)(p) >= h]
        # and differs from RegMax(D - R_D^delta(D - h)) on shallow peak at index 5.
        d = np.array([0.0, 5.0, 4.0, 5.0, 0.0, 1.0, 0.0], dtype=np.float64)
        h = 2.0
        eps = 2.0 * np.finfo(np.float64).resolution * np.abs(d)
        rec = reconstruction(d - h - eps, d, method="dilation")
        formula_bh = (d - rec) >= h
        actual = h_maxima(d, h=h).astype(bool)
        erroneous_regmax_hdome = local_maxima(d - reconstruction(d - h, d, method="dilation")).astype(bool)

        self.assertTrue(np.array_equal(actual, formula_bh))
        self.assertFalse(actual[5])
        self.assertTrue(erroneous_regmax_hdome[5])

    def test_m3_separates_overlapping_cells_with_distance_and_erosion(self):
        mask = make_disk_mask((120, 140), [(60, 50, 20), (60, 78, 20)])
        dist = compute_distance_transform(mask)
        markers, num_markers = marker_strategy_m3_morphological_erosion(
            mask, distance_map=dist
        )
        self.assertEqual(num_markers, 2)

    def test_morphological_cleanup_honors_closing_radius_when_nonzero(self):
        mask = np.zeros((40, 40), dtype=np.uint8)
        mask[10:30, 8:18] = 1
        mask[10:30, 20:30] = 1

        no_close = morphological_cleanup(mask, opening_radius=1, closing_radius=0, min_area=10)
        with_close = morphological_cleanup(mask, opening_radius=1, closing_radius=2, min_area=10)

        self.assertEqual(no_close[20, 18], 0)
        self.assertEqual(with_close[20, 18], 1)

    def test_watershed_filters_tiny_post_fragments(self):
        mask = make_disk_mask((80, 80), [(40, 40, 18)])
        dist = compute_distance_transform(mask)
        markers = np.zeros_like(mask, dtype=np.int32)
        markers[40, 40] = 1
        markers[40, 57] = 2
        labels, count = apply_marker_controlled_watershed(
            dist, markers, mask, min_area=15
        )
        self.assertEqual(count, 1)

    def test_metrics_empty_input_schema_consistency(self):
        empty = calculate_counting_metrics([], [])
        full = calculate_counting_metrics([10, 20], [10, 22])
        self.assertEqual(set(empty.keys()), set(full.keys()))

    def test_empty_and_constant_inputs_do_not_crash(self):
        zero_img = np.zeros((40, 40), dtype=np.float64)
        const_img = np.full((20, 20), 0.5, dtype=np.float64)
        empty_img = np.zeros((0, 0), dtype=np.float64)
        stretched = contrast_stretching(np.full((20, 20), 128, dtype=np.uint8))
        self.assertEqual(stretched.dtype, np.float64)

        count_c, _, _ = baseline_otsu_counting(const_img)
        count_e, _, _ = baseline_otsu_counting(empty_img)
        self.assertEqual((count_c, count_e), (0, 0))

        count_b, _, cleaned = baseline_otsu_counting(zero_img)
        self.assertEqual(count_b, 0)
        dist = compute_distance_transform(cleaned)
        _, n1 = marker_strategy_m1_local_maxima(dist, mask=cleaned)
        _, n2 = marker_strategy_m2_h_maxima(dist, mask=cleaned)
        _, n3 = marker_strategy_m3_morphological_erosion(cleaned, distance_map=dist)
        _, ws_n = apply_marker_controlled_watershed(dist, np.zeros_like(cleaned, dtype=np.int32), cleaned)
        self.assertEqual((n1, n2, n3, ws_n), (0, 0, 0, 0))

    def test_m2_does_not_split_diagonal_eight_connected_plateau(self):
        dist = np.zeros((10, 10), dtype=np.float64)
        dist[2:7, 2:7] = 2.0
        dist[4, 4] = 5.0
        dist[5, 5] = 5.0
        mask = (dist > 0).astype(np.uint8)
        markers, num_markers = marker_strategy_m2_h_maxima(dist, h=1.0, mask=mask)
        self.assertEqual(num_markers, 1)
        self.assertEqual(markers[4, 4], markers[5, 5])

    def test_metrics_handles_zero_gt_and_constant_pred_safely(self):
        m = calculate_counting_metrics([0, 10], [2, 10])
        self.assertLess(m["mape"], 100.0)
        self.assertTrue(np.isfinite(m["mape"]))
        const_m = calculate_counting_metrics([5, 5, 5], [5, 5, 5])
        self.assertEqual(const_m["pearson_r"], 0.0)
        sp = calculate_spatial_metrics(np.zeros((10, 10)), np.zeros((10, 10)))
        self.assertEqual(sp, {"iou": 1.0, "dice": 1.0})

    def test_parse_filename_metadata_valid_and_invalid(self):
        meta = parse_filename_metadata("SIMCEPImages_A07_C27_F1_s01_w2.TIF")
        self.assertEqual(meta, {"cell_count": 27, "blur": 1, "sample_id": 1, "channel": 2})
        with self.assertRaises(ValueError):
            parse_filename_metadata("not_a_bbbc005_file.png")

    def test_real_border_image_m1_preserves_foreground_and_is_deterministic(self):
        img_path = "data/images/SIMCEPImages_A02_C5_F1_s01_w2.TIF"
        res1 = run_single_image_pipeline(img_path, gt_count=5)
        res2 = run_single_image_pipeline(img_path, gt_count=5)
        self.assertEqual(res1["pred_m1"], 5)
        self.assertEqual(res1["pred_m1"], res2["pred_m1"])
        self.assertTrue(np.array_equal(res1["labels_m1"] > 0, res1["cleaned_mask"] > 0))

    def test_gt_count_does_not_leak_into_segmentation_labels(self):
        img_path = "data/images/SIMCEPImages_A07_C27_F1_s01_w2.TIF"
        res_a = run_single_image_pipeline(img_path, gt_count=27)
        res_b = run_single_image_pipeline(img_path, gt_count=999)
        for key in ("labels_base", "labels_m1", "labels_m2", "labels_m3"):
            self.assertTrue(np.array_equal(res_a[key], res_b[key]))

    def test_paired_statistics_exact_wilcoxon_and_bootstrap(self):
        rows = []
        for c in (27, 53):
            for s in range(1, 7):
                for f in (1, 7):
                    rows.append({"cell_count": c, "sample_id": s, "blur": f, "method": "Baseline (Otsu)", "abs_error": 20.0 + s})
                    rows.append({"cell_count": c, "sample_id": s, "blur": f, "method": "M1 (Local Maxima)", "abs_error": 5.0 + 0.5 * s})
        stats = evaluate_paired_statistics(pd.DataFrame(rows), n_boot=2000, seed=42)
        self.assertEqual(len(stats), 1)
        row = stats.iloc[0]
        self.assertGreater(row["delta_mae"], 0.0)
        self.assertLessEqual(row["ci95_low"], row["delta_mae"])
        self.assertLessEqual(row["delta_mae"], row["ci95_high"])
        self.assertLess(row["p_holm"], 0.01)

    def test_visualizer_outputs_ieee_print_scale_dimensions(self):
        with tempfile.TemporaryDirectory() as tmp:
            bar_path = Path(tmp) / "bar.png"
            flow_path = Path(tmp) / "flow.png"
            df = pd.DataFrame([
                {"method": "Baseline (Otsu)", "mae": 34.035},
                {"method": "M1 (Local Maxima)", "mae": 15.771},
            ])
            plot_method_comparison_bar(df, bar_path)
            plot_pipeline_flowchart(flow_path)
            with Image.open(bar_path) as im1:
                self.assertEqual(im1.size, (1035, 705))
            with Image.open(flow_path) as im2:
                self.assertEqual(im2.size, (2130, 975))


if __name__ == "__main__":
    unittest.main()
