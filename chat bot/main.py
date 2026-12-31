import json
import os
import re
import telebot
from datetime import datetime
from dotenv import load_dotenv
from urllib.parse import quote


lokasi_project = os.path.dirname(os.path.abspath(__file__))

load_dotenv(os.path.join(lokasi_project, ".env"))

API_TOKEN = os.getenv("API_TOKEN")

if not API_TOKEN:
    raise ValueError("API_TOKEN belum ditemukan di file .env")

bot = telebot.TeleBot(API_TOKEN)

try:
    info = bot.get_me()
    print("Koneksi Telegram berhasil!")
    print("Nama bot:", info.first_name)
    print("Username:", info.username)

except Exception as e:
    print("Gagal menghubungkan bot:", e)

# Mengambil data barang dari JSON
def ambil_data_barang():
    lokasi_file = os.path.join(
        lokasi_project,
        "Data",
        "stock_barang.json"
    )

    with open(lokasi_file, "r", encoding="utf-8") as file:
        data = json.load(file)

    return data["barang"]

daftar_barang = ambil_data_barang()


def ambil_konfigurasi_toko():
    lokasi_file = os.path.join(
        lokasi_project,
        "Data",
        "stock_barang.json"
    )

    with open(lokasi_file, "r", encoding="utf-8") as file:
        data = json.load(file)

    return {
        "shopee_store_url": (
            data.get("shopee_store_url")
            or os.getenv("SHOPEE_STORE_URL")
            or ""
        ),
        "tokopedia_store_url": (
            data.get("tokopedia_store_url")
            or os.getenv("TOKOPEDIA_STORE_URL")
            or ""
        ),
        "shopee_product_url": (
            data.get("shopee_product_url")
            or os.getenv("SHOPEE_PRODUCT_URL")
            or ""
        ),
        "tokopedia_product_url": (
            data.get("tokopedia_product_url")
            or os.getenv("TOKOPEDIA_PRODUCT_URL")
            or ""
        ),
    }


KONFIGURASI_TOKO = ambil_konfigurasi_toko()

KELOMPOK_USIA_KATEGORI = {
    "setelan dewasa": "Dewasa",
    "ponco": "Dewasa",
    "setelan anak": "Anak-anak",
    "ponco celana anak": "Anak-anak",
}


# Mengambil data FAQ dari JSON
def ambil_data_faq():
    lokasi_file = os.path.join(
        lokasi_project,
        "Data",
        "faq.json"
    )

    with open(lokasi_file, "r", encoding="utf-8") as file:
        data = json.load(file)

    return data


daftar_faq = ambil_data_faq()

JUDUL_KATEGORI_FAQ = {
    "pemesanan": "PEMESANAN",
    "pembayaran": "PEMBAYARAN",
    "pengiriman": "PENGIRIMAN",
    "produk": "INFORMASI PRODUK",
    "layanan": "LAYANAN",
}


# Konfigurasi WhatsApp
def normalisasi_nomor_whatsapp(nomor):
    return re.sub(r"\D", "", nomor or "")


WHATSAPP_NUMBER = normalisasi_nomor_whatsapp(
    os.getenv("WHATSAPP_NUMBER")
)

if not WHATSAPP_NUMBER:
    print("WHATSAPP_NUMBER belum diatur. Tombol WhatsApp dinonaktifkan.")


# Konfigurasi gambar produk
LOKASI_GAMBAR_PRODUK = os.path.join(lokasi_project, "assets")

PREFIKS_GAMBAR_KATEGORI = {
    "setelan dewasa": "rainsuit",
    "setelan anak": "rainsuit",
    "ponco": "raincoat",
    "ponco celana anak": "raincoat",
}

ALIAS_WARNA_GAMBAR = {
    "hitam": ["hitam", "black"],
    "black": ["black", "hitam"],
    "krem": ["krem", "cream"],
    "cream": ["cream", "krem"],
    "dusty-pink": ["dusty-pink", "dusty"],
    "dusty": ["dusty", "dusty-pink"],
    "blue-sky": ["blue-sky", "skyblue", "sky-blue"],
    "skyblue": ["skyblue", "blue-sky", "sky-blue"],
}


def normalisasi_nama_warna(nama_warna):
    slug = re.sub(
        r"[^a-z0-9]+",
        "-",
        nama_warna.strip().lower()
    )

    return slug.strip("-")


def ambil_lokasi_gambar_barang(barang, warna):
    if warna is None:
        return None

    kategori = barang.get("kategori", "").strip().lower()
    prefiks = PREFIKS_GAMBAR_KATEGORI.get(kategori)

    if not prefiks:
        return None

    slug_warna = normalisasi_nama_warna(
        warna.get("nama", "")
    )

    if not slug_warna:
        return None

    kandidat = [slug_warna]

    for alias in ALIAS_WARNA_GAMBAR.get(slug_warna, []):
        if alias not in kandidat:
            kandidat.append(alias)

    for nama_warna_file in kandidat:
        lokasi_file = os.path.join(
            LOKASI_GAMBAR_PRODUK,
            f"{prefiks}-{nama_warna_file}.png"
        )

        if os.path.isfile(lokasi_file):
            return lokasi_file

    return None


def buat_link_whatsapp(pesan):
    if not WHATSAPP_NUMBER:
        return None

    pesan_terkode = quote(pesan, safe="")

    return (
        f"https://wa.me/{WHATSAPP_NUMBER}"
        f"?text={pesan_terkode}"
    )


def buat_tombol_whatsapp(pesan, label="Hubungi Admin via WhatsApp"):
    link = buat_link_whatsapp(pesan)

    if not link:
        return None

    return telebot.types.InlineKeyboardButton(
        label,
        url=link
    )


def buat_markup_whatsapp(pesan, label="Hubungi Admin via WhatsApp"):
    tombol = buat_tombol_whatsapp(pesan, label)

    if not tombol:
        return None

    markup = telebot.types.InlineKeyboardMarkup()
    markup.add(tombol)

    return markup


def tambah_tombol_whatsapp(markup, pesan, label="Hubungi Admin via WhatsApp"):
    tombol = buat_tombol_whatsapp(pesan, label)

    if tombol:
        markup.add(tombol)

    return markup


def pesan_whatsapp_pertanyaan(pertanyaan):
    return (
        "Halo BIZZARO!\n\n"
        "Saya memiliki pertanyaan yang belum tersedia dalam FAQ.\n\n"
        "Pertanyaan:\n"
        f"{pertanyaan}\n\n"
        "Mohon bantuannya. Terima kasih."
    )


def pesan_whatsapp_produk(nama_barang, nama_warna=None):
    pesan = (
        "Halo BIZZARO!\n\n"
        "Saya ingin bertanya mengenai produk berikut:\n\n"
        f"Nama Produk: {nama_barang}\n"
    )

    if nama_warna:
        pesan += f"Warna: {nama_warna}\n"

    pesan += "\nMohon informasi lebih lanjut. Terima kasih."

    return pesan


def pesan_whatsapp_bantuan():
    return (
        "Halo BIZZARO!\n\n"
        "Saya ingin menghubungi admin untuk mendapatkan informasi "
        "atau bantuan lebih lanjut.\n\n"
        "Mohon bantuannya. Terima kasih."
    )


def pesan_whatsapp_komplain(isi_komplain):
    return (
        "Halo BIZZARO!\n\n"
        "Saya ingin menyampaikan keluhan terkait produk atau pelayanan.\n\n"
        "Detail keluhan:\n"
        f"{isi_komplain}\n\n"
        "Mohon bantuan dan tindak lanjutnya. Terima kasih."
    )


def bersihkan_step(chat_id):
    bot.clear_step_handler_by_chat_id(chat_id)


def daftarkan_step(pesan, fungsi, *args):
    bersihkan_step(pesan.chat.id)
    bot.register_next_step_handler(pesan, fungsi, *args)


def ambil_perintah(teks):
    if not isinstance(teks, str):
        return None

    teks = teks.strip()

    if not teks.startswith("/"):
        return None

    return teks.split()[0].split("@")[0].lower()


def akhiri_interaksi(message):
    bersihkan_step(message.chat.id)

    bot.reply_to(
        message,
        "✅ PENCARIAN SELESAI\n\n"
        "Terima kasih telah menggunakan layanan BIZZARO.\n\n"
        "Ketik /start untuk kembali ke menu utama."
    )


# 1. MENU UTAMA (/start)
@bot.message_handler(commands=['start'])
def sapa_user(message):
    bersihkan_step(message.chat.id)

    bot.reply_to(
        message,
        "👋 Halo! Selamat datang di Layanan BIZZARO.\n\n"
        "Ada yang bisa kami bantu?\n\n"
        "1. /barang - Informasi barang\n"
        "2. /faq - FAQ / Informasi layanan\n"
        "3. /komplain - Sampaikan keluhan\n"
        "4. /penilaian - Berikan penilaian layanan\n"
        "5. /admin - Hubungi admin\n\n"
        "Silakan pilih layanan yang kamu butuhkan."
    )


# 2. FAQ / INFORMASI LAYANAN (/faq)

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

    # Meminta pertanyaan berikutnya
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

# 2. INFORMASI BARANG (/barang)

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


def format_harga(harga):
    return f"Rp{int(harga):,}".replace(",", ".")


def ambil_kelompok_usia(barang):
    kelompok = barang.get("kelompok_usia")

    if isinstance(kelompok, str) and kelompok.strip():
        return kelompok.strip()

    kategori = (barang.get("kategori") or "").strip().casefold()

    return KELOMPOK_USIA_KATEGORI.get(kategori)


def daftar_barang_kategori(kategori_dipilih):
    kategori_target = (kategori_dipilih or "").strip().casefold()

    return [
        barang
        for barang in daftar_barang
        if barang.get("kategori", "").strip().casefold() == kategori_target
    ]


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


def normalisasi_input_warna(teks):
    return " ".join((teks or "").strip().casefold().split())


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


def url_marketplace_valid(url):
    if not isinstance(url, str):
        return False

    return url.strip().lower().startswith(("http://", "https://"))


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


def tambah_baris_marketplace(markup, daftar_baris):
    for daftar_tombol in daftar_baris:
        baris = buat_baris_tombol_marketplace(daftar_tombol)

        if baris:
            markup.row(*baris)

    return markup


def buat_markup_marketplace(daftar_baris):
    markup = telebot.types.InlineKeyboardMarkup()
    tambah_baris_marketplace(markup, daftar_baris)

    if not markup.keyboard:
        return None

    return markup


def url_produk_shopee(barang=None):
    if isinstance(barang, dict):
        url = barang.get("shopee_product_url")

        if url_marketplace_valid(url):
            return url

    return KONFIGURASI_TOKO.get("shopee_product_url")


def url_produk_tokopedia(barang=None):
    if isinstance(barang, dict):
        url = barang.get("tokopedia_product_url")

        if url_marketplace_valid(url):
            return url

    return KONFIGURASI_TOKO.get("tokopedia_product_url")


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

# 3. LAYANAN KOMPLAIN (/komplain)
@bot.message_handler(commands=['komplain'])
def tanya_komplain(message):
    bersihkan_step(message.chat.id)

    pertanyaan = bot.reply_to(
        message,
        "Silakan tuliskan keluhan atau masalah yang ingin "
        "disampaikan kepada BIZZARO."
    )

    daftarkan_step(pertanyaan, simpan_komplain)


#penyimpanan komplain pelanggan
def simpan_komplain(message):

    if tangani_perintah(message):
        return

    if not message.text or not message.text.strip():
        bot.reply_to(
            message,
            "Mohon tuliskan keluhan dalam bentuk teks."
        )
        daftarkan_step(message, simpan_komplain)
        return

    isi_komplain = message.text.strip()

    # Lokasi file penyimpanan komplain
    lokasi_file = os.path.join(
        lokasi_project,
        "Data",
        "komplain.json"
    )

    # Membaca data komplain yang sudah ada
    with open(lokasi_file, "r", encoding="utf-8") as file:
        data_komplain = json.load(file)

    # Membuat data komplain baru
    komplain_baru = {
        "tanggal": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "isi_komplain": isi_komplain
    }

    # Menambahkan komplain ke daftar
    data_komplain.append(komplain_baru)

    # Menyimpan kembali ke JSON
    with open(lokasi_file, "w", encoding="utf-8") as file:
        json.dump(
            data_komplain,
            file,
            indent=4,
            ensure_ascii=False
        )

    markup = buat_markup_whatsapp(
        pesan_whatsapp_komplain(isi_komplain),
        "Kirim Keluhan via WhatsApp"
    )

    if markup:
        pesan_komplain = (
            "Terima kasih telah menyampaikan keluhan.\n\n"
            "Keluhan kamu sudah dicatat dan akan menjadi bahan evaluasi "
            "pelayanan kami.\n\n"
            "Tekan tombol di bawah untuk mengirim keluhan melalui "
            "WhatsApp. Kamu perlu menekan tombol Kirim di WhatsApp."
        )
    else:
        pesan_komplain = (
            "Terima kasih telah menyampaikan keluhan.\n\n"
            "Keluhan kamu sudah dicatat dan akan menjadi bahan evaluasi "
            "pelayanan kami.\n\n"
            "Silakan hubungi admin melalui menu /admin."
        )

    bot.reply_to(
        message,
        pesan_komplain,
        reply_markup=markup
    )

    print("Komplain pelanggan berhasil disimpan!")

    # Meminta pelanggan memberikan penilaian
    pertanyaan = bot.send_message(
        message.chat.id,
        "⭐ Untuk evaluasi lebih lanjut, tolong berikan "
        "penilaian terhadap pelayanan kami.\n\n"
        "Silakan pilih angka 1-5:\n\n"
        "1 = Sangat Buruk\n"
        "2 = Buruk\n"
        "3 = Cukup\n"
        "4 = Baik\n"
        "5 = Sangat Baik"
    )

    daftarkan_step(
        pertanyaan,
        simpan_penilaian
    )


lokasi_penilaian = os.path.join(
    lokasi_project, "Data", "penilaian.json"
)

def simpan_data_penilaian(nilai):
    with open(lokasi_penilaian, "r", encoding="utf-8") as file:
        data = json.load(file)

    data_baru = {
        "tanggal": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "nilai": int(nilai)
    }

    data.append(data_baru)

    with open(lokasi_penilaian, "w", encoding="utf-8") as file:
        json.dump(data, file, indent=4, ensure_ascii=False)

# 4. PENILAIAN LAYANAN (/penilaian)
@bot.message_handler(commands=['penilaian'])
def tanya_penilaian(message):
    bersihkan_step(message.chat.id)

    pertanyaan = bot.reply_to(
        message,
        "Silakan berikan penilaian pelayanan kami (1-5):\n\n"
        "1 = Sangat Buruk\n"
        "2 = Buruk\n"
        "3 = Cukup\n"
        "4 = Baik\n"
        "5 = Sangat Baik"
    )

    daftarkan_step(pertanyaan, simpan_penilaian)


@bot.callback_query_handler(func=lambda call: call.data == "buka_barang")
def buka_menu_barang(call):
    bot.answer_callback_query(call.id)
    bersihkan_step(call.message.chat.id)

    bot.send_message(
        call.message.chat.id,
        "📦 SELAMAT DATANG DI INFORMASI PRODUK BIZZARO\n\n"
        "Silakan pilih kategori produk yang ingin kamu lihat:",
        reply_markup=tombol_kategori()
    )


def simpan_penilaian(message):
    if tangani_perintah(message):
        return

    nilai = (message.text or "").strip()

    if nilai in ["1", "2", "3", "4", "5"]:
        bersihkan_step(message.chat.id)
        simpan_data_penilaian(nilai)

        markup = telebot.types.InlineKeyboardMarkup()
        markup.add(
            telebot.types.InlineKeyboardButton(
                "Lihat Produk",
                callback_data="buka_barang"
            )
        )

        bot.reply_to(
            message,
            "Terima kasih atas penilaian yang diberikan!\n\n"
            "Masukan Anda sangat berarti bagi peningkatan "
            "pelayanan BIZZARO.",
            reply_markup=markup
        )

        print("Penilaian pelanggan:", nilai)

    else:
        pesan = bot.reply_to(
            message,
            "Maaf, penilaian tidak valid.\n"
            "Silakan masukkan angka 1 sampai 5."
        )

        daftarkan_step(
            pesan,
            simpan_penilaian
        )


@bot.message_handler(commands=['selesai'])
def selesai_layanan(message):
    akhiri_interaksi(message)


# 5. HUBUNGI ADMIN (/admin)
@bot.message_handler(commands=['admin'])
def hubungi_admin(message):
    bersihkan_step(message.chat.id)

    markup = buat_markup_whatsapp(
        pesan_whatsapp_bantuan(),
        "Hubungi Admin via WhatsApp"
    )

    if markup:
        pesan_admin = (
            "📞 HUBUNGI ADMIN BIZZARO\n\n"
            "Apabila membutuhkan bantuan lebih lanjut atau memiliki "
            "pertanyaan khusus, silakan hubungi admin kami melalui "
            "WhatsApp."
        )
    else:
        pesan_admin = (
            "📞 HUBUNGI ADMIN BIZZARO\n\n"
            "Apabila membutuhkan bantuan lebih lanjut atau memiliki "
            "pertanyaan khusus, silakan hubungi admin kami melalui "
            "kontak yang tersedia."
        )

    bot.reply_to(
        message,
        pesan_admin,
        reply_markup=markup
    )


PETA_PERINTAH = {
    "/start": sapa_user,
    "/barang": mulai_cari_barang,
    "/faq": mulai_faq,
    "/komplain": tanya_komplain,
    "/penilaian": tanya_penilaian,
    "/admin": hubungi_admin,
    "/selesai": selesai_layanan,
}


def tangani_perintah(message):
    perintah = ambil_perintah(getattr(message, "text", None))

    if not perintah:
        return False

    fungsi = PETA_PERINTAH.get(perintah)

    if not fungsi:
        bot.reply_to(
            message,
            "Perintah tidak dikenali. Ketik /start untuk kembali "
            "ke menu utama."
        )
        return True

    fungsi(message)

    return True


# Menjalankan Bot
print("Bot sedang berjalan...")
bot.infinity_polling()
