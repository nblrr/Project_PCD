# PCD Final Project — Project Plan

## 1. Ringkasan Status Proyek

- **Topik Terpilih:** Analisis Pengaruh Strategi Pembentukan Marker terhadap Akurasi Marker-Controlled Watershed untuk Penghitungan Sel pada Citra Mikroskopis BBBC005
- **Fase Saat Ini:** 05 — Experiments & Quantitative Evaluation *(Selesai & Diaudit; Fase 06 Scientific Paper Writing ditunda menunggu persetujuan mulai penulisan)*
- **Status:** Implementasi (`src/`), pengujian regresi (`tests/`), dan eksperimen batch (`results/`) sudah diperbaiki dan diverifikasi ulang; penulisan paper (`paper/`) belum dimulai.
- **Metode Disetujui:** Pengolahan Citra Digital Klasik deterministik (Gaussian Smoothing, Otsu Thresholding, Euclidean Distance Transform, 3 Strategi Marker, Marker-Controlled Watershed) — tanpa Deep Learning.
- **Dataset:** Broad Bioimage Benchmark Collection — BBBC005 v1 (subset terstratifikasi `144` citra `w2` dan `36` binary foreground mask $F_1$).
- **Target Luaran:** Kode modular teruji, laporan eksperimen kuantitatif, artikel ilmiah IEEE Conference (A4 dua kolom `.docx`, Bahasa Indonesia formal, abstrak dwibahasa ID & EN, target Jurnal ITSMART), dan materi presentasi/demo.

---

## 2. Fase Proyek & Progres

| Fase | Deskripsi | Status | Catatan Audit |
|---|---|---|---|
| **01** | **Research Exploration & Ideation** | Selesai | Arsip histori topik |
| **02** | **Topic Selection & Validation** | Selesai | Topik Cell Counting dipilih |
| **03** | **Research Design & Methodology** | Selesai & Direvisi | Spesifikasi BBBC005 disinkronkan di `Dokumen_Perencanaan_Proyek_PCD_Cell_Counting.pdf` & `docs/research_design_cell_counting.md` |
| **04** | **Implementation (Modular Codebase)** | Selesai & Diaudit | Bug M1/M2/M3, `closing_radius`, `min_area`, dan `metrics.py` diperbaiki; `12/12` test lulus |
| **05** | **Experiments & Quantitative Evaluation** | Selesai & Diaudit | 144 citra + 36 mask + 10-konfigurasi sweep + benchmark CellProfiler tereksekusi & reproducible |
| **06** | **Scientific Paper Writing (IEEE Format)** | **Ditunda (Menunggu Persetujuan)** | Dikerjakan di `paper/` setelah peninjauan hasil audit disetujui |
| **07** | **Final Presentation & Deliverables** | Belum Dimulai | Tahap akhir setelah paper |

*(Catatan jejak keputusan: transisi awal Fase 03 $\rightarrow$ 04/05 terjadi pada commit `10812f5` dan `4e6dfd4` tanpa log persetujuan terpisah; perbaikan kode & eksperimen pasca-audit diselesaikan sesuai cakupan `PROJECT_HANDOFF.md`.)*

---

## 3. Work Breakdown Structure (WBS) & Progres Pengerjaan

### Sprint 1: Phase 03 — Research Design & Methodology (Selesai & Disinkronkan)
- [x] **Task 3.1 — Formalisasi Masalah & Research Questions:** 3 RQ inti (RQ1: MCW vs Baseline, RQ2: Perbandingan strategi marker M1/M2/M3, RQ3: Ketahanan terhadap defokus optik).
- [x] **Task 3.2 — Protokol Pengambilan Sampel Dataset:** Subset terstratifikasi BBBC005 `w2` sebanyak `144` citra (`36` tata letak sel unik $\times$ `4` tingkat blur):
  - Kepadatan Sel: Rendah $C \in \{1, 5\}$, Sedang $C \in \{27, 53\}$, Tinggi $C \in \{74, 100\}$ (`s01`–`s06`).
  - Variasi Fokus/Blur aktual di BBBC005: $F \in \{1, 7, 17, 32\}$ *(menggantikan draf awal $F_8/F_{16}$ yang tidak ada di arsip BBBC005)*.
  - Ground-truth foreground mask: `36` citra fokus tajam ($F_1$).
- [x] **Task 3.3 — Spesifikasi Algoritma Matematis & Parameter:**
  - Pra-pemrosesan (`src/preprocessing.py`): Gaussian smoothing ($\sigma = 1.0$) & contrast stretching opsional (default nonaktif).
  - Binerisasi & Baseline (`src/baseline.py`): Otsu global thresholding, opening ($r=2$), closing opsional ($r=0$ default), hole filling, area filter (`min_area=15`), serta Connected Components (`ndi.label`).
  - Transformasi Jarak & Strategi Marker (`src/markers.py`):
    - *M1 (Local Maxima):* `peak_local_max` dengan `min_distance` $\in \{5, 8, 12\}$, `threshold_abs=2.0`, `exclude_border=False`, dan jaminan $\ge 1$ marker/komponen.
    - *M2 ($h$-Maxima):* `skimage.morphology.h_maxima` dengan $h \in \{1.0, 3.0, 5.0\}$, pelabelan 8-konektivitas, dan jaminan $\ge 1$ marker/komponen.
    - *M3 (Distance Thresholding + Morphological Erosion):* Ekstraksi inti $D(p) \ge 10.0$ dilanjutkan erosi morfologi $n_{\text{iter}} \in \{3, 6, 10\}$ dan jaminan $\ge 1$ marker/komponen.
  - Watershed (`src/watershed.py`): Topografi $-D(p)$ dalam `cleaned_mask` menggunakan `skimage.segmentation.watershed` + filter fragmen pasca-watershed `< min_area` (`15` px).
- [x] **Task 3.4 — Desain Skema Data & Harness Evaluasi:** Format CSV memuat metadata citra, `gt_count`, `pred_count`, `error`, `abs_error`, `runtime_ms`, sweep parameter, benchmark CellProfiler, serta IoU/Dice foreground.

---

### Sprint 2: Phase 04 — Implementation (Selesai & Teruji)
- [x] **Task 4.1 — Dataset Loader & Parser (`src/dataset.py`, `src/download_subset.py`):** Regex parser `C`, `F`, `s`, `w`, pembacaan `BBBC005_results_bray.csv`, ekstraktor ZIP selektif tanpa duplikasi.
- [x] **Task 4.2 — Pra-pemrosesan (`src/preprocessing.py`):** Gaussian smoothing, percentile contrast stretching dengan penjagaan input konstan.
- [x] **Task 4.3 — Foreground Segmentation & Baseline (`src/baseline.py`):** Otsu thresholding (dengan guard array kosong/konstan), pembersihan morfologi (`opening`, `closing` opsional, `binary_fill_holes`, filter luas), dan baseline CC.
- [x] **Task 4.4 — Ekstraksi Marker (`src/markers.py`):** EDT dan strategi M1, M2, M3 beserta helper `_ensure_component_markers`.
- [x] **Task 4.5 & 4.6 — Watershed & Post-processing (`src/watershed.py`):** Simulasi watershed pada `-distance_map` serta filter fragmen pasca-watershed `min_area` *(digabungkan di `src/watershed.py`; tidak ada modul terpisah `src/postprocessing.py`)*.
- [x] **Task 4.7 — Evaluasi Kuantitatif (`src/metrics.py`):** MAE, MAPE (aman untuk `y_true = 0`), RMSE, Pearson $r$, OSR/USR neto, dan IoU/Dice foreground.
- [x] **Task 4.8 — Batch Experiment Runner (`src/run_experiments.py`):** Eksekusi 144 citra, validasi manifest, logging runtime, benchmark CellProfiler, parameter sensitivity sweep 10 konfigurasi, dan opsi CLI `--output-dir` / `--no-sweep`.
- [x] **Task 4.9 — Visualisasi (`src/visualizer.py`):** Grafik konsisten warna (`fig1`–`fig3`), tahapan marker terlihat jelas (`fig4`), dan kolase komparasi 4 metode (`fig5`).
- [x] **Task 4.10 — Automated Regression Tests (`tests/test_pipeline.py`):** `12/12` unit & regression tests lulus.

---

### Sprint 3: Phase 05 — Experiments & Evaluation (Selesai & Reproducible)
- [x] **Task 5.1 — Eksekusi Eksperimen Komparatif & Benchmark CellProfiler (`results/metrics_summary.csv`, `results/benchmark_comparison.csv`).**
- [x] **Task 5.2 — Analisis Kepadatan Sel & Parameter Sweep (`results/metrics_detailed.csv`, `results/parameter_sweep.csv`).**
- [x] **Task 5.3 — Analisis Ketahanan Defokus Optik ($F \in \{1, 7, 17, 32\}$).**
- [x] **Task 5.4 — Evaluasi Mask Foreground Spasial $F_1$ (`results/metrics_spatial_f1.csv`, `results/spatial_summary.csv`).**
- [x] **Task 5.5 — Analisis Kasus Kegagalan:** Terdokumentasi kasus *binary EDT plateau collapse* ($C \ge 74$) serta fenomena *compensating errors* (mis. `A07_C27_F1_s01`).

---

### Sprint 4: Phase 06 — Scientific Paper Writing (Ditunda — Menunggu Persetujuan)
- [ ] **Task 6.1 — Abstrak Dwibahasa (ID & EN) & Pendahuluan** (format IEEE Conference A4 2-kolom `.docx`, target Jurnal ITSMART).
- [ ] **Task 6.2 — Tinjauan Pustaka (Related Work)** dengan sitasi primer terverifikasi (termasuk Lehmussola 2007, Bray 2012, Vincent 1993, dan studi pemisahan sel klasik bila ditambahkan).
- [ ] **Task 6.3 — Metodologi & Formulasi Matematis** sesuai implementasi final `src/`.
- [ ] **Task 6.4 — Hasil Eksperimen & Pembahasan** berbasis angka final terverifikasi serta batasan metodologis secara jujur.
- [ ] **Task 6.5 — Kesimpulan & Daftar Pustaka** (DOI terverifikasi).

---

### Sprint 5: Phase 07 — Final Presentation & Packaging (Belum Dimulai)
- [ ] **Task 7.1 — Slide Presentasi** untuk penilaian dosen pengampu (Heri Prasetyo & Herdito Ibnu Dewangkoro).
- [ ] **Task 7.2 — Final Code Packaging & Submission Check.**

---

## 4. Manajemen Risiko & Mitigasi

| Risiko | Dampak | Status Mitigasi |
|---|---|---|
| Ukuran arsip BBBC005 (1,88 GB) | Tinggi | **Termitigasi:** `src/download_subset.py` hanya mengekstrak 144 citra `w2` + 36 mask `F1`. |
| Mask ground-truth BBBC005 hanya foreground biner | Sedang | **Termitigasi secara pelaporan:** IoU/Dice dilaporkan sebagai fidelitas foreground Otsu (bukan instance F1), dan keterbatasan *compensating errors* pada `C >= 27` dijelaskan eksplisit. |
| Tata letak sel berulang pada 4 level blur ($36 \times 4$) | Sedang | **Termitigasi secara pelaporan:** Didokumentasikan bahwa ukuran sampel layout independen adalah 36 (`6 C × 6 s`), bukan 144 citra independen. |
| Kolapsnya binary EDT pada kepadatan tinggi ($C \ge 74$) | Tinggi | **Didokumentasikan jujur:** Terjadi penggabungan foreground Otsu hingga >66% area citra sehingga puncak internal EDT menghilang. |
| Konflik format penulisan IEEE / ITSMART | Rendah | **Siap:** Mengacu ke `docs/8. Penjelasan Final Project.pptx` & template A4 2-kolom `.docx` pada Fase 06. |
