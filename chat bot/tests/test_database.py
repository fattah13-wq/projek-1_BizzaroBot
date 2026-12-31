import json
import shutil
import tempfile
import unittest
from pathlib import Path

from src.database import (
    add_product,
    append_record_compat,
    connect,
    get_complaints,
    get_faq_legacy,
    get_inventory_legacy,
    get_ratings,
    import_faq_json,
    import_inventory_json,
    import_legacy_json,
    init_db,
    save_complaint,
    save_rating,
    scan_photo_assets,
)

PROJECT_DIR = Path(__file__).resolve().parents[1]
PROJECT_DATA = PROJECT_DIR / "Data"


def buat_base_sementara() -> tempfile.TemporaryDirectory:
    return tempfile.TemporaryDirectory()


def tulis_json(path: Path, value) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False), encoding="utf-8")


FAKE_PRODUK = {
    "barang": [
        {
            "id": 1,
            "nama": "Setelan Dewasa",
            "kategori": "Setelan Dewasa",
            "kelompok_usia": "Dewasa",
            "harga": 85000,
            "ukuran": "",
            "shopee_product_url": "https://shopee.example/produk",
            "tokopedia_product_url": "",
            "warna": [{"nama": "Hitam", "stok": 4}, {"nama": "Blue Sky", "stok": 2}],
        }
    ]
}

FAKE_FAQ = {
    "pemesanan": {
        "pertanyaan": ["Bagaimana cara memesan produk?"],
        "kata_kunci": [["cara memesan"]],
        "jawaban": ["Silakan kunjungi marketplace resmi BIZZARO."],
    }
}


class TestRestoreDataAsli(unittest.TestCase):
    """Impor data referensi Bot-1 yang sudah dipulihkan di folder Data."""

    def test_produk_dan_faq_asli_tepat(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            (base / "Data").mkdir()
            shutil.copy(PROJECT_DATA / "stock_barang.json", base / "Data" / "stock_barang.json")
            shutil.copy(PROJECT_DATA / "faq.json", base / "Data" / "faq.json")
            db = base / "Data" / "umkm.db"
            hasil = import_legacy_json(base_dir=base, db_path=db)

            self.assertEqual(hasil["inventory"]["products"], 4)
            self.assertEqual(hasil["inventory"]["variants"], 36)
            self.assertEqual(hasil["inventory"]["skipped"], 0)
            self.assertEqual(hasil["faq"]["categories"], 5)
            self.assertEqual(hasil["faq"]["questions"], 14)
            self.assertEqual(hasil["faq"]["skipped"], 0)

            barang = get_inventory_legacy(db)
            self.assertEqual(
                sorted(item["kategori"] for item in barang),
                ["Ponco", "Ponco Celana Anak", "Setelan Anak", "Setelan Dewasa"],
            )
            harga = {item["kategori"]: item["harga"] for item in barang}
            self.assertEqual(
                harga,
                {
                    "Setelan Dewasa": 85000,
                    "Ponco": 80000,
                    "Setelan Anak": 75000,
                    "Ponco Celana Anak": 75000,
                },
            )
            warna_harapan = [
                "Hitam", "Krem", "Sage", "Dusty Pink", "Lilac",
                "Army", "Blue Sky", "Burgundy", "Navy",
            ]
            for item in barang:
                self.assertEqual(len(item["warna"]), 9)
                self.assertEqual(sorted(w["nama"] for w in item["warna"]), sorted(warna_harapan))

            usia = {item["kategori"]: item["kelompok_usia"] for item in barang}
            self.assertEqual(usia["Setelan Dewasa"], "Dewasa")
            self.assertEqual(usia["Ponco"], "Dewasa")
            self.assertEqual(usia["Setelan Anak"], "Anak-anak")
            self.assertEqual(usia["Ponco Celana Anak"], "Anak-anak")

            ponco = next(item for item in barang if item["kategori"] == "Ponco")
            self.assertTrue(ponco["shopee_product_url"].startswith("https://shopee.co.id/BIZZARO"))
            self.assertTrue(ponco["tokopedia_product_url"].startswith("https://www.tokopedia.com/bizaro-mall/"))

            faq = get_faq_legacy(db)
            self.assertEqual(
                {k: len(v["pertanyaan"]) for k, v in faq.items()},
                {"pemesanan": 3, "pembayaran": 2, "pengiriman": 2, "produk": 3, "layanan": 4},
            )
            for kategori, data in faq.items():
                self.assertEqual(len(data["jawaban"]), len(data["pertanyaan"]))
                self.assertEqual(len(data["kata_kunci"]), len(data["pertanyaan"]))
                self.assertTrue(all(kata for kata in data["kata_kunci"]))


class TestInisialisasiDatabase(unittest.TestCase):
    def test_init_db_membuat_semua_tabel_dan_folder(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            db = base / "Data" / "umkm.db"
            hasil = init_db(db_path=db, base_dir=base)
            self.assertEqual(hasil, db)
            self.assertTrue(db.is_file())
            self.assertTrue((base / "src" / "assets" / "foto").is_dir())

            with connect(db) as conn:
                tabel = {
                    row["name"]
                    for row in conn.execute("SELECT name FROM sqlite_master WHERE type='table'")
                }
            for nama in (
                "categories", "products", "product_variants", "product_assets",
                "faq_categories", "faq_items", "complaints", "ratings", "migration_log",
            ):
                self.assertIn(nama, tabel)

    def test_upgrade_database_lama_menambah_kolom_tanpa_hapus_data(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            db = base / "umkm.db"
            init_db(db_path=db, base_dir=base)
            with connect(db) as conn:
                conn.execute("ALTER TABLE products DROP COLUMN age_group")
                conn.execute("ALTER TABLE products DROP COLUMN shopee_product_url")
                conn.execute("ALTER TABLE products DROP COLUMN tokopedia_product_url")
                conn.execute(
                    "INSERT INTO categories(name, slug) VALUES ('Ponco', 'ponco')"
                )
                conn.execute(
                    "INSERT INTO products(external_key, category_id, name, price) "
                    "VALUES ('legacy:1', 1, 'Ponco', 80000)"
                )
                conn.commit()
            init_db(db_path=db, base_dir=base)
            with connect(db) as conn:
                kolom = {row["name"] for row in conn.execute("PRAGMA table_info(products)")}
                jumlah = conn.execute("SELECT COUNT(*) FROM products").fetchone()[0]
            self.assertTrue({"age_group", "shopee_product_url", "tokopedia_product_url"} <= kolom)
            self.assertEqual(jumlah, 1)


class TestMigrasiProduk(unittest.TestCase):
    def test_migrasi_produk_dan_varian(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            tulis_json(base / "Data" / "stock_barang.json", FAKE_PRODUK)
            db = base / "Data" / "umkm.db"
            init_db(db_path=db, base_dir=base)
            hasil = import_inventory_json(base_dir=base, db_path=db)
            self.assertEqual(hasil, {"products": 1, "variants": 2, "skipped": 0})

            barang = get_inventory_legacy(db)
            self.assertEqual(len(barang), 1)
            self.assertEqual(barang[0]["nama"], "Setelan Dewasa")
            self.assertEqual(barang[0]["kelompok_usia"], "Dewasa")
            self.assertEqual(barang[0]["harga"], 85000)
            self.assertEqual(barang[0]["shopee_product_url"], "https://shopee.example/produk")
            self.assertEqual({w["nama"] for w in barang[0]["warna"]}, {"Hitam", "Blue Sky"})

    def test_file_produk_kosong_atau_tidak_ada_dilewati(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            db = base / "Data" / "umkm.db"
            init_db(db_path=db, base_dir=base)
            self.assertEqual(
                import_inventory_json(base_dir=base, db_path=db),
                {"products": 0, "variants": 0, "skipped": 1},
            )
            (base / "Data" / "stock_barang.json").write_bytes(b"")
            self.assertEqual(
                import_inventory_json(base_dir=base, db_path=db),
                {"products": 0, "variants": 0, "skipped": 1},
            )
            self.assertEqual(get_inventory_legacy(db), [])

    def test_json_produk_rusak_menghasilkan_error_jelas(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            (base / "Data").mkdir()
            (base / "Data" / "stock_barang.json").write_text('{"barang": [', encoding="utf-8")
            db = base / "Data" / "umkm.db"
            init_db(db_path=db, base_dir=base)
            with self.assertRaises(ValueError) as ctx:
                import_inventory_json(base_dir=base, db_path=db)
            self.assertIn("stock_barang.json", str(ctx.exception))
            self.assertIn("baris", str(ctx.exception))


class TestMigrasiFaq(unittest.TestCase):
    def test_migrasi_faq(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            tulis_json(base / "Data" / "faq.json", FAKE_FAQ)
            db = base / "Data" / "umkm.db"
            init_db(db_path=db, base_dir=base)
            hasil = import_faq_json(base_dir=base, db_path=db)
            self.assertEqual(hasil, {"categories": 1, "questions": 1, "skipped": 0})
            faq = get_faq_legacy(db)
            self.assertEqual(faq["pemesanan"]["pertanyaan"], ["Bagaimana cara memesan produk?"])
            self.assertEqual(faq["pemesanan"]["jawaban"], ["Silakan kunjungi marketplace resmi BIZZARO."])
            self.assertEqual(faq["pemesanan"]["kata_kunci"], [["cara memesan"]])

    def test_faq_kosong_tidak_menghapus_data_yang_sudah_ada(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            faq_path = base / "Data" / "faq.json"
            tulis_json(faq_path, FAKE_FAQ)
            db = base / "Data" / "umkm.db"
            init_db(db_path=db, base_dir=base)
            import_faq_json(base_dir=base, db_path=db)
            faq_path.write_bytes(b"")
            hasil = import_faq_json(base_dir=base, db_path=db, force=True)
            self.assertEqual(hasil["skipped"], 1)
            self.assertEqual(
                get_faq_legacy(db)["pemesanan"]["pertanyaan"],
                ["Bagaimana cara memesan produk?"],
            )

    def test_faq_dengan_kategori_tanpa_pertanyaan_dilewati(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            tulis_json(
                base / "Data" / "faq.json",
                {
                    "pemesanan": FAKE_FAQ["pemesanan"],
                    "kosong": {"pertanyaan": [], "jawaban": [], "kata_kunci": []},
                },
            )
            db = base / "Data" / "umkm.db"
            init_db(db_path=db, base_dir=base)
            hasil = import_faq_json(base_dir=base, db_path=db)
            self.assertEqual(hasil["categories"], 1)
            self.assertEqual(hasil["questions"], 1)
            self.assertNotIn("kosong", get_faq_legacy(db))

    def test_json_faq_rusak_menghasilkan_error_jelas(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            (base / "Data").mkdir()
            (base / "Data" / "faq.json").write_text("{bukan json", encoding="utf-8")
            db = base / "Data" / "umkm.db"
            init_db(db_path=db, base_dir=base)
            with self.assertRaises(ValueError) as ctx:
                import_faq_json(base_dir=base, db_path=db)
            self.assertIn("faq.json", str(ctx.exception))


class TestMigrasiIdempoten(unittest.TestCase):
    def test_migrasi_ulang_tidak_menggandakan_data(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            tulis_json(base / "Data" / "stock_barang.json", FAKE_PRODUK)
            tulis_json(base / "Data" / "faq.json", FAKE_FAQ)
            tulis_json(
                base / "Data" / "komplain.json",
                [{"tanggal": "2026-01-01 10:00:00", "isi_komplain": "Produk rusak",
                  "chat_id": 1, "user_id": 2, "username": "tamu"}],
            )
            tulis_json(
                base / "Data" / "penilaian.json",
                [{"tanggal": "2026-01-01 10:05:00", "nilai": 5,
                  "chat_id": 1, "user_id": 2}],
            )
            db = base / "Data" / "umkm.db"
            pertama = import_legacy_json(base_dir=base, db_path=db)
            self.assertEqual(pertama["inventory"]["products"], 1)
            self.assertEqual(pertama["faq"]["questions"], 1)
            self.assertEqual(pertama["complaints"]["records"], 1)
            self.assertEqual(pertama["ratings"]["records"], 1)

            kedua = import_legacy_json(base_dir=base, db_path=db)
            self.assertEqual(kedua["inventory"]["skipped"], 1)
            self.assertEqual(kedua["faq"]["skipped"], 1)
            self.assertEqual(kedua["complaints"]["skipped"], 1)
            self.assertEqual(kedua["ratings"]["skipped"], 1)

            ketiga = import_legacy_json(base_dir=base, db_path=db, force=True)
            self.assertEqual(len(get_inventory_legacy(db)), 1)
            self.assertEqual(len(get_faq_legacy(db)["pemesanan"]["pertanyaan"]), 1)
            with connect(db) as conn:
                self.assertEqual(conn.execute("SELECT COUNT(*) FROM complaints").fetchone()[0], 1)
                self.assertEqual(conn.execute("SELECT COUNT(*) FROM ratings").fetchone()[0], 1)
                self.assertEqual(conn.execute("SELECT COUNT(*) FROM products").fetchone()[0], 1)
                self.assertEqual(conn.execute("SELECT COUNT(*) FROM faq_items").fetchone()[0], 1)
            self.assertEqual(ketiga["complaints"]["records"], 0)

    def test_data_lama_tidak_ditimpa_file_kosong(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            produk_path = base / "Data" / "stock_barang.json"
            faq_path = base / "Data" / "faq.json"
            tulis_json(produk_path, FAKE_PRODUK)
            tulis_json(faq_path, FAKE_FAQ)
            db = base / "Data" / "umkm.db"
            import_legacy_json(base_dir=base, db_path=db)
            produk_path.write_bytes(b"")
            faq_path.write_text("{}", encoding="utf-8")
            hasil = import_legacy_json(base_dir=base, db_path=db, force=True)
            self.assertEqual(hasil["inventory"]["skipped"], 1)
            self.assertEqual(hasil["faq"]["skipped"], 1)
            self.assertEqual(len(get_inventory_legacy(db)), 1)
            self.assertEqual(len(get_faq_legacy(db)["pemesanan"]["pertanyaan"]), 1)


class TestKomplainDanPenilaian(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.base = Path(self.tmp.name)
        self.db = self.base / "Data" / "umkm.db"
        init_db(db_path=self.db, base_dir=self.base)

    def tearDown(self):
        self.tmp.cleanup()

    def test_simpan_komplain_menyimpan_identitas_dan_status(self):
        komplain_id = save_complaint(
            {
                "tanggal": "2026-12-31 09:00:00",
                "isi_komplain": "Jas hujan robek",
                "chat_id": 123,
                "user_id": 456,
                "username": "budi",
            },
            db_path=self.db,
        )
        self.assertGreater(komplain_id, 0)
        data = get_complaints(db_path=self.db)
        self.assertEqual(len(data), 1)
        self.assertEqual(data[0]["complaint_text"], "Jas hujan robek")
        self.assertEqual(data[0]["chat_id"], "123")
        self.assertEqual(data[0]["user_id"], "456")
        self.assertEqual(data[0]["username"], "budi")
        self.assertEqual(data[0]["status"], "baru")
        self.assertEqual(data[0]["created_at"], "2026-12-31 09:00:00")

    def test_komplain_kosong_ditolak(self):
        with self.assertRaises(ValueError):
            save_complaint({"isi_komplain": "   "}, db_path=self.db)

    def test_simpan_penilaian_dan_validasi(self):
        rating_id = save_rating(
            {"tanggal": "2026-12-31 09:05:00", "nilai": 4, "chat_id": 123, "user_id": 456,
             "username": "budi"},
            db_path=self.db,
        )
        self.assertGreater(rating_id, 0)
        data = get_ratings(db_path=self.db)
        self.assertEqual(len(data), 1)
        self.assertEqual(data[0]["rating"], 4)
        self.assertEqual(data[0]["chat_id"], "123")
        self.assertEqual(data[0]["user_id"], "456")
        self.assertEqual(data[0]["created_at"], "2026-12-31 09:05:00")
        for invalid in (0, 6, "abc", None):
            with self.subTest(invalid=invalid), self.assertRaises(ValueError):
                save_rating({"nilai": invalid}, db_path=self.db)

    def test_append_record_compat_menulis_ke_sqlite(self):
        append_record_compat(
            "komplain.json",
            {"isi_komplain": "Barang belum sampai", "chat_id": 9, "user_id": 8},
            db_path=self.db,
        )
        append_record_compat("penilaian.json", {"nilai": 5, "chat_id": 9}, db_path=self.db)
        self.assertEqual(get_complaints(db_path=self.db)[0]["complaint_text"], "Barang belum sampai")
        self.assertEqual(get_ratings(db_path=self.db)[0]["rating"], 5)
        with self.assertRaises(ValueError):
            append_record_compat("faq.json", {}, db_path=self.db)

    def test_add_product_menyimpan_usia_dan_url(self):
        add_product(
            "Ponco", "Ponco", price=80000, age_group="Dewasa",
            shopee_product_url="https://shopee.example/ponco",
            colors=[{"nama": "Navy", "stok": 3}], db_path=self.db,
        )
        barang = get_inventory_legacy(self.db)
        self.assertEqual(barang[0]["kelompok_usia"], "Dewasa")
        self.assertEqual(barang[0]["shopee_product_url"], "https://shopee.example/ponco")
        self.assertEqual(barang[0]["warna"], [{"nama": "Navy", "stok": 3}])


if __name__ == "__main__":
    unittest.main()
