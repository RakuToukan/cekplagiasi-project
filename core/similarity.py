"""FR-9: ukuran kemiripan antar fingerprint dokumen (dalam persen).

- Jaccard  : J(A, B) = |A ∩ B| / |A ∪ B|, pada himpunan fingerprint unik.
- Cosine   : cos(A, B) = Σ(Ai·Bi) / (‖A‖·‖B‖), pada vektor frekuensi fingerprint.
- Euclidean: jarak d antara vektor frekuensi yang sudah dinormalisasi (panjang 1),
             lalu diubah menjadi kemiripan: (1 − d / √2) × 100%.
             d = 0 (identik) → 100%; d = √2 (tidak ada fingerprint sama) → 0%.

Hanya hash yang lolos verifikasi string Rabin-Karp (hash_sama) yang dihitung sebagai
dimensi bersama; hash sama tetapi string beda (spurious hit) dianggap dimensi berbeda.
"""
import math
from collections import Counter
from typing import Iterable


def jaccard(n_sama: int, n_a: int, n_b: int) -> float:
    gabungan = n_a + n_b - n_sama
    return 100 * n_sama / gabungan if gabungan else 0.0


def _panjang(freq: Counter) -> float:
    return math.sqrt(sum(v * v for v in freq.values()))


def cosine(freq_a: Counter, freq_b: Counter, hash_sama: Iterable[int]) -> float:
    mag = _panjang(freq_a) * _panjang(freq_b)
    if not mag:
        return 0.0
    return 100 * sum(freq_a[h] * freq_b[h] for h in hash_sama) / mag


def euclidean(freq_a: Counter, freq_b: Counter, hash_sama: Iterable[int]) -> float:
    pa, pb = _panjang(freq_a), _panjang(freq_b)
    if not pa or not pb:
        return 0.0
    sama = set(hash_sama)
    # dimensi bersama: selisih kuadrat; dimensi milik salah satu dokumen saja: nilainya sendiri kuadrat
    d2 = sum((freq_a[h] / pa - freq_b[h] / pb) ** 2 for h in sama)
    d2 += sum((v / pa) ** 2 for h, v in freq_a.items() if h not in sama)
    d2 += sum((v / pb) ** 2 for h, v in freq_b.items() if h not in sama)
    return 100 * max(0.0, 1 - math.sqrt(d2) / math.sqrt(2))
