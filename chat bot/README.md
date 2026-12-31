# BIZZARO Telegram Bot (Bot-2)

Bot Telegram layanan pelanggan untuk UMKM BIZZARO (jas hujan). Project ini
memakai arsitektur modular dan database SQLite sebagai penyimpanan utama.
Fungsinya mengikuti Bot-1, tetapi kode ditata ulang dalam modul terpisah.

## Fitur

- `/start` — menu utama dan daftar perintah.
- `/barang` — katalog 4 kategori, 9 warna per kategori, foto produk, harga,
  tombol Shopee/Tokopedia, dan WhatsApp.
- `/faq` — 5 kategori FAQ, 14 pertanyaan dengan jawaban masing-masing, serta
  pertanyaan bebas dengan pencocokan kata kunci.
- `/komplain` — menyimpan keluhan ke SQLite lalu memberi tombol WhatsApp.
- `/penilaian` — validasi nilai 1–5, simpan ke SQLite, dan tombol kembali ke
  produk.
- `/admin` — tombol kontak WhatsApp admin.
- `/selesai` — mengakhiri interaksi aktif dan menghapus status percakapan.

Semua teks untuk pelanggan berbahasa Indonesia. Nomor WhatsApp dan token
Telegram tidak ditulis di kode; keduanya dibaca dari `.env`.

## Struktur folder

```text
chat bot/
├── main.py                  # inisialisasi, konfigurasi, registrasi handler
├── codebase/
│   ├── menu.py              # menu utama (/start)
│   ├── barang.py            # kategori, warna, foto, tombol marketplace
│   ├── faq.py               # kategori FAQ, jawaban, pencarian bebas
│   ├── komplain.py          # input dan penyimpanan keluhan
│   ├── penilaian.py         # validasi dan penyimpanan penilaian
│   └── admin.py             # kontak admin
├── src/
│   ├── database.py          # skema, migrasi, CRUD SQLite
│   ├── config.py            # URL marketplace terpusat
│   ├── product_images.py    # resolusi gambar produk
│   └── assets/foto/         # brand, model, dan foto produk
├── scripts/
│   ├── migrate_json_to_sqlite.py
│   └── inspect_records.py
├── Data/
│   ├── stock_barang.json    # data referensi produk
│   ├── faq.json             # data referensi FAQ
│   ├── komplain.json        # riwayat lama (boleh kosong)
│   ├── penilaian.json       # opsional (boleh tidak ada)
│   ├── schema.sql           # dokumentasi skema
│   └── umkm.db              # database lokal, tidak di-commit
├── tests/                   # unit test tanpa token Telegram asli
├── requirements.txt
├── .env.example
└── README_DATABASE.md
```

## Instalasi

```bash
cd "chat bot"
python3 -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

## Konfigurasi

1. Salin `.env.example` menjadi `.env`.
2. Isi `API_TOKEN` dengan token bot dari BotFather.
3. Isi `WHATSAPP_NUMBER` dengan nomor admin (boleh format `+62...`; bot
   menormalkan menjadi angka).
4. Opsional: timpa URL marketplace lewat variabel `SHOPEE_STORE_URL`,
   `TOKOPEDIA_STORE_URL`, `SHOPEE_PRODUCT_URL`, `TOKOPEDIA_PRODUCT_URL`.
   Nilai default ada di `src/config.py` dan sama dengan data referensi Bot-1.

Jangan pernah meng-commit `.env` atau `Data/umkm.db`. Keduanya sudah masuk
`.gitignore`.

## Database SQLite

Database utama: `Data/umkm.db`. Saat bot mulai, `main.py` menjalankan
`init_db()` dan `import_legacy_json()`. Migrasi bersifat idempoten:

- Data produk dan FAQ diimpor dari `Data/stock_barang.json` dan
  `Data/faq.json`.
- File kosong, tidak ada, atau `{}` dilewati tanpa menghapus data yang sudah
  tersimpan.
- JSON rusak dilaporkan dengan pesan yang jelas.
- Impor ulang tidak menggandakan produk, varian, FAQ, komplain, atau
  penilaian.

Migrasi manual:

```bash
python3 scripts/migrate_json_to_sqlite.py
python3 scripts/migrate_json_to_sqlite.py --force   # impor ulang paksa
```

Jika katalog atau FAQ kosong, bot berhenti dengan pesan `DATA BELUM SIAP`
supaya tidak melayani pelanggan dengan data kosong.

Tabel: `categories`, `products`, `product_variants`, `product_assets`,
`faq_categories`, `faq_items`, `complaints`, `ratings`, `migration_log`.

### Melihat komplain dan penilaian

Data pelanggan hanya untuk admin/developer dan ditampilkan lokal di terminal:

```bash
python3 scripts/inspect_records.py --complaints --limit 20
python3 scripts/inspect_records.py --ratings --limit 20
```

Jangan bagikan output yang berisi data pelanggan.

## Produk

- Kategori: Setelan Dewasa (Rp85.000), Ponco (Rp80.000), Setelan Anak
  (Rp75.000), Ponco Celana Anak (Rp75.000).
- Warna: Hitam, Krem, Sage, Dusty Pink, Lilac, Army, Blue Sky, Burgundy, Navy.
- Pencarian warna tidak peka huruf besar/kecil, mendukung kata lebih dari satu
  (contoh `Dusty Pink`, `Blue Sky`), dan menolak warna yang tidak ada.
- Bot tidak menampilkan stok sebagai data real-time dan tidak menampilkan
  ukuran kosong.
- Setelah hasil tampil, pelanggan dapat mencari warna lain di kategori yang
  sama atau mengetik `selesai`.

### Tombol marketplace

Hasil produk menampilkan: `Beli di Shopee`, `Beli di Tokopedia`,
`Kunjungi Toko Shopee`, `Kunjungi Toko Tokopedia`, dan
`Tanya Penjual via WhatsApp`. URL produk khusus dipakai bila tersedia; jika
tidak, bot memakai URL produk terpusat di `src/config.py`.

### Gambar produk

Foto berada di `src/assets/foto/` dan tidak disimpan sebagai BLOB. Aturan nama
file ada di `src/assets/foto/README.md`. Jika foto untuk warna tertentu tidak
ada atau gagal dikirim, bot mengirim teks produk beserta tombol tanpa
menampilkan foto yang salah.

## FAQ

- 5 kategori: Pemesanan (3), Pembayaran (2), Pengiriman (2), Informasi Produk
  (3), Layanan (4). Total 14 pertanyaan dengan jawaban dan kata kunci masing-
  masing.
- Tombol kategori menghasilkan tombol pertanyaan; setiap tombol menampilkan
  jawaban pertanyaan itu saja.
- Pencarian bebas memakai batas kata (`word boundary`), jadi tidak terjadi
  pencocokan substring longgar.
- Pertanyaan yang tidak dikenali mendapat pesan maaf dan tombol WhatsApp.

## Pengujian

```bash
python3 -m unittest discover -s tests -v
```

Test memakai database sementara dan mock Telegram; token asli tidak
dibutuhkan dan `Data/umkm.db` proyek tidak disentuh. Cakupan:

- `tests/test_database.py` — inisialisasi, migrasi, file kosong/rusak,
  idempotensi, komplain, penilaian.
- `tests/test_product.py` — kategori, warna, foto, tombol marketplace.
- `tests/test_faq.py` — kategori, jawaban, pencarian bebas, fallback.
- `tests/test_support.py` — perintah, komplain, penilaian, admin, WhatsApp.

## Alur Git (PKL Week 3)

- Jangan commit langsung ke `main`.
- Gunakan branch fitur, misalnya `feature/database-migration`,
  `feature/product-catalog`, `feature/faq-system`,
  `feature/customer-support`, `feature/testing-docs`.
- Commit dengan pesan jelas, push branch, lalu buat Pull Request untuk direview
  sebelum merge.
- Jangan pernah memasukkan `.env`, token, nomor WhatsApp pribadi, atau file
  database berisi data pelanggan.

## Keterbatasan

- Bot belum diuji dengan token Telegram live dari environment ini; pengujian
  otomatis memakai mock.
- Stok di database adalah data referensi, bukan sinkronisasi real-time
  marketplace.
- Foto kategori anak memakai foto keluarga produk yang sama dengan Bot-1 karena
  aset belum memiliki foto terpisah per warna untuk kategori anak.
- File `komplain.json` dan `penilaian.json` lama di Bot-2 kosong; riwayat
  pelanggan Bot-1 tidak disalin demi privasi.
