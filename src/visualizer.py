"""Modul Visualisasi & Plotting Eksperimen
Penanggung Jawab: Anggota 4 (A4 - Evaluation & Visualization Engineer)

Fungsi:
1. Plot perbandingan MAE antar-metode (fig1_method_comparison_bar.png).
2. Plot sensitivitas kepadatan sel C (fig2_density_analysis.png).
3. Plot degradasi blur optik F (fig3_blur_degradation.png).
4. Visualisasi kolase tahapan pemrosesan (input -> EDT -> marker -> watershed).
"""

from pathlib import Path
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from skimage.morphology import dilation, disk

METHOD_COLORS = {
    "Baseline (Otsu)": "#7f7f7f",
    "M1 (Local Maxima)": "#1f77b4",
    "M2 (h-Maxima)": "#2ca02c",
    "M3 (Erosion)": "#ff7f0e",
}
METHOD_ORDER = [
    "Baseline (Otsu)",
    "M1 (Local Maxima)",
    "M2 (h-Maxima)",
    "M3 (Erosion)",
]


def _get_method_color(method_name: str, idx: int = 0) -> str:
    fallback = ["#1f77b4", "#2ca02c", "#ff7f0e", "#d62728", "#9467bd"]
    return METHOD_COLORS.get(method_name, fallback[idx % len(fallback)])


def plot_method_comparison_bar(
    summary_df: pd.DataFrame,
    output_path: Path | str = "results/figures/fig1_method_comparison_bar.png",
):
    """Menghasilkan bar chart MAE untuk metode yang dievaluasi."""
    Path(output_path).parent.mkdir(parents=True, exist_ok=True)
    fig, ax = plt.subplots(figsize=(7.5, 4.5))
    colors = [_get_method_color(m, i) for i, m in enumerate(summary_df["method"])]
    bars = ax.bar(summary_df["method"], summary_df["mae"], color=colors)
    ax.set_xlabel("Metode Segmentasi", fontsize=11)
    ax.set_ylabel("Mean Absolute Error (sel)", fontsize=11)
    ax.tick_params(axis="both", labelsize=10)
    ax.grid(axis="y", linestyle="--", alpha=0.6)

    for bar in bars:
        height = bar.get_height()
        ax.annotate(
            f"{height:.2f}",
            xy=(bar.get_x() + bar.get_width() / 2, height),
            xytext=(0, 3),
            textcoords="offset points",
            ha="center",
            va="bottom",
            fontsize=10,
        )

    plt.tight_layout()
    plt.savefig(output_path, dpi=300)
    plt.close(fig)


def plot_density_analysis_line(
    df_results: pd.DataFrame,
    output_path: Path | str = "results/figures/fig2_density_analysis.png",
):
    """Line plot pengaruh kepadatan sel (C) terhadap MAE per metode."""
    Path(output_path).parent.mkdir(parents=True, exist_ok=True)
    fig, ax = plt.subplots(figsize=(7.5, 4.5))

    available = list(df_results["method"].unique())
    ordered = [m for m in METHOD_ORDER if m in available] + [m for m in available if m not in METHOD_ORDER]
    for idx, method in enumerate(ordered):
        grp = df_results[df_results["method"] == method]
        agg = grp.groupby("cell_count")["abs_error"].mean()
        ax.plot(
            agg.index,
            agg.values,
            marker="o",
            linewidth=2.0,
            color=_get_method_color(method, idx),
            label=method,
        )

    ax.set_xlabel("Ground-Truth Cell Count (C)", fontsize=11)
    ax.set_ylabel("Mean Absolute Error (sel)", fontsize=11)
    ax.tick_params(axis="both", labelsize=10)
    ax.legend(fontsize=9.5, frameon=True)
    ax.grid(True, linestyle="--", alpha=0.6)

    plt.tight_layout()
    plt.savefig(output_path, dpi=300)
    plt.close(fig)


def plot_blur_degradation_line(
    df_results: pd.DataFrame,
    output_path: Path | str = "results/figures/fig3_blur_degradation.png",
):
    """Line plot degradasi performa akibat tingkat blur optik (F)."""
    Path(output_path).parent.mkdir(parents=True, exist_ok=True)
    fig, ax = plt.subplots(figsize=(7.5, 4.5))

    available = list(df_results["method"].unique())
    ordered = [m for m in METHOD_ORDER if m in available] + [m for m in available if m not in METHOD_ORDER]
    for idx, method in enumerate(ordered):
        grp = df_results[df_results["method"] == method]
        agg = grp.groupby("blur")["abs_error"].mean()
        ax.plot(
            agg.index,
            agg.values,
            marker="s",
            linewidth=2.0,
            color=_get_method_color(method, idx),
            label=method,
        )

    ax.set_xlabel("Tingkat Blur Optik (F)", fontsize=11)
    ax.set_ylabel("Mean Absolute Error (sel)", fontsize=11)
    ax.tick_params(axis="both", labelsize=10)
    ax.legend(fontsize=9.5, frameon=True)
    ax.grid(True, linestyle="--", alpha=0.6)

    plt.tight_layout()
    plt.savefig(output_path, dpi=300)
    plt.close(fig)


def plot_pipeline_stages(
    raw_img: np.ndarray,
    distance_map: np.ndarray,
    markers: np.ndarray,
    ws_labels: np.ndarray,
    output_path: Path | str = "results/figures/fig4_segmentation_examples.png",
):
    """Menampilkan 4 subplot tahapan pemrosesan dengan marker terlihat jelas."""
    Path(output_path).parent.mkdir(parents=True, exist_ok=True)
    fig, axes = plt.subplots(1, 4, figsize=(16, 4))

    num_markers = int(np.sum(np.unique(markers) != 0))
    num_cells = int(np.sum(np.unique(ws_labels) != 0))

    axes[0].imshow(raw_img, cmap="gray")
    axes[0].set_title("(a) Input w2 Citra Asli", fontsize=11)
    axes[0].axis("off")

    axes[1].imshow(distance_map, cmap="jet")
    axes[1].set_title("(b) Euclidean Distance (EDT)", fontsize=11)
    axes[1].axis("off")

    # Dilasi marker untuk visibilitas overlay di atas citra asli
    dilated_markers = dilation(markers > 0, disk(3))
    axes[2].imshow(raw_img, cmap="gray")
    overlay = np.zeros((*raw_img.shape, 4), dtype=np.float32)
    overlay[dilated_markers] = [1.0, 0.2, 0.2, 0.9]
    axes[2].imshow(overlay)
    axes[2].set_title(f"(c) Marker Benih (N={num_markers})", fontsize=11)
    axes[2].axis("off")

    axes[3].imshow(ws_labels, cmap="nipy_spectral")
    axes[3].set_title(f"(d) Watershed Labels (N={num_cells})", fontsize=11)
    axes[3].axis("off")

    plt.tight_layout()
    plt.savefig(output_path, dpi=300)
    plt.close(fig)


def plot_method_comparison_visual(
    raw_img: np.ndarray,
    labels_dict: dict[str, np.ndarray],
    gt_count: int,
    output_path: Path | str = "results/figures/fig5_method_comparison_visual.png",
):
    """Kolase perbandingan hasil label antar-metode (Baseline, M1, M2, M3) pada 1 citra."""
    Path(output_path).parent.mkdir(parents=True, exist_ok=True)
    fig, axes = plt.subplots(1, 5, figsize=(18, 3.8))

    axes[0].imshow(raw_img, cmap="gray")
    axes[0].set_title(f"Input Asli (GT={gt_count})", fontsize=10.5)
    axes[0].axis("off")

    for ax, (name, lbl) in zip(axes[1:], labels_dict.items()):
        pred_n = int(np.sum(np.unique(lbl) != 0))
        ax.imshow(lbl, cmap="nipy_spectral")
        ax.set_title(f"{name}\n(Pred={pred_n})", fontsize=10.5)
        ax.axis("off")

    plt.tight_layout()
    plt.savefig(output_path, dpi=300)
    plt.close(fig)
