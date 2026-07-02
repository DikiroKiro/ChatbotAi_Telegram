"""
Telegram AI Knowledge Bot
==========================
Bot publik yang menjawab pertanyaan berdasarkan informasi yang KAMU (admin)
masukkan sendiri. AI hanya meramu jawaban dari kumpulan teks/dokumen yang
sudah ditambahkan -- bukan dari pengetahuan umum AI.

Alur:
- Admin menambah info lewat command /tambah (langsung di Telegram).
- User biasa kirim pertanyaan apa saja -> bot cari info paling relevan dari
  knowledge base -> AI meramu jawaban HANYA dari info itu.
- Kalau tidak ada info relevan, bot jujur bilang belum punya info tersebut.

Setup:
1. pip install -r requirements.txt
2. Copy .env.example -> .env, isi TELEGRAM_BOT_TOKEN, AI_API_KEY, ADMIN_IDS
3. python bot.py
"""

import os
import re
import json
import logging
from datetime import datetime

from dotenv import load_dotenv
from openai import OpenAI
from telegram import Update
from telegram.constants import ChatAction
from telegram.ext import (
    Application,
    CommandHandler,
    MessageHandler,
    ContextTypes,
    filters,
)

load_dotenv()

TELEGRAM_BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN")
AI_API_KEY = os.getenv("AI_API_KEY")
AI_BASE_URL = os.getenv("AI_BASE_URL", "https://api.openai.com/v1")
AI_MODEL = os.getenv("AI_MODEL", "gpt-4o-mini")
ADMIN_IDS = {int(x) for x in os.getenv("ADMIN_IDS", "").split(",") if x.strip()}
BOT_TOPIC = os.getenv("BOT_TOPIC", "topik ini")
TOP_K = 5  # jumlah entri knowledge base paling relevan yang diambil

DATA_PATH = os.path.join(os.path.dirname(__file__), "knowledge.json")

logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    level=logging.INFO,
)
logger = logging.getLogger(__name__)

ai_client = OpenAI(api_key=AI_API_KEY, base_url=AI_BASE_URL)


# ---------- Database (JSON file) ----------

def load_data() -> list[dict]:
    if not os.path.exists(DATA_PATH):
        return []
    with open(DATA_PATH, "r", encoding="utf-8") as f:
        return json.load(f)


def save_data(entries: list[dict]):
    with open(DATA_PATH, "w", encoding="utf-8") as f:
        json.dump(entries, f, ensure_ascii=False, indent=2)


def init_db():
    if not os.path.exists(DATA_PATH):
        save_data([])


def add_entry(content: str) -> int:
    entries = load_data()
    new_id = (max(e["id"] for e in entries) + 1) if entries else 1
    entries.append({
        "id": new_id,
        "content": content,
        "added_at": datetime.now().isoformat(timespec="seconds"),
    })
    save_data(entries)
    return new_id


def list_entries():
    entries = load_data()
    return [(e["id"], e["content"]) for e in entries]


def delete_entry(entry_id: int) -> bool:
    entries = load_data()
    new_entries = [e for e in entries if e["id"] != entry_id]
    if len(new_entries) == len(entries):
        return False
    save_data(new_entries)
    return True


# ---------- Retrieval sederhana berbasis kata kunci ----------

def retrieve_relevant(query: str, top_k: int = TOP_K) -> list[str]:
    rows = list_entries()
    if not rows:
        return []

    query_words = set(re.findall(r"\w+", query.lower()))
    if not query_words:
        return []

    scored = []
    for entry_id, content in rows:
        content_words = set(re.findall(r"\w+", content.lower()))
        score = len(query_words & content_words)
        if score > 0:
            scored.append((score, content))

    scored.sort(key=lambda x: x[0], reverse=True)
    return [content for _, content in scored[:top_k]]


# ---------- Helper ----------

def is_admin(user_id: int) -> bool:
    return user_id in ADMIN_IDS


# ---------- Handlers ----------

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        f"Halo! Saya bot informasi seputar {BOT_TOPIC}.\n"
        "Tanya apa saja, saya akan jawab berdasarkan info yang tersedia."
    )


async def tambah(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    if not is_admin(user_id):
        await update.message.reply_text("Maaf, command ini khusus admin.")
        return

    text = " ".join(context.args)
    # Kalau admin reply ke pesan lain tanpa argumen, ambil teks pesan yang dibalas
    if not text and update.message.reply_to_message:
        text = update.message.reply_to_message.text or ""

    if not text.strip():
        await update.message.reply_text(
            "Gunakan: /tambah <isi informasi>\n"
            "Atau reply pesan panjang dengan /tambah (tanpa teks tambahan)."
        )
        return

    new_id = add_entry(text.strip())
    await update.message.reply_text(f"Info tersimpan (ID #{new_id}).")


async def daftar(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not is_admin(update.effective_user.id):
        await update.message.reply_text("Maaf, command ini khusus admin.")
        return

    rows = list_entries()
    if not rows:
        await update.message.reply_text("Knowledge base masih kosong.")
        return

    lines = []
    for entry_id, content in rows:
        preview = content[:80] + ("..." if len(content) > 80 else "")
        lines.append(f"#{entry_id}: {preview}")

    await update.message.reply_text("\n".join(lines))


async def hapus(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not is_admin(update.effective_user.id):
        await update.message.reply_text("Maaf, command ini khusus admin.")
        return

    if not context.args or not context.args[0].isdigit():
        await update.message.reply_text("Gunakan: /hapus <id>")
        return

    entry_id = int(context.args[0])
    if delete_entry(entry_id):
        await update.message.reply_text(f"Info #{entry_id} dihapus.")
    else:
        await update.message.reply_text(f"Info #{entry_id} tidak ditemukan.")


async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    chat_id = update.effective_chat.id
    user_text = update.message.text

    await context.bot.send_chat_action(chat_id=chat_id, action=ChatAction.TYPING)

    relevant = retrieve_relevant(user_text)

    if relevant:
        context_block = "\n\n---\n\n".join(relevant)
        system_prompt = (
            f"Kamu adalah asisten informasi seputar {BOT_TOPIC}. "
            "Jawab pertanyaan user HANYA berdasarkan INFORMASI berikut. "
            "Jangan menambahkan informasi di luar itu. Jawab dengan natural, "
            "ringkas, dan dalam Bahasa Indonesia.\n\n"
            f"INFORMASI:\n{context_block}"
        )
    else:
        system_prompt = (
            f"Kamu adalah asisten informasi seputar {BOT_TOPIC}. "
            "Tidak ada informasi relevan yang tersedia untuk pertanyaan ini. "
            "Sampaikan dengan jujur dan sopan bahwa kamu belum punya info "
            "tersebut, jangan mengada-ada jawaban."
        )

    try:
        response = ai_client.chat.completions.create(
            model=AI_MODEL,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_text},
            ],
        )
        reply = response.choices[0].message.content
    except Exception as e:
        logger.error(f"AI API error: {e}")
        reply = "Maaf, terjadi kesalahan saat memproses pertanyaanmu. Coba lagi nanti."

    await update.message.reply_text(reply)


def main():
    if not TELEGRAM_BOT_TOKEN:
        raise RuntimeError("TELEGRAM_BOT_TOKEN belum diisi di .env")
    if not AI_API_KEY:
        raise RuntimeError("AI_API_KEY belum diisi di .env")
    if not ADMIN_IDS:
        logger.warning("ADMIN_IDS belum diisi -- tidak ada yang bisa kelola info!")

    init_db()

    app = Application.builder().token(TELEGRAM_BOT_TOKEN).build()

    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("tambah", tambah))
    app.add_handler(CommandHandler("daftar", daftar))
    app.add_handler(CommandHandler("hapus", hapus))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_message))

    logger.info("Bot berjalan...")
    app.run_polling()


if __name__ == "__main__":
    main()