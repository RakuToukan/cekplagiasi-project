"""Hash polinomial n-gram dan pembentukan fingerprint dokumen.

H = (c1*b^(k-1) + c2*b^(k-2) + ... + ck) mod q
"""
from collections import Counter
from typing import Dict, List

BASIS = 3
MODULUS = 10**9


def hitung_rolling_hash(teks: str, b: int = BASIS, mod: int = MODULUS) -> int:
    # Metode Horner: h = h*b + c, tanpa menghitung pangkat b
    h = 0
    for ch in teks:
        h = (h * b + ord(ch)) % mod
    return h


def rincian_hash(teks: str, b: int = BASIS, mod: int = MODULUS) -> List[dict]:
    # Langkah perhitungan hash per karakter
    k = len(teks)
    baris = []
    h = 0
    for i, ch in enumerate(teks):
        h = (h * b + ord(ch)) % mod
        baris.append(
            {
                "karakter": ch,
                "ASCII": ord(ch),
                "pangkat": k - 1 - i,
                "ASCII x b^pangkat": ord(ch) * b ** (k - 1 - i),
                "hash berjalan": h,
            }
        )
    return baris


def buat_fingerprint(ngrams: List[dict], b: int = BASIS, mod: int = MODULUS) -> dict:
    # ngrams      : n-gram beserta nilai hash-nya
    # fingerprint : {hash: frekuensi}, dipakai rumus kemiripan
    # hash_index  : {hash: [posisi n-gram]}, dipakai pencocokan
    hasil = []
    hash_index: Dict[int, List[int]] = {}
    for pos, ng in enumerate(ngrams):
        h = hitung_rolling_hash(ng["gram"], b, mod)
        hasil.append({**ng, "hash": h})
        hash_index.setdefault(h, []).append(pos)
    return {
        "ngrams": hasil,
        "fingerprint": Counter({h: len(posisi) for h, posisi in hash_index.items()}),
        "hash_index": hash_index,
    }
