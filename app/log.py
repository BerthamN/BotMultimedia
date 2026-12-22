"""Log ke layar dan logs/bot.log. Rahasia selalu disamarkan.

Aturan: pesan mentah departemen tidak boleh dicatat.
"""
import logging
from logging.handlers import RotatingFileHandler

from app.config import ROOT


class Penyamar(logging.Formatter):
    def __init__(self, rahasia):
        super().__init__("%(asctime)s %(levelname)s %(name)s: %(message)s")
        self.rahasia = [r for r in rahasia if r]

    def format(self, record):
        teks = super().format(record)
        for r in self.rahasia:
            teks = teks.replace(r, "***")
        return teks


def siapkan_log(rahasia=()):
    folder = ROOT / "logs"
    folder.mkdir(exist_ok=True)
    handlers = [
        logging.StreamHandler(),
        RotatingFileHandler(folder / "bot.log", maxBytes=500_000, backupCount=3, encoding="utf-8"),
    ]
    for h in handlers:
        h.setFormatter(Penyamar(rahasia))
    logging.basicConfig(level=logging.INFO, handlers=handlers, force=True)
    return logging.getLogger("mulmed")
