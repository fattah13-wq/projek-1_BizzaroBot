"""Konfigurasi terpusat untuk URL marketplace BIZZARO.

Nilai default adalah URL resmi BIZZARO dari data referensi Bot-1. Variabel
lingkungan dengan nama yang sama tetap dapat dipakai untuk menimpa nilai
default tanpa mengubah kode handler.
"""
from __future__ import annotations

import os

DEFAULT_SHOPEE_STORE_URL = "https://id.shp.ee/jBKbfEjb"
DEFAULT_TOKOPEDIA_STORE_URL = "https://www.tokopedia.com/bizaro-mall"
DEFAULT_SHOPEE_PRODUCT_URL = (
    "https://shopee.co.id/BIZZARO-Jas-Hujan-FULL-SEALLER-Pria-Wanita-"
    "Raincoat-Setelan-Celana-Waterproof-Tebal-Kuat-Anti-Rembes-"
    "i.877940144.40301066207?extraParams={%22display_model_id%22%3A208520157141"
    "%2C%22model_selection_logic%22%3A3}&image_ids=id-11134207-822wl-moiwhmn2d81t5d"
)
DEFAULT_TOKOPEDIA_PRODUCT_URL = (
    "https://www.tokopedia.com/bizaro-mall/bizaro-jas-hujan-setelan-full-sealler-"
    "bahan-tebal-dan-nyaman-dipakai-untuk-pria-dan-wanita-"
    "1736286113975010933-1737656413018752629"
    "?extParam=src%3Dshop%26whid%3D19840047&aff_unique_id=&channel=others&chain_key="
)

_DEFAULTS = {
    "shopee_store_url": ("SHOPEE_STORE_URL", DEFAULT_SHOPEE_STORE_URL),
    "tokopedia_store_url": ("TOKOPEDIA_STORE_URL", DEFAULT_TOKOPEDIA_STORE_URL),
    "shopee_product_url": ("SHOPEE_PRODUCT_URL", DEFAULT_SHOPEE_PRODUCT_URL),
    "tokopedia_product_url": ("TOKOPEDIA_PRODUCT_URL", DEFAULT_TOKOPEDIA_PRODUCT_URL),
}


def ambil_konfigurasi_toko() -> dict[str, str]:
    """Kembalikan URL toko dan produk. Env yang kosong memakai nilai default."""
    hasil: dict[str, str] = {}
    for kunci, (nama_env, default) in _DEFAULTS.items():
        nilai = (os.getenv(nama_env) or "").strip()
        hasil[kunci] = nilai or default
    return hasil
