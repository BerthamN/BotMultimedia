"""Menggabungkan info baru ke info satu minggu yang sudah tersimpan."""
from dataclasses import replace
from datetime import date

from app.config import HARI, Jadwal
from app.jadwal import JAM_MALAM, Info, _entri
from app.kalender import tanggal_hari
from app.simpan import DataMinggu

KOLOM_ISI = ("kode", "nama", "hari", "tanggal", "jam", "lokasi", "catatan", "keluarga", "alasan")


def _tanggal(i: Info, jadwal: Jadwal, senin: date) -> date | None:
    if i.tanggal:
        return i.tanggal
    hari = i.hari or next((b.hari for b in jadwal.ibadah if b.kode == i.kode), "")
    return tanggal_hari(senin, hari) if hari in HARI else None


def _kunci(i: Info, jadwal: Jadwal, senin: date):
    tanggal = _tanggal(i, jadwal, senin)
    malam = bool(tanggal) and tanggal.weekday() == 6 and i.jam >= JAM_MALAM
    if malam and i.kode in ("", "ibadah_raya"):
        return ("raya_2", tanggal)
    return ("kode", i.kode) if i.kode else ("event", i.nama.strip().casefold(), tanggal)


def _timpa(lama: Info, baru: Info) -> Info:
    """Hanya kolom yang terisi yang menimpa. Status ditiadakan ikut info terbaru."""
    ubah = {k: getattr(baru, k) for k in KOLOM_ISI if getattr(baru, k)}
    if baru.hari or baru.tanggal:   # pindah hari: tanggal dan hari lama dibuang
        ubah.update(hari=baru.hari, tanggal=baru.tanggal)
    ubah["ditiadakan"] = baru.ditiadakan
    if not baru.ditiadakan:
        ubah["alasan"] = ""
    return replace(lama, **ubah)


def gabung(data: DataMinggu, info: list[Info], jadwal: Jadwal, senin: date,
           pengumuman: list[str] | tuple = ()) -> DataMinggu:
    """Satu panggilan = satu pesan. Beberapa jam untuk ibadah yang sama = beberapa sesi.

    JadwalError kalau ada info yang tidak bisa dijadwalkan; `data` tidak berubah.
    """
    kelompok: dict = {}
    for i in data.info:
        kelompok.setdefault(_kunci(i, jadwal, senin), []).append(i)

    masuk: dict = {}
    for i in info:
        kunci = _kunci(i, jadwal, senin)
        if kunci[0] == "event" and kunci[2] is None:   # event disebut tanpa tanggal
            cocok = [k for k in kelompok if k[0] == "event" and k[1] == kunci[1]]
            kunci = cocok[0] if len(cocok) == 1 else kunci
        masuk.setdefault(kunci, []).append(i)

    for kunci, baru in masuk.items():
        lama = kelompok.get(kunci, [])
        berjam = [b for b in baru if b.jam]
        # Ada jam baru: sesi lama diganti, kolom lainnya diwarisi.
        sesi = [_timpa(lama[0] if lama else b, b) for b in berjam] or lama or baru[:1]
        for b in baru:
            if not b.jam:
                sesi = [_timpa(s, b) for s in sesi]
        for s in sesi:
            _entri(s, jadwal, senin)   # periksa sebelum diterima
        kelompok[kunci] = list(dict.fromkeys(sesi))

    return DataMinggu([i for daftar in kelompok.values() for i in daftar],
                      list(dict.fromkeys([*data.pengumuman, *pengumuman])))