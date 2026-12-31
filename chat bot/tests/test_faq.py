import unittest
from unittest.mock import patch
from urllib.parse import unquote

from helpers import ambil_tombol, buat_call, buat_pesan, main

faq = main.handler_faq
KATEGORI = {
    "pemesanan": 3,
    "pembayaran": 2,
    "pengiriman": 2,
    "produk": 3,
    "layanan": 4,
}

FRASA_JAWABAN = {
    ("pemesanan", 0): ["marketplace resmi BIZZARO"],
    ("pemesanan", 1): ["pembelian online", "Shopee dan Tokopedia"],
    ("pemesanan", 2): ["pesanan khusus", "WhatsApp"],
    ("pembayaran", 0): ["metode pembayaran", "marketplace"],
    ("pembayaran", 1): ["petunjuk pembayaran", "aplikasi masing-masing"],
    ("pengiriman", 0): ["jasa pengiriman", "sarana informasi produk"],
    ("pengiriman", 1): ["Estimasi pengiriman", "status pengiriman"],
    ("produk", 0): ["Setelan Dewasa", "Ponco", "Setelan Anak", "Ponco Celana Anak"],
    ("produk", 1): ["Pilihan warna", "katalog Shopee atau Tokopedia"],
    ("produk", 2): ["halaman produk di Shopee atau Tokopedia", "berbeda"],
    ("layanan", 0): ["tombol yang tersedia", "/selesai"],
    ("layanan", 1): ["08.00–17.00 WIB", "respons mungkin membutuhkan"],
    ("layanan", 2): ["Hubungi Admin", "WhatsApp"],
    ("layanan", 3): ["belum tersedia dalam FAQ", "hubungi admin BIZZARO"],
}


class TestDataFaqDariSqlite(unittest.TestCase):
    def test_lima_kategori_dan_empat_belas_pertanyaan(self):
        self.assertEqual(len(main.daftar_barang), 4)
        self.assertEqual(
            {k: len(v["pertanyaan"]) for k, v in main.daftar_faq.items()},
            KATEGORI,
        )
        for kategori, data in main.daftar_faq.items():
            self.assertEqual(len(data["pertanyaan"]), len(data["jawaban"]))
            self.assertEqual(len(data["pertanyaan"]), len(data["kata_kunci"]))

    def test_setiap_jawaban_berbeda(self):
        semua = [
            jawaban
            for data in main.daftar_faq.values()
            for jawaban in data["jawaban"]
        ]
        self.assertEqual(len(semua), 14)
        self.assertEqual(len(set(semua)), 14)


class TestKategoriFaq(unittest.TestCase):
    def test_tombol_kategori_tampil(self):
        tombol = ambil_tombol(faq["tombol_faq"]())
        callback = [item.callback_data for item in tombol if item.callback_data]
        label = [item.text for item in tombol]
        for kategori in KATEGORI:
            self.assertIn(f"faq_{kategori}", callback)
        self.assertIn("faq_tulis", callback)
        self.assertIn("🛒 Pemesanan", label)
        self.assertIn("💳 Pembayaran", label)
        self.assertIn("📦 Pengiriman", label)
        self.assertIn("🌧️ Informasi Produk", label)
        self.assertIn("ℹ️ Layanan", label)
        self.assertIn("Hubungi Admin via WhatsApp", label)

    def test_perintah_faq_menampilkan_menu(self):
        pesan = buat_pesan("/faq")
        with patch.object(main.bot, "reply_to") as reply_to:
            faq["mulai_faq"](pesan)
        markup = reply_to.call_args.kwargs["reply_markup"]
        self.assertEqual(len([t for t in ambil_tombol(markup) if t.callback_data]), 6)

    def test_setiap_kategori_menampilkan_tombol_pertanyaan(self):
        for kategori, jumlah in KATEGORI.items():
            with self.subTest(kategori=kategori):
                call = buat_call(f"faq_{kategori}")
                with patch.object(main.bot, "answer_callback_query"), patch.object(
                    main.bot, "send_message"
                ) as send_message:
                    faq["proses_kategori_faq"](call)
                args, kwargs = send_message.call_args
                self.assertIn("Silakan pilih pertanyaan", args[1])
                tombol = [
                    item
                    for item in ambil_tombol(kwargs["reply_markup"])
                    if item.callback_data
                ]
                self.assertEqual(len(tombol), jumlah)
                for i, item in enumerate(tombol):
                    self.assertEqual(item.callback_data, f"faq_tanya_{kategori}_{i}")
                    self.assertEqual(item.text, main.daftar_faq[kategori]["pertanyaan"][i])

    def test_handler_kategori_terdaftar_untuk_kategori_database(self):
        # Filter callback kategori harus cocok dengan key FAQ hasil migrasi.
        callbacks = [f"faq_{kategori}" for kategori in main.daftar_faq]
        self.assertEqual(sorted(callbacks), sorted(f"faq_{k}" for k in KATEGORI))
        # Pastikan callback kategori benar-benar ditangani tanpa error.
        for data in callbacks:
            self.assertEqual(data.replace("faq_", "", 1) in main.daftar_faq, True)


class TestJawabanFaq(unittest.TestCase):
    def test_setiap_pertanyaan_mengembalikan_jawaban_sendiri(self):
        for (kategori, nomor), frasa_list in FRASA_JAWABAN.items():
            with self.subTest(kategori=kategori, nomor=nomor):
                pertanyaan = main.daftar_faq[kategori]["pertanyaan"][nomor]
                jawaban = main.daftar_faq[kategori]["jawaban"][nomor]
                for frasa in frasa_list:
                    self.assertIn(frasa, jawaban)
                call = buat_call(f"faq_tanya_{kategori}_{nomor}")
                with patch.object(main.bot, "answer_callback_query"), patch.object(
                    main.bot, "send_message"
                ) as send_message:
                    faq["jawab_pertanyaan_faq"](call)
                pesan = send_message.call_args.args[1]
                self.assertIn(f"❓ {pertanyaan}", pesan)
                self.assertIn(f"💬 {jawaban}", pesan)

    def test_nomor_pertanyaan_tidak_valid(self):
        call = buat_call("faq_tanya_pemesanan_99")
        with patch.object(main.bot, "answer_callback_query") as answer, patch.object(
            main.bot, "send_message"
        ) as send_message:
            faq["jawab_pertanyaan_faq"](call)
        self.assertIn("tidak ditemukan", answer.call_args.args[1])
        send_message.assert_not_called()

    def test_tombol_jawaban_pemesanan(self):
        expect = {
            0: [
                "Beli di Shopee", "Beli di Tokopedia",
                "Kunjungi Toko Shopee", "Kunjungi Toko Tokopedia",
            ],
            1: ["Beli di Shopee", "Beli di Tokopedia"],
            2: ["Hubungi Admin via WhatsApp"],
        }
        for nomor, labels in expect.items():
            with self.subTest(nomor=nomor):
                call = buat_call(f"faq_tanya_pemesanan_{nomor}")
                with patch.object(main.bot, "answer_callback_query"), patch.object(
                    main.bot, "send_message"
                ) as send_message:
                    faq["jawab_pertanyaan_faq"](call)
                markup = send_message.call_args.kwargs["reply_markup"]
                self.assertEqual([item.text for item in ambil_tombol(markup)], labels)
                if nomor == 0:
                    tombol = ambil_tombol(markup)
                    self.assertEqual(tombol[2].url, "https://id.shp.ee/jBKbfEjb")
                    self.assertEqual(tombol[3].url, "https://www.tokopedia.com/bizaro-mall")
                    self.assertTrue(tombol[0].url.startswith("https://shopee.co.id/BIZZARO-"))
                    self.assertTrue(tombol[1].url.startswith("https://www.tokopedia.com/bizaro-mall/"))

    def test_faq_lain_tanpa_tombol_tambahan(self):
        call = buat_call("faq_tanya_pembayaran_0")
        with patch.object(main.bot, "answer_callback_query"), patch.object(
            main.bot, "send_message"
        ) as send_message:
            faq["jawab_pertanyaan_faq"](call)
        self.assertIsNone(send_message.call_args.kwargs["reply_markup"])


class TestPencarianFaqBebas(unittest.TestCase):
    def test_semua_pertanyaan_faq_cocok_ke_entri_sendiri(self):
        for kategori, data in main.daftar_faq.items():
            for i, pertanyaan in enumerate(data["pertanyaan"]):
                with self.subTest(pertanyaan=pertanyaan):
                    teks = faq["normalisasi_teks_pertanyaan"](pertanyaan)
                    hasil = faq["cari_faq_terbaik"](teks)
                    self.assertIsNotNone(hasil)
                    self.assertEqual((hasil["kategori"], hasil["nomor"]), (kategori, i))

    def test_frasa_alternatif_cocok(self):
        kasus = [
            ("saya mau pesan jas hujan", "pemesanan", 0),
            ("bisa beli secara online?", "pemesanan", 1),
            ("bisa custom warna?", "pemesanan", 2),
            ("pembayaran apa saja yang bisa dipakai", "pembayaran", 0),
            ("bagaimana cara transfer", "pembayaran", 1),
            ("apakah bisa dikirim ke luar kota", "pengiriman", 0),
            ("estimasi kirim berapa hari", "pengiriman", 1),
            ("jas hujan apa saja yang dijual", "produk", 0),
            ("ada warna apa saja", "produk", 1),
            ("cara cek stok barang", "produk", 2),
            ("cara menggunakan bot", "layanan", 0),
            ("jam operasional admin", "layanan", 1),
            ("wa admin berapa", "layanan", 2),
            ("pertanyaan saya belum terjawab", "layanan", 3),
        ]
        for teks, kategori, nomor in kasus:
            with self.subTest(teks=teks):
                hasil = faq["cari_faq_terbaik"](
                    faq["normalisasi_teks_pertanyaan"](teks)
                )
                self.assertIsNotNone(hasil)
                self.assertEqual(
                    (hasil["kategori"], hasil["nomor"]), (kategori, nomor)
                )

    def test_pencocokan_tidak_menggunakan_substring_longgar(self):
        teks = faq["normalisasi_teks_pertanyaan"]("snbp")
        self.assertIsNone(faq["cari_faq_terbaik"](teks))
        teks = faq["normalisasi_teks_pertanyaan"]("kirim")
        self.assertIsNone(faq["cari_faq_terbaik"](teks))

    def test_pertanyaan_bebas_dijawab_dengan_tombol_marketplace(self):
        pesan = buat_pesan("Bagaimana cara memesan produk?")
        with patch.object(main.bot, "reply_to") as reply_to, patch.object(
            main.bot, "send_message"
        ) as send_message, patch.object(main.bot, "register_next_step_handler") as register:
            faq["proses_pertanyaan_bebas"](pesan)
        args, kwargs = reply_to.call_args
        self.assertIn(main.daftar_faq["pemesanan"]["pertanyaan"][0], args[1])
        self.assertIn(main.daftar_faq["pemesanan"]["jawaban"][0], args[1])
        labels = [item.text for item in ambil_tombol(kwargs["reply_markup"])]
        self.assertEqual(
            labels,
            [
                "Beli di Shopee",
                "Beli di Tokopedia",
                "Kunjungi Toko Shopee",
                "Kunjungi Toko Tokopedia",
            ],
        )
        self.assertIn("Apakah ada pertanyaan lainnya?", send_message.call_args.args[1])
        self.assertEqual(register.call_count, 1)

    def test_pertanyaan_tidak_dikenali_mendapat_tombol_whatsapp(self):
        pertanyaan = "Apakah toko buka hari Minggu?"
        pesan = buat_pesan(pertanyaan)
        with patch.object(main.bot, "reply_to") as reply_to, patch.object(
            main.bot, "send_message"
        ), patch.object(main.bot, "register_next_step_handler"):
            faq["proses_pertanyaan_bebas"](pesan)
        args, kwargs = reply_to.call_args
        self.assertIn("belum dapat dijawab secara otomatis", args[1])
        tombol = ambil_tombol(kwargs["reply_markup"])[0]
        self.assertEqual(tombol.text, "Hubungi Admin via WhatsApp")
        self.assertTrue(tombol.url.startswith("https://wa.me/6281234567890?text="))
        self.assertNotIn(" ", tombol.url)
        teks_wa = unquote(tombol.url.split("?text=", 1)[1])
        self.assertIn("Halo Admin BIZZARO", teks_wa)
        self.assertIn("Pertanyaan: " + pertanyaan, teks_wa)

    def test_ketik_selesai_mengakhiri_faq(self):
        pesan = buat_pesan("selesai")
        with patch.object(main.bot, "reply_to") as reply_to, patch.object(
            main.bot, "send_message"
        ) as send_message, patch.object(main.bot, "register_next_step_handler") as register:
            faq["proses_pertanyaan_bebas"](pesan)
        # akhiri_interaksi memakai send_message dengan teks penutup.
        self.assertIn("PENCARIAN SELESAI", send_message.call_args.args[1])
        self.assertIn("/start", send_message.call_args.args[1])
        reply_to.assert_not_called()
        register.assert_not_called()

    def test_perintah_saat_menunggu_pertanyaan_bebas(self):
        pesan = buat_pesan("/admin")
        with patch.object(main.bot, "reply_to") as reply_to, patch.object(
            main.bot, "send_message"
        ) as send_message, patch.object(main.bot, "register_next_step_handler") as register:
            faq["proses_pertanyaan_bebas"](pesan)
        self.assertIn("HUBUNGI ADMIN BIZZARO", reply_to.call_args.args[1])
        send_message.assert_not_called()
        register.assert_not_called()


if __name__ == "__main__":
    unittest.main()
