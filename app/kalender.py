"""Tanggal minggu Info Sepekan dan teks lokasi untuk slide."""
import re
from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo

from app.config import HARI

DI_GEREJA = re.compile(r"(?:di\s+)?gereja(?:\s+(?:lantai|lt\.?)\s*(\d+))?", re.IGNORECASE)


def hari_ini(zona: str, sekarang: datetime | None = None) -> date:
    """Tanggal hari ini menurut zona waktu gereja. `sekarang` untuk simulasi."""
    zona_waktu = ZoneInfo(zona)
    return (sekarang.astimezone(zona_waktu) if sekarang else datetime.now(zona_waktu)).date()


def minggu_berikutnya(acuan: date) -> tuple[date, date]:
    """(Senin, Minggu) setelah `acuan`. Kalau `acuan` hari Senin, ambil Senin depannya."""
    senin = acuan + timedelta(days=7 - acuan.weekday())
    return senin, senin + timedelta(days=6)


def tanggal_hari(senin: date, hari: str) -> date:
    return senin + timedelta(days=HARI.index(hari))


def teks_lokasi(lokasi: str | None) -> str:
    """Gereja lantai 1 tidak ditulis; lantai lain ditulis; selain itu apa adanya."""
    teks = (lokasi or "").strip()
    cocok = DI_GEREJA.fullmatch(teks)
    if not cocok:
        return teks
    lantai = cocok[1]
    return f"Lantai {lantai}" if lantai and lantai != "1" else ""
