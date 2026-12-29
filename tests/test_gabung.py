from datetime import date

import pytest

from app.config import muat_jadwal
from app.gabung import gabung
from app.jadwal import Info, JadwalError, susun_jadwal
from app.simpan import DataMinggu

SENIN = date(2026, 12, 28)
JADWAL = muat_jadwal()


def masukkan(*pesan):
    data = DataMinggu()
    for info in pesan:
        data = gabung(data, info, JADWAL, SENIN)
    return data.info


def test_kolom_lama_tidak_hilang():
    [i] = masukkan([Info(kode="youth", jam="18:00", lokasi="Pantai")],
                   [Info(kode="youth", catatan="Bawa Alkitab")])
    assert (i.jam, i.lokasi, i.catatan) == ("18:00", "Pantai", "Bawa Alkitab")


def test_pindah_hari_tidak_dobel():
    [i] = masukkan([Info(kode="youth", tanggal=date(2027, 1, 2))],
                   [Info(kode="youth", hari="jumat")])
    assert (i.hari, i.tanggal) == ("jumat", None)


def test_raya_pagi_dan_malam_terpisah():
    hasil = masukkan([Info(kode="ibadah_raya", catatan="pagi")],
                     [Info(kode="ibadah_raya", jam="19:00")],
                     [Info(kode="ibadah_raya", jam="08:00")])
    assert [(i.jam, i.catatan) for i in hasil] == [("08:00", "pagi"), ("19:00", "")]


def test_dua_sesi_lalu_diganti():
    dua = [Info(kode="doa_puasa", jam="10:00"), Info(kode="doa_puasa", jam="18:00")]
    assert [i.jam for i in masukkan(dua, [Info(kode="doa_puasa", catatan="x")])] == ["10:00", "18:00"]
    assert [i.jam for i in masukkan(dua, [Info(kode="doa_puasa", jam="17:00")])] == ["17:00"]


def test_ditiadakan_lalu_diadakan_lagi():
    batal = [Info(kode="youth", ditiadakan=True, alasan="libur")]
    [i] = masukkan([Info(kode="youth", jam="18:00")], batal)
    assert (i.ditiadakan, i.alasan, i.jam) == (True, "libur", "18:00")
    [i] = masukkan(batal, [Info(kode="youth", jam="17:00")])
    assert (i.ditiadakan, i.alasan) == (False, "")


def test_event_dikenali_dari_nama_dan_tanggal():
    hasil = masukkan([Info(nama="Retret", hari="jumat")], [Info(nama="retret", lokasi="Hila")])
    assert len(hasil) == 1 and hasil[0].lokasi == "Hila"
    assert len(masukkan([Info(nama="Retret", hari="jumat")], [Info(nama="Retret", hari="sabtu")])) == 2


def test_info_salah_tidak_masuk():
    data = DataMinggu([Info(kode="youth")])
    for salah in (Info(kode="tidak_ada"), Info(nama="Tanpa hari"), Info(kode="youth", tanggal=date(2027, 2, 1))):
        with pytest.raises(JadwalError):
            gabung(data, [salah], JADWAL, SENIN)
    assert data == DataMinggu([Info(kode="youth")])


def test_hasil_bisa_disusun():
    entri = susun_jadwal(JADWAL, masukkan([Info(kode="youth", jam="18:00")]), SENIN)
    assert [e.jam for e in entri if e.kode == "youth"] == ["18:00"]