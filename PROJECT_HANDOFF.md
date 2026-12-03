# PROJECT HANDOFF — PCD Cell Counting Project (BBBC005)

> **Dokumen Referensi Lengkap & Status Audit Teknis**  
> **Tanggal Pembaruan:** 2026-12-03  
> **Lokasi Workspace:** `C:\Users\asus\hermes\PCD_PROJECT`  
> **Status Saat Ini:** Perbaikan bug kode (`src/`), pengujian regresi (`tests/`), sweep parameter, pembanding CellProfiler, visualisasi (`results/figures/`), dan sinkronisasi dokumentasi **telah diselesaikan dan diverifikasi**. **Penulisan paper (`paper/`, Fase 06) ditunda menunggu persetujuan akhir.**

---

## 1. Identitas & Konteks Akademik Proyek

- **Judul Penelitian:** *Analisis Pengaruh Strategi Pembentukan Marker terhadap Akurasi Marker-Controlled Watershed untuk Penghitungan Sel pada Citra Mikroskopis BBBC005*
- **Mata Kuliah & Institusi:** Proyek Akhir Pengolahan Citra Digital (PCD), S1 Informatika, Universitas Sebelas Maret (UNS).
- **Dosen Pengampu / Penilai:** Heri Prasetyo & Herdito Ibnu Dewangkoro (sumber: `docs/8. Penjelasan Final Project.pptx`).
- **Ukuran Tim:** 4 mahasiswa (A1–A4).
- **Target Akhir Perkuliahan:**
  1. Program Python modular, deterministik, teruji, ringan di CPU tanpa GPU.
  2. Hasil eksperimen kuantitatif & visual yang komprehensif.
  3. Artikel ilmiah format **IEEE Conference A4 (2 kolom, Microsoft Word `.docx`)** berbahasa Indonesia formal baku dengan **abstrak dwibahasa (ID & EN)**, ditargetkan ke **Jurnal ITSMART (Desember 2026)** *(menunggu persetujuan untuk mulai Fase 06)*.

### Aturan Mutlak (Hard Constraints)
1. **STRICT NON-DEEP LEARNING:** Dilarang menggunakan CNN, U-Net, YOLO, Mask R-CNN, Vision Transformer, atau *transfer learning*. Seluruh pipeline wajib berbasis **PCD klasik** deterministik.
2. **Evidence-Based & Honest Reporting:** Dilarang mengarang angka hasil atau sitasi. Keterbatasan (blur ekstrem, *binary EDT plateau collapse*, *compensating errors*, foreground-only masks, dan struktur layout berulang) wajib dilaporkan apa adanya.
3. **Dataset Restraint:** Jangan mengekstrak/memproses penuh `19.200` citra (`1,88 GB`) secara rutin; gunakan subset terstratifikasi di `data/`.

---

## 2. Struktur Direktori Workspace Aktual

```text
PCD_PROJECT/
├── PROJECT_HANDOFF.md
├── IDEA.md
├── AGENTS.MD
├── README.md
├── requirements.txt
├── .gitignore
│
├── docs/
│   ├── 8. Penjelasan Final Project.pptx
│   ├── Dokumen_Perencanaan_Proyek_PCD_Cell_Counting.pdf
│   ├── PROJECT_PLAN.md
│   ├── detail_proyek.md
│   ├── research_design_cell_counting.md
│   └── contoh/                                        # 5 artikel rujukan gaya penulisan paper IEEE
│
├── research/
│   ├── dataset/
│   │   ├── BBBC005_v1_images.zip                      # 19.200 citra (24 C x 16 F x 25 s x 2 w)
│   │   ├── BBBC005_v1_ground_truth.zip                # 2.400 TIF F1 (1.200 unik w1+w2 di 2 subfolder identik)
│   │   └── BBBC005_results_bray.csv                   # 9.600 baris benchmark CellProfiler
│   └── paper_rujukan/
│       ├── 1991_PAMI_VincentSoille_watershed.pdf
│       ├── Annotated_high-throughput_microscopy_image_sets_fo.pdf
│       └── otsu1979.pdf
│
├── data/                                              # Subset lokal (di-ignore git)
│   ├── images/                                        # 144 citra TIF w2
│   └── masks/                                         # 36 binary foreground mask TIF (khusus F=1)
│
├── src/
│   ├── __init__.py
│   ├── dataset.py
│   ├── download_subset.py
│   ├── preprocessing.py
│   ├── baseline.py
│   ├── markers.py
│   ├── watershed.py
│   ├── metrics.py
│   ├── visualizer.py
│   └── run_experiments.py
│
├── tests/
│   └── test_pipeline.py                               # 12 unit & regression tests (12/12 OK)
│
└── results/
    ├── metrics_summary.csv
    ├── metrics_detailed.csv                           # 576 baris (144 citra x 4 metode)
    ├── metrics_spatial_f1.csv                         # 36 baris evaluasi foreground IoU/Dice pada F=1
    ├── spatial_summary.csv
    ├── parameter_sweep.csv                            # 10 konfigurasi sweep
    ├── benchmark_comparison.csv                       # 4 metode PCD + CellProfiler (Bray Ref)
    └── figures/
        ├── fig1_method_comparison_bar.png
        ├── fig2_density_analysis.png
        ├── fig3_blur_degradation.png
        ├── fig4_segmentation_examples.png
        └── fig5_method_comparison_visual.png
```

---

## 3. Spesifikasi Dataset BBBC005 & Subset Uji Aktual

- **Dataset Resmi:** Broad Bioimage Benchmark Collection — **BBBC005 v1** (Ljosa et al., 2012; simulasi SIMCEP oleh Lehmussola et al., 2007).
- **Ukuran Citra:** `(520, 696)` piksel (`uint8` $\rightarrow$ `float64` `[0.0, 1.0]`).
- **Arsip Resmi:**
  - `BBBC005_v1_images.zip`: `19.200` citra (`24` nilai $C$ × `16` level $F \in \{1, 4, 7, 10, 14, 17, 20, 23, 26, 29, 32, 35, 39, 42, 45, 48\}$ × `25` replika × `2` kanal `w1, w2`).
  - `BBBC005_v1_ground_truth.zip`: `2.400` file `.TIF` khusus $F_1$ yang berisi `1.200` mask unik (`600 w1 + 600 w2`) pada dua subfolder duplikat (`BBBC005_v1_ground_truth/` dan `synthetic_2_ground_truth/`).
- **Subset Terstratifikasi Aktual di `data/`:**
  - **144 citra `w2`:** `6` nilai $C \in \{1, 5, 27, 53, 74, 100\}$ × `4` level $F \in \{1, 7, 17, 32\}$ × `6` replika (`s01`–`s06`).
  - **Struktur Berpasangan Lintas Blur:** Korelasi piksel antara $F_1$ dan $F_7/F_{17}/F_{32}$ pada $(C, s)$ yang sama sangat tinggi ($r \in [0{,}9347, 0{,}9991]$), membuktikan `144` citra tersebut merupakan **36 tata letak sel unik** yang dirender pada 4 level blur.
  - **36 Mask $F_1$:** `data/masks/` berisi 36 *binary foreground/background mask* (`0/255`), **bukan** *instance mask* per sel.

---

## 4. Pipeline & Parameter Implementasi Terverifikasi (`src/`)

1. **Load Citra (`src/dataset.py`):** `load_image(..., as_float=True)` $\rightarrow$ `float64` `[0.0, 1.0]`.
2. **Preprocessing (`src/preprocessing.py`):** `preprocess_pipeline(img, sigma=1.0, apply_stretching=False)`.
3. **Binerisasi & Baseline (`src/baseline.py`):**
   - `otsu_thresholding`: `threshold_otsu` + penjagaan input kosong/konstan.
   - `morphological_cleanup(..., opening_radius=2, closing_radius=0, min_area=15)`: `opening(disk(2))` $\rightarrow$ `closing(disk(closing_radius))` jika $>0$ $\rightarrow$ `binary_fill_holes` $\rightarrow$ hapus komponen `< 15 px`.
   - **Baseline:** `ndi.label(cleaned_mask)`.
4. **EDT & Tiga Strategi Marker (`src/markers.py`):**
   - Semua strategi memanggil `_ensure_component_markers` agar setiap komponen terhubung di `cleaned_mask` memiliki $\ge 1$ marker.
   - **M1:** `peak_local_max(distance_map, min_distance=8, threshold_abs=2.0, exclude_border=False, labels=fg_mask)`.
   - **M2:** `h_maxima(distance_map, h=3.0)` $\rightarrow$ `ndi.label(..., structure=np.ones((3,3)))` (8-konektivitas).
   - **M3:** `core = fg_mask & (dist >= 10.0)` $\rightarrow$ `ndi.binary_erosion(core, iterations=6)` $\rightarrow$ 8-connected labeling.
5. **Watershed & Post-Filter (`src/watershed.py`):**
   - `watershed(-distance_map, markers=markers, mask=mask)` + filter fragmen pasca-watershed `< min_area` (`15` px).

---

## 5. Data Hasil Eksperimen Final (`results/`)

### 5.1 Performa Global (144 Citra) + CellProfiler (`results/benchmark_comparison.csv`)

| Metode | MAE (sel) | MAPE (%) | RMSE (sel) | Pearson $r$ | OSR | USR | Runtime (ms) |
|---|---:|---:|---:|---:|---:|---:|---:|
| **Baseline (Otsu)** | 34.035 | 48.56 | 48.526 | 0.3128 | 0.0000 | 0.7854 | 32.74 |
| **M1 (Local Maxima, $r_{\min}=8$)** | **15.771** | **18.97** | **27.805** | **0.8155** | 0.0005 | **0.3635** | 90.48 |
| **M2 ($h$-Maxima, $h=3.0$)** | 22.917 | 31.26 | 35.636 | 0.7447 | 0.0008 | 0.5280 | 183.41 |
| **M3 (Dist. Threshold + Erosion)** | 30.312 | 42.35 | 44.236 | 0.5426 | 0.0000 | 0.6995 | 89.89 |
| *Referensi: CellProfiler (Bray 2012)* | *12.618* | *38.92* | *18.781* | *0.9308* | *0.0000* | *0.2912* | *—* |

### 5.2 Parameter Sensitivity Sweep (`results/parameter_sweep.csv`)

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

### 5.3 Breakdown Kepadatan ($C$), Strata & Blur ($F$)

**MAE per $C$ (24 citra per kolom):**

| Metode | $C=1$ | $C=5$ | $C=27$ | $C=53$ | $C=74$ | $C=100$ |
|---|---:|---:|---:|---:|---:|---:|
| Baseline (Otsu) | 0.00 | 0.00 | 12.42 | 35.92 | 61.92 | 93.96 |
| M1 (Local Maxima) | 0.00 | 0.00 | 1.67 | 7.25 | 23.58 | 62.12 |
| M2 ($h$-Maxima) | 0.04 | 0.17 | 4.75 | 18.12 | 39.42 | 75.00 |
| M3 (Erosion) | 0.00 | 0.00 | 10.12 | 29.08 | 54.29 | 88.38 |

**Rata-rata Prediksi ($\bar{\hat{y}}$) per $C$:**

| Metode | $C=1$ | $C=5$ | $C=27$ | $C=53$ | $C=74$ | $C=100$ |
|---|---:|---:|---:|---:|---:|---:|
| Baseline (Otsu) | 1.00 | 5.00 | 14.58 | 17.08 | 12.08 | 6.04 |
| M1 (Local Maxima) | 1.00 | 5.00 | 25.58 | 45.75 | 50.42 | 37.88 |
| M2 ($h$-Maxima) | 1.04 | 5.17 | 22.25 | 34.88 | 34.58 | 25.00 |
| M3 (Erosion) | 1.00 | 5.00 | 16.88 | 23.92 | 19.71 | 11.62 |

**Breakdown Strata Kepadatan (48 citra per strata):**

| Metode | Strata | MAE | MAPE (%) | RMSE | Pearson $r$ | OSR | USR |
|---|---|---:|---:|---:|---:|---:|---:|
| Baseline (Otsu) | Low (1, 5) | 0.00 | 0.00 | 0.00 | 1.0000 | 0.0000 | 0.0000 |
| Baseline (Otsu) | Med (27, 53) | 24.17 | 56.88 | 26.97 | 0.4720 | 0.0000 | 0.6042 |
| Baseline (Otsu) | High (74, 100) | 77.94 | 88.81 | 79.60 | -0.7839 | 0.0000 | 0.8958 |
| M1 (Local Maxima) | Low (1, 5) | 0.00 | 0.00 | 0.00 | 1.0000 | 0.0000 | 0.0000 |
| M1 (Local Maxima) | Med (27, 53) | 4.46 | 9.93 | 6.08 | 0.9554 | 0.0016 | 0.1099 |
| M1 (Local Maxima) | High (74, 100) | 42.85 | 47.00 | 47.77 | -0.5879 | 0.0000 | 0.4926 |
| M2 ($h$-Maxima) | Low (1, 5) | 0.10 | 3.75 | 0.38 | 0.9849 | 0.0347 | 0.0000 |
| M2 ($h$-Maxima) | Med (27, 53) | 11.44 | 25.90 | 13.63 | 0.8916 | 0.0000 | 0.2859 |
| M2 ($h$-Maxima) | High (74, 100) | 57.21 | 64.13 | 60.20 | -0.6324 | 0.0000 | 0.6576 |
| M3 (Erosion) | Low (1, 5) | 0.00 | 0.00 | 0.00 | 1.0000 | 0.0000 | 0.0000 |
| M3 (Erosion) | Med (27, 53) | 19.60 | 46.19 | 21.89 | 0.8449 | 0.0000 | 0.4901 |
| M3 (Erosion) | High (74, 100) | 71.33 | 80.87 | 73.42 | -0.7547 | 0.0000 | 0.8199 |

**MAE & Rata-rata Prediksi per Blur ($F$, 36 citra per kolom):**

| Metode | MAE $F=1$ | MAE $F=7$ | MAE $F=17$ | MAE $F=32$ | $\bar{\hat{y}}$ ($F=1 \to F=32$) |
|---|---:|---:|---:|---:|---|
| Baseline (Otsu) | 33.47 | 33.61 | 34.08 | 34.97 | `9.86 → 9.72 → 9.25 → 8.36` |
| M1 (Local Maxima) | 13.50 | 14.58 | 15.81 | 19.19 | `29.94 → 28.81 → 27.53 → 24.14` |
| M2 ($h$-Maxima) | 21.25 | 22.22 | 23.11 | 25.08 | `22.08 → 21.33 → 20.22 → 18.31` |
| M3 (Erosion) | 29.11 | 29.44 | 30.44 | 32.25 | `14.22 → 13.89 → 12.89 → 11.08` |

### 5.4 Evaluasi Spasial Foreground pada $F=1$ (`results/spatial_summary.csv`)
- **Keempat metode identik:** `mean_iou = 0.9661`, `mean_dice = 0.9827` (`C=1: 0.9636`, `C=5: 0.9748`, `C=27: 0.9760`, `C=53: 0.9747`, `C=74: 0.9689`, `C=100: 0.9387`).

---

## 6. Status Perbaikan & Catatan Metodologis

### 6.1 Perbaikan Kode & Visualisasi yang Sudah Selesai
1. **[SELESAI] Bug M1 (`src/markers.py`):** Diganti ke `threshold_abs=2.0`, `exclude_border=False`, `labels=fg_mask`, dan `_ensure_component_markers`. IoU `F1` M1 pulih dari `0.9400` menjadi `0.9661`; MAE global M1 membaik dari `18.403` menjadi `15.771`.
2. **[SELESAI] Bug `closing_radius` & Guard Otsu (`src/baseline.py`):** `closing_radius` kini dieksekusi jika `> 0` (default `0`), dan `otsu_thresholding` aman pada array kosong maupun konstan.
3. **[SELESAI] Bug M2 & M3 (`src/markers.py`):** M2 memakai pelabelan 8-konektivitas + fallback komponen; M3 menerapkan distance thresholding (`distance_threshold=10.0`) + erosi + fallback komponen.
4. **[SELESAI] Post-watershed `min_area` (`src/watershed.py`):** Fragmen `< 15` px dibersihkan pasca-watershed.
5. **[SELESAI] Schema `metrics.py` & Runner (`src/run_experiments.py`):** Skema kosong/non-kosong konsisten, `y_true == 0` aman pada MAPE, runtime tercatat, benchmark CellProfiler dan parameter sweep 10 konfigurasi berjalan otomatis, serta dukungan `--output-dir`.
6. **[SELESAI] Visualisasi (`src/visualizer.py`):** Warna konsisten antar figur (`fig1`–`fig3`), marker didilasi pada `fig4`, serta tambahan kolase komparasi `fig5`.

### 6.2 Batasan Ilmiah yang Wajib Dijelaskan di Paper
- **Compensating errors:** Pada `C >= 27`, error hitung `0` tidak menjamin segmentasi 1-to-1 (mis. `SIMCEPImages_A07_C27_F1_s01_w2.TIF` menghasilkan `Pred=27` pada M1 dari gabungan 1 kluster unsplit `6867` px `(-1)` dan 1 pecahan `424` px `(+1)`).
- **Foreground-only spatial ground truth:** IoU/Dice mengukur mask foreground biner Otsu, bukan pemisahan sel individual.
- **Repeated spatial layout across blur ($36 \times 4$):** 144 citra berasal dari 36 tata letak unik; perhitungkan ketergantungan antarkondisi blur saat membahas signifikansi.
- **Binary EDT collapse ($C \ge 74$):** Penggabungan foreground Otsu >66% menghilangkan lekukan batas dan puncak internal pada binary EDT. *(Catatan: pengujian cepat topografi `-intensity` naive dengan `sigma=2.0, r_min=5` menghasilkan `OSR = 2.03` dan `MAE = 88.29` karena tekstur intra-seluler SIMCEP, sehingga tetap mempertahankan `-EDT` pada pipeline utama.)*

---

## 7. Rujukan Utama Terverifikasi

1. **L. Vincent and P. Soille**, "Watersheds in digital spaces: an efficient algorithm based on immersion simulations," *IEEE Trans. Pattern Anal. Mach. Intell.*, vol. 13, no. 6, pp. 583–598, June 1991. DOI: `10.1109/34.87344`. *(PDF: `research/paper_rujukan/1991_PAMI_VincentSoille_watershed.pdf`)*
2. **V. Ljosa, K. L. Sokolnicki, and A. E. Carpenter**, "Annotated high-throughput microscopy image sets for validation," *Nature Methods*, vol. 9, no. 7, p. 637, July 2012. DOI: `10.1038/nmeth.2083`. *(PDF: `research/paper_rujukan/Annotated_high-throughput_microscopy_image_sets_fo.pdf`)*
3. **N. Otsu**, "A threshold selection method from gray-level histograms," *IEEE Trans. Syst., Man, Cybern.*, vol. 9, no. 1, pp. 62–66, Jan. 1979. DOI: `10.1109/TSMC.1979.4310076`. *(PDF: `research/paper_rujukan/otsu1979.pdf`)*
4. **A. Lehmussola, P. Ruusuvuori, J. Selinummi, H. Huttunen, and O. Yli-Harja**, "Computational framework for simulating fluorescence microscope images with cell populations," *IEEE Trans. Med. Imaging*, vol. 26, no. 7, pp. 1010–1016, July 2007. DOI: `10.1109/TMI.2007.896925`.
5. **M.-A. Bray, A. N. Fraser, T. P. Hasaka, and A. E. Carpenter**, "Workflow and metrics for image quality control in large-scale high-content screens," *J. Biomol. Screen.*, vol. 17, no. 2, pp. 266–274, 2012. DOI: `10.1177/1087057111420292`. *(Menyertai `research/dataset/BBBC005_results_bray.csv`)*
6. **L. Vincent**, "Morphological grayscale reconstruction in image analysis: applications and efficient algorithms," *IEEE Trans. Image Process.*, vol. 2, no. 2, pp. 176–201, Apr. 1993. DOI: `10.1109/83.217222`.
7. **R. C. Gonzalez and R. E. Woods**, *Digital Image Processing*, 4th ed. Pearson, 2018.

---

## 8. Checklist Sisa Pekerjaan

1. [x] Perbaiki `src/markers.py`, `src/baseline.py`, `src/watershed.py`, `src/metrics.py`, `src/preprocessing.py`, `src/dataset.py`, `src/download_subset.py`, `src/visualizer.py`, dan `src/run_experiments.py`.
2. [x] Tambahkan & verifikasi unit/regression tests (`tests/test_pipeline.py`: 12/12 OK).
3. [x] Jalankan ulang eksperimen 144 citra + parameter sweep + benchmark CellProfiler dan verifikasi reproduksibilitas.
4. [x] Sinkronkan seluruh dokumentasi (`README.md`, `IDEA.md`, `AGENTS.MD`, `docs/PROJECT_PLAN.md`, `docs/detail_proyek.md`, `docs/research_design_cell_counting.md`, `PROJECT_HANDOFF.md`).
5. [ ] *(Menunggu persetujuan pengguna)* Rapikan/commit perubahan Git di branch kerja & tentukan tindak lanjut `docs/Dokumen_Perencanaan_Proyek_PCD_Cell_Counting.pdf` (PDF statis) serta paper literatur tambahan bila diperlukan.
6. [ ] *(Fase 06 — Menunggu persetujuan)* Mulai penyusunan paper IEEE Conference A4 2-kolom (`.docx`, Bahasa Indonesia formal + abstrak dwibahasa ID/EN) di `paper/`.
7. [ ] *(Fase 07)* Siapkan slide presentasi final.
