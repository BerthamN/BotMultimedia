"""Simpan dan baca info satu minggu: data/<tanggal Senin>.json."""
import json
import os
from dataclasses import asdict, dataclass, field, fields
from datetime import date, datetime, timezone
from pathlib import Path

from app.config import ROOT
from app.jadwal import Info

FOLDER = ROOT / "data"
VERSI = 1


class SimpanError(Exception):
    pass


@dataclass
class DataMinggu:
    info: list[Info] = field(default_factory=list)
    pengumuman: list[str] = field(default_factory=list)


def path_minggu(senin: date, folder: Path = FOLDER) -> Path:
    if senin.weekday() != 0:
        raise SimpanError(f"{senin} bukan hari Senin")
    return folder / f"{senin.isoformat()}.json"


def _ke_info(mentah: dict) -> Info:
    nilai = dict(mentah)
    if nilai.get("tanggal") is not None:
        nilai["tanggal"] = date.fromisoformat(nilai["tanggal"])
    info = Info(**nilai)   # kolom tak dikenal -> TypeError
    for f in fields(Info):
        isi = getattr(info, f.name)
        if f.name != "tanggal" and type(isi) is not type(f.default):
            raise ValueError(f"isi kolom {f.name} salah: {isi!r}")
    return info


def baca_minggu(senin: date, folder: Path = FOLDER) -> DataMinggu:
    """Minggu yang belum punya file dianggap kosong."""
    path = path_minggu(senin, folder)
    try:
        data = json.loads(path.read_text(encoding="utf-8-sig"))
        if data["versi"] != VERSI:
            raise ValueError(f"versi tidak dikenal: {data['versi']!r}")
        pengumuman = data["pengumuman"]
        if not (isinstance(pengumuman, list) and all(isinstance(p, str) for p in pengumuman)):
            raise ValueError("pengumuman harus daftar teks")
        return DataMinggu([_ke_info(i) for i in data["info"]], pengumuman)
    except FileNotFoundError:
        return DataMinggu()
    except (OSError, ValueError, KeyError, TypeError) as e:
        raise SimpanError(f"File {path.name} rusak atau tidak bisa dibaca: {e}") from None


def simpan_minggu(senin: date, data: DataMinggu, folder: Path = FOLDER) -> Path:
    """Tulis ke file sementara lalu ditukar. File lama yang rusak tidak ditimpa."""
    path = path_minggu(senin, folder)
    baca_minggu(senin, folder)
    info = []
    for i in data.info:
        baris = asdict(i)
        baris["tanggal"] = i.tanggal.isoformat() if i.tanggal else None
        info.append(baris)
    isi = {"versi": VERSI,
           "diperbarui": datetime.now(timezone.utc).isoformat(timespec="seconds"),
           "info": info, "pengumuman": list(data.pengumuman)}
    folder.mkdir(parents=True, exist_ok=True)
    sementara = path.with_suffix(".tmp")
    try:
        sementara.write_text(json.dumps(isi, ensure_ascii=False, indent=2), encoding="utf-8")
        os.replace(sementara, path)
    finally:
        sementara.unlink(missing_ok=True)
    return path