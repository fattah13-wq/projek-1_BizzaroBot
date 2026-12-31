# Aset Foto BIZZARO

Foto disimpan sebagai file biasa, bukan BLOB di SQLite. Resolusi foto ada di
`src/product_images.py`; metadata foto tercatat di tabel `product_assets`.

## Konvensi nama file

| Folder | Nama file | Kegunaan |
|---|---|---|
| `brand/` | `image-brand.png` | Logo BIZZARO. |
| `model/` | `model-adult.png` | Pratinjau kategori dewasa. |
| `model/` | `model-child.png` | Pratinjau kategori anak. |
| `products/` | `raincoat-{warna}.png` | Ponco dan Ponco Celana Anak. |
| `products/` | `rainsuit-{warna}.png` | Setelan Dewasa dan Setelan Anak. |

Slug warna yang dipakai pada nama file:

| Nama warna | Slug file |
|---|---|
| Hitam / Black | `hitam` |
| Krem / Cream | `krem` |
| Sage | `sage` |
| Dusty Pink / Dusty | `dusty` |
| Lilac | `lilac` |
| Army | `army` |
| Blue Sky / Sky Blue | `skyblue` |
| Burgundy | `burgundy` |
| Navy | `navy` |

## Fallback

- Warna dinormalisasi dulu (huruf kecil, spasi ganda dirapikan).
- Jika gambar untuk kategori dan warna itu tidak ada, fungsi mengembalikan
  `None`. Bot lalu mengirim informasi produk sebagai teks dengan tombol tanpa
  menampilkan foto warna lain.
- Jika pengiriman foto gagal, bot mengirim teks dan tombol sebagai cadangan.
- Kategori anak memakai foto `rainsuit-*`/`raincoat-*` yang sama dengan Bot-1
  karena belum ada foto khusus anak per warna.
