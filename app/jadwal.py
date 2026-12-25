"""Menyusun jadwal satu minggu dari jadwal default dan info yang masuk."""
from dataclasses import dataclass, replace
from datetime import date, timedelta

from app.config import HARI, Jadwal
from app.kalender import tanggal_hari, teks_lokasi
from app.ppt import Entri, format_tanggal

JAM_MALAM = "17:00"   # ibadah Minggu mulai jam ini dianggap Ibadah Raya II
BATAS_HARI_DITIADAKAN = 4   # mulai sekian hari, daftarnya masuk Pengumuman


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
    ditiadakan: bool = False
    alasan: str = ""


@dataclass(frozen=True)
class Susunan:
    entri: list[Entri]        # yang dibuatkan slide
    pengumuman: list[str]     # untuk slide Pengumuman
    pengingat: list[str]      # untuk tim MulMed, tidak masuk PPT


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


def _kunci(e: Entri):
    return (e.kode or e.nama.casefold(), e.tanggal)


def susun_minggu(jadwal: Jadwal, info: list[Info], senin: date,
                 pengumuman: list[str] | tuple = ()) -> Susunan:
    """Ibadah wajib masuk otomatis; yang lain hanya kalau diinfokan."""
    semua = [(i, _entri(i, jadwal, senin)) for i in info]
    ada = {e.kode for _, e in semua}
    semua += [(Info(kode=i.kode), _entri(Info(kode=i.kode), jadwal, senin))
              for i in jadwal.ibadah if i.wajib and i.kode not in ada]
    urutan = {i.kode: n for n, i in enumerate(jadwal.ibadah)}

    def urut(e: Entri):
        return (e.tanggal, e.jam or "99:99", urutan.get(e.kode, 99))

    batal = {_kunci(e): (e, i.alasan.strip()) for i, e in semua if i.ditiadakan}
    daftar_batal = sorted(batal.values(), key=lambda x: urut(x[0]))
    # Info ditiadakan mengalahkan info lain untuk ibadah dan hari yang sama.
    aktif = sorted(_gabung([e for _, e in semua if _kunci(e) not in batal]), key=urut)

    pengumuman, pengingat = list(pengumuman), []
    baris = [(f"{format_tanggal(e.tanggal)}: {e.nama}", alasan) for e, alasan in daftar_batal]
    teks = [f"{b} ({alasan})" if alasan else b for b, alasan in baris]
    if len({e.tanggal for e, _ in daftar_batal}) >= BATAS_HARI_DITIADAKAN:
        pengumuman.insert(0, "\n".join(["Ibadah Ditiadakan"] + [f"• {t}" for t in teks]))
    else:
        pengingat += [f"Buat slide DITIADAKAN secara manual: {t}" for t in teks]

    minggu = senin + timedelta(days=6)
    if minggu.day <= 7 and any(e.kode == "ibadah_raya" and e.tanggal == minggu for e in aktif):
        pengingat.append(f"Perjamuan Kudus: {format_tanggal(minggu)} (Minggu pertama)")
    return Susunan(aktif, pengumuman, pengingat)


def susun_jadwal(jadwal: Jadwal, info: list[Info], senin: date) -> list[Entri]:
    """Hanya daftar ibadah yang dibuatkan slide."""
    return susun_minggu(jadwal, info, senin).entri
