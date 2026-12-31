"""Persiapan bersama untuk pengujian handler Bot-2 tanpa token Telegram asli."""
from __future__ import annotations

import atexit
import os
import shutil
import sys
import tempfile
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

PROJECT_DIR = Path(__file__).resolve().parents[1]
if str(PROJECT_DIR) not in sys.path:
    sys.path.insert(0, str(PROJECT_DIR))

# Gunakan database sementara agar Data/umkm.db proyek tidak tersentuh pengujian.
_TEMP_DIR = Path(tempfile.mkdtemp(prefix="bizzaro-test-"))
_TEST_DB = _TEMP_DIR / "umkm.db"
atexit.register(shutil.rmtree, _TEMP_DIR, ignore_errors=True)

os.environ["BIZZARO_DB_PATH"] = str(_TEST_DB)
os.environ["API_TOKEN"] = "123456:test-token"
os.environ["WHATSAPP_NUMBER"] = "+62 812-3456-7890"

with patch(
    "telebot.TeleBot.get_me",
    return_value=SimpleNamespace(first_name="Test", username="test_bot"),
), patch("telebot.TeleBot.infinity_polling"):
    import main  # noqa: E402

TEST_DB = _TEST_DB


def buat_pesan(teks, chat_id=12345, user_id=67890, username="tamu"):
    pesan = MagicMock()
    pesan.text = teks
    pesan.chat.id = chat_id
    pesan.from_user.id = user_id
    pesan.from_user.username = username
    return pesan


def buat_call(data, chat_id=12345):
    call = MagicMock()
    call.data = data
    call.id = "callback-1"
    call.message.chat.id = chat_id
    return call


def ambil_tombol(markup):
    if markup is None:
        return []
    return [tombol for baris in markup.keyboard for tombol in baris]


def tombol_dengan_label(markup, label):
    for tombol in ambil_tombol(markup):
        if tombol.text == label:
            return tombol
    raise AssertionError(f"Tombol {label} tidak ditemukan")
