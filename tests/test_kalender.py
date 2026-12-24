from datetime import date, datetime, timezone

import pytest

from app.kalender import hari_ini, minggu_berikutnya, tanggal_hari, teks_lokasi


@pytest.mark.parametrize("acuan", [date(2026, 12, 28), date(2027, 1, 1), date(2027, 1, 2),
                                   date(2027, 1, 3)])
def test_minggu_berikutnya(acuan):
    assert minggu_berikutnya(acuan) == (date(2027, 1, 4), date(2027, 1, 10))


def test_hari_ini_memakai_wit():
    # Sabtu 16.00 UTC sudah hari Minggu 01.00 di Jayapura.
    sekarang = datetime(2027, 1, 2, 16, 0, tzinfo=timezone.utc)
    assert hari_ini("Asia/Jayapura", sekarang) == date(2027, 1, 3)


def test_tanggal_hari():
    assert tanggal_hari(date(2027, 1, 4), "senin") == date(2027, 1, 4)
    assert tanggal_hari(date(2027, 1, 4), "minggu") == date(2027, 1, 10)


@pytest.mark.parametrize("masuk, keluar", [
    (None, ""), ("gereja", ""), ("Gereja Lantai 1", ""),
    ("gereja lantai 2", "Lantai 2"), ("di gereja lt. 2", "Lantai 2"),
    ("GSJA Makedonia", "GSJA Makedonia"), ("Jl. Gereja No. 2", "Jl. Gereja No. 2"),
])
def test_teks_lokasi(masuk, keluar):
    assert teks_lokasi(masuk) == keluar
