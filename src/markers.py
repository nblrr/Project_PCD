"""Modul Strategi Pembentukan Marker
Penanggung Jawab: Anggota 3 (A3 - Marker & Watershed Engineer)

Fungsi:
1. Menghitung Euclidean Distance Transform (EDT).
2. Strategi M1: Local Maxima Peak Finding (parameter: r_min).
3. Strategi M2: h-Maxima Transform / Peak Suppression (parameter: h).
4. Strategi M3: Distance Thresholding & Morphological Erosion (parameter: n_iter).
"""

from typing import Optional, Tuple
import numpy as np
import scipy.ndimage as ndi
from skimage.feature import peak_local_max
from skimage.morphology import h_maxima


def compute_distance_transform(binary_mask: np.ndarray) -> np.ndarray:
    """Menghitung Euclidean Distance Transform (EDT) pada foreground mask.

    Rumus: D(p) = min_{q in Background} ||p - q||_2
    Nilai puncak lokal merupakan kandidat pusat geometris objek pada mask biner.
    """
    return ndi.distance_transform_edt(binary_mask)


def _ensure_component_markers(
    markers: np.ndarray,
    fg_mask: np.ndarray,
    distance_map: np.ndarray,
) -> Tuple[np.ndarray, int]:
    """Memastikan setiap komponen 4-terhubung di fg_mask memiliki minimal 1 marker."""
    out = markers.astype(np.int32, copy=True)
    fg = fg_mask > 0
    if not np.any(fg):
        return out, 0

    cc, num_cc = ndi.label(fg)
    next_id = int(out.max()) + 1
    for comp_id in range(1, num_cc + 1):
        comp_mask = cc == comp_id
        if not np.any(out[comp_mask] > 0):
            masked_dist = np.where(comp_mask, distance_map, -1.0)
            r, c = np.unravel_index(np.argmax(masked_dist), distance_map.shape)
            out[r, c] = next_id
            next_id += 1

    unique_markers = np.unique(out)
    num_markers = int(np.sum(unique_markers != 0))
    return out, num_markers


def marker_strategy_m1_local_maxima(
    distance_map: np.ndarray,
    min_distance: int = 8,
    threshold_abs: float = 2.0,
    threshold_rel: Optional[float] = None,
    exclude_border: bool = False,
    mask: Optional[np.ndarray] = None,
) -> Tuple[np.ndarray, int]:
    """Strategi M1: Deteksi puncak lokal langsung pada peta jarak EDT.

    Menggunakan jendela persegi metrik Chebyshev berjari-jari min_distance
    (ukuran 2*r_min + 1 per sumbu), pertidaksamaan ketat D(p) > threshold_abs
    sesuai implementasi skimage.feature.peak_local_max, seleksi antarpuncak
    dengan jarak minimum r_min, exclude_border=False, serta jaminan >=1 marker
    per komponen 4-terhubung pada mask latar depan.

    Args:
        distance_map: Peta jarak Euclidean.
        min_distance: Jarak minimum supresi antarpuncak dalam metrik Chebyshev.
        threshold_abs: Ambang jarak minimum absolut ketat D(p) > threshold_abs (piksel).
        threshold_rel: Ambang relatif opsional terhadap max(distance_map).
        exclude_border: Abaikan puncak di dekat tepi citra (default False).
        mask: Mask biner foreground opsional untuk menjamin >=1 marker/komponen.
    Returns:
        markers: Array integer berisi label unik untuk setiap benih marker.
        num_markers: Jumlah marker yang terdeteksi.
    """
    fg_mask = (mask > 0) if mask is not None else (distance_map > 0)
    if not np.any(fg_mask):
        return np.zeros(distance_map.shape, dtype=np.int32), 0

    coordinates = peak_local_max(
        distance_map,
        min_distance=min_distance,
        threshold_abs=threshold_abs,
        threshold_rel=threshold_rel,
        exclude_border=exclude_border,
        labels=fg_mask.astype(np.int32),
    )
    markers = np.zeros(distance_map.shape, dtype=np.int32)
    for idx, (r, c) in enumerate(coordinates, start=1):
        markers[r, c] = idx
    return _ensure_component_markers(markers, fg_mask, distance_map)


def marker_strategy_m2_h_maxima(
    distance_map: np.ndarray,
    h: float = 3.0,
    mask: Optional[np.ndarray] = None,
) -> Tuple[np.ndarray, int]:
    """Strategi M2: h-Maxima Transform berbasis rekonstruksi dilasi geodesik.

    Memanggil skimage.morphology.h_maxima(distance_map, h) yang menghitung
    masker biner B_h(p) = 1[D(p) - R^delta_D(D - h - eps_D)(p) >= h] untuk
    0 < h <= max(D) - min(D), dengan koreksi resolusi numerik float64
    eps_D(p) = 2 * finfo(float64).resolution * |D(p)| (dan B_h = 0 jika h
    melebihi rentang D). Komponen B_h dilabeli dengan 8-konektivitas, lalu
    ditambahkan satu marker cadangan per komponen latar depan tanpa marker.

    Args:
        distance_map: Peta jarak Euclidean (float64).
        h: Ketinggian ambang supresi puncak (divariasikan {1.0, 3.0, 5.0}).
        mask: Mask biner foreground opsional agar komponen kecil (EDT <= h) tetap terjaga.
    Returns:
        markers: Array integer berlabel unik.
        num_markers: Jumlah marker terdeteksi.
    """
    fg_mask = (mask > 0) if mask is not None else (distance_map > 0)
    if not np.any(fg_mask):
        return np.zeros(distance_map.shape, dtype=np.int32), 0

    h_max = h_maxima(distance_map, h=h)
    markers, _ = ndi.label(h_max, structure=np.ones((3, 3), dtype=int))
    return _ensure_component_markers(markers, fg_mask, distance_map)


def marker_strategy_m3_morphological_erosion(
    binary_mask: np.ndarray,
    distance_map: Optional[np.ndarray] = None,
    distance_threshold: float = 10.0,
    n_iter: int = 6,
) -> Tuple[np.ndarray, int]:
    """Strategi M3: Distance Thresholding diikuti Erosi Morfologi Berulang.

    Tahapan:
    1. Binerisasi inti berdasarkan peta jarak: B_core = {p in FG : D(p) >= distance_threshold}.
    2. Erosi morfologi berulang sebanyak n_iter kali memakai elemen penstruktur
       bawaan SciPy (silang 3x3 / 4-konektivitas: pusat + empat tetangga aksial,
       border_value=0); jika n_iter == 0, tahap erosi dilewati.
    3. Pelabelan 8-konektivitas dan fallback 1 marker per komponen 4-terhubung
       pada fg_mask yang belum memiliki marker.

    Args:
        binary_mask: Mask biner foreground.
        distance_map: Peta jarak Euclidean (dihitung otomatis jika None).
        distance_threshold: Ambang minimum EDT sebelum erosi (piksel).
        n_iter: Jumlah iterasi erosi (divariasikan {3, 6, 10}).
    Returns:
        markers: Array integer berlabel unik hasil erosi.
        num_markers: Jumlah marker terdeteksi.
    """
    fg_mask = binary_mask > 0
    if not np.any(fg_mask):
        return np.zeros(binary_mask.shape, dtype=np.int32), 0

    dist = distance_map if distance_map is not None else compute_distance_transform(fg_mask)
    core = fg_mask & (dist >= distance_threshold)
    eroded = ndi.binary_erosion(core, iterations=n_iter) if n_iter > 0 else core
    markers, _ = ndi.label(eroded, structure=np.ones((3, 3), dtype=int))
    return _ensure_component_markers(markers, fg_mask, dist)
