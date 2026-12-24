from datetime import date

import pytest
from pptx import Presentation

from app.ppt import Entri, PptError, buat_ppt

SENIN, MINGGU = date(2027, 1, 4), date(2027, 1, 10)


def teks_slide(path):
    return ["\n".join(s.text_frame.text for s in slide.shapes if s.has_text_frame)
            for slide in Presentation(path).slides]


def test_isi_hapus_urutkan(tmp_path):
    file = tmp_path / "hasil.pptx"
    buat_ppt([Entri("Youth", date(2027, 1, 9), "19:00"),
              Entri("Doa 1 Jam", SENIN, "19:00")], SENIN, MINGGU, file)
    teks = teks_slide(file)
    assert len(teks) == 8  # cover, sambutan, 2 ibadah, 4 slide penutup
    assert "DOA 1" in teks[2] and "YOUTH" in teks[3]
    assert "19.00 WIT" in teks[2] and "Senin, 4 Januari 2027" in teks[2]
    assert not any("{" in t for t in teks)


def test_hf_generik_dan_pengumuman(tmp_path):
    file = tmp_path / "hasil.pptx"
    buat_ppt([Entri("HF Asyer", date(2027, 1, 7), keluarga="Kel. A"),
              Entri("Kaum Wanita Wilayah", date(2027, 1, 6))],
             SENIN, MINGGU, file, pengumuman=["Baris satu\nBaris dua"])
    teks = teks_slide(file)
    assert "Kaum Wanita Wilayah" in teks[2]
    assert "ASYER" in teks[4] and "Kel. A" in teks[4]
    assert "Baris satu\nBaris dua" in teks[5]


def test_peringatan_info_tanpa_slot(tmp_path):
    hasil = buat_ppt([Entri("Ibadah Raya", MINGGU, "09:00", catatan="x")],
                     SENIN, MINGGU, tmp_path / "a.pptx")
    assert hasil == []  # slide 12 punya slot catatan
    hasil = buat_ppt([Entri("40 Menit Dalam Lawatan Tuhan (Kesembuhan Ilahi)",
                            date(2027, 1, 6), catatan="x")], SENIN, MINGGU, tmp_path / "b.pptx")
    assert "catatan tidak tampil" in hasil[0]


@pytest.mark.parametrize("entri", [
    [Entri("Youth", date(2027, 1, 20))],
])
def test_ditolak(tmp_path, entri):
    with pytest.raises(PptError):
        buat_ppt(entri, SENIN, MINGGU, tmp_path / "a.pptx")


def test_hf_digandakan_dan_urut(tmp_path):
    file = tmp_path / "a.pptx"
    kamis = date(2027, 1, 7)
    buat_ppt([Entri("HF Yehuda", kamis, "19:00"), Entri("HF Asyer", kamis, "19:00"),
              Entri("HF Zebulon", kamis, "18:00")], SENIN, MINGGU, file)
    teks = teks_slide(file)
    assert len(teks) == 10  # 2 awal, pembuka, 3 HF, 4 penutup
    assert [n for t in teks for n in ("ZEBULON", "ASYER", "YEHUDA") if n in t] == \
        ["ZEBULON", "ASYER", "YEHUDA"]
    assert not any("{" in t for t in teks)


def test_event_ganda_dan_gambar_ikut_tersalin(tmp_path):
    file = tmp_path / "a.pptx"
    buat_ppt([Entri("KKR", MINGGU, "18:00"), Entri("Koinonia", date(2027, 1, 6))],
             SENIN, MINGGU, file)
    slides = list(Presentation(file).slides)
    assert "Koinonia" in teks_slide(file)[2] and "KKR" in teks_slide(file)[3]
    gambar = [sorted(r.target_ref for r in s.part.rels.values() if "image" in r.reltype)
              for s in slides[2:4]]
    assert gambar[0] == gambar[1]


@pytest.mark.parametrize("jumlah, slide", [(0, 0), (3, 1), (4, 2), (7, 3)])
def test_pengumuman_maksimal_tiga(tmp_path, jumlah, slide):
    file = tmp_path / "a.pptx"
    buat_ppt([], SENIN, MINGGU, file, pengumuman=[f"Info {i}" for i in range(jumlah)])
    halaman = [t for t in teks_slide(file) if "PENGUMUMAN" in t]
    assert len(halaman) == slide
    assert all(t.count("Info ") <= 3 for t in halaman)
    assert sum(t.count("Info ") for t in halaman) == jumlah


def runs(path, penanda):
    return [r for s in Presentation(path).slides for k in s.shapes if k.has_text_frame
            for p in k.text_frame.paragraphs for r in p.runs if penanda in r.text]


def test_font_mengecil_hanya_bila_panjang(tmp_path):
    file = tmp_path / "a.pptx"
    peringatan = buat_ppt(
        [Entri("HF Asyer", date(2027, 1, 7), keluarga="Kel. Pendek"),
         Entri("HF Yehuda", date(2027, 1, 7), keluarga="Kel. Bapak Ibu Contoh Panjang")],
        SENIN, MINGGU, file)
    assert runs(file, "Pendek")[0].font.size.pt == pytest.approx(47.94, abs=0.1)
    assert 33 < runs(file, "Panjang")[0].font.size.pt < 47
    assert peringatan == []


def test_terlalu_panjang_diperingatkan_tanpa_dipotong(tmp_path):
    file = tmp_path / "a.pptx"
    catatan = "kata " * 80
    hasil = buat_ppt([Entri("Kaum Pria", date(2027, 1, 5), catatan=catatan)], SENIN, MINGGU, file)
    assert "catatan terlalu panjang" in hasil[0]
    assert runs(file, "kata")[0].text.count("kata") == 80


def test_judul_pengumuman_tebal_dan_butir_panjang_pindah(tmp_path):
    file = tmp_path / "a.pptx"
    panjang = "Judul {}\n" + "\n".join(["• rincian"] * 4)
    buat_ppt([], SENIN, MINGGU, file, pengumuman=[panjang.format(i) for i in "ABC"])
    assert all(runs(file, f"Judul {i}")[0].font.bold for i in "ABC")
    assert not any(r.font.bold for r in runs(file, "rincian"))
    assert sum("PENGUMUMAN" in t for t in teks_slide(file)) == 2


def test_hf_selang_seling(tmp_path):
    file = tmp_path / "a.pptx"
    kamis, jumat = date(2027, 1, 7), date(2027, 1, 8)
    buat_ppt([Entri("HF Asyer", kamis), Entri("HF Zebulon", kamis), Entri("HF Yehuda", kamis),
              Entri("HF Asyer", jumat)], SENIN, MINGGU, file)
    posisi = [k.left for s in Presentation(file).slides for k in s.shapes
              if k.has_text_frame and "FAMILY" in k.text_frame.text
              and any(n in k.text_frame.text for n in ("ASYER", "ZEBULON", "YEHUDA"))]
    kiri, kanan = posisi[0], posisi[1]
    assert kiri < kanan
    assert posisi == [kiri, kanan, kiri, kiri]  # hari baru mulai lagi dari kiri