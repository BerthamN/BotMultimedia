import logging

import pytest

from app.config import ROOT, ConfigError, muat_jadwal, muat_rahasia
from app.log import Penyamar

ASLI = (ROOT / "config" / "jadwal.yaml").read_text(encoding="utf-8")


def test_jadwal_asli_valid():
    assert muat_jadwal().ibadah


@pytest.mark.parametrize("lama, baru", [
    ('jam: "19:00"', 'jam: "25:00"'),
    ('jam: "19:00"', "jam: 19:00"),
    ("hari: senin", "hari: senen"),
    ("wajib: true, lokasi", "wajib: ya, lokasi_x: 1, lokasi"),
    ("wajib: false", "wajib: mungkin"),
    ("HF Zebulon", "HF Asyer"),
    ("kode: hf_zebulon", "kode: hf_asyer"),
    ("kode: youth", "kode: Youth Sabtu"),
    ("Asia/Jayapura", "Asia/Ambon"),
])
def test_jadwal_salah_ditolak(tmp_path, lama, baru):
    file = tmp_path / "jadwal.yaml"
    file.write_text(ASLI.replace(lama, baru, 1), encoding="utf-8")
    with pytest.raises(ConfigError):
        muat_jadwal(file)


def test_whitelist(tmp_path):
    file = tmp_path / ".env"
    file.write_text("WHITELIST_MULMED=12, 34\n", encoding="utf-8")
    assert muat_rahasia(file).whitelist["WHITELIST_MULMED"] == {12, 34}
    file.write_text("WHITELIST_MULMED=abc\n", encoding="utf-8")
    with pytest.raises(ConfigError):
        muat_rahasia(file)


def test_rahasia_disamarkan():
    record = logging.LogRecord("t", logging.INFO, "", 0, "token=%s", ("abc123",), None)
    assert "abc123" not in Penyamar(["abc123"]).format(record)
