import os
import re
import telebot

# Menghubungkan modul database
from src.database import (
    init_db,
    import_legacy_json,
    get_inventory_legacy,
    get_faq_legacy,
    append_record_compat
)
from src.config import ambil_konfigurasi_toko
from src.product_images import product_photo_path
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
# Menyiapkan database SQLite (dapat diarahkan ke file lain lewat env untuk pengujian)
DB_PATH = os.getenv("BIZZARO_DB_PATH") or os.path.join(
    lokasi_project,
    "Data",
    "umkm.db"
)

init_db(
    db_path=DB_PATH,
    base_dir=lokasi_project
)

# Impor data referensi secara idempoten. File kosong/tidak ada dilewati dan
# database yang sudah berisi tidak ditimpa oleh data kosong.
try:
    import_legacy_json(
        base_dir=lokasi_project,
        db_path=DB_PATH
    )
except (ValueError, OSError) as e:
    print("Peringatan migrasi data:", e)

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


# MEMBACA DATA PRODUK DARI SQLITE
def ambil_data_barang():
    return get_inventory_legacy(db_path=DB_PATH)


daftar_barang = ambil_data_barang()


# KONFIGURASI TOKO (terpusat di src/config.py, dapat ditimpa lewat .env)
KONFIGURASI_TOKO = ambil_konfigurasi_toko()


# KELOMPOK USIA PRODUK (fallback bila database belum menyimpan kelompok usia)
KELOMPOK_USIA_KATEGORI = {
    "setelan dewasa": "Dewasa",
    "ponco": "Dewasa",
    "setelan anak": "Anak-anak",
    "ponco celana anak": "Anak-anak"
}


# MEMBACA DATA FAQ DARI SQLITE
def ambil_data_faq():
    return get_faq_legacy(db_path=DB_PATH)


daftar_faq = ambil_data_faq()


def validasi_data_awal():
    """Pastikan bot tidak mulai dengan katalog atau FAQ kosong."""
    masalah = []
    if not daftar_barang:
        masalah.append("katalog produk kosong")
    if not daftar_faq:
        masalah.append("FAQ kosong")
    if masalah:
        pesan = (
            "DATA BELUM SIAP: " + ", ".join(masalah) + ". "
            "Periksa Data/stock_barang.json dan Data/faq.json, lalu jalankan: "
            "python3 scripts/migrate_json_to_sqlite.py"
        )
        print(pesan)
        raise RuntimeError(pesan)


validasi_data_awal()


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


# MENCARI LOKASI GAMBAR PRODUK (resolusi ada di src/product_images.py)
def ambil_lokasi_gambar_barang(barang, warna):
    if not isinstance(barang, dict) or not isinstance(warna, dict):
        return None

    lokasi = product_photo_path(
        barang.get("kategori"),
        warna.get("nama")
    )

    return str(lokasi) if lokasi else None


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


# MENYIMPAN DATA KE DATABASE AKTIF (DB_PATH)
def simpan_record(nama_file, record):
    return append_record_compat(
        nama_file,
        record,
        db_path=DB_PATH
    )


# MENGHUBUNGKAN SEMUA MODUL
# Menyiapkan fungsi dan data untuk setiap modul
layanan = {
    "bersihkan_step": bersihkan_step,
    "daftarkan_step": daftarkan_step,
    "tangani_perintah": tangani_perintah,
    "akhiri_interaksi": akhiri_interaksi,

    "lokasi_project": lokasi_project,
    "append_record_compat": simpan_record,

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
