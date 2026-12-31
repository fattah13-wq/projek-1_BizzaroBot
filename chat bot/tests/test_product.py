import unittest
from unittest.mock import patch
from urllib.parse import unquote

from helpers import ambil_tombol, buat_call, buat_pesan, main, tombol_dengan_label

from src.config import (
    DEFAULT_SHOPEE_PRODUCT_URL,
    DEFAULT_SHOPEE_STORE_URL,
    DEFAULT_TOKOPEDIA_PRODUCT_URL,
    DEFAULT_TOKOPEDIA_STORE_URL,
    ambil_konfigurasi_toko,
)
from src.product_images import product_photo_path

KATEGORI = {
    "Setelan Dewasa": ("rainsuit", 85000, "Dewasa"),
    "Ponco": ("raincoat", 80000, "Dewasa"),
    "Setelan Anak": ("rainsuit", 75000, "Anak-anak"),
    "Ponco Celana Anak": ("raincoat", 75000, "Anak-anak"),
}

WARNA = [
    ("Hitam", "hitam"),
    ("Krem", "krem"),
    ("Sage", "sage"),
    ("Dusty Pink", "dusty"),
    ("Lilac", "lilac"),
    ("Army", "army"),
    ("Blue Sky", "skyblue"),
    ("Burgundy", "burgundy"),
    ("Navy", "navy"),
]


class TestDataProdukDariSqlite(unittest.TestCase):
    def test_empat_kategori_sembilan_warna_harga_dan_usia(self):
        self.assertEqual(len(main.daftar_barang), 4)
        for nama, (_, harga, usia) in KATEGORI.items():
            barang = next(item for item in main.daftar_barang if item["kategori"] == nama)
            self.assertEqual(barang["harga"], harga)
            self.assertEqual(barang["kelompok_usia"], usia)
            self.assertEqual(len(barang["warna"]), 9)
            self.assertEqual(
                sorted(w["nama"] for w in barang["warna"]),
                sorted(nama_warna for nama_warna, _ in WARNA),
            )


class TestMenuDanPilihanKategori(unittest.TestCase):
    def test_perintah_barang_menampilkan_empat_kategori(self):
        pesan = buat_pesan("/barang")
        with patch.object(main.bot, "reply_to") as reply_to:
            main.handler_barang["mulai_cari_barang"](pesan)
        markup = reply_to.call_args.kwargs["reply_markup"]
        tombol = ambil_tombol(markup)
        self.assertEqual(len(tombol), 4)
        self.assertEqual(
            [item.callback_data for item in tombol],
            [
                "kategori_Setelan_Dewasa",
                "kategori_Ponco",
                "kategori_Setelan_Anak",
                "kategori_Ponco_Celana_Anak",
            ],
        )

    def test_pilih_kategori_menampilkan_harga_dan_sembilan_warna(self):
        for kategori, (_, harga, _) in KATEGORI.items():
            with self.subTest(kategori=kategori):
                data_callback = "kategori_" + kategori.replace(" ", "_")
                call = buat_call(data_callback)
                with patch.object(main.bot, "answer_callback_query"), patch.object(
                    main.bot, "send_message"
                ) as send_message, patch.object(
                    main.bot, "register_next_step_handler"
                ) as register:
                    main.handler_barang["pilih_kategori"](call)

                pesan = send_message.call_args.args[1]
                self.assertIn(f"KATEGORI: {kategori.upper()}", pesan)
                self.assertIn(f"Harga: Rp{harga:,}".replace(",", "."), pesan)
                for nama_warna, _ in WARNA:
                    self.assertIn(f"• {nama_warna}", pesan)
                self.assertIn("Silakan ketik nama warna yang ingin dilihat.", pesan)
                self.assertNotIn("stok", pesan.lower())
                self.assertEqual(register.call_args.args[1], main.handler_barang["cari_barang"])
                self.assertEqual(register.call_args.args[2], kategori.replace("_", " "))


class TestPencarianWarna(unittest.TestCase):
    def _cari(self, teks, kategori):
        pesan = buat_pesan(teks)
        with patch.object(main.bot, "send_photo") as send_photo, patch.object(
            main.bot, "send_message"
        ) as send_message, patch.object(
            main.bot, "register_next_step_handler"
        ) as register:
            main.handler_barang["cari_barang"](pesan, kategori)
        return send_photo, send_message, register

    def test_semua_kategori_dan_warna_menampilkan_foto_benar(self):
        for kategori, (prefix, _, usia) in KATEGORI.items():
            for nama_warna, slug in WARNA:
                with self.subTest(kategori=kategori, warna=nama_warna):
                    send_photo, send_message, register = self._cari(nama_warna, kategori)
                    send_photo.assert_called_once()
                    args, kwargs = send_photo.call_args
                    self.assertEqual(args[0], 12345)
                    caption = kwargs["caption"]
                    self.assertIn(f"Nama: {kategori}", caption)
                    self.assertIn(f"Warna: {nama_warna}", caption)
                    self.assertIn(f"Kategori: {usia}", caption)
                    self.assertIn("Harga: Rp", caption)
                    self.assertIn("ketersediaan terbaru", caption)
                    self.assertNotIn("sinkron", caption.lower())
                    self.assertNotIn("stok", caption.lower())
                    self.assertNotIn("ukuran:", caption.lower())

                    # File dibuka sebagai file handle; periksa nama file lewat resolver.
                    lokasi = product_photo_path(kategori, nama_warna)
                    self.assertIsNotNone(lokasi)
                    self.assertEqual(lokasi.name, f"{prefix}-{slug}.png")
                    self.assertTrue(lokasi.is_file())

                    markup = kwargs["reply_markup"]
                    self.assertIsNotNone(markup)
                    self.assertEqual(register.call_args.args[2], kategori)

    def test_case_insensitive_dan_multi_kata(self):
        for teks, nama in [
            ("lilac", "Lilac"),
            ("LILAC", "Lilac"),
            ("  Dusty   Pink ", "Dusty Pink"),
            ("blue sky", "Blue Sky"),
            ("BLUE SKY", "Blue Sky"),
        ]:
            with self.subTest(teks=teks):
                send_photo, _, _ = self._cari(teks, "Ponco")
                send_photo.assert_called_once()
                self.assertIn(f"Warna: {nama}", send_photo.call_args.kwargs["caption"])

    def test_warna_tidak_tersedia_tidak_menampilkan_foto(self):
        for teks in ["pink", "lila", "sky", "Warna Tidak Ada"]:
            with self.subTest(teks=teks):
                send_photo, send_message, register = self._cari(teks, "Ponco")
                send_photo.assert_not_called()
                pesan_error = [
                    call.args[1]
                    for call in send_message.call_args_list
                    if "tidak ditemukan" in call.args[1]
                ]
                self.assertEqual(len(pesan_error), 1)
                self.assertEqual(register.call_count, 1)

    def test_pencarian_berurutan_tetap_di_kategori_sama(self):
        for teks in ["Lilac", "Krem", "Burgundy"]:
            send_photo, _, register = self._cari(teks, "Setelan Dewasa")
            send_photo.assert_called_once()
            self.assertEqual(register.call_args.args[2], "Setelan Dewasa")


class TestGambarProduk(unittest.TestCase):
    def test_resolusi_semua_kategori_dan_warna(self):
        for kategori, (prefix, _, _) in KATEGORI.items():
            for nama_warna, slug in WARNA:
                with self.subTest(kategori=kategori, warna=nama_warna):
                    path = product_photo_path(kategori, nama_warna)
                    self.assertIsNotNone(path)
                    self.assertEqual(path.name, f"{prefix}-{slug}.png")
                    self.assertTrue(path.is_file())

    def test_alias_warna_dan_kategori_tidak_dikenal(self):
        self.assertEqual(product_photo_path("Ponco", "black").name, "raincoat-hitam.png")
        self.assertEqual(product_photo_path("Setelan Dewasa", "cream").name, "rainsuit-krem.png")
        self.assertIsNone(product_photo_path("Ponco", "Warna Tidak Ada"))
        self.assertIsNone(product_photo_path("Aksesori", "Hitam"))
        self.assertIsNotNone(product_photo_path("Ponco", None))
        self.assertTrue(product_photo_path("Ponco", None).name.startswith("model-"))

    def test_gambar_tidak_tersedia_memakai_fallback_teks(self):
        pesan = buat_pesan("Hitam")
        with patch.object(main, "product_photo_path", return_value=None), patch.object(
            main.bot, "send_photo"
        ) as send_photo, patch.object(
            main.bot, "send_message"
        ) as send_message, patch.object(
            main.bot, "register_next_step_handler"
        ):
            main.handler_barang["cari_barang"](pesan, "Ponco")
        send_photo.assert_not_called()
        pertama = send_message.call_args_list[0].args[1]
        self.assertIn("Nama: Ponco", pertama)
        self.assertIn("Warna: Hitam", pertama)
        self.assertIn("Harga: Rp80.000", pertama)
        self.assertIsNotNone(send_message.call_args_list[0].kwargs.get("reply_markup"))

    def test_gagal_kirim_foto_tetap_mengirim_teks_dan_tombol(self):
        pesan = buat_pesan("Hitam")
        with patch.object(main.bot, "send_photo", side_effect=RuntimeError("gagal")), patch.object(
            main.bot, "send_message"
        ) as send_message, patch.object(
            main.bot, "register_next_step_handler"
        ):
            main.handler_barang["cari_barang"](pesan, "Ponco")
        pertama = send_message.call_args_list[0]
        self.assertIn("Nama: Ponco", pertama.args[1])
        self.assertIn("Warna: Hitam", pertama.args[1])
        self.assertIsNotNone(pertama.kwargs.get("reply_markup"))


class TestTombolMarketplace(unittest.TestCase):
    def _markup(self, kategori="Ponco", warna="Hitam"):
        barang = next(item for item in main.daftar_barang if item["kategori"] == kategori)
        objek_warna = next(item for item in barang["warna"] if item["nama"] == warna)
        pesan = buat_pesan(warna)
        with patch.object(main.bot, "send_photo") as send_photo, patch.object(
            main.bot, "register_next_step_handler"
        ), patch.object(main.bot, "send_message"):
            main.handler_barang["cari_barang"](pesan, kategori)
        return send_photo.call_args.kwargs["reply_markup"]

    def test_url_terpusat_sesuai_data_referensi(self):
        konfigurasi = ambil_konfigurasi_toko()
        self.assertEqual(konfigurasi["shopee_store_url"], DEFAULT_SHOPEE_STORE_URL)
        self.assertEqual(konfigurasi["tokopedia_store_url"], DEFAULT_TOKOPEDIA_STORE_URL)
        self.assertEqual(konfigurasi["shopee_product_url"], DEFAULT_SHOPEE_PRODUCT_URL)
        self.assertEqual(konfigurasi["tokopedia_product_url"], DEFAULT_TOKOPEDIA_PRODUCT_URL)
        self.assertEqual(konfigurasi["shopee_store_url"], "https://id.shp.ee/jBKbfEjb")
        self.assertEqual(konfigurasi["tokopedia_store_url"], "https://www.tokopedia.com/bizaro-mall")
        self.assertIn("extraParams=", konfigurasi["shopee_product_url"])
        self.assertIn("image_ids=id-11134207-822wl-moiwhmn2d81t5d", konfigurasi["shopee_product_url"])
        self.assertIn("extParam=src%3Dshop%26whid%3D19840047", konfigurasi["tokopedia_product_url"])

    def test_lima_tombol_produk_tampil_benar(self):
        markup = self._markup("Ponco", "Lilac")
        tombol = ambil_tombol(markup)
        self.assertEqual(
            [item.text for item in tombol],
            [
                "Beli di Shopee",
                "Beli di Tokopedia",
                "Kunjungi Toko Shopee",
                "Kunjungi Toko Tokopedia",
                "Tanya Penjual via WhatsApp",
            ],
        )
        self.assertEqual([len(baris) for baris in markup.keyboard], [2, 2, 1])
        self.assertEqual(tombol[0].url, DEFAULT_SHOPEE_PRODUCT_URL)
        self.assertEqual(tombol[1].url, DEFAULT_TOKOPEDIA_PRODUCT_URL)
        self.assertEqual(tombol[2].url, "https://id.shp.ee/jBKbfEjb")
        self.assertEqual(tombol[3].url, "https://www.tokopedia.com/bizaro-mall")
        self.assertTrue(tombol[4].url.startswith("https://wa.me/6281234567890?text="))
        teks_wa = unquote(tombol[4].url.split("?text=", 1)[1])
        self.assertIn("Nama produk: Ponco", teks_wa)
        self.assertIn("Warna: Lilac", teks_wa)
        self.assertNotIn(" ", tombol[4].url)

    def test_produk_tanpa_url_khusus_memakai_konfigurasi_global(self):
        for kategori in ["Setelan Dewasa", "Setelan Anak", "Ponco Celana Anak"]:
            with self.subTest(kategori=kategori):
                markup = self._markup(kategori, "Sage")
                tombol = tombol_dengan_label(markup, "Beli di Shopee")
                self.assertEqual(tombol.url, DEFAULT_SHOPEE_PRODUCT_URL)

    def test_url_tidak_valid_tidak_menampilkan_tombol_rusak(self):
        konfigurasi = {
            "shopee_store_url": "bukan-url",
            "tokopedia_store_url": "   ",
            "shopee_product_url": "shopee.co.id/tanpa-skema",
            "tokopedia_product_url": None,
        }
        barang = next(item for item in main.daftar_barang if item["kategori"] == "Setelan Dewasa")
        self.assertEqual(barang["shopee_product_url"], "")
        pesan = buat_pesan("Hitam")
        with patch.dict(main.KONFIGURASI_TOKO, konfigurasi, clear=True), patch.object(
            main.bot, "send_photo"
        ) as send_photo, patch.object(
            main.bot, "register_next_step_handler"
        ), patch.object(main.bot, "send_message"):
            main.handler_barang["cari_barang"](pesan, "Setelan Dewasa")
        tombol = ambil_tombol(send_photo.call_args.kwargs["reply_markup"])
        self.assertEqual([item.text for item in tombol], ["Tanya Penjual via WhatsApp"])

    def test_env_menimpa_url_default(self):
        with patch.dict(
            "os.environ",
            {"SHOPEE_STORE_URL": "https://shopee.example/toko"},
            clear=False,
        ):
            konfigurasi = ambil_konfigurasi_toko()
        self.assertEqual(konfigurasi["shopee_store_url"], "https://shopee.example/toko")
        self.assertEqual(konfigurasi["tokopedia_store_url"], DEFAULT_TOKOPEDIA_STORE_URL)


if __name__ == "__main__":
    unittest.main()
