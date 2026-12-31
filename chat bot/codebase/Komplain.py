import os
import json
from datetime import datetime


def daftar_handler_komplain(bot, layanan):

    # Mengambil fungsi dan data pendukung dari main.py
    bersihkan_step = layanan["bersihkan_step"]
    daftarkan_step = layanan["daftarkan_step"]
    tangani_perintah = layanan["tangani_perintah"]

    lokasi_project = layanan["lokasi_project"]

    buat_markup_whatsapp = layanan["buat_markup_whatsapp"]
    pesan_whatsapp_komplain = layanan["pesan_whatsapp_komplain"]

    simpan_penilaian = layanan["simpan_penilaian"]

    # Layanan komplain (/komplain)
    @bot.message_handler(commands=['komplain'])
    def tanya_komplain(message):
        bersihkan_step(message.chat.id)

        pertanyaan = bot.reply_to(
            message,
            "Silakan tuliskan keluhan atau masalah yang ingin "
            "disampaikan kepada BIZZARO."
        )

        daftarkan_step(pertanyaan, simpan_komplain)

    # Penyimpanan komplain pelanggan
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

        return {
        "tanya_komplain": tanya_komplain
    }