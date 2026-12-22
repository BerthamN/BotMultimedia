"""Jalankan: python -m app.contoh_ppt  (hasil: data/contoh.pptx). Data rekaan."""
from datetime import date

from app.config import ROOT
from app.ppt import Entri, buat_ppt


def main():
    hasil = ROOT / "data" / "contoh.pptx"
    peringatan = buat_ppt([
        Entri("Doa 1 Jam", date(2027, 1, 4), "19:00"),
        Entri("Kaum Pria", date(2027, 1, 5), "19:00", "Kel. Contoh, Jl. Contoh No. 1",
              "Titik kumpul di gereja pukul 18.30 WIT"),
        Entri("40 Menit Dalam Lawatan Tuhan (Kesembuhan Ilahi)", date(2027, 1, 6), "19:00"),
        Entri("HF Yehuda", date(2027, 1, 7), "19:00", "Jl. Contoh No. 2", "", "Kel. Contoh"),
        Entri("HF Asyer", date(2027, 1, 7), "19:00", "Jl. Contoh No. 3", "", "Kel. Contoh A"),
        Entri("HF Zebulon", date(2027, 1, 7), "19:00", "Jl. Contoh No. 4",
              "Kumpul di gereja pukul 18.30 WIT", "Kel. Contoh B"),
        Entri("Kaum Wanita Wilayah", date(2027, 1, 6), "16:00", "GSJA Contoh"),
        Entri("KKR", date(2027, 1, 10), "18:00"),
        Entri("Doa & Puasa", date(2027, 1, 8), "18:00"),
        Entri("Youth", date(2027, 1, 9), "19:00", "Lantai 2"),
        Entri("Ibadah Raya", date(2027, 1, 10), "09:00"),
        Entri("Sekolah Minggu", date(2027, 1, 10), "09:00", "Lantai 2"),
    ], date(2027, 1, 4), date(2027, 1, 10), hasil,
        pengumuman=[
            "Pendaftaran Baptisan Selam\n• Daftar paling lambat 10 Januari\n• Hubungi sekretariat gereja",
            "Kerja Bakti\nHari Sabtu pukul 08.00 WIT.",
            "Latihan Paduan Suara\nSetiap hari Jumat.",
            "Pendataan Jemaat Baru\nDibuka setelah Ibadah Raya.",
            "Kebersihan\nMohon menjaga kebersihan ruang ibadah.",
            "Parkir\nKendaraan diparkir dengan tertib.",
        ])
    print("Tersimpan:", hasil)
    for p in peringatan:
        print("PERINGATAN:", p)


if __name__ == "__main__":
    main()
