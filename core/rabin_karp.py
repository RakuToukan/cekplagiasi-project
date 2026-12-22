"""Pencocokan Rabin-Karp antar fingerprint dokumen."""


def cocokkan(fp_a: dict, fp_b: dict) -> dict:
    ngrams_a, ngrams_b = fp_a["ngrams"], fp_b["ngrams"]
    index_a, index_b = fp_a["hash_index"], fp_b["hash_index"]
    hash_valid, gram_sama = set(), set()
    idx_a, idx_b = [], []
    spurious = 0

    # Tahap 1: ambil hash yang ada di kedua dokumen
    for h in index_a.keys() & index_b.keys():
        # Tahap 2: verifikasi string n-gram pada hash yang sama
        gram_a = {ngrams_a[i]["gram"] for i in index_a[h]}
        gram_b = {ngrams_b[i]["gram"] for i in index_b[h]}
        cocok = gram_a & gram_b

        # Collision: hash sama tetapi string berbeda, tidak dihitung cocok
        if not cocok:
            spurious += 1
            continue

        # Tahap 3: simpan kecocokan dan posisi n-gram di tiap dokumen
        hash_valid.add(h)
        gram_sama |= cocok
        idx_a.extend(i for i in index_a[h] if ngrams_a[i]["gram"] in cocok)
        idx_b.extend(i for i in index_b[h] if ngrams_b[i]["gram"] in cocok)

    return {
        "hash_valid": hash_valid,
        "gram_sama": sorted(gram_sama),
        "idx_a": sorted(idx_a),
        "idx_b": sorted(idx_b),
        "spurious": spurious,
    }
