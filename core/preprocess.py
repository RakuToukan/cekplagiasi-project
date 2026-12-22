"""Preprocessing teks bahasa Indonesia: pembersihan, tokenisasi, kata henti, dan stemming."""
import re
import string
from typing import Dict, List, Optional

from Sastrawi.Stemmer.StemmerFactory import StemmerFactory
from Sastrawi.StopWordRemover.StopWordRemoverFactory import StopWordRemoverFactory

# Pola pembersihan teks
_URL_RE = re.compile(r"https?://\S+|www\.\S+")
_ANGKA_RE = re.compile(r"\d+")
_KATA_RE = re.compile(r"\S+")
_TANDA_BACA = str.maketrans("", "", string.punctuation)


class PreprosesingTeks:
    def __init__(self, kata_henti: Optional[List[str]] = None):
        # Stemmer dan daftar kata henti Sastrawi
        self._stemmer = StemmerFactory().create_stemmer()
        daftar = list(StopWordRemoverFactory().get_stop_words())
        if kata_henti:
            daftar.extend(kata_henti)
        self.daftar_kata_henti = set(daftar)
        # Simpan hasil stemming agar kata yang sama tidak diproses ulang
        self._cache_imbuhan: Dict[str, List[str]] = {}

    @staticmethod
    def bersihkan_kata(kata: str) -> str:
        # Huruf kecil, lalu hapus URL, angka, dan tanda baca
        kata = kata.lower()
        kata = _URL_RE.sub("", kata)
        kata = _ANGKA_RE.sub("", kata)
        return kata.translate(_TANDA_BACA).strip()

    def potong_imbuhan(self, kata: str) -> List[str]:
        # Ubah kata ke bentuk dasar; hasilnya bisa nol, satu, atau beberapa kata
        if kata not in self._cache_imbuhan:
            self._cache_imbuhan[kata] = self._stemmer.stem(kata).split()
        return self._cache_imbuhan[kata]

    def proses(
        self,
        teks: str,
        gunakan_kata_henti: bool = True,
        gunakan_pemotong_imbuhan: bool = True,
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

        # Potong imbuhan (stemming)
        if gunakan_pemotong_imbuhan:
            token_akhir = [(d, i) for t, i in token_tanpa_henti for d in self.potong_imbuhan(t)]
        else:
            token_akhir = token_tanpa_henti

        return {
            "words": words,
            "token_bersih": [t for t, _ in token_bersih],
            "token_tanpa_kata_henti": [t for t, _ in token_tanpa_henti],
            "tokens": [{"tok": t, "orig_idx": i} for t, i in token_akhir],
        }
