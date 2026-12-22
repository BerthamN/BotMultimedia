"""Jalankan: python -m app.main"""
import sys

from app.config import ConfigError, muat_jadwal, muat_rahasia
from app.log import siapkan_log


def main() -> int:
    try:
        jadwal = muat_jadwal()
        rahasia = muat_rahasia()
    except ConfigError as e:
        print(f"GAGAL: {e}")
        return 1
    log = siapkan_log(rahasia.nilai.values())
    wajib = sum(i.wajib for i in jadwal.ibadah)
    log.info("Pengaturan OK: %d ibadah (%d wajib)", len(jadwal.ibadah), wajib)
    if rahasia.yang_kosong():
        log.warning("Belum diisi di .env: %s", ", ".join(rahasia.yang_kosong()))
    return 0


if __name__ == "__main__":
    sys.exit(main())
