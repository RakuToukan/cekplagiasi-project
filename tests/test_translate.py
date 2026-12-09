"""Tes terjemahan tanpa jaringan: layanan terjemahan diganti fungsi palsu."""
import pytest

from core import translate as tr


def test_pecah_teks_tidak_melebihi_batas():
    teks = "Kalimat pertama. " * 40 + "kata " * 300
    for bagian in tr.pecah_teks(teks, maks_karakter=100):
        assert len(bagian) <= 100
    assert " ".join(tr.pecah_teks("A b. C d.", 450)) == "A b. C d."


def test_terjemahan_pertahankan_paragraf_dan_cache(monkeypatch):
    panggilan = []

    def palsu(bagian):
        panggilan.append(bagian)
        return bagian.upper()

    monkeypatch.setattr(tr, "_gtx", palsu)
    monkeypatch.setattr(tr.time, "sleep", lambda s: None)
    tr._cache.clear()
    teks = "Satu dua.\\n\\nTiga &amp; empat."
    teks = teks.replace("\\n", "\n")
    assert tr.terjemahkan_teks(teks) == "SATU DUA.\n\nTIGA & EMPAT."
    jumlah = len(panggilan)
    tr.terjemahkan_teks(teks)
    assert len(panggilan) == jumlah  # hasil kedua diambil dari cache


def test_pakai_cadangan_jika_utama_gagal(monkeypatch):
    def gagal(bagian):
        raise ConnectionError("tidak ada jaringan")

    monkeypatch.setattr(tr, "_gtx", gagal)
    monkeypatch.setattr(tr, "_mymemory", lambda b: "cadangan")
    monkeypatch.setattr(tr.time, "sleep", lambda s: None)
    tr._cache.clear()
    assert tr.terjemahkan_teks("Hello world.") == "cadangan"


def test_gagal_semua_raise(monkeypatch):
    def gagal(bagian):
        raise ConnectionError("x")

    monkeypatch.setattr(tr, "_gtx", gagal)
    monkeypatch.setattr(tr, "_mymemory", gagal)
    monkeypatch.setattr(tr.time, "sleep", lambda s: None)
    tr._cache.clear()
    with pytest.raises(RuntimeError):
        tr.terjemahkan_teks("Hello world.")


def test_deteksi_bahasa():
    assert tr.deteksi_bahasa(
        "Diabetes is a group of interconnected disorders that are characterized by high blood sugar."
    ) == "en"
    assert tr.deteksi_bahasa(
        "Diabetes adalah sekelompok gangguan yang saling berkaitan yang ditandai dengan tingginya kadar gula darah."
    ) == "id"
