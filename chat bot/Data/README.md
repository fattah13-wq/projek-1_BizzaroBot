# Folder Data

`stock_barang.json` dan `faq.json` adalah data referensi (seed) yang berasal dari
Bot-1. Skrip migrasi mengimpor data tersebut ke `umkm.db` tanpa menghapus JSON.

- `stock_barang.json`: 4 kategori produk, 9 warna per kategori, harga, kelompok
  usia, dan URL marketplace per produk.
- `faq.json`: 5 kategori dan 14 pertanyaan beserta jawaban dan kata kunci.
- `komplain.json` dan `penilaian.json`: file riwayat lama. Keduanya boleh kosong
  atau tidak ada. Migrasi melewati file kosong/tidak ada tanpa menghapus data
  yang sudah tersimpan di database.
- `schema.sql`: dokumentasi skema SQLite.
- `umkm.db`: dibuat otomatis saat migrasi atau saat bot dimulai. File lokal ini
  diabaikan oleh Git karena dapat berisi data pelanggan.

Perintah migrasi yang aman:

```bash
python3 scripts/migrate_json_to_sqlite.py
```

Jalankan ulang perintah ini setelah mengubah data JSON. Migrasi bersifat
idempoten: data yang sama tidak digandakan, file kosong dilewati, dan JSON yang
rusak dilaporkan tanpa menimpa database.
