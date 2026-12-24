"""Preprocessing teks bahasa Indonesia: pembersihan, tokenisasi, kata henti, dan lemmatization."""
import re
import string
from typing import Dict, List, Optional, Tuple

import stanza
from Sastrawi.StopWordRemover.StopWordRemoverFactory import StopWordRemoverFactory

# Pola pembersihan teks
_URL_RE = re.compile(r"https?://\S+|www\.\S+")
_ANGKA_RE = re.compile(r"\d+")
_KATA_RE = re.compile(r"\S+")
_TANDA_BACA = str.maketrans("", "", string.punctuation)

# Dokumen panjang diproses per potongan sebanyak ini token agar hemat memori
_TOKEN_PER_POTONGAN = 200

# Jumlah dokumen yang hasil lemmatization-nya disimpan
_MAKS_CACHE = 64


class PreprosesingTeks:
    def __init__(self, kata_henti: Optional[List[str]] = None):
        # Model lemmatization bahasa Indonesia, diunduh otomatis saat pertama kali dipakai
        self._pipeline = stanza.Pipeline(
            "id",
            processors="tokenize,pos,lemma",
            package={"pos": "gsd_nocharlm"},  # model ringan, lebih cepat dan hemat memori
            tokenize_pretokenized=True,
            download_method=stanza.DownloadMethod.REUSE_RESOURCES,
            use_gpu=False,
            verbose=False,
        )

        # Daftar kata henti Sastrawi
        daftar = list(StopWordRemoverFactory().get_stop_words())
        if kata_henti:
            daftar.extend(kata_henti)
        self.daftar_kata_henti = set(daftar)
        # Simpan hasil lemmatization agar dokumen yang sama tidak diproses ulang
        self._cache_lemma: Dict[Tuple[str, ...], List[str]] = {}

    @staticmethod
    def bersihkan_kata(kata: str) -> str:
        # Huruf kecil, lalu hapus URL, angka, dan tanda baca
        kata = kata.lower()
        kata = _URL_RE.sub("", kata)
        kata = _ANGKA_RE.sub("", kata)
        return kata.translate(_TANDA_BACA).strip()

    def lemmatisasi(self, token: List[str]) -> List[str]:
        # Ubah setiap token ke bentuk dasar; satu token menghasilkan tepat satu lemma
        if not token:
            return []
        kunci = tuple(token)
        if kunci not in self._cache_lemma:
            potongan = [token[i : i + _TOKEN_PER_POTONGAN] for i in range(0, len(token), _TOKEN_PER_POTONGAN)]
            dokumen = self._pipeline(potongan)
            lemma = [(k.lemma or k.text).lower() for kalimat in dokumen.sentences for k in kalimat.words]
            if len(lemma) != len(token):
                raise RuntimeError(f"Lemmatization menghasilkan {len(lemma)} lemma untuk {len(token)} token")
            if len(self._cache_lemma) >= _MAKS_CACHE:
                self._cache_lemma.clear()
            self._cache_lemma[kunci] = lemma
        return self._cache_lemma[kunci]

    def proses(
        self,
        teks: str,
        gunakan_kata_henti: bool = True,
        gunakan_lemmatization: bool = True,
    ) -> dict:
        # words  : kata asli dan posisinya, [{"raw", "start", "end"}]
        # tokens : hasil preprocessing, [{"tok", "orig_idx"}], orig_idx = indeks di words
        words = []
        token_bersih = []

        # Tokenisasi dan pembersihan per kata
        for m in _KATA_RE.finditer(teks):
            idx = len(words)
            words.append({"raw": m.group(), "start": m.start(), "end": m.end()})
            bersih = self.bersihkan_kata(m.group())
            if bersih:
                token_bersih.append((bersih, idx))

        # Hapus kata henti
        if gunakan_kata_henti:
            token_tanpa_henti = [(t, i) for t, i in token_bersih if t not in self.daftar_kata_henti]
        else:
            token_tanpa_henti = token_bersih

        # Lemmatization, indeks kata asli tetap dibawa
        if gunakan_lemmatization:
            lemma = self.lemmatisasi([t for t, _ in token_tanpa_henti])
            token_akhir = [(d, i) for d, (_, i) in zip(lemma, token_tanpa_henti)]
        else:
            token_akhir = token_tanpa_henti

        return {
            "words": words,
            "token_bersih": [t for t, _ in token_bersih],
            "token_tanpa_kata_henti": [t for t, _ in token_tanpa_henti],
            "tokens": [{"tok": t, "orig_idx": i} for t, i in token_akhir],
        }
