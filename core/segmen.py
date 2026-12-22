"""Penyusunan bagian teks yang cocok (segmen) sebagai dasar highlight."""
from typing import Dict, List

from .similarity import panjang_vektor


def deret_cocok(fp_x: dict, fp_y: dict) -> List[tuple]:
    # Cari deretan n-gram cocok yang berurutan di X dan Y.
    # Hasil: (awal di X, akhir di X, awal di Y, akhir di Y)
    panjang = {}
    for i, ng in enumerate(fp_x["ngrams"]):
        for j in fp_y["hash_index"].get(ng["hash"], ()):
            if fp_y["ngrams"][j]["gram"] != ng["gram"]:
                continue
            # Sambung deretan jika n-gram sebelumnya di kedua dokumen juga cocok
            panjang[(i, j)] = panjang.get((i - 1, j - 1), 0) + 1

    # Ambil hanya deretan yang tidak bisa diperpanjang lagi
    return [
        (i - n + 1, i, j - n + 1, j)
        for (i, j), n in panjang.items()
        if (i + 1, j + 1) not in panjang
    ]


def _rentang_kata(fp: dict, awal: int, akhir: int) -> tuple:
    # Rentang indeks kata asli dari deretan n-gram
    return min(fp["ngrams"][awal]["orig_idx"]), max(fp["ngrams"][akhir]["orig_idx"])


def _potong(teks: str, words: list, lo: int, hi: int) -> str:
    # Potongan teks asli dari kata ke-lo sampai kata ke-hi
    return teks[words[lo]["start"] : words[hi]["end"]]


def susun_segmen(ix: int, nama: list, teks: list, pres: list, fps: list) -> List[dict]:
    words_x = pres[ix]["words"]

    # Kumpulkan deretan cocok dokumen ix terhadap semua dokumen lain
    kandidat = []
    for iy in range(len(fps)):
        if iy == ix:
            continue
        for i0, i1, j0, j1 in deret_cocok(fps[ix], fps[iy]):
            x_lo, x_hi = _rentang_kata(fps[ix], i0, i1)
            y_lo, y_hi = _rentang_kata(fps[iy], j0, j1)
            kandidat.append(
                {"x_lo": x_lo, "x_hi": x_hi, "y": iy, "y_lo": y_lo, "y_hi": y_hi, "kata": x_hi - x_lo + 1}
            )

    # Gabungkan rentang yang tumpang tindih atau bersebelahan
    kandidat.sort(key=lambda k: (k["x_lo"], -k["kata"]))
    gabung = []
    for k in kandidat:
        if gabung and k["x_lo"] <= gabung[-1]["hi"] + 1:
            gabung[-1]["hi"] = max(gabung[-1]["hi"], k["x_hi"])
            gabung[-1]["kandidat"].append(k)
        else:
            gabung.append({"lo": k["x_lo"], "hi": k["x_hi"], "kandidat": [k]})

    # Susun data segmen, sumber utama = deretan terpanjang
    segmen = []
    for no, g in enumerate(gabung, 1):
        utama = max(g["kandidat"], key=lambda k: k["kata"])
        words_y = pres[utama["y"]]["words"]
        segmen.append(
            {
                "no": no,
                "lo": g["lo"],
                "hi": g["hi"],
                "kata": g["hi"] - g["lo"] + 1,
                "sumber": nama[utama["y"]],
                "sumber_lain": sorted({nama[k["y"]] for k in g["kandidat"]} - {nama[utama["y"]]}),
                # Nomor dokumen sumber, sumber utama di depan
                "nomor_dok": [utama["y"] + 1] + sorted({k["y"] + 1 for k in g["kandidat"]} - {utama["y"] + 1}),
                "teks_x": _potong(teks[ix], words_x, g["lo"], g["hi"]),
                "teks_sumber": _potong(teks[utama["y"]], words_y, utama["y_lo"], utama["y_hi"]),
                "kandidat": g["kandidat"],
            }
        )
    return segmen


def sumber_teratas(segmen: List[dict]) -> List[dict]:
    # Jumlah kata yang cocok untuk setiap dokumen sumber
    per_sumber = {}
    for s in segmen:
        for k in s["kandidat"]:
            per_sumber.setdefault(k["y"], set()).update(range(k["x_lo"], k["x_hi"] + 1))
    hasil = [{"y": y, "nomor": y + 1, "kata": len(kata)} for y, kata in per_sumber.items()]
    return sorted(hasil, key=lambda a: (-a["kata"], a["y"]))


def _tingkat_cosine(a: int, b: int) -> int:
    # Suku rumus Cosine: a x b, makin besar jika n-gram berulang di kedua dokumen
    return 3 if a * b >= 4 else 2 if a * b >= 2 else 1


def _tingkat_euclidean(a: float, b: float) -> int:
    # Suku rumus Euclidean: selisih a dan b, makin dekat makin tinggi tingkatnya
    rasio = min(a, b) / max(a, b)
    return 3 if rasio >= 0.8 else 2 if rasio >= 0.5 else 1


def tingkat_sorot(n_kata: int, fp_x: dict, cocok: List[tuple]) -> Dict[str, List[int]]:
    # Kekuatan highlight setiap kata menurut tiap algoritma: 0 (tidak cocok) sampai 3.
    # cocok: [(fingerprint dokumen lain, posisi n-gram X yang cocok)]
    tingkat = {m: [0] * n_kata for m in ("jaccard", "cosine", "euclidean")}
    freq_x = fp_x["fingerprint"]
    panjang_x = panjang_vektor(freq_x)
    for fp_y, posisi in cocok:
        freq_y = fp_y["fingerprint"]
        panjang_y = panjang_vektor(freq_y)
        for i in posisi:
            h = fp_x["ngrams"][i]["hash"]
            a, b = freq_x[h], freq_y[h]
            nilai = {
                "jaccard": 2,  # hanya ada atau tidak ada, jadi semua sama kuat
                "cosine": _tingkat_cosine(a, b),
                "euclidean": _tingkat_euclidean(a / panjang_x, b / panjang_y),
            }
            # Satu kata bisa tercakup beberapa n-gram, ambil tingkat tertinggi
            lo, hi = _rentang_kata(fp_x, i, i)
            for m, t in nilai.items():
                for w in range(lo, hi + 1):
                    tingkat[m][w] = max(tingkat[m][w], t)
    return tingkat
