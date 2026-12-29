from datetime import date

import pytest
from pptx import Presentation

from app.config import muat_jadwal
from app.jadwal import Info
from app.minggu import bersihkan, buat_ppt_minggu, tambah_info
from app.simpan import SimpanError

HARI_INI = date(2026, 12, 29)   # Selasa
JADWAL = muat_jadwal()


def test_rotasi_menyisakan_empat_minggu(tmp_path):
    simpan = ["2026-12-14.json", "2026-12-21.json", "2026-12-28.json", "2027-01-04.json",
              "InfoSepekan_2026-12-14.pptx", "contoh.pptx", ".gitkeep"]
    buang = ["2026-12-07.json", "InfoSepekan_2026-12-07.pptx"]
    for nama in simpan + buang:
        (tmp_path / nama).write_text("x")
    assert bersihkan(HARI_INI, tmp_path) == buang
    assert sorted(p.name for p in tmp_path.iterdir()) == sorted(simpan)


@pytest.mark.parametrize("senin", [date(2026, 12, 21), date(2027, 1, 11)])
def test_minggu_lain_ditolak(tmp_path, senin):
    with pytest.raises(SimpanError):
        tambah_info([Info(kode="youth")], JADWAL, senin, HARI_INI, folder=tmp_path)


def test_dari_info_sampai_ppt(tmp_path):
    senin = date(2027, 1, 4)
    tambah_info([Info(kode="youth", jam="18:00")], JADWAL, senin, HARI_INI, folder=tmp_path)
    tambah_info([], JADWAL, senin, HARI_INI, ["Kerja Bakti\nSabtu pagi."], tmp_path)
    file, peringatan = buat_ppt_minggu(JADWAL, senin, HARI_INI, tmp_path)
    teks = "\n".join(s.text_frame.text for sl in Presentation(file).slides
                     for s in sl.shapes if s.has_text_frame)
    assert "18.00 WIT" in teks and "Kerja Bakti" in teks
    assert any("Perjamuan Kudus" in p for p in peringatan) == (date(2027, 1, 10).day <= 7)