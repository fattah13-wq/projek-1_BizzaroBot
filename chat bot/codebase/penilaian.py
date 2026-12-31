
from datetime import datetime
import telebot


def daftar_handler_penilaian(bot, layanan):

    # Mengambil fungsi dan data pendukung dari main.py
    bersihkan_step = layanan["bersihkan_step"]
    daftarkan_step = layanan["daftarkan_step"]
    tangani_perintah = layanan["tangani_perintah"]

    append_record_compat = layanan["append_record_compat"]

    # Menyimpan data penilaian ke database
    def simpan_data_penilaian(nilai, message):

        data_baru = {
            "tanggal": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "nilai": int(nilai),
            "chat_id": message.chat.id,
            "user_id": message.from_user.id,
            "username": message.from_user.username
        }

        append_record_compat("penilaian.json", data_baru)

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

        try:
            nilai = int(message.text.strip())

            if 1 <= nilai <= 5:
                simpan_data_penilaian(nilai, message)

                markup = telebot.types.InlineKeyboardMarkup()
                markup.add(
                    telebot.types.InlineKeyboardButton(
                        "Lihat Produk",
                        callback_data="buka_barang"
                    )
                )

                bot.reply_to(
                    message,
                    "Terima kasih atas penilaian yang diberikan!\n"
                    "Penilaian kamu sangat berarti bagi BIZZARO.",
                    reply_markup=markup
                )

                print("Penilaian pelanggan:", nilai)

            else:
                raise ValueError

        except (ValueError, AttributeError):
            bot.reply_to(
                message,
                "Maaf, penilaian tidak valid.\n"
                "Silakan masukkan angka 1 sampai 5."
            )

            daftarkan_step(message, simpan_penilaian)

    return {
        "tanya_penilaian": tanya_penilaian,
        "simpan_penilaian": simpan_penilaian,
        "simpan_data_penilaian": simpan_data_penilaian
    }
