"""Perbandingan antar dokumen: setiap dokumen dibandingkan dengan semua dokumen lain."""
import time
from typing import Dict, List, Tuple

import numpy as np
import pandas as pd

from .rabin_karp import cocokkan
from .similarity import cosine, euclidean, jaccard


def _ukur(fungsi, *args) -> tuple:
    # Jalankan fungsi dan catat waktunya dalam detik
    mulai = time.perf_counter()
    hasil = fungsi(*args)
    return hasil, time.perf_counter() - mulai


def bandingkan_pasangan(fp_a: dict, fp_b: dict) -> dict:
    # Pencocokan fingerprint kedua dokumen
    hasil, t_cocok = _ukur(cocokkan, fp_a, fp_b)

    # Jumlah fingerprint unik, irisan, dan gabungan
    freq_a, freq_b = fp_a["fingerprint"], fp_b["fingerprint"]
    n_a, n_b, n_sama = len(freq_a), len(freq_b), len(hasil["hash_valid"])
    hasil.update(n_a=n_a, n_b=n_b, sama=n_sama, gabungan=n_a + n_b - n_sama)

    # Skor kemiripan dan waktu tiap algoritma (pencocokan + rumus)
    hasil["jaccard"], t_jaccard = _ukur(jaccard, n_sama, n_a, n_b)
    hasil["cosine"], t_cosine = _ukur(cosine, freq_a, freq_b, hasil["hash_valid"])
    hasil["euclidean"], t_euclidean = _ukur(euclidean, freq_a, freq_b, hasil["hash_valid"])
    hasil["waktu"] = {
        "jaccard": t_cocok + t_jaccard,
        "cosine": t_cocok + t_cosine,
        "euclidean": t_cocok + t_euclidean,
    }
    return hasil


def bandingkan_semua(fps: List[dict]) -> Dict[Tuple[int, int], dict]:
    # Skor simetris, jadi pasangan (i, j) cukup dihitung sekali: n(n-1)/2 pasangan
    n = len(fps)
    return {(i, j): bandingkan_pasangan(fps[i], fps[j]) for i in range(n) for j in range(i + 1, n)}


def ambil_pasangan(hasil: Dict[Tuple[int, int], dict], x: int, y: int) -> dict:
    # Hasil pasangan dari sudut pandang dokumen x terhadap y
    if x < y:
        r = hasil[(x, y)]
        return {**r, "idx_x": r["idx_a"], "idx_y": r["idx_b"], "n_x": r["n_a"], "n_y": r["n_b"]}
    r = hasil[(y, x)]
    return {**r, "idx_x": r["idx_b"], "idx_y": r["idx_a"], "n_x": r["n_b"], "n_y": r["n_a"]}


def tabel_pasangan(nama: List[str], hasil: dict, n: int, b: int, mod: int) -> pd.DataFrame:
    # Tabel hasil: satu baris untuk setiap arah pasangan
    baris = []
    for (i, j), r in hasil.items():
        for x, y in ((i, j), (j, i)):
            baris.append(
                {
                    "x": nama[x],
                    "pembanding": nama[y],
                    "n": n,
                    "b": b,
                    "mod": mod,
                    "sama": r["sama"],
                    "gabungan": r["gabungan"],
                    "jaccard": round(r["jaccard"], 2),
                    "spurious_hit": r["spurious"],
                }
            )
    return pd.DataFrame(baris)


def matriks(nama: List[str], hasil: dict) -> pd.DataFrame:
    # Matriks Jaccard n x n, diagonal dikosongkan
    m = np.full((len(nama), len(nama)), np.nan)
    for (i, j), r in hasil.items():
        m[i, j] = m[j, i] = round(r["jaccard"], 2)
    return pd.DataFrame(m, index=nama, columns=nama)
