"""Rumus kemiripan antar fingerprint dokumen, hasil dalam persen (0-100)."""
import math
from collections import Counter
from typing import Iterable


def jaccard(n_sama: int, n_a: int, n_b: int) -> float:
    # |A ∩ B| / |A ∪ B| pada himpunan fingerprint unik
    gabungan = n_a + n_b - n_sama
    return 100 * n_sama / gabungan if gabungan else 0.0


def panjang_vektor(freq: Counter) -> float:
    # Panjang (magnitudo) vektor frekuensi
    return math.sqrt(sum(v * v for v in freq.values()))


def cosine(freq_a: Counter, freq_b: Counter, hash_sama: Iterable[int]) -> float:
    # Σ(Ai·Bi) / (‖A‖·‖B‖) pada vektor frekuensi fingerprint
    mag = panjang_vektor(freq_a) * panjang_vektor(freq_b)
    if not mag:
        return 0.0
    return 100 * sum(freq_a[h] * freq_b[h] for h in hash_sama) / mag


def euclidean(freq_a: Counter, freq_b: Counter, hash_sama: Iterable[int]) -> float:
    # Jarak d antara vektor frekuensi ternormalisasi, diubah menjadi (1 - d/√2) x 100%
    pa, pb = panjang_vektor(freq_a), panjang_vektor(freq_b)
    if not pa or not pb:
        return 0.0
    sama = set(hash_sama)

    # Fingerprint yang ada di kedua dokumen
    d2 = sum((freq_a[h] / pa - freq_b[h] / pb) ** 2 for h in sama)
    # Fingerprint yang hanya ada di salah satu dokumen
    d2 += sum((v / pa) ** 2 for h, v in freq_a.items() if h not in sama)
    d2 += sum((v / pb) ** 2 for h, v in freq_b.items() if h not in sama)

    # d = 0 berarti identik (100%), d = √2 berarti tidak ada yang sama (0%)
    return 100 * max(0.0, 1 - math.sqrt(d2) / math.sqrt(2))
