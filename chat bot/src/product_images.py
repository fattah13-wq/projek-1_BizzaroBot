"""Resolusi gambar produk BIZZARO berdasarkan kategori dan warna.

Aturan nama file mengikuti aset yang sudah ada di `src/assets/foto/`:
- `products/raincoat-{warna}.png` untuk Ponco dan Ponco Celana Anak.
- `products/rainsuit-{warna}.png` untuk Setelan Dewasa dan Setelan Anak.
- `model/model-adult.png` dan `model/model-child.png` untuk pratinjau kategori.

Gambar anak memakai foto keluarga produk yang sama dengan Bot-1 karena arsip
aset tidak memiliki potongan khusus per warna untuk kategori anak.
"""
from __future__ import annotations

import re
from pathlib import Path

ASSET_DIR = Path(__file__).resolve().parent / "assets" / "foto"

PREFIKS_KATEGORI = {
    "setelan dewasa": "rainsuit",
    "setelan anak": "rainsuit",
    "ponco": "raincoat",
    "ponco celana anak": "raincoat",
}

KATEGORI_ANAK = {"setelan anak", "ponco celana anak"}

# Nama warna yang dinormalisasi -> bagian nama file gambar.
SLUG_WARNA = {
    "hitam": "hitam",
    "black": "hitam",
    "krem": "krem",
    "cream": "krem",
    "sage": "sage",
    "dusty pink": "dusty",
    "dusty": "dusty",
    "lilac": "lilac",
    "army": "army",
    "blue sky": "skyblue",
    "skyblue": "skyblue",
    "burgundy": "burgundy",
    "navy": "navy",
}


def _normalize(value: object) -> str:
    text = str(value or "").casefold().replace("_", " ")
    text = re.sub(r"[^a-z0-9\s]", " ", text)
    return " ".join(text.split())


def brand_logo_path() -> Path | None:
    """Kembalikan path logo BIZZARO, atau None jika aset belum tersedia."""
    path = ASSET_DIR / "brand" / "image-brand.png"
    return path if path.is_file() else None


def category_preview_path(category: object) -> Path | None:
    """Kembalikan foto model untuk pratinjau kategori (tanpa warna)."""
    category_key = _normalize(category)
    if category_key not in PREFIKS_KATEGORI:
        return None
    nama_file = "model-child.png" if category_key in KATEGORI_ANAK else "model-adult.png"
    path = ASSET_DIR / "model" / nama_file
    return path if path.is_file() else None


def product_photo_path(category: object, color: object = None) -> Path | None:
    """Kembalikan file gambar yang cocok untuk kategori dan warna tertentu.

    Pencocokan warna bersifat persis setelah normalisasi (huruf besar/kecil dan
    spasi ganda diabaikan). Jika gambar untuk warna tersebut tidak ada, fungsi
    mengembalikan None agar pemanggil dapat memakai fallback teks tanpa
    menampilkan foto produk yang salah.
    """
    category_key = _normalize(category)
    prefix = PREFIKS_KATEGORI.get(category_key)
    if not prefix:
        return None

    color_key = _normalize(color)
    if not color_key:
        return category_preview_path(category_key)

    slug = SLUG_WARNA.get(color_key)
    if not slug:
        # Warna di luar daftar resmi tidak boleh menebak file lain.
        return None

    path = ASSET_DIR / "products" / f"{prefix}-{slug}.png"
    return path if path.is_file() else None
