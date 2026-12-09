"""Terjemahan dokumen bahasa Inggris ke bahasa Indonesia sebelum preprocessing.

Diadaptasi dari `preprosesingteks.terjemahkan_teks` di notebook
rabin_karp_similarity_translate.ipynb:
1. Utama   : endpoint translate.googleapis.com (client=gtx), en -> id, potongan <= 1500 karakter.
2. Cadangan: MyMemoryTranslator (deep-translator), en-GB -> id-ID, potongan <= 450 karakter.

Tambahan untuk aplikasi:
- Bahasa setiap dokumen dideteksi dulu (langdetect); hanya dokumen bahasa Inggris yang diterjemahkan.
- Terjemahan dilakukan per paragraf agar batas paragraf tetap ada di pratinjau.

Catatan: teks dokumen dikirim ke layanan terjemahan pihak ketiga (Google, MyMemory).
"""
import html
import re
import time
from typing import Callable, Dict, List

import requests

_cache: Dict[str, str] = {}


def pecah_teks(teks: str, maks_karakter: int = 450) -> List[str]:
    """Pecah teks per kalimat menjadi potongan <= maks_karakter (kalimat panjang dipecah per kata)."""
    potongan, sementara = [], ""
    for kalimat in re.split(r"(?<=[.!?])\s+", teks.strip()):
        if len(sementara) + len(kalimat) + 1 <= maks_karakter:
            sementara = f"{sementara} {kalimat}".strip()
        else:
            if sementara:
                potongan.append(sementara)
            if len(kalimat) <= maks_karakter:
                sementara = kalimat
            else:
                sementara = ""
                for kata in kalimat.split():
                    if len(sementara) + len(kata) + 1 <= maks_karakter:
                        sementara = f"{sementara} {kata}".strip()
                    else:
                        if sementara:
                            potongan.append(sementara)
                        sementara = kata
    if sementara:
        potongan.append(sementara)
    return potongan


def _gtx(bagian: str) -> str:
    resp = requests.get(
        "https://translate.googleapis.com/translate_a/single",
        params={"client": "gtx", "sl": "en", "tl": "id", "dt": "t", "q": bagian},
        timeout=15,
    )
    resp.raise_for_status()
    return "".join(item[0] for item in resp.json()[0] if item[0])


def _mymemory(bagian: str) -> str:
    from deep_translator import MyMemoryTranslator

    return MyMemoryTranslator(source="en-GB", target="id-ID").translate(bagian)


def _terjemahkan_paragraf(paragraf: str, penerjemah: Callable[[str], str], maks: int, jeda: float) -> str:
    hasil = []
    for bagian in pecah_teks(paragraf, maks_karakter=maks):
        hasil.append(penerjemah(bagian))
        time.sleep(jeda)
    return html.unescape(" ".join(hasil))


def terjemahkan_teks(teks: str, percobaan: int = 3) -> str:
    """Terjemahkan teks EN -> ID. Batas paragraf (baris kosong) dipertahankan.

    Raise RuntimeError jika layanan utama dan cadangan gagal.
    """
    if not teks.strip():
        return teks
    if teks in _cache:
        return _cache[teks]
    paragraf = [p for p in re.split(r"\n\s*\n", teks) if p.strip()]

    alasan = ""
    for percobaan_ke in range(1, percobaan + 1):
        try:
            hasil = "\n\n".join(_terjemahkan_paragraf(p, _gtx, 1500, 0.3) for p in paragraf)
            _cache[teks] = hasil
            return hasil
        except Exception as e:  # jaringan, rate limit, format respons berubah
            alasan = f"GTX {type(e).__name__}: {e}"
            time.sleep(2 * percobaan_ke)

    try:
        hasil = "\n\n".join(_terjemahkan_paragraf(p, _mymemory, 450, 0.5) for p in paragraf)
        _cache[teks] = hasil
        return hasil
    except Exception as e:
        alasan += f" | MyMemory {type(e).__name__}: {e}"

    raise RuntimeError(f"Terjemahan EN->ID gagal: {alasan}")


def deteksi_bahasa(teks: str) -> str:
    """Kode bahasa ISO 639-1 (mis. 'en', 'id'), atau 'tidak diketahui'."""
    try:
        from langdetect import DetectorFactory, detect

        DetectorFactory.seed = 0  # hasil deteksi konsisten
        return detect(teks[:5000])
    except Exception:
        return "tidak diketahui"
