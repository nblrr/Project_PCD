"""Modul Visualisasi & Plotting Eksperimen (Skala Cetak 1:1 IEEE 300 DPI)
Penanggung Jawab: Anggota 4 (A4 - Evaluation & Visualization Engineer)

Fungsi:
1. Plot perbandingan MAE antar-metode (fig1_method_comparison_bar.png, 1 kolom 3,45").
2. Plot sensitivitas kepadatan sel C (fig2_density_analysis.png, 1 kolom 3,45").
3. Plot degradasi blur optik F (fig3_blur_degradation.png, 1 kolom 3,45").
4. Visualisasi kolase tahapan pemrosesan (fig4_segmentation_examples.png, 2 kolom 7,10").
5. Visualisasi perbandingan 4 metode (fig5_method_comparison_visual.png, 2 kolom 7,10").
6. Diagram alir pipeline (fig0_pipeline_flowchart.png, 2 kolom 7,10").
"""

from pathlib import Path
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch
import numpy as np
import pandas as pd
from skimage.morphology import dilation, disk

METHOD_COLORS = {
    "Baseline (Otsu)": "#636363",
    "M1 (Local Maxima)": "#1f77b4",
    "M2 (h-Maxima)": "#2ca02c",
    "M3 (Erosion)": "#d95f02",
}
METHOD_MARKERS = {
    "Baseline (Otsu)": "o",
    "M1 (Local Maxima)": "s",
    "M2 (h-Maxima)": "^",
    "M3 (Erosion)": "D",
}
METHOD_LINESTYLES = {
    "Baseline (Otsu)": "-",
    "M1 (Local Maxima)": "-",
    "M2 (h-Maxima)": "--",
    "M3 (Erosion)": "-.",
}
METHOD_SHORT_LABELS = {
    "Baseline (Otsu)": "Baseline\n(Otsu)",
    "M1 (Local Maxima)": "M1\n(Local Max)",
    "M2 (h-Maxima)": "M2\n(h-Maxima)",
    "M3 (Erosion)": "M3\n(Erosion)",
}
METHOD_ORDER = [
    "Baseline (Otsu)",
    "M1 (Local Maxima)",
    "M2 (h-Maxima)",
    "M3 (Erosion)",
]


def _apply_ieee_style():
    plt.rcParams.update({
        "font.family": "serif",
        "font.serif": ["Times New Roman", "DejaVu Serif"],
        "mathtext.fontset": "stix",
        "axes.edgecolor": "#000000",
        "axes.linewidth": 0.7,
        "xtick.color": "#000000",
        "ytick.color": "#000000",
        "text.color": "#000000",
        "axes.labelcolor": "#000000",
    })


def _get_method_color(method_name: str, idx: int = 0) -> str:
    fallback = ["#1f77b4", "#2ca02c", "#d95f02", "#7570b3", "#636363"]
    return METHOD_COLORS.get(method_name, fallback[idx % len(fallback)])


def plot_method_comparison_bar(
    summary_df: pd.DataFrame,
    output_path: Path | str = "results/figures/fig1_method_comparison_bar.png",
):
    """Menghasilkan bar chart MAE 1:1 skala cetak IEEE 1 kolom (3,45 x 2,35 inci)."""
    _apply_ieee_style()
    Path(output_path).parent.mkdir(parents=True, exist_ok=True)
    fig, ax = plt.subplots(figsize=(3.45, 2.35), dpi=300)

    methods = list(summary_df["method"])
    labels = [METHOD_SHORT_LABELS.get(m, m) for m in methods]
    colors = [_get_method_color(m, i) for i, m in enumerate(methods)]
    values = summary_df["mae"].to_numpy(dtype=float)

    bars = ax.bar(
        range(len(methods)),
        values,
        width=0.62,
        color=colors,
        edgecolor="#000000",
        linewidth=0.6,
        zorder=3,
    )
    ax.set_xticks(range(len(methods)))
    ax.set_xticklabels(labels, fontsize=7.8)
    ax.set_xlabel("Metode Segmentasi", fontsize=8.5, labelpad=3)
    ax.set_ylabel("MAE (sel)", fontsize=8.5, labelpad=3)
    ax.set_ylim(0, float(np.max(values)) * 1.18 if len(values) else 40.0)
    ax.tick_params(axis="y", labelsize=8.0)
    ax.grid(axis="y", linestyle="--", linewidth=0.5, alpha=0.55, zorder=0)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)

    for bar in bars:
        height = bar.get_height()
        lbl = f"{height:.3f}".replace(".", ",")
        ax.annotate(
            lbl,
            xy=(bar.get_x() + bar.get_width() / 2.0, height),
            xytext=(0, 2.5),
            textcoords="offset points",
            ha="center",
            va="bottom",
            fontsize=7.8,
            fontweight="bold",
        )

    fig.tight_layout(pad=0.35)
    fig.savefig(output_path, dpi=300)
    plt.close(fig)


def plot_density_analysis_line(
    df_results: pd.DataFrame,
    output_path: Path | str = "results/figures/fig2_density_analysis.png",
):
    """Line plot pengaruh kepadatan sel (C) terhadap MAE (1 kolom 3,45 x 2,40 inci)."""
    _apply_ieee_style()
    Path(output_path).parent.mkdir(parents=True, exist_ok=True)
    fig, ax = plt.subplots(figsize=(3.45, 2.40), dpi=300)

    available = list(df_results["method"].unique())
    ordered = [m for m in METHOD_ORDER if m in available] + [m for m in available if m not in METHOD_ORDER]
    x_ticks = sorted(df_results["cell_count"].unique().tolist())

    for idx, method in enumerate(ordered):
        grp = df_results[df_results["method"] == method]
        agg = grp.groupby("cell_count")["abs_error"].mean()
        ax.plot(
            agg.index,
            agg.values,
            marker=METHOD_MARKERS.get(method, "o"),
            markersize=4.2,
            linestyle=METHOD_LINESTYLES.get(method, "-"),
            linewidth=1.4,
            color=_get_method_color(method, idx),
            label=method,
        )

    ax.set_xticks(x_ticks)
    ax.set_xticklabels([str(v) for v in x_ticks], fontsize=7.8)
    ax.set_xlabel("Jumlah Sel Aktual ($C$)", fontsize=8.5, labelpad=3)
    ax.set_ylabel("MAE (sel)", fontsize=8.5, labelpad=3)
    ax.tick_params(axis="y", labelsize=8.0)
    ax.legend(fontsize=7.2, frameon=True, framealpha=0.95, edgecolor="#cccccc", loc="upper left")
    ax.grid(True, linestyle="--", linewidth=0.5, alpha=0.55)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)

    fig.tight_layout(pad=0.35)
    fig.savefig(output_path, dpi=300)
    plt.close(fig)


def plot_blur_degradation_line(
    df_results: pd.DataFrame,
    output_path: Path | str = "results/figures/fig3_blur_degradation.png",
):
    """Line plot degradasi performa akibat tingkat blur optik (F) (1 kolom 3,45 x 2,40 inci)."""
    _apply_ieee_style()
    Path(output_path).parent.mkdir(parents=True, exist_ok=True)
    fig, ax = plt.subplots(figsize=(3.45, 2.40), dpi=300)

    available = list(df_results["method"].unique())
    ordered = [m for m in METHOD_ORDER if m in available] + [m for m in available if m not in METHOD_ORDER]
    x_ticks = sorted(df_results["blur"].unique().tolist())

    for idx, method in enumerate(ordered):
        grp = df_results[df_results["method"] == method]
        agg = grp.groupby("blur")["abs_error"].mean()
        ax.plot(
            agg.index,
            agg.values,
            marker=METHOD_MARKERS.get(method, "s"),
            markersize=4.2,
            linestyle=METHOD_LINESTYLES.get(method, "-"),
            linewidth=1.4,
            color=_get_method_color(method, idx),
            label=method,
        )

    ax.set_xticks(x_ticks)
    ax.set_xticklabels([str(v) for v in x_ticks], fontsize=7.8)
    ax.set_xlabel("Tingkat Defokus Optik ($F$)", fontsize=8.5, labelpad=3)
    ax.set_ylabel("MAE (sel)", fontsize=8.5, labelpad=3)
    ax.set_ylim(8, 42)
    ax.tick_params(axis="y", labelsize=8.0)
    ax.legend(
        fontsize=7.0,
        frameon=True,
        framealpha=0.95,
        edgecolor="#cccccc",
        loc="upper center",
        ncol=2,
        columnspacing=0.9,
        handlelength=1.8,
    )
    ax.grid(True, linestyle="--", linewidth=0.5, alpha=0.55)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)

    fig.tight_layout(pad=0.35)
    fig.savefig(output_path, dpi=300)
    plt.close(fig)


def plot_pipeline_stages(
    raw_img: np.ndarray,
    distance_map: np.ndarray,
    markers: np.ndarray,
    ws_labels: np.ndarray,
    output_path: Path | str = "results/figures/fig4_segmentation_examples.png",
):
    """Kolase 4 panel tahapan pemrosesan skala 1:1 2 kolom penuh (7,10 x 1,85 inci)."""
    _apply_ieee_style()
    Path(output_path).parent.mkdir(parents=True, exist_ok=True)
    fig, axes = plt.subplots(1, 4, figsize=(7.10, 1.85), dpi=300)

    num_markers = int(np.sum(np.unique(markers) != 0))
    num_cells = int(np.sum(np.unique(ws_labels) != 0))

    axes[0].imshow(raw_img, cmap="gray")
    axes[0].set_title("(a) Citra Input w2", fontsize=8.2, pad=3)
    axes[0].axis("off")

    axes[1].imshow(distance_map, cmap="jet")
    axes[1].set_title("(b) Peta Jarak (EDT)", fontsize=8.2, pad=3)
    axes[1].axis("off")

    dilated_markers = dilation(markers > 0, disk(4))
    axes[2].imshow(raw_img, cmap="gray")
    overlay = np.zeros((*raw_img.shape, 4), dtype=np.float32)
    overlay[dilated_markers] = [1.0, 0.15, 0.15, 0.95]
    axes[2].imshow(overlay)
    axes[2].set_title(f"(c) Marker Benih (N={num_markers})", fontsize=8.2, pad=3)
    axes[2].axis("off")

    axes[3].imshow(ws_labels, cmap="nipy_spectral")
    axes[3].set_title(f"(d) Label Watershed (N={num_cells})", fontsize=8.2, pad=3)
    axes[3].axis("off")

    fig.subplots_adjust(left=0.005, right=0.995, top=0.86, bottom=0.02, wspace=0.04)
    fig.savefig(output_path, dpi=300)
    plt.close(fig)


def plot_method_comparison_visual(
    raw_img: np.ndarray,
    labels_dict: dict[str, np.ndarray],
    gt_count: int,
    output_path: Path | str = "results/figures/fig5_method_comparison_visual.png",
):
    """Kolase 5 panel perbandingan label antar-metode skala 1:1 2 kolom (7,10 x 1,68 inci)."""
    _apply_ieee_style()
    Path(output_path).parent.mkdir(parents=True, exist_ok=True)
    fig, axes = plt.subplots(1, 5, figsize=(7.10, 1.68), dpi=300)

    short_titles = {
        "Baseline (Otsu)": "Baseline (Otsu)",
        "M1 (Local Maxima)": "M1 (Local Max)",
        "M2 (h-Maxima)": "M2 (h-Maxima)",
        "M3 (Erosion)": "M3 (Erosion)",
    }

    axes[0].imshow(raw_img, cmap="gray")
    axes[0].set_title(f"Input w2\n(GT={gt_count})", fontsize=7.8, pad=3)
    axes[0].axis("off")

    for ax, (name, lbl) in zip(axes[1:], labels_dict.items()):
        pred_n = int(np.sum(np.unique(lbl) != 0))
        ax.imshow(lbl, cmap="nipy_spectral")
        title_name = short_titles.get(name, name)
        ax.set_title(f"{title_name}\n(Pred={pred_n})", fontsize=7.8, pad=3)
        ax.axis("off")

    fig.subplots_adjust(left=0.005, right=0.995, top=0.79, bottom=0.02, wspace=0.04)
    fig.savefig(output_path, dpi=300)
    plt.close(fig)


def plot_pipeline_flowchart(
    output_path: Path | str = "paper/fig0_pipeline_flowchart.png",
):
    """Diagram alir pipeline 1:1 skala cetak IEEE 2 kolom penuh (7,10 x 3,25 inci, 300 DPI)."""
    _apply_ieee_style()
    Path(output_path).parent.mkdir(parents=True, exist_ok=True)

    fig, ax = plt.subplots(figsize=(7.10, 3.25), dpi=300)
    ax.set_xlim(0, 100)
    ax.set_ylim(0, 100)
    ax.axis("off")

    def draw_box(x, y, w, h, text, bold=False, fs=7.8):
        box = FancyBboxPatch(
            (x, y),
            w,
            h,
            boxstyle="round,pad=0.35,rounding_size=1.1",
            linewidth=0.9,
            edgecolor="#000000",
            facecolor="#ffffff",
        )
        ax.add_patch(box)
        ax.text(
            x + w / 2.0,
            y + h / 2.0,
            text,
            ha="center",
            va="center",
            fontsize=fs,
            fontweight="bold" if bold else "normal",
            linespacing=1.22,
        )

    def arrow(x1, y1, x2, y2):
        ax.annotate(
            "",
            xy=(x2, y2),
            xytext=(x1, y1),
            arrowprops=dict(arrowstyle="-|>", color="#000000", lw=0.9, mutation_scale=9),
        )

    # Top row: Input -> Preprocessing -> Foreground Otsu
    draw_box(
        2, 79, 27, 17,
        "Citra Input BBBC005 w2\n(520 × 696 px, uint8 → float64 [0, 1])",
        bold=True,
        fs=7.6,
    )
    draw_box(
        34, 79, 29, 17,
        "1. Pra-pemrosesan Citra\nGaussian 2D (σ = 1,0 px, radius 4 px)\nPeregangan kontras nonaktif",
        fs=7.6,
    )
    draw_box(
        68, 79, 30, 17,
        "2. Segmentasi Latar Depan\nOtsu (I > t*) → Opening disk (r = 2)\nHole Filling → Filter Area (≥ 15 px)",
        fs=7.6,
    )
    arrow(29.5, 87.5, 33.4, 87.5)
    arrow(63.5, 87.5, 67.4, 87.5)

    # Branch down from Foreground (center x=83, y=79)
    ax.plot([83, 83], [78.5, 72.5], color="#000000", lw=0.9)
    ax.plot([15.5, 83], [72.5, 72.5], color="#000000", lw=0.9)
    arrow(15.5, 72.5, 15.5, 66.5)
    arrow(65.5, 72.5, 65.5, 66.5)

    # Left branch: Baseline
    draw_box(
        2, 49, 27, 17,
        "Jalur Baseline (B)\nConnected Components\n(4-konektivitas, tanpa watershed)",
        fs=7.6,
    )
    arrow(15.5, 48.5, 15.5, 41.0)
    draw_box(
        2, 23, 27, 17.5,
        "Prediksi Jumlah Sel Baseline\n& Evaluasi Mask Latar Depan F1",
        bold=True,
        fs=7.6,
    )

    # Right branch: EDT -> M1 / M2 / M3 -> Watershed -> Evaluation
    draw_box(
        33.5, 52, 64.5, 14,
        "3. Euclidean Distance Transform (EDT)\nD(p) = min ||p − q||₂ ke latar belakang pada mask bersih",
        fs=7.7,
    )
    # Split EDT to M1, M2, M3 with clean spacing
    ax.plot([65.5, 65.5], [51.5, 47.0], color="#000000", lw=0.9)
    ax.plot([43.25, 87.5], [47.0, 47.0], color="#000000", lw=0.9)
    arrow(43.25, 47.0, 43.25, 42.0)
    arrow(65.25, 47.0, 65.25, 42.0)
    arrow(87.5, 47.0, 87.5, 42.0)

    draw_box(
        33.5, 25.5, 19.5, 16.0,
        "M1: Local Maxima\nr_min = {5, 8, 12}\nD > 2,0; tepi inklusif",
        fs=7.3,
    )
    draw_box(
        55.5, 25.5, 19.5, 16.0,
        "M2: h-Maxima\nh = {1,0; 3,0; 5,0}\nLabel 8-konektivitas",
        fs=7.3,
    )
    draw_box(
        77.5, 25.5, 20.5, 16.0,
        "M3: Dist. + Erosi\nD ≥ 10,0; K silang 3×3\nn_iter = {3, 6, 10}",
        fs=7.3,
    )

    # Merge M1, M2, M3 -> Watershed + Eval
    ax.plot([43.25, 43.25], [25.0, 21.0], color="#000000", lw=0.9)
    ax.plot([65.25, 65.25], [25.0, 21.0], color="#000000", lw=0.9)
    ax.plot([87.5, 87.5], [25.0, 21.0], color="#000000", lw=0.9)
    ax.plot([43.25, 87.5], [21.0, 21.0], color="#000000", lw=0.9)
    arrow(65.5, 21.0, 65.5, 17.5)

    draw_box(
        33.5, 2.0, 64.5, 15.0,
        "4. Jaminan ≥ 1 Marker/Komponen, Marker-Controlled Watershed (−D dalam mask, ≥ 15 px)\n& Evaluasi Kuantitatif (MAE, MAPE, RMSE, r, OSR/USR, Wilcoxon n = 36, IoU/Dice F1)",
        bold=True,
        fs=7.3,
    )

    fig.subplots_adjust(left=0.01, right=0.99, top=0.99, bottom=0.01)
    fig.savefig(output_path, dpi=300)
    plt.close(fig)
