# Desain Riset & Metodologi Teknis: Penghitungan Sel via Marker-Controlled Watershed pada BBBC005

**Dokumen:** Spesifikasi Riset & Desain Eksperimen (Direvisi Mengikuti Kalibrasi BBBC005 Aktual & Audit Implementasi)  
**Topik:** Analisis Pengaruh Strategi Pembentukan Marker terhadap Akurasi Marker-Controlled Watershed untuk Penghitungan Sel pada Citra Mikroskopis BBBC005  
**Institusi:** Program Studi Informatika, Universitas Sebelas Maret (UNS)

---

## 1. Pendahuluan & Landasan Teoretis

### 1.1 Masalah Pemisahan Sel Berimpitan (*Touching Cells*)
Pada citra mikroskopi fluoresensi, sel-sel biologis kerap tumbuh dalam kluster atau berdekatan sehingga batas antarsel saling menempel (*touching* atau *partially overlapping*). Segmentasi berbasis ambang biner global (*global thresholding*, misal Otsu) akan mengenali kluster sel tersebut sebagai satu komponen terhubung (*single connected component*). Akibatnya, penghitungan jumlah sel menghasilkan galat negatif yang signifikan (*severe under-counting*).

### 1.2 Formulasi Matematis Algoritma

#### A. Pra-pemrosesan Citra
Citra 8-bit grayscale $I_{\text{uint8}} \in [0, 255]$ dikonversi ke skala ternormalisasi $I \in [0, 1]$ (`float64`), lalu dihaluskan dengan filter Gaussian 2D ($\sigma = 1{,}0$):
$$G(x, y) = \frac{1}{2\pi\sigma^2} \exp\left(-\frac{x^2 + y^2}{2\sigma^2}\right)$$
*Contrast stretching* berbasis persentil (2%–98%) tersedia sebagai opsi modul (`apply_stretching=False` secara default agar distribusi intensitas asli tetap terjaga sebelum ambang Otsu).

#### B. Otsu Global Thresholding (1979)
Memisahkan intensitas piksel citra menjadi dua kelas (latar belakang $C_0$ dengan ambang $\le t$ dan latar depan $C_1$ dengan ambang $> t$) dengan memaksimalkan variansi antarkelas:
$$\sigma_B^2(t) = \omega_0(t) \omega_1(t) [\mu_0(t) - \mu_1(t)]^2$$
Nilai ambang optimal $t^*$ adalah $t^* = \arg\max_t \sigma_B^2(t)$, menghasilkan mask biner $B(x, y) = \mathbb{I}[I_{\text{prep}}(x, y) > t^*]$.

#### C. Operasi Morfologi Pembersihan
Mask biner awal $B(x, y)$ dibersihkan secara deterministik dengan urutan:
1. **Opening:** $B \circ K = (B \ominus K) \oplus K$ dengan elemen penstruktur piringan (*disk*) berjari-jari $r_{\text{open}} = 2$ piksel untuk menghapus bintik derau latar.
2. **Closing (opsional):** $B \bullet K = (B \oplus K) \ominus K$ (default `closing_radius = 0`, karena *closing* berisiko menjembatani celah sempit antarsel yang berdekatan).
3. **Binary Hole Filling:** Menutup lubang intra-seluler.
4. **Area Filtering:** Menghapus komponen terhubung berluas $< 15$ piksel.

#### D. Transformasi Jarak Euclidean (*Euclidean Distance Transform* / EDT)
Untuk setiap piksel latar depan $p = (x, y) \in \text{Foreground}$, jarak Euclidean minimum ke piksel latar belakang terdekat $q = (u, v) \in \text{Background}$ dihitung sebagai:
$$D(p) = \min_{q \in \text{Background}} \sqrt{(x - u)^2 + (y - v)^2}$$

#### E. Tiga Strategi Pembentukan Marker
Seluruh strategi menggunakan citra, mask bersih, dan peta jarak $D$ yang identik, serta menjamin setiap komponen terhubung foreground memiliki minimal satu marker pada titik maksimum $D$ komponennya (`_ensure_component_markers`) agar sel terisolasi atau sel kecil tidak terhapus saat watershed:

1. **Strategi M1 — Local Maxima Peak Finding:**
   Mendeteksi puncak lokal pada peta jarak $D(p)$ dengan jarak supresi minimum antarpuncak $r_{\min} \in \{5, 8, 12\}$ (default `8`), ambang jarak absolut $T_{\text{dist}} = 2{,}0$ piksel, dan `exclude_border=False`:
   $$M_1 = \left\{ p \mid D(p) = \max_{q \in \mathcal{N}_{r_{\min}}(p)} D(q) \text{ dan } D(p) \ge T_{\text{dist}} \right\}$$
   *(Catatan kalibrasi: ambang absolut menggantikan ambang relatif global agar kluster padat dengan $\max(D)$ besar tidak menghapus sel terisolasi kecil di bagian lain citra.)*

2. **Strategi M2 — $h$-Maxima Transform (Peak Suppression):**
   Memanfaatkan rekonstruksi dilasi geodesik $\mathcal{R}_D^\delta(D - h)$ (Vincent, 1993) untuk mengekstrak *h-dome* dan menekan puncak dengan ketinggian relatif $< h$, dengan $h \in \{1{,}0;\ 3{,}0;\ 5{,}0\}$ (default `3.0`):
   $$\text{HMAX}_h(D) = \text{RegionalMaxima}\big(D - \mathcal{R}_D^\delta(D - h)\big)$$
   Pelabelan marker memakai **8-konektivitas** agar plateau diagonal tetap menjadi satu marker tunggal, disertai *fallback* komponen untuk sel kecil dengan $\max D \le h$.

3. **Strategi M3 — Distance Thresholding & Morphological Erosion:**
   Mengekstrak inti sel pada peta jarak dengan ambang piksel tetap $D_{\text{thresh}} = 10{,}0$ px agar sel di pinggir kluster padat tidak terhapus oleh maksimum global kluster lain, diikuti erosi morfologi biner $n_{\text{iter}} \in \{3, 6, 10\}$ kali (default `6`) dan pelabelan 8-konektivitas:
   $$B_{\text{core}} = \{ p \in \text{Foreground} \mid D(p) \ge D_{\text{thresh}} \}, \quad M_3 = \text{Label}\big(B_{\text{core}} \ominus^n K\big)$$

#### F. Marker-Controlled Watershed & Pasca-pemrosesan
Fungsi topografi dibentuk dari inversi peta jarak $g(p) = -D(p)$ dan dibatasi hanya di dalam `cleaned_mask` (`skimage.segmentation.watershed`). Fragmen pasca-watershed dengan luas $< 15$ piksel dihapus (`min_area = 15`) sebelum menghitung jumlah label unik non-nol sebagai prediksi jumlah sel.

---

## 2. Dataset Benchmark: BBBC005 v1

### 2.1 Spesifikasi Arsip Resmi
- **Sumber:** Broad Bioimage Benchmark Collection — **BBBC005 v1** (Ljosa et al., 2012; simulator SIMCEP oleh Lehmussola et al., 2007).
- **Dimensi & Tipe:** $520 \times 696$ piksel (tinggi $\times$ lebar), grayscale 8-bit (`uint8`).
- **Variasi Aktual pada Arsip (`BBBC005_v1_images.zip`, 19.200 citra):**
  - 24 nilai diskrit jumlah sel $C \in \{1, 5, 10, 14, 18, 23, 27, 31, 35, 40, 44, 48, 53, 57, 61, 66, 70, 74, 78, 83, 87, 91, 96, 100\}$.
  - 16 nilai diskrit tingkat kekaburan (*defocus blur*): $F \in \{1, 4, 7, 10, 14, 17, 20, 23, 26, 29, 32, 35, 39, 42, 45, 48\}$.
  - 2 kanal: `w1` (*cell body*) dan `w2` (*nuclei stain*, kanal utama proyek ini).
  - *(Catatan revisi dari draf Fase 03 awal: nilai $F_8$ dan $F_{16}$ tidak tersedia pada arsip resmi BBBC005, sehingga protokol dikalibrasi menjadi $F_7$ dan $F_{17}$.)*
- **Format Penamaan File Aktual:**
  Contoh: `SIMCEPImages_A07_C27_F1_s01_w2.TIF` (`C27`: ground-truth 27 sel, `F1`: blur fokus 1, `s01`: sampel ke-1, `w2`: kanal inti sel).

### 2.2 Protokol Stratified Sampling Aktual (`data/`, 144 Citra)
Untuk efisiensi eksekusi deterministik pada CPU tanpa mengunduh/memproses seluruh 1,88 GB:
1. **Strata Kepadatan Sel ($C$):**
   - Rendah: $C \in \{1, 5\}$ (48 citra)
   - Sedang: $C \in \{27, 53\}$ (48 citra)
   - Tinggi: $C \in \{74, 100\}$ (48 citra)
2. **Variasi Defokus Optik ($F$):** $F \in \{1, 7, 17, 32\}$ (masing-masing 36 citra).
3. **Replika Sampel:** `s01`–`s06` per kombinasi $(C, F)$.
   - **Catatan Desain Statistik Penting:** Berdasarkan korelasi piksel lintas $F$ ($r \ge 0{,}9347$), keempat level blur pada $(C, s)$ yang sama merupakan rendering kabur dari **tata letak sel sintetis yang sama**. Dengan demikian, 144 citra uji merepresentasikan **36 tata letak sel unik $\times$ 4 kondisi pengaburan berpasangan (*repeated measures*)**.
4. **Subset Ground-Truth Mask (`data/masks/`):** 36 file mask khusus kondisi fokus tajam ($F_1$), berupa **binary foreground/background mask** (`0/255`), bukan *instance mask* per sel individu.

---

## 3. Arsitektur Perangkat Lunak Aktual (`src/` & `tests/`)

```text
PCD_PROJECT/
├── IDEA.md
├── AGENTS.MD
├── README.md
├── PROJECT_HANDOFF.md
├── requirements.txt
├── docs/
│   ├── 8. Penjelasan Final Project.pptx
│   ├── Dokumen_Perencanaan_Proyek_PCD_Cell_Counting.pdf
│   ├── PROJECT_PLAN.md
│   ├── detail_proyek.md
│   ├── research_design_cell_counting.md
│   └── contoh/
├── research/
│   ├── dataset/
│   │   └── BBBC005_results_bray.csv
│   └── paper_rujukan/
├── data/
│   ├── images/              # 144 citra w2 terstratifikasi
│   └── masks/               # 36 binary foreground masks F1
├── src/
│   ├── __init__.py
│   ├── dataset.py           # Parser BBBC005, filter strata, ekstraktor ZIP, loader
│   ├── download_subset.py   # Ekstraktor selektif subset ke data/
│   ├── preprocessing.py     # Gaussian filter & percentile contrast stretching
│   ├── baseline.py          # Otsu thresholding, morfologi cleanup, baseline CC
│   ├── markers.py           # EDT, M1 (Local Maxima), M2 (h-Maxima), M3 (Dist + Erosi)
│   ├── watershed.py         # Inverted EDT watershed & filter area min_area
│   ├── metrics.py           # MAE, MAPE, RMSE, Pearson r, OSR/USR neto, IoU, Dice
│   ├── visualizer.py        # Plot perbandingan, densitas, blur, tahapan & kolase
│   └── run_experiments.py   # Runner eksperimen batch, parameter sweep & benchmark
├── tests/
│   └── test_pipeline.py     # 12 unit & regression tests
└── results/                 # CSV kuantitatif & figur PNG
```

---

## 4. Matriks Eksperimen & Metrik Evaluasi

### 4.1 Matriks Metode & Parameter Sweep
1. **Metode 0 (Baseline):** Otsu Thresholding $\rightarrow$ Morfologi $\rightarrow$ Connected Components Labeling.
2. **Metode 1 (MCW - M1):** Otsu $\rightarrow$ EDT $\rightarrow$ Local Maxima (`r_min` $\in \{5, 8, 12\}$) $\rightarrow$ Watershed.
3. **Metode 2 (MCW - M2):** Otsu $\rightarrow$ EDT $\rightarrow$ $h$-Maxima (`h` $\in \{1{,}0;\ 3{,}0;\ 5{,}0\}$) $\rightarrow$ Watershed.
4. **Metode 3 (MCW - M3):** Otsu $\rightarrow$ EDT $\rightarrow$ Distance Threshold (`10.0` px) + Erosi (`n_iter` $\in \{3, 6, 10\}$) $\rightarrow$ Watershed.
5. **Pembanding Eksternal:** Hasil CellProfiler (Bray et al., 2012) dari `BBBC005_results_bray.csv` pada 144 citra yang sama.

### 4.2 Formula Metrik & Batasan Evaluasi
- **MAE, MAPE ($y_i > 0$), RMSE, Pearson $r$** dihitung dari jumlah sel terprediksi $\hat{y}_i$ vs ground truth $y_i$.
- **Rasio Galat Hitung Neto per Citra (OSR & USR):**
  $$\text{OSR} = \frac{\sum_{i=1}^N \max(0, \hat{y}_i - y_i)}{\sum_{i=1}^N y_i}, \quad \text{USR} = \frac{\sum_{i=1}^N \max(0, y_i - \hat{y}_i)}{\sum_{i=1}^N y_i}$$
- **IoU & Dice pada Subset Mask $F_1$:**
  $$\text{IoU} = \frac{|S_{\text{pred}} \cap S_{\text{gt}}|}{|S_{\text{pred}} \cup S_{\text{gt}}|}, \quad \text{Dice} = \frac{2 |S_{\text{pred}} \cap S_{\text{gt}}|}{|S_{\text{pred}}| + |S_{\text{gt}}|}$$

---

## 5. Batasan Penelitian & Antisipasi Pertanyaan Reviewer

| Aspek / Pertanyaan Reviewer | Penjelasan & Bukti Empiris |
|---|---|
| *Mengapa tidak memakai U-Net atau Cellpose?* | Proyek menguji batas metode deterministik klasik sesuai kontrak kuliah PCD. Metode klasik transparan secara matematis, tidak memerlukan data latih, dan berjalan cepat di CPU (`~33–183 ms/citra`). |
| *Apakah IoU/Dice membuktikan pemisahan sel individual?* | **Tidak.** Mask resmi BBBC005 hanya berupa *foreground/background mask* biner. Oleh karena itu, IoU/Dice mengukur fidelitas segmentasi foreground Otsu (`0,9661` / `0,9827` pada keempat metode), bukan ketepatan batas antarsel. |
| *Apakah jumlah prediksi tepat berarti nol kesalahan pemisahan?* | **Tidak selalu.** Pada kepadatan sedang–tinggi ($C \ge 27$), dapat terjadi *compensating errors* (misal pada `A07_C27_F1_s01`, satu pasangan sel menyatu `[-1]` terkompensasi oleh satu pecahan sel `[+1]`, menghasilkan prediksi total tepat `27`). |
| *Mengapa performa turun drastis pada $C \in \{74, 100\}$?* | Pada kepadatan tinggi, mask foreground Otsu menyatu hingga $>66\%$ luas citra menjadi beberapa gumpalan raksasa sehingga peta jarak biner (EDT) kehilangan lekukan batas internal (*binary EDT plateau collapse*). |
| *Mengapa performa turun pada blur $F_{32}$?* | Defokus berat memperlebar profil intensitas dan mengaburkan gradien tepi sel, menyebabkan mask Otsu melebar/melebur dan meratakan puncak EDT. |
