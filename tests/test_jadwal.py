from datetime import date

import pytest

from app.config import muat_jadwal
from app.jadwal import Info, JadwalError, susun_jadwal, susun_minggu
from app.ppt import buat_ppt

SENIN = date(2027, 1, 4)
WAJIB = ["lawatan_tuhan", "doa_puasa", "ibadah_raya", "sekolah_minggu"]


def susun(*info):
    return susun_jadwal(muat_jadwal(), list(info), SENIN)


def cari(hasil, kode):
    return [e for e in hasil if e.kode == kode]


def test_tanpa_info_hanya_wajib():
    hasil = susun()
    assert [e.kode for e in hasil] == WAJIB
    assert [e.lokasi for e in hasil] == ["", "", "", "Lantai 2"]


def test_info_menimpa_default():
    hasil = susun(Info("doa_puasa", hari="kamis", jam="19:00"),
                  Info("youth", hari="minggu", lokasi="Kel. A"))
    (doa,), (youth,) = cari(hasil, "doa_puasa"), cari(hasil, "youth")
    assert (doa.tanggal, doa.jam) == (date(2027, 1, 7), "19:00")
    assert (youth.tanggal, youth.jam, youth.lokasi) == (date(2027, 1, 10), "19:00", "Kel. A")


@pytest.mark.parametrize("info", [
    Info(hari="minggu", jam="18:00"),
    Info("ibadah_raya", jam="17:00"),
])
def test_minggu_malam_jadi_raya_2(info):
    hasil = susun(info)
    assert cari(hasil, "ibadah_raya")[0].jam == "09:00"
    assert cari(hasil, "ibadah_raya_2")[0].nama == "Ibadah Raya II"


def test_event_terpisah_dan_nama_dari_info():
    hasil = susun(Info(nama="Kaum Wanita Wilayah", hari="selasa"),
                  Info(nama="KKR", hari="minggu", jam="18:00"),
                  Info("kaum_wanita", jam="17:00"))
    assert {"Kaum Wanita Wilayah", "Kaum Wanita", "KKR"} <= {e.nama for e in hasil}


def test_gabung_hanya_ibadah_dan_tempat_sama():
    hasil = susun(Info("doa_1_jam", jam="06:00"), Info("doa_1_jam"),
                  Info("kaum_pria", hari="senin", lokasi="Kel. A"),
                  Info("kaum_pria", hari="senin", lokasi="Kel. B"))
    assert [e.jam for e in cari(hasil, "doa_1_jam")] == ["06:00 & 19:00"]
    assert len(cari(hasil, "kaum_pria")) == 2


@pytest.mark.parametrize("info", [
    Info("tidak_ada"), Info(nama="KKR"), Info(hari="senin"),
    Info("youth", tanggal=date(2027, 1, 20)),
])
def test_info_ditolak(info):
    with pytest.raises(JadwalError):
        susun(info)


def test_hasil_bisa_jadi_ppt(tmp_path):
    hasil = susun(Info("hf_asyer", jam="19:00", keluarga="Kel. A"),
                  Info("doa_1_jam", jam="06:00"), Info("doa_1_jam"))
    assert buat_ppt(hasil, SENIN, date(2027, 1, 10), tmp_path / "a.pptx") == []


def minggu(*info, senin=SENIN, **lain):
    return susun_minggu(muat_jadwal(), list(info), senin, **lain)


def batal(kode, **lain):
    return Info(kode, ditiadakan=True, **lain)


def test_wajib_ditiadakan_tidak_muncul_dan_diingatkan():
    hasil = minggu(Info("doa_puasa", jam="19:00"), batal("doa_puasa", alasan="retret"))
    assert not cari(hasil.entri, "doa_puasa")
    assert hasil.pengumuman == []
    assert hasil.pengingat == [
        "Buat slide DITIADAKAN secara manual: Jumat, 8 Januari 2027: Doa & Puasa (retret)"]


def test_empat_hari_masuk_pengumuman():
    tiga = [batal("doa_1_jam"), batal("kaum_pria"), batal("hf_asyer")]
    assert minggu(*tiga).pengumuman == []
    hasil = minggu(*tiga, batal("doa_puasa"), pengumuman=["Info lain"])
    assert hasil.pengumuman[0].startswith("Ibadah Ditiadakan\n• Senin, 4 Januari 2027: Doa 1 Jam")
    assert hasil.pengumuman[1] == "Info lain"
    assert hasil.pengingat == []


def test_pengingat_perjamuan_kudus(tmp_path):
    assert minggu().pengingat == []                                     # Minggu 10 Januari
    hasil = minggu(senin=date(2026, 12, 28))                            # Minggu 3 Januari
    assert "Perjamuan Kudus: Minggu, 3 Januari 2027" in hasil.pengingat[0]
    assert minggu(senin=date(2027, 1, 11)).pengingat == []              # Minggu 17 Januari
    assert minggu(batal("ibadah_raya"), senin=date(2026, 12, 28)).pengingat[-1].startswith("Buat")
