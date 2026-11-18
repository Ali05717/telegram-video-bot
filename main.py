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
CREATE TABLE IF NOT EXISTS videos (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    file_id TEXT NOT NULL
)
""")

db.commit()


async def delete_later(message):
    await asyncio.sleep(DELETE_AFTER)

    try:
        await message.delete()
        print("Video deleted successfully")
    except Exception as e:
        print("Delete error:", e)


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):

    if not context.args:
        await update.message.reply_text(
            "سلام! 🎬\n"
            "برای دریافت فیلم، لینک اختصاصی آن را باز کنید."
        )
        return

    code = context.args[0]

    if not code.startswith("v"):
        return

    try:
        video_id = int(code[1:])
    except ValueError:
        return

    result = db.execute(
        "SELECT file_id FROM videos WHERE id=?",
        (video_id,)
    ).fetchone()

    if result:
        try:
            sent_message = await update.message.reply_video(
                result[0]
            )

            await update.message.reply_text(
                "⚠️ هشدار: فیلم تا ۳۰ ثانیه دیگر حذف می‌شود."
            )

            context.application.create_task(
                delete_later(sent_message)
            )

        except Exception as e:
            print("Send error:", e)

    else:
        await update.message.reply_text(
            "❌ فیلم پیدا نشد."
        )


async def receive_video(update: Update, context: ContextTypes.DEFAULT_TYPE):

    if update.effective_user.id != ADMIN_ID:
        return

    video = update.message.video

    cursor = db.execute(
        "INSERT INTO videos (file_id) VALUES (?)",
        (video.file_id,)
    )

    db.commit()

    video_id = cursor.lastrowid

    username = (
        await context.bot.get_me()
    ).username

    link = f"https://t.me/{username}?start=v{video_id}"

    await update.message.reply_text(
        "🙄🩸 فیلم با موفقیت ذخیره شد!\n\n"
        f"✌️😑 شماره فیلم: {video_id}\n\n"
        "🔗 لینک اختصاصی فیلم:\n"
        f"{link}"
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
        MessageHandler(filters.VIDEO, receive_video)
    )

    print("Bot is running...")

    app.run_polling()


if __name__ == "__main__":
    main()
