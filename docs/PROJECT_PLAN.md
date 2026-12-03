# PCD Final Project — Rencana Proyek, Log Audit & Hasil Eksperimen

> **Dokumen Tunggal Manajemen Fase, WBS, Audit Kode, & Ringkasan Hasil Terverifikasi**  
> **Tanggal Pembaruan:** 2026-12-03  
> **Judul Penelitian:** *Analisis Pengaruh Strategi Pembentukan Marker terhadap Akurasi Marker-Controlled Watershed untuk Penghitungan Sel pada Citra Mikroskopis BBBC005*  

---

## 1. Ringkasan Status Proyek

- **Fase Saat Ini:** **06 — Scientific Paper Writing *(Selesai & Diaudit; siap menuju Fase 07 Presentasi Final & Pengemasan)***
- **Metode Disetujui:** Pengolahan Citra Digital Klasik deterministik tanpa Deep Learning (`src/`).
- **Dataset:** Broad Bioimage Benchmark Collection — BBBC005 v1 (`144` citra `w2` + `36` mask foreground $F_1$ di `data/`).
- **Artefak Paper Final:** [paper_ieee_bbbc005.docx](../paper/paper_ieee_bbbc005.docx) *(6 halaman IEEE Conference A4 2-kolom)* dan [fig0_pipeline_flowchart.png](../paper/fig0_pipeline_flowchart.png), dengan panduan format di [PANDUAN_PENULISAN_PAPER_IEEE.md](PANDUAN_PENULISAN_PAPER_IEEE.md).

---

## 2. Tabel Progres Fase

| Fase | Deskripsi | Status | Artefak & Catatan |
|---|---|---|---|
| **01** | **Research Exploration & Ideation** | Selesai | Histori eksplorasi awal |
| **02** | **Topic Selection & Validation** | Selesai | Topik Cell Counting dipilih |
| **03** | **Research Design & Methodology** | Selesai & Disinkronkan | [research_design_cell_counting.md](research_design_cell_counting.md), [Dokumen_Perencanaan_Proyek_PCD_Cell_Counting.pdf](Dokumen_Perencanaan_Proyek_PCD_Cell_Counting.pdf) |
| **04** | **Implementation (Modular Codebase)** | Selesai & Diaudit | `src/`, `tests/test_pipeline.py` (`12/12` tes lulus) |
| **05** | **Experiments & Quantitative Evaluation** | Selesai & Diaudit | `results/` (6 CSV + 5 grafik PNG, reproducible 100%) |
| **06** | **Scientific Paper Writing (IEEE Format)** | **Selesai & Diaudit** | `paper/paper_ieee_bbbc005.docx`, [PANDUAN_PENULISAN_PAPER_IEEE.md](PANDUAN_PENULISAN_PAPER_IEEE.md) |
| **07** | **Final Presentation & Packaging** | Belum Dimulai | Slide presentasi penilaian & pengemasan akhir |

*(Catatan jejak commit: transisi awal Fase 03 $\rightarrow$ 04/05 terjadi pada commit `10812f5` dan `4e6dfd4`; konsolidasi dokumentasi dan penulisan paper Fase 06 selesai pada branch `dev`.)*

---

## 3. Work Breakdown Structure (WBS) & Checklist

### Sprint 1: Phase 03 — Research Design & Methodology (Selesai & Disinkronkan)
- [x] **Task 3.1 — Formalisasi Masalah & RQ1–RQ3** (MCW vs Baseline, M1 vs M2 vs M3, ketahanan blur).
- [x] **Task 3.2 — Kalibrasi Protokol Sampling BBBC005:** `144` citra `w2` (`C ∈ {1, 5, 27, 53, 74, 100}`, `F ∈ {1, 7, 17, 32}`, `s01–s06`; `36` tata letak sel unik) + `36` mask `F1`. *(Kalibrasi dari draf awal $F_8/F_{16}$ ke nilai diskrit aktual $F_7/F_{17}$.)*
- [x] **Task 3.3 — Spesifikasi Matematis & Parameter** di [research_design_cell_counting.md](research_design_cell_counting.md).
- [x] **Task 3.4 — Desain Skema Data & Harness Evaluasi (`results/`).**

### Sprint 2: Phase 04 — Implementation & Log Audit Perbaikan Kode (Selesai & Teruji)
- [x] **Task 4.1 — Dataset Loader & Parser (`src/dataset.py`, `src/download_subset.py`):** Parser regex `C/F/s/w`, pembacaan `BBBC005_results_bray.csv`, ekstraktor ZIP selektif tanpa duplikasi.
- [x] **Task 4.2 — Pra-pemrosesan (`src/preprocessing.py`):** Gaussian smoothing ($\sigma=1{,}0$) & percentile contrast stretching opsional (aman pada input konstan).
- [x] **Task 4.3 — Foreground Segmentation & Baseline (`src/baseline.py`):** Perbaikan bug `closing_radius` (dieksekusi bila $>0$, default `0`) serta guard input kosong/konstan pada `otsu_thresholding`.
- [x] **Task 4.4 — Ekstraksi Marker (`src/markers.py`):**
  - Perbaikan M1 ke `threshold_abs=2.0`, `exclude_border=False`, `labels=fg_mask`, dan `_ensure_component_markers` (memulihkan IoU `F1` dari `0.9400` ke `0.9661` dan MAE global dari `18.403` ke `15.771`).
  - Perbaikan M2 (pelabelan 8-konektivitas + fallback komponen) dan M3 (`distance_threshold=10.0` + erosi + fallback komponen).
- [x] **Task 4.5 & 4.6 — Watershed & Post-processing (`src/watershed.py`):** Simulasi watershed pada `-distance_map` dan filter fragmen pasca-watershed `< min_area` (`15` px). *(Digabung di `src/watershed.py`; tidak ada modul terpisah `postprocessing.py`.)*
- [x] **Task 4.7 — Evaluasi Kuantitatif (`src/metrics.py`):** Konsistensi skema kosong/non-kosong, perlindungan pembagian nol (`y_true == 0`) pada MAPE, OSR/USR neto, IoU/Dice.
- [x] **Task 4.8 — Batch Experiment Runner (`src/run_experiments.py`):** Eksekusi `144` citra + `36` mask, runtime tracking, benchmark CellProfiler, *parameter sweep* 10 konfigurasi, opsi `--output-dir` / `--no-sweep`.
- [x] **Task 4.9 — Visualisasi (`src/visualizer.py`):** Konsistensi warna `fig1`–`fig3`, dilasi marker pada `fig4`, dan kolase komparasi 4 metode pada `fig5`.
- [x] **Task 4.10 — Automated Regression Tests (`tests/test_pipeline.py`):** `12/12` unit & regression tests lulus.

### Sprint 3: Phase 05 — Experiments & Quantitative Evaluation (Selesai & Reproducible)
- [x] **Task 5.1 — Eksekusi Komparasi Global & Benchmark CellProfiler (`results/metrics_summary.csv`, `results/benchmark_comparison.csv`).**
- [x] **Task 5.2 — Analisis Kepadatan Sel & Parameter Sweep (`results/metrics_detailed.csv`, `results/parameter_sweep.csv`).**
- [x] **Task 5.3 — Analisis Ketahanan Defokus Optik ($F \in \{1, 7, 17, 32\}$).**
- [x] **Task 5.4 — Evaluasi Mask Foreground Spasial $F_1$ (`results/metrics_spatial_f1.csv`, `results/spatial_summary.csv`).**
- [x] **Task 5.5 — Analisis Kasus Kegagalan:** Terdokumentasi *binary EDT plateau collapse* ($C \ge 74$) dan *compensating errors* (`A07_C27_F1_s01`).

### Sprint 4: Phase 06 — Scientific Paper Writing (Selesai & Diaudit)
- [x] **Task 6.1 — Panduan Format & Spesifikasi Penulisan (`docs/PANDUAN_PENULISAN_PAPER_IEEE.md`).**
- [x] **Task 6.2 — Diagram Alir Pipeline (`paper/fig0_pipeline_flowchart.png`).**
- [x] **Task 6.3 — Penyusunan Artikel Ilmiah IEEE A4 2-Kolom 6 Halaman (`paper/paper_ieee_bbbc005.docx`)** dengan abstrak dwibahasa (ID & EN), Times New Roman `#000000`, 5 tabel tanpa warna, Persamaan `(1)`–`(11)`, serta daftar pustaka `[1]`–`[7]`.
- [x] **Task 6.4 — Audit Silang & Validasi Struktur/PDF (`docx_validate.py`, Word COM PDF preview `6` halaman, pemeriksaan angka & sitasi).**

### Sprint 5: Phase 07 — Final Presentation & Packaging (Berikutnya)
- [ ] **Task 7.1 — Slide Presentasi Final** untuk penilaian dosen pengampu (Heri Prasetyo & Herdito Ibnu Dewangkoro).
- [ ] **Task 7.2 — Final Code & Submission Packaging Check** (termasuk keputusan kebersihan berkas opsional seperti `docs/contoh/` atau pembaruan PDF statis Fase 03 bila diperlukan).

---

## 4. Ringkasan Hasil Eksperimen Terverifikasi (`results/`)

### 4.1 Performa Global (144 Citra) & Benchmark CellProfiler (`results/benchmark_comparison.csv`)

| Metode | MAE (sel) | MAPE (%) | RMSE (sel) | Pearson $r$ | OSR | USR | Runtime (ms) |
|---|---:|---:|---:|---:|---:|---:|---:|
| **Baseline (Otsu)** | 34.035 | 48.56 | 48.526 | 0.3128 | 0.0000 | 0.7854 | 32.74 |
| **M1 (Local Maxima, $r_{\min}=8$)** | **15.771** | **18.97** | **27.805** | **0.8155** | 0.0005 | **0.3635** | 90.48 |
| **M2 ($h$-Maxima, $h=3.0$)** | 22.917 | 31.26 | 35.636 | 0.7447 | 0.0008 | 0.5280 | 183.41 |
| **M3 (Dist. Threshold + Erosi, $n=6$)** | 30.312 | 42.35 | 44.236 | 0.5426 | 0.0000 | 0.6995 | 89.89 |
| *Referensi: CellProfiler (Bray 2012)* | *12.618* | *38.92* | *18.781* | *0.9308* | *0.0000* | *0.2912* | *—* |

### 4.2 Parameter Sensitivity Sweep 10 Konfigurasi (`results/parameter_sweep.csv`)

| Metode | Parameter | MAE | MAPE (%) | RMSE | Pearson $r$ | OSR | USR |
|---|---|---:|---:|---:|---:|---:|---:|
| Baseline (Otsu) | default | 34.035 | 48.56 | 48.526 | 0.3128 | 0.0000 | 0.7854 |
| **M1 (Local Maxima)** | **`r_min=5`** | **12.812** | **15.99** | **24.187** | **0.8308** | 0.0125 | **0.2832** |
| M1 (Local Maxima) | `r_min=8` | 15.771 | 18.97 | 27.805 | 0.8155 | 0.0005 | 0.3635 |
| M1 (Local Maxima) | `r_min=12` | 18.208 | 22.81 | 30.348 | 0.7995 | 0.0000 | 0.4202 |
| M2 ($h$-Maxima) | `h=1.0` | 19.083 | 25.00 | 31.516 | 0.7807 | 0.0008 | 0.4396 |
| M2 ($h$-Maxima) | `h=3.0` | 22.917 | 31.26 | 35.636 | 0.7447 | 0.0008 | 0.5280 |
| M2 ($h$-Maxima) | `h=5.0` | 25.243 | 34.97 | 38.360 | 0.6976 | 0.0008 | 0.5817 |
| M3 (Erosion) | `n_iter=3` | 31.250 | 43.87 | 45.389 | 0.4839 | 0.0000 | 0.7212 |
| M3 (Erosion) | `n_iter=6` | 30.312 | 42.35 | 44.236 | 0.5426 | 0.0000 | 0.6995 |
| M3 (Erosion) | `n_iter=10` | 28.861 | 39.83 | 42.662 | 0.5838 | 0.0000 | 0.6660 |

### 4.3 Breakdown Kepadatan ($C$), Strata, & Blur ($F$) (`results/metrics_detailed.csv`)

**MAE dan Rata-rata Prediksi per Nilai $C$ (24 citra per kolom):**

| Metode | Metrik | $C=1$ | $C=5$ | $C=27$ | $C=53$ | $C=74$ | $C=100$ |
|---|---|---:|---:|---:|---:|---:|---:|
| Baseline (Otsu) | MAE / $\bar{\hat{y}}$ | 0.00 / 1.00 | 0.00 / 5.00 | 12.42 / 14.58 | 35.92 / 17.08 | 61.92 / 12.08 | 93.96 / 6.04 |
| **M1 (Local Maxima)** | **MAE / $\bar{\hat{y}}$** | **0.00 / 1.00** | **0.00 / 5.00** | **1.67 / 25.58** | **7.25 / 45.75** | **23.58 / 50.42** | **62.12 / 37.88** |
| M2 ($h$-Maxima) | MAE / $\bar{\hat{y}}$ | 0.04 / 1.04 | 0.17 / 5.17 | 4.75 / 22.25 | 18.12 / 34.88 | 39.42 / 34.58 | 75.00 / 25.00 |
| M3 (Erosion) | MAE / $\bar{\hat{y}}$ | 0.00 / 1.00 | 0.00 / 5.00 | 10.12 / 16.88 | 29.08 / 23.92 | 54.29 / 19.71 | 88.38 / 11.62 |

**Breakdown per Strata Kepadatan (48 citra per strata):**

| Metode | Strata | MAE | MAPE (%) | RMSE | Pearson $r$ | OSR | USR |
|---|---|---:|---:|---:|---:|---:|---:|
| Baseline (Otsu) | Low (1, 5) / Med (27, 53) / High (74, 100) | 0.00 / 24.17 / 77.94 | 0.00 / 56.88 / 88.81 | 0.00 / 26.97 / 79.60 | 1.0000 / 0.4720 / -0.7839 | 0.0000 / 0.0000 / 0.0000 | 0.0000 / 0.6042 / 0.8958 |
| **M1 (Local Maxima)** | **Low / Med / High** | **0.00 / 4.46 / 42.85** | **0.00 / 9.93 / 47.00** | **0.00 / 6.08 / 47.77** | **1.0000 / 0.9554 / -0.5879** | 0.0000 / 0.0016 / 0.0000 | **0.0000 / 0.1099 / 0.4926** |
| M2 ($h$-Maxima) | Low / Med / High | 0.10 / 11.44 / 57.21 | 3.75 / 25.90 / 64.13 | 0.38 / 13.63 / 60.20 | 0.9849 / 0.8916 / -0.6324 | 0.0347 / 0.0000 / 0.0000 | 0.0000 / 0.2859 / 0.6576 |
| M3 (Erosion) | Low / Med / High | 0.00 / 19.60 / 71.33 | 0.00 / 46.19 / 80.87 | 0.00 / 21.89 / 73.42 | 1.0000 / 0.8449 / -0.7547 | 0.0000 / 0.0000 / 0.0000 | 0.0000 / 0.4901 / 0.8199 |

**MAE & Rata-rata Prediksi per Tingkat Blur ($F$, 36 citra per kolom):**

| Metode | MAE $F=1$ | MAE $F=7$ | MAE $F=17$ | MAE $F=32$ | $\bar{\hat{y}}$ ($F=1 \to F=32$) |
|---|---:|---:|---:|---:|---|
| Baseline (Otsu) | 33.47 | 33.61 | 34.08 | 34.97 | `9.86 → 9.72 → 9.25 → 8.36` |
| **M1 (Local Maxima)** | **13.50** | **14.58** | **15.81** | **19.19** | `29.94 → 28.81 → 27.53 → 24.14` |
| M2 ($h$-Maxima) | 21.25 | 22.22 | 23.11 | 25.08 | `22.08 → 21.33 → 20.22 → 18.31` |
| M3 (Erosion) | 29.11 | 29.44 | 30.44 | 32.25 | `14.22 → 13.89 → 12.89 → 11.08` |

### 4.4 Evaluasi Mask Foreground pada $F=1$ (`results/spatial_summary.csv`)
- **Keempat metode identik:** `mean_iou = 0.9661`, `mean_dice = 0.9827` (`C=1: 0.9636`, `C=5: 0.9748`, `C=27: 0.9760`, `C=53: 0.9747`, `C=74: 0.9689`, `C=100: 0.9387`), mengonfirmasi fidelitas mask Otsu dan proteksi komponen pada M1–M3.

---

## 5. Manajemen Risiko & Mitigasi

| Risiko | Dampak | Status Mitigasi |
|---|---|---|
| Ukuran arsip BBBC005 (1,88 GB) | Tinggi | **Termitigasi:** `src/download_subset.py` hanya mengekstrak `144` citra `w2` + `36` mask `F1`. |
| Mask ground-truth BBBC005 hanya foreground biner | Sedang | **Termitigasi secara pelaporan:** IoU/Dice dilaporkan sebagai fidelitas foreground Otsu, dan keterbatasan *compensating errors* pada `C >= 27` dijelaskan eksplisit. |
| Tata letak sel berulang pada 4 level blur ($36 \times 4$) | Sedang | **Termitigasi secara pelaporan:** Didokumentasikan bahwa jumlah tata letak independen adalah `36` (`6 C × 6 s`). |
| Kolapsnya binary EDT pada kepadatan tinggi ($C \ge 74$) | Tinggi | **Didokumentasikan jujur:** Foreground Otsu menyatu hingga `69,00%` rata-rata pada $C=100$ sehingga puncak internal EDT menghilang. |
| Kesesuaian format penulisan IEEE / ITSMART | Rendah | **Terselesaikan:** Memenuhi `docs/PANDUAN_PENULISAN_PAPER_IEEE.md` & tervalidasi pada `paper/paper_ieee_bbbc005.docx`. |
