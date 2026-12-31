
def daftar_menu(bot):
    @bot.message_handler(commands=['start'])
    def sapa_user(message):
        bot.clear_step_handler_by_chat_id(message.chat.id)

        bot.reply_to(
            message,
            "👋 Halo! Selamat datang di Layanan BIZZARO.\n\n"
            "Ada yang bisa kami bantu?\n\n"
            "1. /barang - Informasi barang\n"
            "2. /faq - FAQ / Informasi layanan\n"
            "3. /komplain - Sampaikan keluhan\n"
            "4. /penilaian - Berikan penilaian layanan\n"
            "5. /admin - Hubungi admin\n"
            "6. /selesai - Akhiri layanan\n\n"
            "Silakan pilih layanan yang kamu butuhkan."
        )

        
    return {
        "sapa_user": sapa_user
    }