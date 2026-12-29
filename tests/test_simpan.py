from datetime import date

import pytest

from app.jadwal import Info
from app.simpan import DataMinggu, SimpanError, baca_minggu, simpan_minggu

SENIN = date(2026, 12, 28)


def contoh():
    return DataMinggu(
        [Info(kode="youth", jam="18:00", catatan="Bawa Alkitab\nDatang awal"),
         Info(nama="Ibadah Tutup Tahun", tanggal=date(2026, 12, 31), lokasi="gereja"),
         Info(kode="umas", ditiadakan=True, alasan="libur")],
        ["Kerja bakti — Sabtu"],
    )


def test_data_kembali_utuh(tmp_path):
    simpan_minggu(SENIN, contoh(), tmp_path)
    assert baca_minggu(SENIN, tmp_path) == contoh()
    assert [p.name for p in tmp_path.iterdir()] == ["2026-12-28.json"]


def test_minggu_tanpa_file_kosong(tmp_path):
    assert baca_minggu(SENIN, tmp_path) == DataMinggu()


def test_bukan_senin_ditolak(tmp_path):
    with pytest.raises(SimpanError):
        simpan_minggu(date(2026, 12, 29), contoh(), tmp_path)


@pytest.mark.parametrize("isi", [
    "",
    "{rusak",
    "[]",
    '{"versi": 9, "info": [], "pengumuman": []}',
    '{"versi": 1, "info": [{"kolom_asing": 1}], "pengumuman": []}',
    '{"versi": 1, "info": [{"jam": 19}], "pengumuman": []}',
    '{"versi": 1, "info": [], "pengumuman": "teks"}',
])
def test_file_rusak_tidak_ditimpa(tmp_path, isi):
    file = tmp_path / "2026-12-28.json"
    file.write_text(isi, encoding="utf-8")
    with pytest.raises(SimpanError):
        baca_minggu(SENIN, tmp_path)
    with pytest.raises(SimpanError):
        simpan_minggu(SENIN, contoh(), tmp_path)
    assert file.read_text(encoding="utf-8") == isi