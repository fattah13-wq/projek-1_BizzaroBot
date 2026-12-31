
import os
import json
import telebot
from datetime import datetime


def daftar_handler_penilaian(bot, layanan):

    # Mengambil fungsi dan data pendukung dari main.py
    bersihkan_step = layanan["bersihkan_step"]
    daftarkan_step = layanan["daftarkan_step"]
    tangani_perintah = layanan["tangani_perintah"]
    lokasi_project = layanan["lokasi_project"]

    # Lokasi file penyimpanan penilaian
    lokasi_penilaian = os.path.join(
        lokasi_project,
        "Data",
        "penilaian.json"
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

    # Layanan penilaian (/penilaian)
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

    # Mengembalikan fungsi agar bisa digunakan modul lain
    return {
        "tanya_penilaian": tanya_penilaian,
        "simpan_penilaian": simpan_penilaian
    }
