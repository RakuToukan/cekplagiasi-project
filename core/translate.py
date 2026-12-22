"""Deteksi bahasa dan terjemahan dokumen Inggris ke Indonesia lewat layanan daring."""
import html
import re
import time
from typing import Callable, Dict, List

import requests

# Simpan hasil terjemahan agar teks yang sama tidak dikirim ulang
_cache: Dict[str, str] = {}


def pecah_teks(teks: str, maks_karakter: int = 450) -> List[str]:
    # Pecah teks per kalimat sesuai batas karakter layanan, kalimat panjang dipecah per kata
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
    # Layanan utama: Google Translate
    resp = requests.get(
        "https://translate.googleapis.com/translate_a/single",
        params={"client": "gtx", "sl": "en", "tl": "id", "dt": "t", "q": bagian},
        timeout=15,
    )
    resp.raise_for_status()
    return "".join(item[0] for item in resp.json()[0] if item[0])


def _mymemory(bagian: str) -> str:
    # Layanan cadangan: MyMemory
    from deep_translator import MyMemoryTranslator

    return MyMemoryTranslator(source="en-GB", target="id-ID").translate(bagian)


def _terjemahkan_paragraf(paragraf: str, penerjemah: Callable[[str], str], maks: int, jeda: float) -> str:
    # Terjemahkan satu paragraf, potongan demi potongan dengan jeda
    hasil = []
    for bagian in pecah_teks(paragraf, maks_karakter=maks):
        hasil.append(penerjemah(bagian))
        time.sleep(jeda)
    return html.unescape(" ".join(hasil))


def terjemahkan_teks(teks: str, percobaan: int = 3) -> str:
    # Terjemahkan seluruh teks, batas paragraf dipertahankan
    if not teks.strip():
        return teks
    if teks in _cache:
        return _cache[teks]
    paragraf = [p for p in re.split(r"\n\s*\n", teks) if p.strip()]

    # Coba layanan utama beberapa kali
    alasan = ""
    for percobaan_ke in range(1, percobaan + 1):
        try:
            hasil = "\n\n".join(_terjemahkan_paragraf(p, _gtx, 1500, 0.3) for p in paragraf)
            _cache[teks] = hasil
            return hasil
        except Exception as e:
            alasan = f"GTX {type(e).__name__}: {e}"
            time.sleep(2 * percobaan_ke)

    # Pakai layanan cadangan jika layanan utama gagal
    try:
        hasil = "\n\n".join(_terjemahkan_paragraf(p, _mymemory, 450, 0.5) for p in paragraf)
        _cache[teks] = hasil
        return hasil
    except Exception as e:
        alasan += f" | MyMemory {type(e).__name__}: {e}"

    raise RuntimeError(f"Terjemahan EN->ID gagal: {alasan}")


def deteksi_bahasa(teks: str) -> str:
    # Hasil berupa kode bahasa, misalnya "en" atau "id"
    try:
        from langdetect import DetectorFactory, detect

        # Seed tetap agar hasil deteksi konsisten
        DetectorFactory.seed = 0
        return detect(teks[:5000])
    except Exception:
        return "tidak diketahui"
