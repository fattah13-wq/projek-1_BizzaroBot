
import os
import re
import json
import telebot

from datetime import datetime
from urllib.parse import quote
from dotenv import load_dotenv

# Menghubungkan modul chatbot
from codebase.menu import daftar_menu
from codebase.barang import daftar_handler_barang
from codebase.faq import daftar_handler_faq
from codebase.komplain import daftar_handler_komplain
from codebase.penilaian import daftar_handler_penilaian
from codebase.admin import daftar_handler_admin


# Menentukan lokasi folder project
lokasi_project = os.path.dirname(os.path.abspath(__file__))

# Mengambil konfigurasi dari file .env
load_dotenv(os.path.join(lokasi_project, ".env"))

# Mengambil token Telegram
API_TOKEN = os.getenv("API_TOKEN")

if not API_TOKEN:
    raise ValueError("API_TOKEN belum ditemukan di file .env")

# Membuat koneksi bot Telegram
bot = telebot.TeleBot(API_TOKEN)

try:
    informasi_bot = bot.get_me()
    print(f"Koneksi Telegram berhasil! Bot: @{informasi_bot.username}")
except Exception as e:
    print("Koneksi Telegram gagal:", e)


# MEMBACA DATA PRODUK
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


# KONFIGURASI TOKO
def ambil_konfigurasi_toko():
    lokasi_file = os.path.join(
        lokasi_project,
        "Data",
        "stock_barang.json"
    )

    with open(lokasi_file, "r", encoding="utf-8") as file:
        data = json.load(file)

    return {
        "shopee_store_url": data.get(
            "shopee_store_url",
            os.getenv("SHOPEE_STORE_URL")
        ),
        "tokopedia_store_url": data.get(
            "tokopedia_store_url",
            os.getenv("TOKOPEDIA_STORE_URL")
        ),
        "shopee_product_url": data.get(
            "shopee_product_url",
            os.getenv("SHOPEE_PRODUCT_URL")
        ),
        "tokopedia_product_url": data.get(
            "tokopedia_product_url",
            os.getenv("TOKOPEDIA_PRODUCT_URL")
        )
    }


KONFIGURASI_TOKO = ambil_konfigurasi_toko()


# KELOMPOK USIA PRODUK
KELOMPOK_USIA_KATEGORI = {
    "setelan dewasa": "Dewasa",
    "ponco": "Dewasa",
    "setelan anak": "Anak-anak",
    "ponco celana anak": "Anak-anak"
}



# MEMBACA DATA FAQ
def ambil_data_faq():
    lokasi_file = os.path.join(
        lokasi_project,
        "Data",
        "faq.json"
    )

    with open(lokasi_file, "r", encoding="utf-8") as file:
        return json.load(file)


daftar_faq = ambil_data_faq()


JUDUL_KATEGORI_FAQ = {
    "pemesanan": "PEMESANAN",
    "pembayaran": "PEMBAYARAN",
    "pengiriman": "PENGIRIMAN",
    "produk": "INFORMASI PRODUK",
    "layanan": "LAYANAN"
}

# KONFIGURASI WHATSAPP
def normalisasi_nomor_whatsapp(nomor):
    return re.sub(r"\D", "", nomor or "")


WHATSAPP_NUMBER = normalisasi_nomor_whatsapp(
    os.getenv("WHATSAPP_NUMBER")
)

if not WHATSAPP_NUMBER:
    print("Peringatan: Nomor WhatsApp admin belum diatur.")

# MEMBUAT LINK WHATSAPP
def buat_link_whatsapp(pesan):
    if not WHATSAPP_NUMBER:
        return None

    pesan_terkode = quote(pesan, safe="")

    return (
        f"https://wa.me/{WHATSAPP_NUMBER}"
        f"?text={pesan_terkode}"
    )


# MEMBUAT TOMBOL WHATSAPP

def buat_tombol_whatsapp(
    pesan,
    label="Hubungi Admin via WhatsApp"
):
    link = buat_link_whatsapp(pesan)

    if not link:
        return None

    return telebot.types.InlineKeyboardButton(
        label,
        url=link
    )


def buat_markup_whatsapp(
    pesan,
    label="Hubungi Admin via WhatsApp"
):
    tombol = buat_tombol_whatsapp(pesan, label)

    if not tombol:
        return None

    markup = telebot.types.InlineKeyboardMarkup()
    markup.add(tombol)

    return markup


def tambah_tombol_whatsapp(
    markup,
    pesan,
    label="Hubungi Admin via WhatsApp"
):
    tombol = buat_tombol_whatsapp(pesan, label)

    if tombol:
        markup.add(tombol)

    return markup


# TEMPLATE PESAN WHATSAPP


def pesan_whatsapp_pertanyaan(pertanyaan):
    return (
        "Halo Admin BIZZARO,\n\n"
        "Saya ingin bertanya mengenai layanan BIZZARO.\n\n"
        f"Pertanyaan: {pertanyaan}"
    )


def pesan_whatsapp_produk(
    nama_barang,
    nama_warna=None
):
    pesan = (
        "Halo Admin BIZZARO,\n\n"
        "Saya ingin bertanya mengenai produk:\n\n"
        f"Nama produk: {nama_barang}\n"
    )

    if nama_warna:
        pesan += f"Warna: {nama_warna}\n"

    pesan += "\nMohon informasi lebih lanjut. Terima kasih."

    return pesan


def pesan_whatsapp_bantuan():
    return (
        "Halo Admin BIZZARO,\n\n"
        "Saya membutuhkan bantuan mengenai layanan BIZZARO."
    )


def pesan_whatsapp_komplain(isi_komplain):
    return (
        "Halo Admin BIZZARO,\n\n"
        "Saya ingin menyampaikan keluhan:\n\n"
        f"{isi_komplain}"
    )

# KONFIGURASI GAMBAR PRODUK
LOKASI_GAMBAR_PRODUK = os.path.join(
    lokasi_project,
    "assets"
)

PREFIKS_GAMBAR_KATEGORI = {
    "setelan dewasa": "rainsuit",
    "setelan anak": "rainsuit",
    "ponco": "raincoat",
    "ponco celana anak": "raincoat"
}

# ALIAS NAMA WARNA
ALIAS_WARNA_GAMBAR = {
    "hitam": ["hitam", "black"],
    "black": ["black", "hitam"],
    "krem": ["krem", "cream"],
    "cream": ["cream", "krem"],
    "dusty-pink": ["dusty-pink", "dusty"],
    "dusty": ["dusty", "dusty-pink"],
    "blue-sky": ["blue-sky", "skyblue", "sky-blue"],
    "skyblue": ["skyblue", "blue-sky", "sky-blue"]
}



# NORMALISASI NAMA WARNA
def normalisasi_nama_warna(nama_warna):
    return re.sub(
        r"[^a-z0-9]+",
        "-",
        (nama_warna or "").strip().casefold()
    ).strip("-")

# MENCARI LOKASI GAMBAR PRODUK
def ambil_lokasi_gambar_barang(barang, warna):
    if warna is None:
        return None

    kategori = (
        barang.get("kategori") or ""
    ).strip().casefold()

    prefiks = PREFIKS_GAMBAR_KATEGORI.get(kategori)

    if not prefiks:
        return None

    nama_warna = normalisasi_nama_warna(
        warna.get("nama")
    )

    if not nama_warna:
        return None

    kandidat_warna = ALIAS_WARNA_GAMBAR.get(
        nama_warna,
        [nama_warna]
    )

    for kandidat in kandidat_warna:
        lokasi_gambar = os.path.join(
            LOKASI_GAMBAR_PRODUK,
            f"{prefiks}-{kandidat}.png"
        )

        if os.path.isfile(lokasi_gambar):
            return lokasi_gambar

    return None

# STEP HANDLER
def bersihkan_step(chat_id):
    bot.clear_step_handler_by_chat_id(chat_id)


def daftarkan_step(pesan, fungsi, *args):
    bersihkan_step(pesan.chat.id)

    bot.register_next_step_handler(
        pesan,
        fungsi,
        *args
    )

# MENGAMBIL PERINTAH TELEGRAM
def ambil_perintah(teks):
    if not isinstance(teks, str):
        return None

    if not teks.startswith("/"):
        return None

    perintah = teks.split()[0].split("@")[0].lower()

    return perintah


# MENGAKHIRI INTERAKSI
def akhiri_interaksi(message):
    bersihkan_step(message.chat.id)

    bot.send_message(
        message.chat.id,
        "✅ PENCARIAN SELESAI\n\n"
        "Terima kasih telah menggunakan layanan BIZZARO.\n\n"
        "Ketik /start untuk kembali ke menu utama."
    )


# PETA PERINTAH
PETA_PERINTAH = {}


# MENANGANI PERINTAH SAAT STEP AKTIF
def tangani_perintah(message):
    perintah = ambil_perintah(
        getattr(message, "text", None)
    )

    if not perintah:
        return False

    fungsi = PETA_PERINTAH.get(perintah)

    if not fungsi:
        bot.reply_to(
            message,
            "Perintah tidak dikenali.\n"
            "Ketik /start untuk melihat menu utama."
        )

        return True

    fungsi(message)

    return True


# PERINTAH SELESAI
def selesai_layanan(message):
    akhiri_interaksi(message)


# MENGHUBUNGKAN SEMUA MODUL
# Menyiapkan fungsi dan data untuk setiap modul
layanan = {
    "bersihkan_step": bersihkan_step,
    "daftarkan_step": daftarkan_step,
    "tangani_perintah": tangani_perintah,
    "akhiri_interaksi": akhiri_interaksi,

    "lokasi_project": lokasi_project,

    "daftar_barang": daftar_barang,
    "KELOMPOK_USIA_KATEGORI": KELOMPOK_USIA_KATEGORI,
    "KONFIGURASI_TOKO": KONFIGURASI_TOKO,

    "daftar_faq": daftar_faq,
    "JUDUL_KATEGORI_FAQ": JUDUL_KATEGORI_FAQ,

    "tambah_tombol_whatsapp": tambah_tombol_whatsapp,
    "buat_markup_whatsapp": buat_markup_whatsapp,

    "pesan_whatsapp_pertanyaan": pesan_whatsapp_pertanyaan,
    "pesan_whatsapp_produk": pesan_whatsapp_produk,
    "pesan_whatsapp_bantuan": pesan_whatsapp_bantuan,
    "pesan_whatsapp_komplain": pesan_whatsapp_komplain,

    "ambil_lokasi_gambar_barang": ambil_lokasi_gambar_barang
}


# 1. MODUL PENILAIAN
handler_penilaian = daftar_handler_penilaian(
    bot,
    layanan
)

layanan.update(handler_penilaian)


# 2. MODUL BARANG
handler_barang = daftar_handler_barang(
    bot,
    layanan
)

layanan.update(handler_barang)


# 3. MODUL FAQ
handler_faq = daftar_handler_faq(
    bot,
    layanan
)

layanan.update(handler_faq)


# 4. MODUL KOMPLAIN
handler_komplain = daftar_handler_komplain(
    bot,
    layanan
)

layanan.update(handler_komplain)


# 5. MODUL ADMIN
handler_admin = daftar_handler_admin(
    bot,
    layanan
)

layanan.update(handler_admin)


# 6. MODUL MENU UTAMA
handler_menu = daftar_menu(bot)

# MENGISI PETA PERINTAH
PETA_PERINTAH.update({
    "/start": handler_menu["sapa_user"],
    "/barang": handler_barang["mulai_cari_barang"],
    "/faq": handler_faq["mulai_faq"],
    "/komplain": handler_komplain["tanya_komplain"],
    "/penilaian": handler_penilaian["tanya_penilaian"],
    "/admin": handler_admin["hubungi_admin"],
    "/selesai": selesai_layanan
})


# MENJALANKAN BOT
print("Bot BIZZARO sedang berjalan...")

bot.infinity_polling()
