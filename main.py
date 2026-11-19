import os
import sqlite3
import asyncio

from telegram import Update
from telegram.ext import (
    Application,
    CommandHandler,
    MessageHandler,
    ContextTypes,
    filters
)

TOKEN = os.getenv("BOT_TOKEN")
ADMIN_ID = int(os.getenv("ADMIN_ID", "0"))

DELETE_AFTER = 30

db = sqlite3.connect(
    "videos.db",
    check_same_thread=False
)

db.execute("""
CREATE TABLE IF NOT EXISTS files (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    file_id TEXT NOT NULL,
    file_type TEXT NOT NULL,
    caption_text TEXT DEFAULT ''
)
""")

db.commit()

# آخرین فایل ارسال‌شده توسط ادمین
last_file_id = None


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):

    if not context.args:
        await update.message.reply_text(
            "سلام! 🎬\n"
            "برای دریافت فایل، لینک اختصاصی آن را باز کنید."
        )
        return

    code = context.args[0]

    if not code.startswith("f"):
        return

    try:
        file_id = int(code[1:])
    except ValueError:
        return

    result = db.execute(
        "SELECT file_id, file_type, caption_text FROM files WHERE id=?",
        (file_id,)
    ).fetchone()

    if not result:
        await update.message.reply_text("❌ فایل پیدا نشد.")
        return

    telegram_file_id, file_type, caption_text = result

    try:
        if file_type == "video":
            sent = await update.message.reply_video(
                telegram_file_id
            )
        else:
            sent = await update.message.reply_photo(
                telegram_file_id
            )

        await asyncio.sleep(0.5)

        if caption_text:
            await update.message.reply_text(caption_text)
        else:
            await update.message.reply_text(
                "⚠️ متن همراه این فایل تنظیم نشده است."
            )

        context.application.create_task(
            delete_later(sent)
        )

    except Exception as e:
        print("Send error:", e)


async def delete_later(message):

    await asyncio.sleep(DELETE_AFTER)

    try:
        await message.delete()
        print("File message deleted.")
    except Exception as e:
        print("Delete error:", e)


async def receive_file(update: Update, context: ContextTypes.DEFAULT_TYPE):

    global last_file_id

    if update.effective_user.id != ADMIN_ID:
        return

    message = update.message

    if message.video:
        telegram_file_id = message.video.file_id
        file_type = "video"

    elif message.photo:
        telegram_file_id = message.photo[-1].file_id
        file_type = "photo"

    else:
        return

    cursor = db.execute(
        "INSERT INTO files (file_id, file_type) VALUES (?, ?)",
        (telegram_file_id, file_type)
    )

    db.commit()

    last_file_id = cursor.lastrowid

    username = (await context.bot.get_me()).username

    link = f"https://t.me/{username}?start=f{last_file_id}"

    await message.reply_text(
        "✅ فایل با موفقیت ذخیره شد!\n\n"
        f"شماره فایل: {last_file_id}\n\n"
        "حالا متن دلخواهت را در پیام بعدی بفرست.\n\n"
        f"🔗 لینک اختصاصی:\n{link}"
    )


async def receive_text(update: Update, context: ContextTypes.DEFAULT_TYPE):

    global last_file_id

    if update.effective_user.id != ADMIN_ID:
        return

    if not last_file_id:
        await update.message.reply_text(
            "❌ هنوز فایلی برای تنظیم متن وجود ندارد."
        )
        return

    text = update.message.text

    db.execute(
        "UPDATE files SET caption_text=? WHERE id=?",
        (text, last_file_id)
    )

    db.commit()

    await update.message.reply_text(
        "✅ متن با موفقیت به آخرین فایل متصل شد."
    )


async def get_id(update: Update, context: ContextTypes.DEFAULT_TYPE):

    await update.message.reply_text(
        f"Your ID: {update.effective_user.id}"
    )


def main():

    if not TOKEN:
        raise ValueError("BOT_TOKEN تنظیم نشده است.")

    app = Application.builder().token(TOKEN).build()

    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("id", get_id))

    app.add_handler(
        MessageHandler(
            filters.VIDEO | filters.PHOTO,
            receive_file
        )
    )

    app.add_handler(
        MessageHandler(
            filters.TEXT & ~filters.COMMAND,
            receive_text
        )
    )

    print("Bot is running...")

    app.run_polling()


if __name__ == "__main__":
    main(305)
