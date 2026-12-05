# Proyek PCD: Penghitungan Sel via Marker-Controlled Watershed pada Citra BBBC005

> **Analisis Pengaruh Strategi Pembentukan Marker terhadap Akurasi Marker-Controlled Watershed untuk Penghitungan Sel pada Citra Mikroskopis BBBC005**  
> Proyek Akhir Mata Kuliah Pengolahan Citra Digital (PCD)  
> Program Studi Informatika — Universitas Sebelas Maret (UNS)

---

## 1. Ringkasan Proyek

Penelitian ini mengatasi permasalahan **sel yang saling menempel atau bertumpang-tindih (*touching/overlapping cells*)** pada citra mikroskopi fluoresensi. Pendekatan ambang biner global (*Otsu Thresholding*) menggabungkan kluster sel menjadi satu komponen terhubung, sehingga menyebabkan *under-counting* yang berat pada kepadatan sedang hingga tinggi.

Proyek ini membandingkan secara matematis dan empiris metode **Baseline** dengan **3 strategi pembentukan marker** berbasis *Euclidean Distance Transform* (EDT) pada *Marker-Controlled Watershed* (Vincent & Soille, 1991):
1. **Baseline (B) — Otsu Thresholding + Connected Components** (tanpa watershed).
2. **M1 — Local Maxima Peak Finding** (parameter radius supresi $r_{\min} \in \{5, 8, 12\}$, default `8`, `threshold_abs=2.0`, `exclude_border=False`).
3. **M2 — $h$-Maxima Transform** (parameter kedalaman supresi $h \in \{1.0, 3.0, 5.0\}$, default `3.0`, pelabelan 8-konektivitas).
4. **M3 — Distance Thresholding & Morphological Erosion** (`distance_threshold=10.0` px diikuti $n_{\text{iter}} \in \{3, 6, 10\}$ iterasi erosi, default `6`).

Evaluasi dijalankan pada subset terstratifikasi dengan variasi kepadatan sel $C \in \{1, 5, 27, 53, 74, 100\}$ dan tingkat defokus optik $F \in \{1, 7, 17, 32\}$. Seluruh pipeline 100% menggunakan Pengolahan Citra Digital klasik deterministik (**tanpa Deep Learning**).

---

## 3. Dataset Benchmark: BBBC005 v1

Dataset berasal dari **Broad Bioimage Benchmark Collection (BBBC005 v1)** (Ljosa et al., 2012; simulasi SIMCEP oleh Lehmussola et al., 2007):
* Citra mikroskopi sintetis berdimensi $520 \times 696$ piksel (tinggi $\times$ lebar, grayscale 8-bit).
* Kanal utama yang dianalisis: **`w2` (nuclei stain fluoresensi)**.
* **Protokol Sampling Terstratifikasi (`144` citra uji, `36` tata letak sel unik $\times$ `4` level blur):**
  * **Kepadatan Rendah:** $C \in \{1, 5\}$ (48 citra).
  * **Kepadatan Sedang:** $C \in \{27, 53\}$ (48 citra).
  * **Kepadatan Tinggi:** $C \in \{74, 100\}$ (48 citra).
  * **Level Blur Fokus:** $F \in \{1, 7, 17, 32\}$ (masing-masing 36 citra).
  * **Replika:** 6 tata letak sampel per nilai $C$ (`s01`–`s06`), masing-masing dirender pada keempat level blur $F$.
* **Subset Mask Ground-Truth (`data/masks/`):** `36` file `.TIF` khusus kondisi fokus tajam ($F_1$), berupa **binary foreground/background mask** (`0/255`), bukan *instance mask* per sel.

---

## 4. Panduan Instalasi, Pengujian & Menjalankan Proyek

### A. Prasyarat Sistem
* Python 3.10 atau versi lebih baru (diverifikasi pada Python 3.14).
* CPU standar (tidak memerlukan GPU).

### B. Setup Virtual Environment
```bash
git clone <url-repositori>
cd PCD_PROJECT

python -m venv venv
# Windows (PowerShell):
.\venv\Scripts\Activate.ps1
# Linux / macOS:
source venv/bin/activate

pip install -r requirements.txt
```

### C. Menyiapkan Subset Data (Ekstraksi Selektif dari Arsip ZIP Lokal)
```bash
python -m src.download_subset
```
*(Mengekstrak 144 citra `w2` dan 36 mask `F1` ke `data/` tanpa mengekstrak seluruh arsip 1,88 GB.)*

### D. Menjalankan Unit & Regression Tests
```bash
python -m unittest discover -s tests -v
```

### E. Menjalankan Eksperimen End-to-End
```bash
python -m src.run_experiments
```
Opsi CLI tambahan:
* `--data-dir <path>` (default: `data`)
* `--output-dir <path>` (default: `results`)
* `--metadata-csv <path>` (default: `research/dataset/BBBC005_results_bray.csv`)
* `--no-sweep` (lewati parameter sensitivity sweep untuk eksekusi cepat)
* `--extended` (jalankan uji statistik Wilcoxon/bootstrap n=36, sapuan diperluas, LOLO CV, dan ablasi fallback)
* `--flowchart <path>` (regenerasi diagram alir pipeline skala cetak 1:1 IEEE, mis. `paper/fig0_pipeline_flowchart.png`)

Luaran eksperimen tersimpan di `results/`:
* `results/metrics_summary.csv` — Ringkasan metrik global & rata-rata runtime per metode.
* `results/metrics_detailed.csv` — Hasil lengkap per citra $\times$ metode (576 baris).
* `results/metrics_spatial_f1.csv` & `results/spatial_summary.csv` — Evaluasi foreground IoU & Dice pada 36 citra $F_1$.
* `results/parameter_sweep.csv` — Parameter sensitivity sweep awal (10 konfigurasi).
* `results/benchmark_comparison.csv` — Perbandingan metode PCD dengan referensi CellProfiler (Bray et al., 2012).
* `results/statistical_tests.csv`, `results/extended_sweep.csv`, `results/validation_lolo.csv`, `results/fallback_ablation.csv`, `results/runtime_environment.json` — Luaran analisis lanjutan & log lingkungan.
* `results/figures/` — Grafik & kolase visual skala cetak 1:1 IEEE (`fig1_method_comparison_bar.png` s.d. `fig5_method_comparison_visual.png`).

---

## 5. Struktur Repositori

```text
PCD_PROJECT/
├── README.md                                  # Dokumentasi utama & panduan menjalankan kode
├── requirements.txt                           # Dependensi Python (numpy, opencv, scipy, skimage, matplotlib, pandas)
├── .gitignore                                 # Aturan ignore file data/zip besar & artefak lokal
│
├── docs/                                      # Dokumen perencanaan, desain, & panduan IEEE
│   ├── 8. Penjelasan Final Project.pptx       # Kontrak kuliah & ketentuan dosen pengampu
│   ├── Dokumen_Perencanaan_Proyek_PCD_Cell_Counting.pdf
│   ├── PROJECT_PLAN.md                        # Status fase, WBS, log audit kode, & ringkasan hasil
│   ├── research_design_cell_counting.md       # Desain riset, RQ1–RQ3, formulasi matematis, & batasan
│   ├── PANDUAN_PENULISAN_PAPER_IEEE.md        # Ketentuan format IEEE A4, tipografi, & data terverifikasi
│   └── contoh/                                # 5 artikel rujukan gaya penulisan paper IEEE
│
├── research/                                  # Arsip dataset & paper rujukan primer
│   ├── dataset/
│   │   ├── BBBC005_results_bray.csv           # Benchmark CellProfiler (9.600 baris)
│   │   ├── BBBC005_v1_ground_truth.zip        # Arsip ground-truth mask F1 (di-ignore git)
│   │   └── BBBC005_v1_images.zip              # Arsip penuh citra BBBC005 (di-ignore git)
│   └── paper_rujukan/
│       ├── 1991_PAMI_VincentSoille_watershed.pdf
│       ├── Annotated_high-throughput_microscopy_image_sets_fo.pdf
│       └── otsu1979.pdf
│
├── src/                                       # Kode sumber modular
│   ├── __init__.py
│   ├── dataset.py                             # [A1] Parser BBBC005, filter strata, loader
│   ├── download_subset.py                     # [A1] Ekstraktor selektif ZIP -> data/
│   ├── preprocessing.py                       # [A2] Gaussian smoothing & contrast stretching
│   ├── baseline.py                            # [A2] Otsu thresholding, morfologi, baseline CC
│   ├── markers.py                             # [A3] EDT & strategi marker M1, M2, M3
│   ├── watershed.py                           # [A3] Marker-controlled watershed + filter min_area
│   ├── metrics.py                             # [A4] MAE, MAPE, RMSE, Pearson r, OSR, USR, IoU, Dice
│   ├── statistics_eval.py                     # [A4] Uji Wilcoxon/bootstrap n=36, sapuan diperluas, LOLO CV, ablasi fallback
│   ├── visualizer.py                          # [A4] Grafik 1:1 IEEE, kolase visual, & diagram alir
│   ├── statistics_eval.py                     # [A4] Uji Wilcoxon/bootstrap, LOLO CV, ablasi fallback
│   └── run_experiments.py                     # [A1] Runner eksperimen batch, sweep, & log lingkungan
│
├── tests/                                     # Pengujian unit & regresi
│   └── test_pipeline.py
│
├── data/                                      # Subset lokal 144 citra + 36 mask (di-ignore git)
│   ├── images/
│   └── masks/
│
├── results/                                   # Luaran CSV & figur eksperimen (di-track git)
│   ├── metrics_summary.csv
│   ├── metrics_detailed.csv
│   ├── metrics_spatial_f1.csv
│   ├── spatial_summary.csv
│   ├── parameter_sweep.csv
│   ├── benchmark_comparison.csv
│   └── figures/
│
└── paper/                                     # Artikel ilmiah IEEE & diagram alir (di-ignore git)
    ├── Paper_PCD_Kel-2.docx
    ├── build_ieee_paper.py
    └── fig0_pipeline_flowchart.png
```

*(Catatan: Rangkuman status fase, log perbaikan kode, dan tabel hasil terverifikasi tersimpan di [docs/PROJECT_PLAN.md](docs/PROJECT_PLAN.md), sedangkan formulasi matematis dan batasan penelitian dirangkum di [docs/research_design_cell_counting.md](docs/research_design_cell_counting.md).)*

---

## 6. Referensi Kunci

1. **V. Ljosa, K. L. Sokolnicki, & A. E. Carpenter (2012).** *Annotated high-throughput microscopy image sets for validation.* Nature Methods, 9(7), 637. DOI: `10.1038/nmeth.2083`.
2. **M.-A. Bray, A. N. Fraser, T. P. Hasaka, & A. E. Carpenter (2012).** *Workflow and metrics for image quality control in large-scale high-content screens.* J. Biomol. Screen., 17(2), 266–274. DOI: `10.1177/1087057111420292`.
3. **N. Otsu (1979).** *A threshold selection method from gray-level histograms.* IEEE TSMC, 9(1), 62–66. DOI: `10.1109/TSMC.1979.4310076`.
4. **L. Vincent & P. Soille (1991).** *Watersheds in digital spaces: an efficient algorithm based on immersion simulations.* IEEE TPAMI, 13(6), 583–598. DOI: `10.1109/34.87344`.
5. **L. Vincent (1993).** *Morphological grayscale reconstruction in image analysis: applications and efficient algorithms.* IEEE TIP, 2(2), 176–201. DOI: `10.1109/83.217222`.
6. **R. C. Gonzalez & R. E. Woods (2018).** *Digital Image Processing*, 4th Edition, Pearson.
7. **A. Lehmussola, P. Ruusuvuori, J. Selinummi, H. Huttunen, & O. Yli-Harja (2007).** *Computational framework for simulating fluorescence microscope images with cell populations.* IEEE TMI, 26(7), 1010–1016. DOI: `10.1109/TMI.2007.896925`.
