# Telegram AI Knowledge Bot

Bot Telegram yang menjawab pertanyaan user berdasarkan knowledge base yang dimasukkan oleh admin. AI hanya meramu jawaban dari informasi yang sudah disediakan — bukan dari pengetahuan umum internet.

---

## 🚀 Fitur

- 🤖 **AI-powered** — Meramu jawaban natural dari knowledge base
- 📝 **Knowledge Base Management** — Admin dapat menambah/menghapus info via Telegram
- 🔍 **Smart Retrieval** — Mencari info paling relevan berdasarkan kata kunci
- 🛡️ **Admin-only Commands** — Hanya admin yang bisa mengelola info

---

## 📋 Commands

| Command | Akses | Deskripsi |
|---------|-------|-----------|
| `/start` | Semua | Menampilkan pesan sambutan |
| `/tambah <text>` | Admin | Menambah info ke knowledge base |
| `/daftar` | Admin | Menampilkan semua info (dengan ID) |
| `/hapus <id>` | Admin | Menghapus info berdasarkan ID |
| *(text biasa)* | Semua | Bot menjawab pertanyaan berdasarkan knowledge base |

---

## ⚙️ Setup

1. Clone repo & install dependencies:
```bash
pip install -r requirements.txt
```

2. Buat file `.env` dari contoh:
```bash
cp .env.example .env
```

3. Edit `.env` dengan credentials Anda:
```bash
TELEGRAM_BOT_TOKEN=your_bot_token_here
AI_API_KEY=your_ai_api_key_here
AI_BASE_URL=https://api.openai.com/v1
AI_MODEL=gpt-4o-mini
ADMIN_IDS=123456789,987654321
BOT_TOPIC="topik chatbot ini"
```

4. Jalankan:
```bash
python bot.py
```

---

## 📁 Struktur File

```
raka/
├── bot.py                          # Main script
├── knowledge.json                  # Knowledge base (auto-generated)
├── knowledge.json.example        # Contoh knowledge base
├── .env                            # Credentials (jangan di-commit!)
├── .env.example                    # Template .env
└── requirements.txt                # Dependencies
```

---

## 🔒 Keamanan

- **JANGAN** commit file `.env` ke GitHub!
- File ini sudah di `.gitignore`
- Knowledge base tersimpan di `knowledge.json` (boleh di-commit karena hanya berisi info umum)

---

## 📝 Contoh Knowledge Base

 knowledge.json.example sudah berisi 5 contoh informasi umum:
- ☕ Tentang kopi arabika
- 🌍 Fakta tentang bentuk bumi
- 🍡 Takoyaki, makanan jepang
- 🌱 Proses photosintesis
- ⚽ Cristiano Ronaldo

Admin bisa menambah info baru lewat Telegram command `/tambah`.

---

## 🛠️ Tech Stack

- [Python](https://python.org)
- [python-telegram-bot](https://github.com/python-telegram-bot/python-telegram-bot)
- [OpenAI API](https://openai.com/api) (atau compatible API)
- JSON file untuk knowledge base

---

Made with ❤️ by Raka
