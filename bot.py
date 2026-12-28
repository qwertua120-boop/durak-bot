from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup, WebAppInfo
from telegram.ext import Application, CommandHandler, ContextTypes

TOKEN = "8787260299:AAFe4qRcY1yvab6RcnDMObbSQZ8ygh4pDOs"
GAME_URL = "https://telegram-durak-game.onrender.com"

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    keyboard = [[InlineKeyboardButton("🃏 Durak o'ynash", web_app=WebAppInfo(url=GAME_URL))]]
    await update.message.reply_text("O'yinni boshlash uchun tugmani bosing:", reply_markup=InlineKeyboardMarkup(keyboard))

app = Application.builder().token(TOKEN).build()
app.add_handler(CommandHandler("start", start))
app.add_handler(CommandHandler("durak", start))
app.run_polling()
