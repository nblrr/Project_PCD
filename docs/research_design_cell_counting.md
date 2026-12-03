# Desain Riset & Metodologi Teknis: Penghitungan Sel via Marker-Controlled Watershed pada BBBC005

> **Dokumen Tunggal Referensi Riset, Kepatuhan Akademik, & Spesifikasi Metodologi**  
> **Judul Penelitian:** *Analisis Pengaruh Strategi Pembentukan Marker terhadap Akurasi Marker-Controlled Watershed untuk Penghitungan Sel pada Citra Mikroskopis BBBC005*  
> **Institusi:** Program Studi Informatika, Fakultas Teknologi Informasi dan Sains Data, Universitas Sebelas Maret (UNS)  
> **Dosen Pengampu / Penilai:** Heri Prasetyo & Herdito Ibnu Dewangkoro  

---

## 1. Tujuan, Rumusan Masalah, & Kepatuhan Aturan Dosen

### 1.1 Latar Belakang & Rumusan Masalah (*Research Questions*)
Pada citra mikroskopi fluoresensi, sel-sel biologis kerap tumbuh saling bersentuhan atau bertumpang-tindih sebagian (*touching/overlapping cells*). Segmentasi berbasis ambang biner global (*global thresholding*, seperti metode Otsu) membaca kluster sel yang menempel sebagai satu komponen terhubung (*single connected component*), sehingga memicu kesalahan hitung negatif yang berat (*severe under-counting*). Sebaliknya, algoritma *watershed* tanpa pengendalian benih (*marker*) rentan terhadap *over-segmentation* akibat riak tepi dan puncak semu pada peta jarak, sedangkan variasi *defocus blur* semakin mengaburkan lekukan batas antarsel.

Penelitian ini menjawab tiga pertanyaan penelitian (*research questions*):
1. **RQ1:** Sejauh mana metode *Marker-Controlled Watershed* mampu mereduksi kesalahan penghitungan (*counting error*) dibandingkan metode *baseline* (Otsu + Connected Components) pada citra sel dengan tingkat kepadatan rendah, sedang, hingga tinggi?
2. **RQ2:** Bagaimana perbandingan performa dan sensitivitas parameter antara strategi pembentukan marker berbasis *Distance Transform Local Maxima* (**M1**), *$h$-maxima transform* (**M2**), dan *distance thresholding + morphological erosion* (**M3**) dalam menekan *over-segmentation* maupun *under-segmentation*?
3. **RQ3:** Bagaimana ketahanan (*robustness*) masing-masing strategi segmentasi terhadap degradasi fokus optik (*defocus blur* $F \in \{1, 7, 17, 32\}$)?

### 1.2 Kepatuhan Ketentuan Resmi Perkuliahan (`docs/8. Penjelasan Final Project.pptx`)
| Persyaratan Dosen | Kesesuaian dalam Proyek Ini |
|---|---|
| **Ranah PCD Klasik** | Berfokus penuh pada domain Pengolahan Citra Digital klasik: filter Gaussian 2D, binerisasi Otsu, morfologi matematis, *Euclidean Distance Transform* (EDT), ekstraksi marker, dan *marker-controlled watershed*. |
| **Strict Non-Deep Learning** | **Tidak menggunakan deep learning maupun transfer learning** (tanpa CNN, U-Net, YOLO, Mask R-CNN, ViT, VGG, ResNet, MobileNet). Seluruh pipeline deterministik dan transparan secara matematis. |
| **Kapasitas Sarjana (S1)** | Dirancang untuk tim 4 mahasiswa (`A1`–`A4`) dan berjalan cepat di CPU standar tanpa GPU (`~33–183 ms/citra`). |
| **Strategi Riset** | Analisis komparatif (*Method Extension & Parameter Sensitivity*): membandingkan Baseline vs M1–M3 di bawah variasi kepadatan dan blur, ditambah *parameter sweep* (10 konfigurasi), tolok ukur eksternal CellProfiler, serta analisis kegagalan empiris. |
| **Target Artikel Ilmiah** | Format IEEE Conference A4 dua kolom (`.docx`), Bahasa Indonesia formal baku, abstrak dwibahasa (ID & EN), ditargetkan ke Jurnal ITSMART (`paper/paper_ieee_bbbc005.docx`). |

---

## 2. Alur Pipeline & Formulasi Matematis (`src/`)

```text
Citra Input BBBC005 Kanal w2 (520 x 696, Grayscale uint8 -> float64 [0, 1])
         │
         ▼
[1. Preprocessing — src/preprocessing.py]
├── Gaussian Filter 2D isotropik (sigma = 1.0)
└── Contrast Stretching opsional (persentil 2%–98%, default False)
         │
         ▼
[2. Foreground Segmentation — src/baseline.py]
├── Global Otsu Thresholding -> Mask Biner Awal (I > t*)
└── Morfologi: Opening (disk r=2) -> Closing opsional (default r=0)
    -> Binary Hole Filling -> Area Filter (min_area = 15 px)
         │
         ├───────────────────────────────────────────┐
         │ (Jalur Baseline)                          │ (Jalur Marker-Controlled Watershed)
         ▼                                           ▼
[Baseline]                                  [3. Euclidean Distance Transform — src/markers.py]
└── Connected Components (ndi.label)        └── D(p) = min_{q ∈ BG} ||p - q||_2
         │                                           │
         ▼                                           ▼
   Prediksi Count                           [4. Ekstraksi Marker — src/markers.py]
                                            ├── M1: Local Maxima (r_min, T_abs=2.0, border=True)
                                            ├── M2: h-Maxima (h, pelabelan 8-konektivitas)
                                            └── M3: Dist. Threshold (>= 10.0) + Erosi (n_iter)
                                                *(Semua menjamin >= 1 marker per komponen)*
                                                          │
                                                          ▼
                                            [5. Marker-Controlled Watershed — src/watershed.py]
                                            ├── Topografi: -D(p) dalam batas foreground mask
                                            ├── Flooding terpandu marker (skimage watershed)
                                            └── Filter fragmen pasca-watershed (< 15 px)
                                                          │
                                                          ▼
                                               Prediksi Count & Label Akhir
```

### 2.1 Pra-pemrosesan (`src/preprocessing.py`)
Citra 8-bit keabuan dinormalisasi ke rentang `float64 [0, 1]`, lalu diperhalus memakai filter Gaussian 2D ($\sigma = 1{,}0$ piksel):
$$G(x, y) = \frac{1}{2\pi\sigma^2} \exp\left(-\frac{x^2 + y^2}{2\sigma^2}\right)$$
*Contrast stretching* persentil (2%–98%) tersedia sebagai opsi modul (`apply_stretching=False` secara baku agar skala intensitas relatif antarlevel blur tetap terjaga).

### 2.2 Segmentasi Otsu & Pembersihan Morfologi (`src/baseline.py`)
Ambang global optimal $t^*$ memaksimalkan variansi antarkelas (Otsu, 1979):
$$\sigma_B^2(t) = \omega_0(t)\omega_1(t)[\mu_0(t) - \mu_1(t)]^2, \quad t^* = \arg\max_t \sigma_B^2(t)$$
Mask biner awal $B(x, y) = \mathbb{I}[I_{\text{prep}}(x, y) > t^*]$ dibersihkan secara deterministik dengan urutan:
1. **Opening:** $B \circ K = (B \ominus K) \oplus K$ dengan elemen penstruktur *disk* berjari-jari $r_{\text{open}} = 2$ piksel.
2. **Closing (opsional):** $B \bullet K$ (`closing_radius = 0` secara baku karena rongga sel sudah ditutup oleh *hole filling*, sedangkan *closing* berisiko menjembatani celah sempit antarsel berdekatan).
3. **Binary Hole Filling:** menutup lubang intra-seluler (`scipy.ndimage.binary_fill_holes`).
4. **Area Filtering:** membuang komponen terhubung berluas $< 15$ piksel (`min_area = 15`).

Pada jalur **Baseline**, mask bersih langsung dilabeli menggunakan `scipy.ndimage.label` (4-konektivitas) tanpa pemisahan *watershed*.

### 2.3 Transformasi Jarak Euclidean & Tiga Strategi Marker (`src/markers.py`)
Untuk seluruh metode *watershed*, mask foreground bersih yang identik diubah menjadi peta jarak Euclidean (EDT):
$$D(p) = \min_{q \in \text{Background}} \|p - q\|_2$$
Ketiga strategi dilengkapi fungsi penjaminan komponen (`_ensure_component_markers`) sehingga setiap komponen terhubung di mask foreground memiliki minimal satu marker pada piksel dengan nilai $D(p)$ maksimum (mencegah hilangnya sel terisolasi atau sel kecil):
1. **Strategi M1 — Local Maxima Peak Finding:**  
   Mendeteksi puncak lokal dengan jarak minimum antarpuncak $r_{\min} \in \{5, 8, 12\}$ (default `8`), ambang absolut $T_{\text{abs}} = 2{,}0$ piksel, dan `exclude_border=False`:
   $$M_1 = \left\{ p \mid D(p) = \max_{q \in \mathcal{N}_{r_{\min}}(p)} D(q) \;\land\; D(p) \ge T_{\text{abs}} \right\}$$
   *(Pemakaian ambang absolut mencegah kluster padat dengan $\max(D)$ besar menyingkirkan sel kecil terisolasi di area lain citra.)*
2. **Strategi M2 — $h$-Maxima Transform (Peak Suppression):**  
   Menerapkan rekonstruksi dilasi geodesik $\mathcal{R}_D^\delta(D - h)$ (Vincent, 1993) dengan kedalaman supresi $h \in \{1{,}0;\ 3{,}0;\ 5{,}0\}$ (default `3.0`), dilanjutkan pelabelan **8-konektivitas** agar *plateau* diagonal tidak terbelah menjadi dua benih semu:
   $$M_2 = \text{RegionalMaxima}\big(D - \mathcal{R}_D^\delta(D - h)\big)$$
3. **Strategi M3 — Distance Thresholding & Morphological Erosion:**  
   Mengekstrak inti peta jarak pada ambang $D(p) \ge 10{,}0$ piksel lalu melakukan erosi biner berulang sebanyak $n_{\text{iter}} \in \{3, 6, 10\}$ (default `6`) sebelum pelabelan 8-konektivitas:
   $$M_3 = \text{Label}\big(\{ p \mid D(p) \ge 10{,}0 \} \ominus^{n_{\text{iter}}} K\big)$$

### 2.4 Marker-Controlled Watershed & Pasca-pemrosesan (`src/watershed.py`)
Algoritma *watershed* berbasis simulasi perendaman (Vincent & Soille, 1991) dijalankan pada fungsi topografi inversi $g(p) = -D(p)$ dan dibatasi di dalam `cleaned_mask` (`skimage.segmentation.watershed`). Fragmen hasil pemisahan yang luasnya $< 15$ piksel (`min_area = 15`) dihapus sebelum menghitung jumlah label unik bukan nol sebagai prediksi jumlah sel $\hat{y}_i$.

---

## 3. Dataset Benchmark BBBC005 v1 & Protokol Sampling

- **Sumber:** Broad Bioimage Benchmark Collection — **BBBC005 v1** (Ljosa et al., 2012; simulator SIMCEP oleh Lehmussola et al., 2007).
- **Arsip Resmi (`research/dataset/BBBC005_v1_images.zip` & `BBBC005_v1_ground_truth.zip`):**
  - `19.200` citra sintetis berdimensi $520 \times 696$ piksel (grayscale 8-bit), mencakup `24` nilai diskrit jumlah sel ($C \in \{1 \dots 100\}$), `16` level defokus fokus diskrit ($F \in \{1, 4, 7, 10, 14, 17, 20, 23, 26, 29, 32, 35, 39, 42, 45, 48\}$), `25` replika (`s01`–`s25`), dan `2` kanal (`w1` badan sel, `w2` inti sel).
  - `BBBC005_v1_ground_truth.zip` memuat `2.400` berkas `.TIF` khusus $F_1$ (`1.200` mask unik `600 w1 + 600 w2` di dalam dua subfolder duplikat).
  - *(Catatan kalibrasi dari draf awal: nilai $F_8$ dan $F_{16}$ tidak ada di arsip BBBC005; nilai diskrit aktual terdekat yang dipakai adalah $F_7$ dan $F_{17}$.)*
- **Subset Terstratifikasi Lokal (`data/`, 144 Citra `w2` + 36 Mask `F1`):**
  - **Strata Kepadatan:** Rendah $C \in \{1, 5\}$ (`48` citra), Sedang $C \in \{27, 53\}$ (`48` citra), Tinggi $C \in \{74, 100\}$ (`48` citra).
  - **Variasi Defokus Optik:** $F \in \{1, 7, 17, 32\}$ (`36` citra per level).
  - **Replika & Struktur Berpasangan:** `s01`–`s06` per kombinasi $(C, F)$. Korelasi piksel lintas $F$ terhadap $F_1$ sangat tinggi ($r \in [0{,}9347;\ 0{,}9991]$), membuktikan 144 citra uji merupakan **36 tata letak sel unik $\times$ 4 kondisi pengaburan berpasangan**.
  - **Ground Truth:** Jumlah sel eksak diekstrak secara deterministik dari nama berkas (mis. `SIMCEPImages_A07_C27_F1_s01_w2.TIF`) dan diverifikasi terhadap `research/dataset/BBBC005_results_bray.csv`. Mask di `data/masks/` hanya tersedia pada $F_1$ dan berupa *binary foreground/background mask*, bukan *instance mask*.

---

## 4. Matriks Eksperimen, Metrik, & Batasan Penelitian

### 4.1 Empat Eksperimen Utama (`src/run_experiments.py`)
1. **Eksperimen 1 (Performa Global & Benchmark Eksternal):** Baseline vs M1 (`r_min=8`), M2 (`h=3.0`), dan M3 (`n_iter=6`) pada 144 citra serta perbandingan terhadap hasil CellProfiler (Bray et al., 2012) dari `BBBC005_results_bray.csv`.
2. **Eksperimen 2 (Analisis Kepadatan & Parameter Sensitivity Sweep):** Evaluasi strata kepadatan serta sapuan parameter 10 konfigurasi ($r_{\min} \in \{5, 8, 12\}$, $h \in \{1, 3, 5\}$, $n_{\text{iter}} \in \{3, 6, 10\}$).
3. **Eksperimen 3 (Ketahanan Defokus Optik):** Analisis degradasi akurasi dari $F = 1$ hingga $F = 32$.
4. **Eksperimen 4 (Evaluasi Spasial Foreground $F_1$):** Pengukuran IoU dan koefisien Dice pada 36 citra $F_1$.

### 4.2 Formula Metrik (`src/metrics.py`)
- **Penghitungan Sel:** MAE, MAPE ($y_i > 0$), RMSE, korelasi Pearson ($r$), dan rasio galat hitung neto tingkat citra:
  $$\text{OSR} = \frac{\sum_{i=1}^N \max(0, \hat{y}_i - y_i)}{\sum_{i=1}^N y_i}, \quad \text{USR} = \frac{\sum_{i=1}^N \max(0, y_i - \hat{y}_i)}{\sum_{i=1}^N y_i}$$
- **Segmentasi Foreground ($F_1$):**
  $$\text{IoU} = \frac{|S_{\text{pred}} \cap S_{\text{gt}}|}{|S_{\text{pred}} \cup S_{\text{gt}}|}, \quad \text{Dice} = \frac{2|S_{\text{pred}} \cap S_{\text{gt}}|}{|S_{\text{pred}}| + |S_{\text{gt}}|}$$

### 4.3 Batasan Metodologis & Catatan Eksperimental Penting
| Aspek / Pertanyaan Reviewer | Penjelasan & Bukti Empiris Terverifikasi |
|---|---|
| *Mengapa tidak memakai U-Net atau Cellpose?* | Kontrak perkuliahan PCD mewajibkan pendekatan klasik non-DL yang deterministik, transparan secara matematis, bebas data latih, dan ringan pada CPU (`~33–183 ms/citra`). |
| *Apakah IoU/Dice membuktikan pemisahan sel individual?* | **Tidak.** Mask resmi BBBC005 hanya *foreground/background* biner pada $F_1$, sehingga IoU/Dice (`0,9661` / `0,9827` pada keempat metode) mengukur fidelitas foreground Otsu, bukan batas instans antarsel. |
| *Apakah prediksi tepat menjamin pemisahan 1-to-1?* | **Tidak selalu.** Pada kepadatan $C \ge 27$ dapat terjadi *compensating errors* (misal pada `SIMCEPImages_A07_C27_F1_s01_w2.TIF`, M1 mencatat `Pred=27` karena satu kluster `6.867` px gagal terpisah `[-1]` terkompensasi satu pecahan `424` px `[+1]`). |
| *Mengapa performa kolaps pada $C \in \{74, 100\}$?* | Pada $C=74$ dan $C=100$, foreground Otsu menyatu hingga `50,40%` dan `69,00%` (rentang `64,26%–76,74%`) luas citra sehingga puncak internal EDT biner menghilang (*binary EDT plateau collapse*). Pengujian cepat alternatif topografi `-intensity` naif (`sigma=2.0, r_min=5`) justru memicu *over-segmentation* berat (`OSR = 2,03`, `MAE = 88,29`) akibat tekstur intra-seluler SIMCEP, sehingga `-EDT` dipertahankan. |
| *Mengapa tidak menganggap 144 citra sepenuhnya independen?* | Ke-144 citra berasal dari **36 tata letak sel unik** yang diburamkan ulang pada 4 level $F$ (*repeated measures*). |

---

## 5. Rujukan Utama Terverifikasi

1. **V. Ljosa, K. L. Sokolnicki, & A. E. Carpenter (2012).** *Annotated high-throughput microscopy image sets for validation.* Nature Methods, 9(7), 637. DOI: `10.1038/nmeth.2083`.
2. **M.-A. Bray, A. N. Fraser, T. P. Hasaka, & A. E. Carpenter (2012).** *Workflow and metrics for image quality control in large-scale high-content screens.* Journal of Biomolecular Screening, 17(2), 266–274. DOI: `10.1177/1087057111420292`.
3. **N. Otsu (1979).** *A threshold selection method from gray-level histograms.* IEEE Trans. Syst., Man, Cybern., 9(1), 62–66. DOI: `10.1109/TSMC.1979.4310076`.
4. **L. Vincent & P. Soille (1991).** *Watersheds in digital spaces: an efficient algorithm based on immersion simulations.* IEEE Trans. Pattern Anal. Mach. Intell., 13(6), 583–598. DOI: `10.1109/34.87344`.
5. **L. Vincent (1993).** *Morphological grayscale reconstruction in image analysis: applications and efficient algorithms.* IEEE Trans. Image Process., 2(2), 176–201. DOI: `10.1109/83.217222`.
6. **R. C. Gonzalez & R. E. Woods (2018).** *Digital Image Processing*, 4th ed. Pearson.
7. **A. Lehmussola, P. Ruusuvuori, J. Selinummi, H. Huttunen, & O. Yli-Harja (2007).** *Computational framework for simulating fluorescence microscope images with cell populations.* IEEE Trans. Med. Imaging, 26(7), 1010–1016. DOI: `10.1109/TMI.2007.896925`.
