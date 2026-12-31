# Modul Database Chatbot Layanan UMKM (BIZZARO)

Modul ini menyimpan data operasional di SQLite (`Data/umkm.db`) dan mencatat
foto di `src/assets/foto/`. Data JSON di `Data/` dipakai sebagai sumber
referensi/migrasi.

## Struktur aktual

```text
chat bot/
├── Data/
│   ├── stock_barang.json       # 4 produk, 9 warna per produk, harga, URL
│   ├── faq.json                # 5 kategori, 14 pertanyaan + kata kunci
│   ├── komplain.json           # riwayat lama (boleh kosong)
│   ├── penilaian.json          # opsional (boleh tidak ada)
│   ├── umkm.db                 # database SQLite lokal, tidak di-commit
│   ├── schema.sql              # dokumentasi skema
│   └── README.md
├── src/
│   ├── __init__.py
│   ├── database.py             # koneksi, skema, migrasi, CRUD
│   ├── config.py               # URL marketplace terpusat
│   ├── product_images.py       # resolusi foto produk
│   └── assets/foto/
│       ├── README.md
│       ├── brand/              # logo BIZZARO
│       ├── model/              # foto model dewasa/anak
│       └── products/           # raincoat-*.png dan rainsuit-*.png
├── scripts/
│   ├── migrate_json_to_sqlite.py
│   └── inspect_records.py
├── tests/
│   ├── helpers.py
│   ├── test_database.py
│   ├── test_product.py
│   ├── test_faq.py
│   └── test_support.py
├── main.py
├── codebase/
├── requirements.txt
└── README.md
```

## Tabel database

| Tabel | Isi |
|---|---|
| `categories` | Kategori produk: Setelan Dewasa, Ponco, Setelan Anak, Ponco Celana Anak. |
| `products` | Nama, kategori, ukuran, deskripsi, kelompok usia (`age_group`), URL produk Shopee/Tokopedia, harga, stok umum. |
| `product_variants` | Warna, SKU opsional, dan stok per warna. |
| `product_assets` | Path relatif, jenis aset (`brand`, `model`, `product`), tipe media, ukuran, hash, relasi foto ke produk/variasi. |
| `faq_categories` | Kategori FAQ dan urutan tampil. |
| `faq_items` | Pertanyaan, jawaban, kata kunci (JSON), urutan, status aktif. |
| `complaints` | Isi komplain, waktu, `chat_id`, `user_id`, `username`, status tindak lanjut (`baru` secara default). |
| `ratings` | Nilai 1–5, waktu, `chat_id`, `user_id`, catatan opsional. |
| `migration_log` | Hash file sumber agar impor yang sama tidak diulang dan tidak menggandakan data. |

## Aturan migrasi

- `import_legacy_json()` mengimpor `stock_barang.json`, `faq.json`,
  `komplain.json`, dan `penilaian.json`, lalu memindai foto.
- File yang tidak ada, kosong (0 byte), atau berisi `{}`/`[]` dilewati. Data
  yang sudah ada di database tidak dihapus.
- JSON rusak menghasilkan `ValueError` dengan nama file dan posisi baris/kolom.
- Produk dan varian di-upsert berdasarkan kunci stabil, sehingga impor ulang
  tidak menggandakan baris.
- Komplain dan penilaian memakai hash record (`legacy_hash`) untuk mencegah
  duplikasi, termasuk saat `--force`.
- `--force` hanya memaksa impor ulang sumber; tidak menghapus database.
- Database lama yang belum memiliki kolom `age_group`, `shopee_product_url`,
  atau `tokopedia_product_url` di-upgrade otomatis oleh `init_db()` tanpa
  menghapus data.

## Perintah penting

Jalankan dari folder `chat bot`:

```bash
# Buat/perbarui database dari file JSON
python3 scripts/migrate_json_to_sqlite.py

# Paksa impor ulang sumber JSON
python3 scripts/migrate_json_to_sqlite.py --force

# Lihat komplain/penilaian terbaru (khusus admin, lokal)
python3 scripts/inspect_records.py --complaints --limit 20
python3 scripts/inspect_records.py --ratings --limit 20

# Jalankan pengujian
python3 -m unittest discover -s tests -v
```

## Integrasi dengan `main.py`

`main.py` memanggil `init_db()`, lalu `import_legacy_json()` secara aman
sebelum membaca data. Data produk dan FAQ dibaca lewat `get_inventory_legacy()`
dan `get_faq_legacy()`. Komplain dan penilaian baru ditulis ke database aktif
lewat `append_record_compat()` yang diarahkan ke `DB_PATH`.

`DB_PATH` dapat diarahkan ke file lain lewat variabel lingkungan
`BIZZARO_DB_PATH` (dipakai oleh test agar database proyek tidak tersentuh).

Data pelanggan tidak boleh dipublikasikan. File `Data/umkm.db`, `.env`, dan
file database lain sudah diabaikan oleh Git.
