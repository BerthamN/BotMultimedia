"""Memuat dan memeriksa config/jadwal.yaml serta .env."""
import re
from dataclasses import dataclass
from pathlib import Path
from zoneinfo import ZoneInfo

import yaml
from dotenv import dotenv_values

ROOT = Path(__file__).resolve().parent.parent
HARI = ("senin", "selasa", "rabu", "kamis", "jumat", "sabtu", "minggu")
KOLOM = {"kode", "nama", "hari", "jam", "wajib", "lokasi"}
RAHASIA = ("TELEGRAM_BOT_TOKEN", "DEEPSEEK_API_KEY", "GEMINI_API_KEY")
PERAN = ("WHITELIST_PEMBUAT", "WHITELIST_MULMED", "WHITELIST_DEPARTEMEN")
POLA_KODE = re.compile(r"[a-z0-9_]+")
POLA_JAM = re.compile(r"([01]\d|2[0-3]):[0-5]\d")


class ConfigError(Exception):
    pass


@dataclass(frozen=True)
class Ibadah:
    kode: str
    nama: str
    hari: str
    jam: str | None
    wajib: bool
    lokasi: str | None


@dataclass(frozen=True)
class Jadwal:
    zona_waktu: str
    gereja: str
    ibadah: tuple[Ibadah, ...]


def _teks(nilai) -> bool:
    return isinstance(nilai, str) and bool(nilai.strip())


def muat_jadwal(path: Path = ROOT / "config" / "jadwal.yaml") -> Jadwal:
    try:
        data = yaml.safe_load(path.read_text(encoding="utf-8-sig"))
    except FileNotFoundError:
        raise ConfigError(f"File jadwal tidak ditemukan: {path}") from None
    except yaml.YAMLError as e:
        raise ConfigError(f"Format YAML salah di {path.name}:\n{e}") from None
    if not isinstance(data, dict):
        raise ConfigError(f"{path.name} kosong atau susunannya salah")

    salah = []
    zona, gereja, daftar = data.get("zona_waktu"), data.get("gereja"), data.get("ibadah")
    try:
        ZoneInfo(zona)
    except Exception:
        salah.append(f"zona_waktu tidak dikenal: {zona!r}")
    if not _teks(gereja):
        salah.append("gereja belum diisi")
    if not isinstance(daftar, list) or not daftar:
        salah.append("daftar ibadah kosong")
        daftar = []

    hasil, nama_terpakai, kode_terpakai = [], set(), set()
    for no, item in enumerate(daftar, 1):
        if not isinstance(item, dict) or set(item) != KOLOM:
            salah.append(f"ibadah ke-{no}: kolom harus tepat {', '.join(sorted(KOLOM))}")
            continue
        label = f"ibadah ke-{no} ({item['nama']})"
        jumlah_awal = len(salah)
        kode = item["kode"]
        if not (isinstance(kode, str) and POLA_KODE.fullmatch(kode)):
            salah.append(f"{label}: kode hanya boleh huruf kecil, angka, dan garis bawah")
        elif kode in kode_terpakai:
            salah.append(f"{label}: kode ganda")
        else:
            kode_terpakai.add(kode)
        if not _teks(item["nama"]):
            salah.append(f"{label}: nama kosong")
        elif item["nama"].casefold() in nama_terpakai:
            salah.append(f"{label}: nama ganda")
        else:
            nama_terpakai.add(item["nama"].casefold())
        if item["hari"] not in HARI:
            salah.append(f"{label}: hari salah {item['hari']!r}")
        jam = item["jam"]
        if jam is not None and not (isinstance(jam, str) and POLA_JAM.fullmatch(jam)):
            salah.append(f'{label}: jam salah {jam!r}, contoh yang benar "19:00" (pakai tanda kutip)')
        if not isinstance(item["wajib"], bool):
            salah.append(f"{label}: wajib harus true atau false")
        if item["lokasi"] is not None and not _teks(item["lokasi"]):
            salah.append(f"{label}: lokasi harus teks atau null")
        if len(salah) == jumlah_awal:
            hasil.append(Ibadah(**item))

    if salah:
        raise ConfigError("Jadwal bermasalah:\n- " + "\n- ".join(salah))
    return Jadwal(zona, gereja, tuple(hasil))


@dataclass(frozen=True)
class Rahasia:
    nilai: dict[str, str]
    whitelist: dict[str, frozenset[int]]

    def yang_kosong(self) -> list[str]:
        kosong = [k for k in RAHASIA if not self.nilai[k]]
        return kosong + [k for k in PERAN if not self.whitelist[k]]


def muat_rahasia(path: Path = ROOT / ".env") -> Rahasia:
    if not path.exists():
        raise ConfigError("File .env belum ada. Salin dari .env.example")
    env = dotenv_values(path, encoding="utf-8-sig")
    nilai = {k: (env.get(k) or "").strip() for k in RAHASIA}
    whitelist = {}
    for peran in PERAN:
        bagian = [b.strip() for b in (env.get(peran) or "").split(",") if b.strip()]
        if not all(b.isdecimal() for b in bagian):
            raise ConfigError(f"{peran}: ID harus angka, dipisah koma")
        whitelist[peran] = frozenset(map(int, bagian))
    return Rahasia(nilai, whitelist)
