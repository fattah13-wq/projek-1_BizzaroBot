import os
import re
import telebot


def daftar_handler_barang(bot, layanan):

    # Mengambil fungsi pendukung dari main.py
    bersihkan_step = layanan["bersihkan_step"]
    daftarkan_step = layanan["daftarkan_step"]

    @bot.callback_query_handler(
        func=lambda call: call.data == "buka_barang"
    )
    def buka_menu_barang(call):
        bot.answer_callback_query(call.id)
        bersihkan_step(call.message.chat.id)

        bot.send_message(
            call.message.chat.id,
            "📦 SELAMAT DATANG DI INFORMASI PRODUK BIZZARO\n\n"
            "Silakan pilih kategori produk yang ingin kamu lihat:",
            reply_markup=tombol_kategori()
        )

    # Membuat tombol kategori
    def tombol_kategori():
        markup = telebot.types.InlineKeyboardMarkup(row_width=2)

        tombol_setelan_dewasa = telebot.types.InlineKeyboardButton(
            "🧥 Setelan Dewasa", callback_data="kategori_Setelan_Dewasa"
        )

        tombol_ponco = telebot.types.InlineKeyboardButton(
            "🌧️ Ponco", callback_data="kategori_Ponco"
        )

        tombol_setelan_anak = telebot.types.InlineKeyboardButton(
            "🧒🧥 Setelan Anak", callback_data="kategori_Setelan_Anak"
        )

        tombol_ponco_anak = telebot.types.InlineKeyboardButton(
            "🧒🌧️ Ponco Celana Anak", callback_data="kategori_Ponco_Celana_Anak"
        )

        markup.add(
            tombol_setelan_dewasa,
            tombol_ponco,
            tombol_setelan_anak,
            tombol_ponco_anak
        )

        return markup

    # Memulai layanan informasi barang
    @bot.message_handler(commands=['barang'])
    def mulai_cari_barang(message):
        bersihkan_step(message.chat.id)

        bot.reply_to(
            message,
            "📦 SELAMAT DATANG DI INFORMASI PRODUK BIZZARO\n\n"
            "Silakan pilih kategori produk yang ingin kamu lihat:",
            reply_markup=tombol_kategori()
        )

    # Menampilkan pilihan warna berdasarkan kategori
    @bot.callback_query_handler(
        func=lambda call: call.data.startswith("kategori_")
    )
    def pilih_kategori(call):
        bot.answer_callback_query(call.id)

        kategori_dipilih = call.data.replace(
            "kategori_", "", 1
        ).replace("_", " ")

        bersihkan_step(call.message.chat.id)

        pesan = format_pilihan_kategori(kategori_dipilih)

        pertanyaan = bot.send_message(
            call.message.chat.id,
            pesan
        )

        # Meneruskan kategori yang dipilih ke fungsi pencarian
        daftarkan_step(
            pertanyaan,
            cari_barang,
            kategori_dipilih
        )


    # Mengambil data yang dibutuhkan dari main.py
    daftar_barang = layanan["daftar_barang"]
    KELOMPOK_USIA_KATEGORI = layanan["KELOMPOK_USIA_KATEGORI"]

    # Format harga barang
    def format_harga(harga):
        return f"Rp{int(harga):,}".replace(",", ".")

    # Mengambil kelompok usia produk
    def ambil_kelompok_usia(barang):
        kelompok = barang.get("kelompok_usia")

        if isinstance(kelompok, str) and kelompok.strip():
            return kelompok.strip()

        kategori = (barang.get("kategori") or "").strip().casefold()

        return KELOMPOK_USIA_KATEGORI.get(kategori)

    # Mengambil daftar barang berdasarkan kategori
    def daftar_barang_kategori(kategori_dipilih):
        kategori_target = (kategori_dipilih or "").strip().casefold()

        return [
            barang
            for barang in daftar_barang
            if barang.get("kategori", "").strip().casefold() == kategori_target
        ]

    # Normalisasi input warna
    def normalisasi_input_warna(teks):
        return " ".join((teks or "").strip().casefold().split())

    # Menampilkan pilihan kategori produk
    def format_pilihan_kategori(kategori_dipilih):
        produk_kategori = daftar_barang_kategori(kategori_dipilih)

        baris = [
            f"📦 KATEGORI: {kategori_dipilih.upper()}",
            ""
        ]

        if not produk_kategori:
            baris.append("Maaf, belum ada produk pada kategori ini.")
            return "\n".join(baris)

        if len(produk_kategori) == 1:
            baris.append(
                f"Harga: {format_harga(produk_kategori[0].get('harga', 0))}"
            )
        else:
            for barang in produk_kategori:
                baris.append(
                    f"• {barang['nama'].strip()} - "
                    f"{format_harga(barang.get('harga', 0))}"
                )

        warna_tersedia = []
        warna_dilihat = set()

        for barang in produk_kategori:
            if not isinstance(barang.get("warna"), list):
                continue

            for warna in barang["warna"]:
                nama_warna = (warna.get("nama") or "").strip()
                kunci = normalisasi_input_warna(nama_warna)

                if nama_warna and kunci not in warna_dilihat:
                    warna_dilihat.add(kunci)
                    warna_tersedia.append(nama_warna)

        baris.append("")
        baris.append("Pilihan Warna:")

        if warna_tersedia:
            for nama_warna in warna_tersedia:
                baris.append(f"• {nama_warna}")
        else:
            baris.append("Belum ada informasi warna.")

        baris.append("")
        baris.append("Silakan ketik nama warna yang ingin dilihat.")

        return "\n".join(baris)


    # Mencocokkan produk berdasarkan warna
    def cocokkan_produk_warna(kategori_dipilih, teks_warna):
        target = normalisasi_input_warna(teks_warna)

        if not target:
            return []

        produk_kategori = daftar_barang_kategori(kategori_dipilih)

        # Pencocokan utama: nama warna harus sama persis setelah dinormalisasi.
        hasil = []

        for barang in produk_kategori:
            if isinstance(barang.get("warna"), list):
                for warna in barang["warna"]:
                    nama_warna = normalisasi_input_warna(
                        warna.get("nama")
                    )

                    if target == nama_warna:
                        hasil.append((barang, warna))
            else:
                if target == normalisasi_input_warna(barang.get("nama")):
                    hasil.append((barang, None))

        if hasil:
            return hasil

        # Dukungan input lama yang menyebut nama produk dan warna secara persis.
        for barang in produk_kategori:
            if not isinstance(barang.get("warna"), list):
                continue

            for warna in barang["warna"]:
                gabungan = normalisasi_input_warna(
                    f"{barang.get('nama', '')} {warna.get('nama', '')}"
                )

                if target == gabungan:
                    hasil.append((barang, warna))

        return hasil

    # Mengambil konfigurasi toko dari main.py
    KONFIGURASI_TOKO = layanan["KONFIGURASI_TOKO"]

    # Memeriksa validitas URL marketplace
    def url_marketplace_valid(url):
        if not isinstance(url, str):
            return False

        return url.strip().lower().startswith(("http://", "https://"))

    # Membuat baris tombol marketplace
    def buat_baris_tombol_marketplace(daftar_tombol):
        tombol_valid = []

        for label, url in daftar_tombol:
            if url_marketplace_valid(url):
                tombol_valid.append(
                    telebot.types.InlineKeyboardButton(
                        label,
                        url=url.strip()
                    )
                )

        return tombol_valid

    # Menambahkan baris tombol marketplace
    def tambah_baris_marketplace(markup, daftar_baris):
        for daftar_tombol in daftar_baris:
            baris = buat_baris_tombol_marketplace(daftar_tombol)

            if baris:
                markup.row(*baris)

        return markup

    # Membuat markup marketplace
    def buat_markup_marketplace(daftar_baris):
        markup = telebot.types.InlineKeyboardMarkup()
        tambah_baris_marketplace(markup, daftar_baris)

        if not markup.keyboard:
            return None

        return markup

    # Mengambil URL produk Shopee
    def url_produk_shopee(barang=None):
        if isinstance(barang, dict):
            url = barang.get("shopee_product_url")

            if url_marketplace_valid(url):
                return url

        return KONFIGURASI_TOKO.get("shopee_product_url")

    # Mengambil URL produk Tokopedia
    def url_produk_tokopedia(barang=None):
        if isinstance(barang, dict):
            url = barang.get("tokopedia_product_url")

            if url_marketplace_valid(url):
                return url

        return KONFIGURASI_TOKO.get("tokopedia_product_url")

    # Membuat daftar tombol pembelian produk
    def daftar_tombol_beli_produk(barang=None):
        return [
            (
                "Beli di Shopee",
                url_produk_shopee(barang)
            ),
            (
                "Beli di Tokopedia",
                url_produk_tokopedia(barang)
            ),
        ]

    # Membuat daftar tombol toko
    def daftar_tombol_toko():
        return [
            (
                "Kunjungi Toko Shopee",
                KONFIGURASI_TOKO.get("shopee_store_url")
            ),
            (
                "Kunjungi Toko Tokopedia",
                KONFIGURASI_TOKO.get("tokopedia_store_url")
            ),
        ]

    # fungsi pendukung tombol WhatsApp dan pesan WhatsApp produk
    tambah_tombol_whatsapp = layanan["tambah_tombol_whatsapp"]
    pesan_whatsapp_produk = layanan["pesan_whatsapp_produk"]
    ambil_lokasi_gambar_barang = layanan["ambil_lokasi_gambar_barang"]

    # Membuat pesan hasil pencarian produk
    def pesan_hasil_produk(barang, warna=None):
        baris = [
            "🔎 HASIL PRODUK",
            "",
            f"Nama: {barang['nama'].strip()}"
        ]

        if warna is not None:
            baris.append(f"Warna: {warna.get('nama', '').strip()}")

        kelompok_usia = ambil_kelompok_usia(barang)

        if kelompok_usia:
            baris.append(f"Kategori: {kelompok_usia}")

        baris.append(f"Harga: {format_harga(barang.get('harga', 0))}")
        baris.append("")
        baris.append(
            "ℹ️ Untuk pembelian dan informasi ketersediaan terbaru, "
            "silakan kunjungi marketplace berikut."
        )

        return "\n".join(baris)

    # Membuat tombol pada hasil produk
    def buat_markup_hasil_produk(barang, warna=None):
        markup = telebot.types.InlineKeyboardMarkup()

        nama_barang = barang["nama"].strip()
        nama_warna = None

        if warna is not None:
            nama_warna = warna.get("nama", "").strip()

        tambah_baris_marketplace(
            markup,
            [
                daftar_tombol_beli_produk(barang),
                daftar_tombol_toko()
            ]
        )

        tambah_tombol_whatsapp(
            markup,
            pesan_whatsapp_produk(
                nama_barang,
                nama_warna
            ),
            "Tanya Penjual via WhatsApp"
        )

        if not markup.keyboard:
            return None

        return markup

    # Menambah fungsi pendukung pencarian 
    tangani_perintah = layanan["tangani_perintah"]
    akhiri_interaksi = layanan["akhiri_interaksi"]

    # Fungsi pencarian produk
    def cari_barang(message, kategori_dipilih):
        if tangani_perintah(message):
            return

        if not message.text or not message.text.strip():
            bot.reply_to(
                message,
                "Mohon ketik nama warna dalam bentuk teks."
            )
            daftarkan_step(message, cari_barang, kategori_dipilih)
            return

        teks_pencarian = message.text.strip()

        # Mengakhiri pencarian
        if teks_pencarian.casefold() == "selesai":
            akhiri_interaksi(message)
            return

        hasil = cocokkan_produk_warna(
            kategori_dipilih,
            teks_pencarian
        )

        # Menampilkan hasil pencarian
        if hasil:
            for barang, warna in hasil:
                pesan = pesan_hasil_produk(barang, warna)
                markup = buat_markup_hasil_produk(barang, warna)

                lokasi_gambar = ambil_lokasi_gambar_barang(
                    barang,
                    warna
                )

                if lokasi_gambar:
                    try:
                        with open(lokasi_gambar, "rb") as file_gambar:
                            bot.send_photo(
                                message.chat.id,
                                file_gambar,
                                caption=pesan,
                                reply_markup=markup
                            )
                    except Exception as e:
                        print("Gagal mengirim gambar produk:", e)

                        bot.send_message(
                            message.chat.id,
                            pesan,
                            reply_markup=markup
                        )
                else:
                    bot.send_message(
                        message.chat.id,
                        pesan,
                        reply_markup=markup
                    )
        else:
            bot.send_message(
                message.chat.id,
                "❌ Maaf, warna yang kamu cari tidak ditemukan "
                "dalam kategori ini."
            )

        # Meminta pencarian warna berikutnya
        pertanyaan = bot.send_message(
            message.chat.id,
            "🔎 Ingin melihat warna lainnya?\n\n"
            "Silakan ketik nama warna yang ingin dicari.\n\n"
            "Ketik selesai untuk mengakhiri pencarian."
        )

        daftarkan_step(
            pertanyaan,
            cari_barang,
            kategori_dipilih
        )

    return {
        "mulai_cari_barang": mulai_cari_barang,
        "buka_menu_barang": buka_menu_barang,
        "pilih_kategori": pilih_kategori,
        "cari_barang": cari_barang,
        "format_pilihan_kategori": format_pilihan_kategori,
        "cocokkan_produk_warna": cocokkan_produk_warna,
        "pesan_hasil_produk": pesan_hasil_produk,
        "buat_markup_hasil_produk": buat_markup_hasil_produk,
        "buat_markup_marketplace": buat_markup_marketplace,
        "daftar_tombol_beli_produk": daftar_tombol_beli_produk,
        "daftar_tombol_toko": daftar_tombol_toko
    }