"""Menyusun jadwal satu minggu dari jadwal default dan info yang masuk."""
from dataclasses import dataclass, replace
from datetime import date, timedelta

from app.config import HARI, Jadwal
from app.kalender import tanggal_hari, teks_lokasi
from app.ppt import Entri

JAM_MALAM = "17:00"   # ibadah Minggu mulai jam ini dianggap Ibadah Raya II


class JadwalError(Exception):
    pass


@dataclass(frozen=True)
class Info:
    """Satu info yang masuk. Kolom kosong berarti memakai jadwal default."""
    kode: str = ""                # kosong = event
    nama: str = ""                # nama event
    hari: str = ""                # senin..minggu
    tanggal: date | None = None   # mengalahkan `hari`
    jam: str = ""                 # "19:00"
    lokasi: str = ""
    catatan: str = ""
    keluarga: str = ""


def _entri(info: Info, jadwal: Jadwal, senin: date) -> Entri:
    baku = {i.kode: i for i in jadwal.ibadah}
    if info.kode and info.kode not in baku:
        raise JadwalError(f"Kode ibadah tidak dikenal: {info.kode}")
    dasar = baku.get(info.kode)
    label = dasar.nama if dasar else info.nama or "Event tanpa nama"

    hari = info.hari or (dasar.hari if dasar else "")
    if info.tanggal:
        tanggal = info.tanggal
    elif hari in HARI:
        tanggal = tanggal_hari(senin, hari)
    else:
        raise JadwalError(f"{label}: hari atau tanggal belum jelas")
    if not senin <= tanggal <= senin + timedelta(days=6):
        raise JadwalError(f"{label}: tanggal {tanggal} di luar minggu ini")

    kode, nama = info.kode, dasar.nama if dasar else info.nama
    malam = tanggal.weekday() == 6 and info.jam >= JAM_MALAM
    if malam and kode in ("", "ibadah_raya"):   # dikenali dari jam, bukan nama
        kode, nama, dasar = "ibadah_raya_2", info.nama, None
        nama = nama or "Ibadah Raya II"
    if not nama:
        raise JadwalError(f"Event pada {tanggal} belum punya nama")

    return Entri(nama, tanggal,
                 jam=info.jam or (dasar.jam if dasar else None) or "",
                 lokasi=teks_lokasi(info.lokasi or (dasar.lokasi if dasar else None)),
                 catatan=info.catatan, keluarga=info.keluarga, kode=kode)


def _gabung(daftar: list[Entri]) -> list[Entri]:
    """Ibadah yang sama, di hari dan tempat yang sama, jadi satu slide."""
    hasil = {}
    for e in sorted(daftar, key=lambda e: e.jam):
        kunci = (e.kode or e.nama.casefold(), e.tanggal, e.lokasi.casefold(), e.keluarga)
        lama = hasil.get(kunci)
        if not lama:
            hasil[kunci] = e
            continue
        jam = [j for j in lama.jam.split(" & ") + [e.jam] if j]
        catatan = [c for c in (lama.catatan, e.catatan) if c]
        hasil[kunci] = replace(lama, jam=" & ".join(dict.fromkeys(jam)),
                               catatan="\n".join(dict.fromkeys(catatan)))
    return list(hasil.values())


def susun_jadwal(jadwal: Jadwal, info: list[Info], senin: date) -> list[Entri]:
    """Ibadah wajib masuk otomatis; yang lain hanya kalau diinfokan."""
    daftar = [_entri(i, jadwal, senin) for i in info]
    ada = {e.kode for e in daftar}
    daftar += [_entri(Info(kode=i.kode), jadwal, senin)
               for i in jadwal.ibadah if i.wajib and i.kode not in ada]
    urutan = {i.kode: n for n, i in enumerate(jadwal.ibadah)}
    return sorted(_gabung(daftar),
                  key=lambda e: (e.tanggal, e.jam or "99:99", urutan.get(e.kode, 99)))
