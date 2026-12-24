"""Mengisi template PPT: isi slot, hapus yang kosong, urutkan slide."""
import copy
import math
import re
import textwrap
from dataclasses import dataclass
from datetime import date
from pathlib import Path

import yaml
from pptx import Presentation
from pptx.util import Pt

from app.config import ROOT, muat_jadwal

PETA = ROOT / "config" / "template_putih_biru.yaml"
SLOT = re.compile(r"\{([a-z_]+)\}")
MAKS_PENGUMUMAN = 3
HARI = ("Senin", "Selasa", "Rabu", "Kamis", "Jumat", "Sabtu", "Minggu")
BULAN = ("Januari", "Februari", "Maret", "April", "Mei", "Juni", "Juli",
         "Agustus", "September", "Oktober", "November", "Desember")


class PptError(Exception):
    pass


@dataclass(frozen=True)
class Entri:
    nama: str
    tanggal: date
    jam: str = ""        # "19:00"
    lokasi: str = ""     # teks yang tampil di slide
    catatan: str = ""
    keluarga: str = ""   # khusus HF
    kode: str = ""       # kode baku; kosong = dicari dari nama


def format_tanggal(t: date, hari: bool = True) -> str:
    teks = f"{t.day} {BULAN[t.month - 1]} {t.year}"
    return f"{HARI[t.weekday()]}, {teks}" if hari else teks


def _ganti_paragraf(p, isi: dict) -> bool:
    """Isi slot pada satu paragraf. False = paragraf jadi kosong dan harus dibuang."""
    ada = SLOT.findall(p.text)
    if not ada:
        return True
    if sum(len(SLOT.findall(r.text)) for r in p.runs) != len(ada):
        raise PptError(f"Slot terpotong format di template: {p.text!r}. Ketik ulang slotnya.")
    tak_dikenal = [s for s in ada if s not in isi]
    if tak_dikenal:
        raise PptError(f"Slot tidak dikenal di template: {tak_dikenal}")
    for r in p.runs:
        r.text = SLOT.sub(lambda m: " ".join(isi[m[1]].split("\n")), r.text)
    return bool(p.text.strip())


def _jumlah_baris(teks: list[str], lebar: float, ukuran: float, lebar_huruf: float) -> int:
    """Perkiraan jumlah baris. Baris kosong tetap dihitung satu."""
    muat = max(1, int(lebar / (lebar_huruf * ukuran)))
    total = 0
    for baris in teks:
        kata = baris.split()
        # Kata yang lebih panjang dari satu baris dipecah, seperti di PowerPoint.
        total += max(1, len(textwrap.wrap(" ".join(kata), muat))) if kata else 1
    return total


def _skala(teks: list[str], lebar: float, ukuran: float, slot: str, font: dict):
    """(skala font, muat?) untuk teks pada satu kotak."""
    jenis = {"ibadah": "judul", "nama_hf": "nama_hf"}.get(slot, "isi")
    lebar_huruf = font["lebar_huruf"][jenis]
    batas = font["batas_baris"][slot]
    langkah = round((1 - font["minimum"]) / font["langkah"])
    for i in range(langkah + 1):
        s = 1 - i * font["langkah"]
        baris = _jumlah_baris(teks, lebar, ukuran * s, lebar_huruf)
        # Judul nama HF tidak boleh terpotong di tengah kata.
        utuh = slot != "nama_hf" or all(len(k) * lebar_huruf * ukuran * s <= lebar
                                        for t in teks for k in t.split())
        if baris * s <= batas and utuh:
            return s, True
    return font["minimum"], False


def _ukuran(paragraf) -> float | None:
    return next((r.font.size.pt for p in paragraf for r in p.runs if r.font.size), None)


def _atur_font(shape, paragraf: list, slot: str, font: dict) -> bool:
    """Kecilkan font bila perlu. False = masih terlalu panjang pada ukuran minimum."""
    ukuran = _ukuran(paragraf)
    if slot not in font["batas_baris"] or not ukuran:
        return True
    s, muat = _skala([p.text for p in paragraf], shape.width / 12700, ukuran, slot, font)
    if s < 1:
        for p in paragraf:
            for r in p.runs:
                if r.font.size:
                    r.font.size = Pt(r.font.size.pt * s)
            jarak = p.line_spacing
            if hasattr(jarak, "pt"):   # jarak baris tetap ikut dikecilkan
                p.line_spacing = Pt(jarak.pt * s)
    return muat


def _isi_slide(slide, isi: dict, font: dict) -> list[str]:
    """Isi satu slide. Hasil: nama slot yang masih terlalu panjang."""
    kepanjangan = []
    for shape in list(slide.shapes):
        if not shape.has_text_frame or not SLOT.search(shape.text_frame.text):
            continue
        tf = shape.text_frame
        terisi = {}   # slot -> paragraf hasil isian
        for p in list(tf.paragraphs):
            # Nilai berbaris banyak (pengumuman, catatan): satu paragraf per baris.
            slot = SLOT.fullmatch(p.text.strip())
            baris = isi.get(slot[1], "").strip("\n").split("\n") if slot else []
            salinan = [p]
            for _ in baris[1:]:
                baru = copy.deepcopy(p._p)
                salinan[-1]._p.addnext(baru)
                salinan.append(type(p)(baru, tf))
            p_asal = p.text
            for i, q in enumerate(salinan):
                nilai = {**isi, slot[1]: baris[i]} if len(baris) > 1 else isi
                # Baris kosong sebagai jarak antar pengumuman tetap dipertahankan.
                if not _ganti_paragraf(q, nilai) and len(baris) <= 1:
                    if len(tf.paragraphs) > 1:
                        q._p.getparent().remove(q._p)
                        continue
                if slot:
                    terisi.setdefault(slot[1], []).append(q)
                else:
                    for nama in SLOT.findall(p_asal):
                        terisi.setdefault(nama, []).append(q)
        # Judul pengumuman (baris pertama tiap butir) ditebalkan.
        sebelumnya = ""
        for q in terisi.get("pengumuman", []):
            if q.text.strip() and not sebelumnya.strip():
                for r in q.runs:
                    r.font.bold = True
            sebelumnya = q.text
        for nama, paragraf in terisi.items():
            if not _atur_font(shape, paragraf, nama, font):
                kepanjangan.append(nama)
        if not tf.text.strip():
            shape._element.getparent().remove(shape._element)
    return kepanjangan


def _salin_slide(prs, asal):
    """Salinan utuh sebuah slide (latar, gambar, tautan), ditaruh di akhir."""
    baru = prs.slides.add_slide(asal.slide_layout)
    el = baru._element
    for anak in list(el):
        el.remove(anak)
    for anak in asal._element:
        el.append(copy.deepcopy(anak))
    # Relasi disamakan agar rId di dalam XML tetap menunjuk gambar yang benar.
    rels = baru.part.rels._rels
    rels.clear()
    rels.update({k: v for k, v in asal.part.rels._rels.items()
                 if not v.reltype.endswith("/notesSlide")})
    return type(baru)(el, baru.part)  # objek baru: cache isi lama tidak terpakai


def _bagi_pengumuman(daftar: list[str], slide, font: dict) -> list[str]:
    """Maksimal 3 butir per slide; kurang dari itu kalau tidak muat."""
    kotak = next(s for s in slide.shapes
                 if s.has_text_frame and "{pengumuman}" in s.text_frame.text)
    ukuran = _ukuran(kotak.text_frame.paragraphs)
    halaman, sisa = [], list(daftar)
    while sisa:
        jumlah = min(MAKS_PENGUMUMAN, len(sisa))
        while jumlah > 1 and not _skala("\n\n".join(sisa[:jumlah]).split("\n"),
                                        kotak.width / 12700, ukuran, "pengumuman", font)[1]:
            jumlah -= 1
        halaman.append("\n\n".join(sisa[:jumlah]))
        sisa = sisa[jumlah:]
    return halaman


def buat_ppt(entri: list[Entri], awal: date, akhir: date, keluaran: Path,
             pengumuman: list[str] | tuple = (), peta_path: Path = PETA) -> list[str]:
    """Simpan PPT ke `keluaran`. Hasil: daftar peringatan (info yang tidak tampil)."""
    peta = yaml.safe_load(peta_path.read_text(encoding="utf-8-sig"))
    prs = Presentation(ROOT / peta["file"])
    daftar_id = prs.slides._sldIdLst
    ids, slides = list(daftar_id), list(prs.slides)
    rencana, peringatan = [], []   # rencana: (nomor slide template, isi), urut tampil

    def pakai(nomor: int, isi: dict, label: str = ""):
        slot = set()
        for s in slides[nomor - 1].shapes:
            if s.has_text_frame:
                slot.update(SLOT.findall(s.text_frame.text))
        for kolom in ("jam", "lokasi", "catatan", "keluarga"):
            if isi.get(kolom) and kolom not in slot:
                peringatan.append(f"{label}: {kolom} tidak tampil, slide {nomor} tidak punya slotnya")
        rencana.append((nomor, isi, label))

    pakai(peta["awal"]["cover"], {"tanggal_awal": format_tanggal(awal, False),
                                  "tanggal_akhir": format_tanggal(akhir, False)})
    pakai(peta["awal"]["selamat_datang"], {})

    ibadah = muat_jadwal().ibadah
    kode_nama = {i.nama: i.kode for i in ibadah}
    posisi = {i.kode: n for n, i in enumerate(ibadah)}

    def kode_entri(e: Entri) -> str:
        return e.kode or kode_nama.get(e.nama, "")

    def nomor_slide(e: Entri) -> int:
        if kode_entri(e).startswith("hf_") or e.nama.startswith("HF "):
            return peta["hf"]
        return peta["ibadah"].get(kode_entri(e), peta["generik"])

    def kunci(e: Entri):
        return (e.tanggal, e.jam or "99:99", nomor_slide(e), posisi.get(kode_entri(e), 99))

    urutan_hf = {}   # tanggal -> jumlah HF yang sudah dipakai
    for e in sorted(entri, key=kunci):
        if not awal <= e.tanggal <= akhir:
            raise PptError(f"{e.nama}: tanggal {e.tanggal} di luar minggu ini")
        isi = {"tanggal": format_tanggal(e.tanggal),
               "jam": f"{e.jam.replace(':', '.')} WIT" if e.jam else "",
               "lokasi": e.lokasi, "catatan": e.catatan, "keluarga": e.keluarga}
        nomor = nomor_slide(e)
        if nomor == peta["hf"]:
            ke = urutan_hf.get(e.tanggal, 0)
            if ke == 0:
                pakai(peta["hf_pembuka"], {"tanggal": isi["tanggal"]}, e.nama)
            urutan_hf[e.tanggal] = ke + 1
            isi["nama_hf"] = e.nama[3:].upper()
            if ke % 2:   # selang-seling: kiri, kanan, kiri
                nomor = peta["hf_kanan"]
        elif nomor == peta["generik"]:
            isi["ibadah"] = e.nama
        pakai(nomor, isi, e.nama)

    daftar = [p.strip() for p in pengumuman if p.strip()]
    for teks in _bagi_pengumuman(daftar, slides[peta["pengumuman"] - 1], peta["font"]):
        pakai(peta["pengumuman"], {"pengumuman": teks}, "Pengumuman")
    for nomor in peta["akhir"]:
        pakai(nomor, {})

    # Semua salinan dibuat dulu selagi slide asli belum diisi.
    terpakai, tujuan = set(), []
    for nomor, _, _ in rencana:
        if nomor in terpakai:
            salinan = _salin_slide(prs, slides[nomor - 1])
            tujuan.append((salinan, list(daftar_id)[-1]))
        else:
            terpakai.add(nomor)
            tujuan.append((slides[nomor - 1], ids[nomor - 1]))
    for (slide, _), (_, isi, label) in zip(tujuan, rencana):
        for slot in _isi_slide(slide, isi, peta["font"]):
            peringatan.append(f"{label}: {slot} terlalu panjang, cek slide-nya")

    # Susun ulang daftar slide; slide yang tidak dipakai ikut terbuang dari file.
    for sid in list(daftar_id):
        daftar_id.remove(sid)
    for i, sid in enumerate(ids, 1):
        if i not in terpakai:
            prs.part.drop_rel(sid.rId)
    for _, sid in tujuan:
        daftar_id.append(sid)
    keluaran.parent.mkdir(parents=True, exist_ok=True)
    prs.save(keluaran)
    return peringatan
