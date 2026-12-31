import unittest
from unittest.mock import patch
from urllib.parse import parse_qs, unquote, urlparse

from helpers import TEST_DB, ambil_tombol, buat_call, buat_pesan, main

from src.database import connect, get_complaints, get_ratings

komplain = main.handler_komplain
penilaian = main.handler_penilaian
admin = main.handler_admin
menu = main.handler_menu


class TestMenuDanPerintah(unittest.TestCase):
    def setUp(self):
        with connect(TEST_DB) as conn:
            conn.execute("DELETE FROM complaints")
            conn.execute("DELETE FROM ratings")
            conn.commit()

    def test_peta_perintah_lengkap(self):
        self.assertEqual(
            set(main.PETA_PERINTAH),
            {"/start", "/barang", "/faq", "/komplain", "/penilaian", "/admin", "/selesai"},
        )

    def test_data_awal_kosong_menghentikan_bot_dengan_pesan_jelas(self):
        for atribut, nilai in [("daftar_barang", []), ("daftar_faq", {})]:
            with self.subTest(atribut=atribut):
                with patch.object(main, atribut, nilai):
                    with self.assertRaises(RuntimeError) as ctx:
                        main.validasi_data_awal()
                self.assertIn("DATA BELUM SIAP", str(ctx.exception))
                self.assertIn("migrate_json_to_sqlite.py", str(ctx.exception))

    def test_start_menampilkan_menu_dan_selesai(self):
        pesan = buat_pesan("/start")
        with patch.object(main.bot, "reply_to") as reply_to, patch.object(
            main.bot, "clear_step_handler_by_chat_id"
        ) as clear:
            menu["sapa_user"](pesan)
        teks = reply_to.call_args.args[1]
        for perintah in ["/barang", "/faq", "/komplain", "/penilaian", "/admin", "/selesai"]:
            self.assertIn(perintah, teks)
        clear.assert_called_with(12345)

    def test_start_saat_flow_aktif_mengembalikan_menu(self):
        pesan = buat_pesan("/start")
        with patch.object(main.bot, "reply_to") as reply_to, patch.object(
            main.bot, "clear_step_handler_by_chat_id"
        ) as clear, patch.object(main.bot, "send_photo") as send_photo, patch.object(
            main.bot, "register_next_step_handler"
        ) as register:
            main.handler_barang["cari_barang"](pesan, "Ponco")
        self.assertIn("Selamat datang di Layanan BIZZARO", reply_to.call_args.args[1])
        clear.assert_called_with(12345)
        send_photo.assert_not_called()
        register.assert_not_called()

    def test_selesai_menutup_interaksi_dan_menghapus_state(self):
        pesan = buat_pesan("/selesai")
        with patch.object(main.bot, "clear_step_handler_by_chat_id") as clear, patch.object(
            main.bot, "send_message"
        ) as send_message:
            main.PETA_PERINTAH["/selesai"](pesan)
        clear.assert_called_with(12345)
        teks = send_message.call_args.args[1]
        self.assertIn("PENCARIAN SELESAI", teks)
        self.assertIn("Terima kasih", teks)
        self.assertIn("/start", teks)

    def test_selesai_saat_menunggu_warna_tidak_mengirim_foto(self):
        pesan = buat_pesan("selesai")
        with patch.object(main.bot, "send_photo") as send_photo, patch.object(
            main.bot, "send_message"
        ) as send_message, patch.object(main.bot, "register_next_step_handler") as register:
            main.handler_barang["cari_barang"](pesan, "Ponco")
        send_photo.assert_not_called()
        self.assertIn("PENCARIAN SELESAI", send_message.call_args.args[1])
        register.assert_not_called()


class TestKomplain(unittest.TestCase):
    def setUp(self):
        with connect(TEST_DB) as conn:
            conn.execute("DELETE FROM complaints")
            conn.execute("DELETE FROM ratings")
            conn.commit()

    def test_perintah_komplain_meminta_keluhan_dan_mendaftarkan_step(self):
        pesan = buat_pesan("/komplain")
        with patch.object(main.bot, "reply_to") as reply_to, patch.object(
            main.bot, "register_next_step_handler"
        ) as register:
            komplain["tanya_komplain"](pesan)
        self.assertIn("Silakan tuliskan keluhan", reply_to.call_args.args[1])
        self.assertEqual(register.call_args.args[1], komplain["simpan_komplain"])

    def test_komplain_disimpan_ke_sqlite_dan_dapat_diambil(self):
        isi = "Jas hujan saya robek di bagian lengan."
        pesan = buat_pesan(isi, chat_id=111, user_id=222, username="budi")
        with patch.object(main.bot, "reply_to") as reply_to, patch.object(
            main.bot, "send_message"
        ), patch.object(main.bot, "register_next_step_handler") as register:
            komplain["simpan_komplain"](pesan)

        data = get_complaints(db_path=TEST_DB)
        self.assertEqual(len(data), 1)
        self.assertEqual(data[0]["complaint_text"], isi)
        self.assertEqual(data[0]["chat_id"], "111")
        self.assertEqual(data[0]["user_id"], "222")
        self.assertEqual(data[0]["username"], "budi")
        self.assertEqual(data[0]["status"], "baru")
        self.assertTrue(data[0]["created_at"])

        args, kwargs = reply_to.call_args
        self.assertIn("Terima kasih telah menyampaikan keluhan", args[1])
        self.assertIn("Kirim di WhatsApp", args[1])
        tombol = ambil_tombol(kwargs["reply_markup"])[0]
        self.assertEqual(tombol.text, "Kirim Keluhan via WhatsApp")
        self.assertTrue(tombol.url.startswith("https://wa.me/6281234567890?text="))
        teks_wa = unquote(tombol.url.split("?text=", 1)[1])
        self.assertIn("Halo Admin BIZZARO", teks_wa)
        self.assertIn("Saya ingin menyampaikan keluhan", teks_wa)
        self.assertIn(isi, teks_wa)

        # Setelah komplain, bot menawarkan penilaian.
        self.assertEqual(register.call_args.args[1], penilaian["simpan_penilaian"])

    def test_perintah_komplain_tidak_disimpan_sebagai_isi_keluhan(self):
        for perintah in ["/komplain", "/admin", "/start", "/faq"]:
            with self.subTest(perintah=perintah):
                pesan = buat_pesan(perintah, chat_id=555)
                with patch.object(main.bot, "reply_to") as reply_to, patch.object(
                    main.bot, "send_message"
                ) as send_message, patch.object(main.bot, "register_next_step_handler"):
                    komplain["simpan_komplain"](pesan)
                self.assertEqual(
                    [row for row in get_complaints(db_path=TEST_DB) if row["chat_id"] == "555"],
                    [],
                )
                if perintah == "/komplain":
                    self.assertIn("Silakan tuliskan keluhan", reply_to.call_args.args[1])
                elif perintah == "/admin":
                    self.assertIn("HUBUNGI ADMIN BIZZARO", reply_to.call_args.args[1])
                elif perintah == "/start":
                    self.assertIn("Selamat datang", reply_to.call_args.args[1])
                else:
                    self.assertIn("PUSAT BANTUAN", reply_to.call_args.args[1])
                send_message.assert_not_called()

    def test_komplain_non_teks_tidak_disimpan(self):
        pesan = buat_pesan(None, chat_id=556)
        with patch.object(main.bot, "reply_to") as reply_to, patch.object(
            main.bot, "register_next_step_handler"
        ) as register:
            komplain["simpan_komplain"](pesan)
        self.assertEqual(get_complaints(db_path=TEST_DB), [])
        self.assertIn("bentuk teks", reply_to.call_args.args[1])
        self.assertEqual(register.call_args.args[1], komplain["simpan_komplain"])


class TestPenilaian(unittest.TestCase):
    def setUp(self):
        with connect(TEST_DB) as conn:
            conn.execute("DELETE FROM ratings")
            conn.commit()

    def test_perintah_penilaian_meminta_angka_dan_registrasi(self):
        pesan = buat_pesan("/penilaian")
        with patch.object(main.bot, "reply_to") as reply_to, patch.object(
            main.bot, "register_next_step_handler"
        ) as register:
            penilaian["tanya_penilaian"](pesan)
        self.assertIn("1-5", reply_to.call_args.args[1])
        self.assertEqual(register.call_args.args[1], penilaian["simpan_penilaian"])

    def test_nilai_tidak_valid_ditolak_tanpa_menyimpan(self):
        for nilai in ["0", "6", "abc", None]:
            with self.subTest(nilai=nilai):
                pesan = buat_pesan(nilai, chat_id=700)
                with patch.object(main.bot, "reply_to") as reply_to, patch.object(
                    main.bot, "register_next_step_handler"
                ) as register:
                    penilaian["simpan_penilaian"](pesan)
                self.assertEqual(get_ratings(db_path=TEST_DB), [])
                self.assertIn("tidak valid", reply_to.call_args.args[1])
                self.assertEqual(register.call_args.args[1], penilaian["simpan_penilaian"])

    def test_nilai_valid_tersimpan_sekali_dan_ada_tombol_produk(self):
        for nilai in range(1, 6):
            with self.subTest(nilai=nilai):
                with connect(TEST_DB) as conn:
                    conn.execute("DELETE FROM ratings")
                    conn.commit()
                pesan = buat_pesan(str(nilai), chat_id=800 + nilai, user_id=900, username="sari")
                with patch.object(main.bot, "reply_to") as reply_to, patch.object(
                    main.bot, "register_next_step_handler"
                ) as register:
                    penilaian["simpan_penilaian"](pesan)

                data = [r for r in get_ratings(db_path=TEST_DB) if r["chat_id"] == str(800 + nilai)]
                self.assertEqual(len(data), 1)
                self.assertEqual(data[0]["rating"], nilai)
                self.assertEqual(data[0]["user_id"], "900")
                self.assertTrue(data[0]["created_at"])

                args, kwargs = reply_to.call_args
                self.assertIn("Terima kasih atas penilaian", args[1])
                tombol = ambil_tombol(kwargs["reply_markup"])
                self.assertEqual(len(tombol), 1)
                self.assertEqual(tombol[0].text, "Lihat Produk")
                self.assertEqual(tombol[0].callback_data, "buka_barang")
                # Respons valid tidak mendaftarkan step baru -> tidak membuat duplikat.
                register.assert_not_called()

    def test_perintah_saat_menunggu_penilaian_tidak_menyimpan(self):
        for perintah, frasa in [
            ("/admin", "HUBUNGI ADMIN BIZZARO"),
            ("/selesai", "PENCARIAN SELESAI"),
            ("/start", "Selamat datang"),
        ]:
            with self.subTest(perintah=perintah):
                pesan = buat_pesan(perintah, chat_id=777)
                with patch.object(main.bot, "reply_to") as reply_to, patch.object(
                    main.bot, "send_message"
                ) as send_message, patch.object(main.bot, "register_next_step_handler") as register:
                    penilaian["simpan_penilaian"](pesan)
                self.assertEqual(get_ratings(db_path=TEST_DB), [])
                teks = send_message.call_args.args[1] if send_message.called else reply_to.call_args.args[1]
                self.assertIn(frasa, teks)
                register.assert_not_called()

    def test_tombol_lihat_produk_membuka_menu_produk(self):
        call = buat_call("buka_barang")
        with patch.object(main.bot, "answer_callback_query"), patch.object(
            main.bot, "send_message"
        ) as send_message:
            main.handler_barang["buka_menu_barang"](call)
        teks = send_message.call_args.args[1]
        self.assertIn("INFORMASI PRODUK BIZZARO", teks)
        markup = send_message.call_args.kwargs["reply_markup"]
        self.assertEqual(len(ambil_tombol(markup)), 4)


class TestAdminDanWhatsApp(unittest.TestCase):
    def test_admin_menampilkan_tombol_whatsapp_benar(self):
        pesan = buat_pesan("/admin")
        with patch.object(main.bot, "reply_to") as reply_to:
            admin["hubungi_admin"](pesan)
        args, kwargs = reply_to.call_args
        self.assertIn("HUBUNGI ADMIN BIZZARO", args[1])
        tombol = ambil_tombol(kwargs["reply_markup"])[0]
        self.assertEqual(tombol.text, "Hubungi Admin via WhatsApp")
        self.assertTrue(tombol.url.startswith("https://wa.me/6281234567890?text="))
        teks_wa = unquote(tombol.url.split("?text=", 1)[1])
        self.assertIn("Halo Admin BIZZARO", teks_wa)
        self.assertIn("Saya membutuhkan bantuan", teks_wa)
        self.assertNotIn("/admin", teks_wa)

    def test_konfigurasi_whatsapp_kosong_menonaktifkan_tombol(self):
        pesan = buat_pesan("/admin")
        with patch.object(main, "WHATSAPP_NUMBER", ""), patch.object(
            main.bot, "reply_to"
        ) as reply_to:
            admin["hubungi_admin"](pesan)
        args, kwargs = reply_to.call_args
        self.assertIsNone(kwargs.get("reply_markup"))

    def test_encoding_pesan_whatsapp_indonesia(self):
        pesan = (
            "Halo BIZZARO! Apakah bisa COD?\n"
            "Alamat: Jl. Merdeka No. 10 & dekat pasar?\n"
            "Terima kasih, kak ñ"
        )
        url = main.buat_link_whatsapp(pesan)
        self.assertTrue(url.startswith("https://wa.me/6281234567890?text="))
        bagian = urlparse(url)
        self.assertEqual(bagian.scheme, "https")
        self.assertEqual(bagian.netloc, "wa.me")
        self.assertIn("%0A", url)
        self.assertIn("%20", url)
        self.assertIn("%26", url)
        self.assertNotIn("+", url.split("?text=", 1)[1])
        self.assertEqual(parse_qs(bagian.query)["text"][0], pesan)

    def test_semua_template_whatsapp_berbahasa_indonesia(self):
        teks = "\n".join([
            main.pesan_whatsapp_produk("Ponco", "Lilac"),
            main.pesan_whatsapp_bantuan(),
            main.pesan_whatsapp_pertanyaan("Apakah ada diskon?"),
            main.pesan_whatsapp_komplain("Produk saya rusak."),
        ])
        self.assertIn("Halo Admin BIZZARO", teks)
        for frasa in ["Ask Seller", "Hello", "I would", "Could you", "Product:", "Color:", "Chat via"]:
            self.assertNotIn(frasa, teks)

    def test_wa_me_tidak_tertanam_di_modul_handler(self):
        from pathlib import Path

        codebase = Path(main.__file__).resolve().parent / "codebase"
        for file in codebase.glob("*.py"):
            isi = file.read_text(encoding="utf-8")
            self.assertNotIn("wa.me/", isi, file.name)
            self.assertNotIn("628", isi, file.name)


if __name__ == "__main__":
    unittest.main()
