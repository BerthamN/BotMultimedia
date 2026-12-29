"""Alur per minggu: rotasi 4 file, terima info, buat PPT dari data tersimpan."""
import re
from datetime import date, timedelta
from pathlib import Path

from app.config import Jadwal
from app.gabung import gabung
from app.jadwal import Info, susun_minggu
from app.ppt import buat_ppt
from app.simpan import FOLDER, SimpanError, baca_minggu, simpan_minggu

MINGGU_ARSIP = 2   # disimpan selain minggu berjalan dan minggu depan
POLA_FILE = re.compile(r"(?:InfoSepekan_)?(\d{4}-\d{2}-\d{2})\.(?:json|pptx)")


def senin_berjalan(hari_ini: date) -> date:
    return hari_ini - timedelta(days=hari_ini.weekday())


def bersihkan(hari_ini: date, folder: Path = FOLDER) -> list[str]:
    """Hapus data dan PPT minggu yang lebih tua dari arsip. Hasil: nama yang terhapus."""
    batas = senin_berjalan(hari_ini) - timedelta(weeks=MINGGU_ARSIP)
    terhapus = []
    for path in sorted(folder.glob("*")):
        cocok = POLA_FILE.fullmatch(path.name)
        if not cocok:
            continue
        try:
            if date.fromisoformat(cocok[1]) < batas:
                path.unlink()
                terhapus.append(path.name)
        except (ValueError, OSError):   # tanggal aneh atau file sedang dibuka
            continue
    return terhapus


def tambah_info(info: list[Info], jadwal: Jadwal, senin: date, hari_ini: date,
                pengumuman: list[str] | tuple = (), folder: Path = FOLDER) -> None:
    """Satu panggilan = satu pesan. Hanya untuk minggu berjalan atau minggu depan."""
    bersihkan(hari_ini, folder)
    ini = senin_berjalan(hari_ini)
    if senin not in (ini, ini + timedelta(weeks=1)):
        raise SimpanError(f"Minggu {senin} bukan minggu berjalan atau minggu depan")
    data = gabung(baca_minggu(senin, folder), info, jadwal, senin, pengumuman)
    simpan_minggu(senin, data, folder)


def buat_ppt_minggu(jadwal: Jadwal, senin: date, hari_ini: date,
                    folder: Path = FOLDER) -> tuple[Path, list[str]]:
    """PPT dari data tersimpan. Hasil: (file, peringatan untuk tim MulMed)."""
    bersihkan(hari_ini, folder)
    data = baca_minggu(senin, folder)
    susunan = susun_minggu(jadwal, data.info, senin, data.pengumuman)
    keluaran = folder / f"InfoSepekan_{senin.isoformat()}.pptx"
    peringatan = buat_ppt(susunan.entri, senin, senin + timedelta(days=6), keluaran,
                          susunan.pengumuman)
    return keluaran, susunan.pengingat + peringatan