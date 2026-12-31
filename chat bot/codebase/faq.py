
import re
import telebot


def daftar_handler_faq(bot, layanan):

    # Mengambil data dan fungsi pendukung dari main.py
    daftar_faq = layanan["daftar_faq"]
    JUDUL_KATEGORI_FAQ = layanan["JUDUL_KATEGORI_FAQ"]

    bersihkan_step = layanan["bersihkan_step"]
    daftarkan_step = layanan["daftarkan_step"]

    tambah_tombol_whatsapp = layanan["tambah_tombol_whatsapp"]
    pesan_whatsapp_bantuan = layanan["pesan_whatsapp_bantuan"]
    buat_markup_marketplace = layanan["buat_markup_marketplace"]
    daftar_tombol_beli_produk = layanan["daftar_tombol_beli_produk"]
    daftar_tombol_toko = layanan["daftar_tombol_toko"]
    buat_markup_whatsapp = layanan["buat_markup_whatsapp"]
    tangani_perintah = layanan["tangani_perintah"]
    akhiri_interaksi = layanan["akhiri_interaksi"]
    pesan_whatsapp_pertanyaan = layanan["pesan_whatsapp_pertanyaan"]


    # Membuat tombol kategori FAQ
    def tombol_faq():
        markup = telebot.types.InlineKeyboardMarkup(row_width=2)

        tombol_pemesanan = telebot.types.InlineKeyboardButton(
            "🛒 Pemesanan", callback_data="faq_pemesanan"
        )

        tombol_pembayaran = telebot.types.InlineKeyboardButton(
            "💳 Pembayaran", callback_data="faq_pembayaran"
        )

        tombol_pengiriman = telebot.types.InlineKeyboardButton(
            "📦 Pengiriman", callback_data="faq_pengiriman"
        )

        tombol_produk = telebot.types.InlineKeyboardButton(
            "🌧️ Informasi Produk", callback_data="faq_produk"
        )

        tombol_layanan = telebot.types.InlineKeyboardButton(
            "ℹ️ Layanan", callback_data="faq_layanan"
        )

        markup.add(
            tombol_pemesanan,
            tombol_pembayaran,
            tombol_pengiriman,
            tombol_produk,
            tombol_layanan
        )

        tombol_tulis = telebot.types.InlineKeyboardButton(
            "✍️ Tulis Pertanyaan Sendiri",
            callback_data="faq_tulis"
        )

        markup.add(tombol_tulis)

        tambah_tombol_whatsapp(
            markup,
            pesan_whatsapp_bantuan(),
            "Hubungi Admin via WhatsApp"
        )

        return markup

    # Memulai layanan FAQ
    @bot.message_handler(commands=['faq'])
    def mulai_faq(message):
        bersihkan_step(message.chat.id)

        bot.reply_to(
            message,
            "❓ PUSAT BANTUAN BIZZARO\n\n"
            "Silakan pilih kategori informasi yang ingin kamu ketahui:",
            reply_markup=tombol_faq()
        )

    # Menangani klik kategori FAQ
    # Memproses pilihan kategori FAQ
    @bot.callback_query_handler(
        func=lambda call: call.data in [
            f"faq_{kategori}" for kategori in daftar_faq
        ]
    )
    def proses_kategori_faq(call):

        kategori = call.data.replace("faq_", "", 1)

        pertanyaan = daftar_faq[kategori]["pertanyaan"]

        markup = telebot.types.InlineKeyboardMarkup(row_width=1)

        for i, teks in enumerate(pertanyaan):
            tombol = telebot.types.InlineKeyboardButton(
                teks,
                callback_data=f"faq_tanya_{kategori}_{i}"
            )
            markup.add(tombol)

        bot.answer_callback_query(call.id)
        bersihkan_step(call.message.chat.id)

        judul_kategori = JUDUL_KATEGORI_FAQ.get(
            kategori,
            kategori.upper()
        )

        bot.send_message(
            call.message.chat.id,
            f"📌 KATEGORI {judul_kategori}\n\n"
            "Silakan pilih pertanyaan yang ingin kamu ketahui:",
            reply_markup=markup
        )

    # Memproses pilihan pertanyaan dan menampilkan jawaban FAQ
    @bot.callback_query_handler(
        func=lambda call: call.data.startswith("faq_tanya_")
    )
    def jawab_pertanyaan_faq(call):

        bagian = call.data.split("_")

        kategori = bagian[2]
        nomor = int(bagian[3])

        daftar_pertanyaan = daftar_faq[kategori]["pertanyaan"]
        daftar_jawaban = daftar_faq[kategori]["jawaban"]

        if nomor >= len(daftar_pertanyaan) or nomor >= len(daftar_jawaban):
            bot.answer_callback_query(
                call.id,
                "Pertanyaan tidak ditemukan."
            )
            return

        pertanyaan = daftar_pertanyaan[nomor]
        jawaban = daftar_jawaban[nomor]

        bot.answer_callback_query(call.id)
        bersihkan_step(call.message.chat.id)

        markup = buat_markup_jawaban_faq(kategori, nomor)

        bot.send_message(
            call.message.chat.id,
            f"❓ {pertanyaan}\n\n"
            f"💬 {jawaban}",
            reply_markup=markup
        )

    # Membuat tombol tambahan pada jawaban FAQ
    def buat_markup_jawaban_faq(kategori, nomor):
        if kategori == "pemesanan":
            if nomor == 0:
                return buat_markup_marketplace(
                    [
                        daftar_tombol_beli_produk(),
                        daftar_tombol_toko()
                    ]
                )

            if nomor == 1:
                return buat_markup_marketplace(
                    [
                        daftar_tombol_beli_produk()
                    ]
                )

            if nomor == 2:
                return buat_markup_whatsapp(
                    pesan_whatsapp_bantuan(),
                    "Hubungi Admin via WhatsApp"
                )

        return None

    # Memulai input pertanyaan sendiri
    @bot.callback_query_handler(
        func=lambda call: call.data == "faq_tulis"
    )
    def mulai_input_faq(call):
        bot.answer_callback_query(call.id)
        bersihkan_step(call.message.chat.id)

        pesan = bot.send_message(
            call.message.chat.id,
            "✍️ SILAKAN TULIS PERTANYAANMU\n\n"
            "Ketik pertanyaan seputar produk atau layanan BIZZARO."
        )

        daftarkan_step(
            pesan,
            proses_pertanyaan_bebas
        )  

    # Memproses pertanyaan berdasarkan kata kunci
    def normalisasi_teks_pertanyaan(teks):
        teks = re.sub(
            r"[^a-z0-9\s]",
            " ",
            teks.lower()
        )

        return " ".join(teks.split())


    def kata_kunci_cocok(teks_pengguna, kata_kunci):
        pola = (
            r"(?<![a-z0-9])"
            + re.escape(kata_kunci)
            + r"(?![a-z0-9])"
        )

        return re.search(pola, teks_pengguna) is not None


    def cari_faq_terbaik(teks_pengguna):
        hasil_terbaik = None
        skor_terbaik = 0

        for kategori, data in daftar_faq.items():
            for i, daftar_kata in enumerate(data["kata_kunci"]):
                kata_cocok = []

                for kata in daftar_kata:
                    kata_normal = normalisasi_teks_pertanyaan(kata)

                    if (
                        kata_normal
                        and kata_normal not in kata_cocok
                        and kata_kunci_cocok(
                            teks_pengguna,
                            kata_normal
                        )
                    ):
                        kata_cocok.append(kata_normal)

                if not kata_cocok:
                    continue

                skor = sum(
                    len(kata.split())
                    for kata in kata_cocok
                )

                if skor > skor_terbaik:
                    skor_terbaik = skor
                    hasil_terbaik = {
                        "kategori": kategori,
                        "nomor": i
                    }

        return hasil_terbaik

    # Memproses pertanyaan yang ditulis pengguna
    def proses_pertanyaan_bebas(message):

        if tangani_perintah(message):
            return

        if not message.text or not message.text.strip():
            bot.reply_to(
                message,
                "Mohon kirim pertanyaan dalam bentuk teks."
            )
            daftarkan_step(message, proses_pertanyaan_bebas)
            return

        if message.text.strip().casefold() == "selesai":
            akhiri_interaksi(message)
            return

        teks_pertanyaan = message.text.strip()
        teks_pengguna = normalisasi_teks_pertanyaan(teks_pertanyaan)
        hasil_terbaik = cari_faq_terbaik(teks_pengguna)

        if hasil_terbaik is not None:
            kategori = hasil_terbaik["kategori"]
            nomor = hasil_terbaik["nomor"]
            pertanyaan_faq = daftar_faq[kategori]["pertanyaan"][nomor]
            jawaban = daftar_faq[kategori]["jawaban"][nomor]
            markup = buat_markup_jawaban_faq(kategori, nomor)

            bot.reply_to(
                message,
                f"❓ {pertanyaan_faq}\n\n"
                f"💬 {jawaban}",
                reply_markup=markup
            )

        else:
            markup = buat_markup_whatsapp(
                pesan_whatsapp_pertanyaan(teks_pertanyaan),
                "Hubungi Admin via WhatsApp"
            )

            if markup:
                pesan_maaf = (
                    "Maaf, pertanyaanmu belum dapat dijawab secara otomatis "
                    "karena belum tersedia dalam FAQ.\n\n"
                    "Silakan hubungi admin BIZZARO melalui WhatsApp "
                    "untuk mendapatkan bantuan lebih lanjut."
                )
            else:
                pesan_maaf = (
                    "Maaf, pertanyaanmu belum dapat dijawab secara otomatis "
                    "karena belum tersedia dalam FAQ.\n\n"
                    "Silakan hubungi admin BIZZARO melalui menu /admin."
                )

            bot.reply_to(
                message,
                pesan_maaf,
                reply_markup=markup
            )

        pesan_lanjutan = bot.send_message(
            message.chat.id,
            "❓ Apakah ada pertanyaan lainnya?\n\n"
            "Silakan ketik pertanyaan berikutnya.\n"
            "Ketik selesai untuk mengakhiri."
        )

        daftarkan_step(
            pesan_lanjutan,
            proses_pertanyaan_bebas
        )

    return {
        "mulai_faq": mulai_faq,
        "tombol_faq": tombol_faq,
        "proses_kategori_faq": proses_kategori_faq,
        "jawab_pertanyaan_faq": jawab_pertanyaan_faq,
        "mulai_input_faq": mulai_input_faq,
        "proses_pertanyaan_bebas": proses_pertanyaan_bebas,
        "normalisasi_teks_pertanyaan": normalisasi_teks_pertanyaan,
        "cari_faq_terbaik": cari_faq_terbaik,
        "buat_markup_jawaban_faq": buat_markup_jawaban_faq
    }