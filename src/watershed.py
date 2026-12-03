"""Modul Marker-Controlled Watershed Segmentation
Penanggung Jawab: Anggota 3 (A3 - Marker & Watershed Engineer)

Fungsi:
1. Rekonstruksi fungsi topografi permukaan (inversi EDT).
2. Simulasi perendaman (immersion) Vincent & Soille (1991).
3. Segmentasi objek sel individual dan penghitungan jumlah sel akhir.
"""

from typing import Tuple
import numpy as np
from skimage.segmentation import watershed


def apply_marker_controlled_watershed(
    distance_map: np.ndarray,
    markers: np.ndarray,
    mask: np.ndarray,
    min_area: int = 0,
) -> Tuple[np.ndarray, int]:
    """Menjalankan segmentasi Marker-Controlled Watershed.

    Topografi dibentuk dari inversi peta jarak:
        surface = -distance_map
    di mana titik pusat sel menjadi lembah terdalam (basins) dan batas antar-sel
    menjadi punggungan (watershed ridges). Proses flooding dibatasi hanya
    di dalam wilayah mask foreground Otsu. Fragmen hasil pemisahan yang luasnya
    kurang dari min_area dihapus sebagai pasca-pemrosesan.

    Args:
        distance_map: Peta jarak Euclidean hasil EDT.
        markers: Array marker berlabel unik (1, 2, ..., M).
        mask: Mask biner constraint foreground (Otsu).
        min_area: Luas minimum region (piksel) agar dianggap sebagai sel valid.
    Returns:
        labels: Peta segmentasi sel berlabel individual (0 = background).
        cell_count: Jumlah total sel yang berhasil disegmentasi.
    """
    if not np.any(mask) or not np.any(markers):
        return np.zeros(mask.shape, dtype=np.int32), 0

    # Inversi jarak sebagai surface topografi
    surface = -distance_map

    # Jalankan simulasi watershed
    labels = watershed(surface, markers=markers, mask=mask).astype(np.int32, copy=False)

    # Filter fragmen kecil pasca-watershed
    if min_area > 0 and np.any(labels):
        region_sizes = np.bincount(labels.ravel())
        too_small = region_sizes < min_area
        too_small[0] = False
        labels[too_small[labels]] = 0

    # Hitung jumlah sel unik (mengabaikan background label 0)
    unique_labels = np.unique(labels)
    cell_count = int(np.sum(unique_labels != 0))

    return labels, cell_count
