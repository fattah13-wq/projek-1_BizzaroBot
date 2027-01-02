
def daftar_handler_admin(bot, layanan):

    # Mengambil fungsi pendukung dari main.py
    bersihkan_step = layanan["bersihkan_step"]
    buat_markup_whatsapp = layanan["buat_markup_whatsapp"]
    pesan_whatsapp_bantuan = layanan["pesan_whatsapp_bantuan"]

    # Hubungi admin (/admin)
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
                "Jika anda  membutuhkan bantuan lebih lanjut atau memiliki "
                "pertanyaan khusus, silakan hubungi admin kami melalui "
                "WhatsApp."
            )
        else:
            pesan_admin = (
                "📞 HUBUNGI ADMIN BIZZARO\n\n"
                "Jika anda membutuhkan bantuan lebih lanjut atau memiliki "
                "pertanyaan khusus, silakan hubungi admin kami melalui "
                "kontak yang tersedia."
            )

        bot.reply_to(
            message,
            pesan_admin,
            reply_markup=markup
        )

    return {
        "hubungi_admin": hubungi_admin
    }
