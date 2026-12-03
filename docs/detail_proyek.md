# Catatan Detail Proyek: Penghitungan Sel Otomatis (Cell Counting)

Dokumen ini menjelaskan secara ringkas dan praktis apa yang dikerjakan di proyek ini, alur metode aktual pada `src/`, hasil eksperimen terbaru pada `results/`, serta luaran akhir proyek.

---

## 1. Inti Proyek: Sebenarnya Kita Ngapain?

### Masalah Nyata di Lapangan
Di laboratorium biologi, peneliti sering memotret sel menggunakan mikroskop fluoresensi untuk menghitung populasi sel. Masalahnya:
1. **Menghitung manual itu lama dan melelahkan** jika sampel berjumlah ratusan hingga ribuan citra.
2. **Sel mikroskop sering menempel atau bertumpuk (*touching/overlapping cells*).** Jika hanya memakai ambang biner global (Otsu), beberapa sel yang menempel terbaca sebagai **satu komponen besar**, menyebabkan *under-counting* berat.
3. **Fokus mikroskop bisa meleset (blur/defokus)** sehingga batas antarsel menjadi kabur dan makin menyatu.

### Yang Kita Kerjakan
Kita membangun sistem berbasis **Pengolahan Citra Digital (PCD) Klasik** untuk:
1. Mendeteksi sel dari citra mikroskop fluoresensi sintetis benchmark **BBBC005 v1** (kanal `w2`).
2. Memisahkan sel-sel yang saling menempel menggunakan **Marker-Controlled Watershed**.
3. Membandingkan **3 strategi pembuatan marker** (M1, M2, M3) terhadap **Baseline (Otsu + CC)** di berbagai kepadatan sel, level blur, dan variasi parameter.

> **Catatan Aturan Dosen (`docs/8. Penjelasan Final Project.pptx`):**  
> Proyek ini **tidak memakai Deep Learning maupun transfer learning** (tanpa YOLO, U-Net, CNN, VGG, ResNet, atau MobileNet). Seluruh pipeline memakai metode matematika PCD klasik yang deterministik, ringan di CPU biasa, dan dapat dijelaskan langkah demi langkah.

---

## 2. Alur Metode Aktual (`src/`): Dari Gambar Masuk Sampai Keluar Angka

```text
[Citra Fluoresensi Asli w2 (520 x 696, uint8 -> float64)]
              │
              ▼
   1. Preprocessing (`src/preprocessing.py`: Gaussian Filter sigma=1.0; stretching opsional False)
              │
              ▼
   2. Segmentasi Biner (`src/baseline.py`: Otsu + Opening disk(2) + Hole Filling + Area Filter >= 15 px)
              │
              ▼
   3. Peta Jarak (`src/markers.py`: Euclidean Distance Transform / EDT)
              │
              ▼
   4. Ekstraksi Marker (`src/markers.py`: M1 / M2 / M3 + fallback >= 1 marker per komponen)
              │
              ▼
   5. Pemisahan Sel (`src/watershed.py`: Marker-Controlled Watershed pada -EDT + filter pasca-watershed >= 15 px)
              │
              ▼
   6. Evaluasi & Visualisasi (`src/metrics.py`, `src/visualizer.py`, `src/run_experiments.py`)
```

### Langkah demi Langkahnya:
1. **Preprocessing:** Citra kanal `w2` (`uint8`) dikonversi ke `float64 [0, 1]` dan diperhalus dengan **Gaussian Filter ($\sigma = 1{,}0$)**. (*Contrast stretching persentil 2%–98% tersedia secara opsional dan dimatikan secara default agar skala intensitas konsisten antarlevel blur.*)
2. **Binerisasi & Pembersihan:** Menggunakan **Otsu Thresholding**, diikuti morfologi **Opening (`disk(2)`)**, **Hole Filling**, dan **Area Filtering (`min_area=15` px)**. (`closing_radius` diset default `0` karena *hole filling* sudah menutup lubang internal, sedangkan *closing* berisiko menautkan sel berdekatan.)
3. **Euclidean Distance Transform (EDT):** Setiap piksel foreground dihitung jaraknya ke background terdekat ($D(p)$). Pusat sel memiliki nilai tertinggi.
4. **Ekstraksi Marker (4 Metode yang Dibandingkan):**
   * **Baseline (Otsu):** Mask biner langsung dihitung dengan *Connected Components* (`ndi.label`) tanpa watershed.
   * **Strategi M1 — Local Maxima (`min_distance=8` default; sweep `{5, 8, 12}`):** Mencari puncak lokal EDT dengan `threshold_abs=2.0` piksel dan `exclude_border=False` agar sel terisolasi maupun sel tepi tidak terhapus.
   * **Strategi M2 — $h$-Maxima (`h=3.0` default; sweep `{1.0, 3.0, 5.0}`):** Menekan puncak lokal dangkal berkedalaman $< h$ memakai rekonstruksi geodesik dan pelabelan 8-konektivitas.
   * **Strategi M3 — Distance Thresholding + Erosi (`distance_threshold=10.0`, `n_iter=6` default; sweep `{3, 6, 10}`):** Memotong inti peta jarak $D \ge 10{,}0$ lalu melakukan erosi biner berulang untuk memisahkan jembatan antarsel.
   *(M1, M2, dan M3 menjamin setiap komponen terhubung di mask foreground memiliki minimal 1 marker agar tidak ada sel terisolasi yang terhapus oleh watershed.)*
5. **Marker-Controlled Watershed & Post-processing:** Simulasi penggenangan dijalankan pada `-EDT` dalam batas `cleaned_mask`, lalu fragmen pasca-pemisahan `< 15` piksel dibuang sebelum menghitung jumlah label unik.

---

## 3. Dataset yang Dipakai (`data/`)

* **Nama Dataset:** Broad Bioimage Benchmark Collection — **BBBC005 v1**.
* **Dimensi:** $520 \times 696$ piksel (tinggi $\times$ lebar), grayscale 8-bit.
* **Protokol Sampling Terstratifikasi (`144` Citra `w2`):**
  * **Kepadatan Rendah:** $C \in \{1, 5\}$ sel per citra (`48` citra).
  * **Kepadatan Sedang:** $C \in \{27, 53\}$ sel per citra (`48` citra).
  * **Kepadatan Tinggi:** $C \in \{74, 100\}$ sel per citra (`48` citra).
  * **Tingkat Blur/Defokus:** $F \in \{1, 7, 17, 32\}$ (`36` citra per level blur).
  * Tiap kombinasi $(C, F)$ memiliki 6 replika (`s01`–`s06`). Keempat level blur untuk $(C, s)$ yang sama merupakan variasi blur dari **36 tata letak sel unik**.
* **Ground-Truth Mask (`data/masks/`):** `36` mask foreground biner pada $F_1$ (mengukur fidelitas foreground Otsu melalui IoU & Dice, bukan pemisahan sel individual).

---

## 4. Hasil Eksperimen Terkini (Setelah Perbaikan & Verifikasi)

### 4.1 Performa Global pada 144 Citra (`results/metrics_summary.csv` & `results/benchmark_comparison.csv`)

| Metode / Strategi | MAE (sel) | MAPE (%) | RMSE (sel) | Pearson $r$ | USR Neto | Rata-rata Waktu (ms) |
|---|---:|---:|---:|---:|---:|---:|
| **Baseline (Otsu)** | 34.035 | 48.56 | 48.526 | 0.3128 | 0.7854 | 32.74 |
| **M1 (Local Maxima, $r_{\min}=8$)** | **15.771** | **18.97** | **27.805** | **0.8155** | **0.3635** | 90.48 |
| **M2 ($h$-Maxima, $h=3.0$)** | 22.917 | 31.26 | 35.636 | 0.7447 | 0.5280 | 183.41 |
| **M3 (Dist. Threshold + Erosi, $n_{\text{iter}}=6$)** | 30.312 | 42.35 | 44.236 | 0.5426 | 0.6995 | 89.89 |
| *Referensi: CellProfiler (Bray et al., 2012)* | *12.618* | *38.92* | *18.781* | *0.9308* | *0.2912* | *—* |

### 4.2 Ringkasan Parameter Sensitivity Sweep (`results/parameter_sweep.csv`)
* **M1 (`r_min=5`):** Mencapai performa terbaik dari seluruh konfigurasi uji PCD (`MAE = 12.812`, `MAPE = 15.99%`, `RMSE = 24.187`, `r = 0.8308`, `OSR = 0.0125`), mendekati `MAE` CellProfiler (`12.618`) dengan `MAPE` lebih rendah (`15.99%` vs `38.92%`).
* **M2 (`h=1.0` vs `5.0`):** Menurunkan $h$ memperbaiki akurasi dari `MAE = 25.243` ($h=5$) menjadi `19.083` ($h=1$, `r = 0.7807`).
* **M3 (`n_iter=3, 6, 10`):** Menaikkan iterasi erosi menurunkan `MAE` secara bertahap dari `31.250` ($n=3$) menjadi `28.861` ($n=10$).

### 4.3 Temuan Penting Lainnya
* **Evaluasi Spasial $F_1$ (`results/spatial_summary.csv`):** Setelah bug hilangnya komponen pada M1 diperbaiki, keempat metode mencapai `mean_iou = 0.9661` dan `mean_dice = 0.9827` yang identik (validasi konsistensi mask foreground Otsu).
* **Kepadatan Ekstrem ($C = 74 \to 100$):** Prediksi rata-rata semua metode turun saat $C$ naik ke `100` (mis. M1 `50.42 → 37.88`) karena foreground Otsu menyatu hingga 66–76% area citra (*binary EDT plateau collapse*).
* **Keterbatasan Evaluasi:** Pada $C \ge 27$, masih mungkin terjadi *compensating errors* (sel tergabung dan sel terpecah yang saling meniadakan dalam jumlah akhir, seperti pada `SIMCEPImages_A07_C27_F1_s01_w2.TIF` di mana `Pred=27` muncul dari satu pasangan sel bergabung dan satu pecahan `424` px).

---

## 5. Daftar Luaran Proyek

1. **Kode Sumber & Tes (`src/`, `tests/`):**
   * `python -m unittest discover -s tests -v` (`12/12` tes lulus).
   * `python -m src.run_experiments` (reproducible 100%).
2. **Data & Grafik Evaluasi (`results/`):**
   * `metrics_summary.csv`, `metrics_detailed.csv`, `metrics_spatial_f1.csv`, `spatial_summary.csv`, `parameter_sweep.csv`, `benchmark_comparison.csv`.
   * Grafik di `results/figures/`:
     * `fig1_method_comparison_bar.png`
     * `fig2_density_analysis.png`
     * `fig3_blur_degradation.png`
     * `fig4_segmentation_examples.png`
     * `fig5_method_comparison_visual.png`
3. **Paper Ilmiah IEEE Conference (`paper/` — ditunda ke Fase 06 menunggu persetujuan)** dan **Slide Presentasi (Fase 07)**.
