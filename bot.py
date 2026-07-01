"""
Poultry Vet Bot — Telegram-бот по болезням сельскохозяйственной птицы.

Никаких кнопок и меню: пользователь просто пишет текстом свободную
формулировку симптомов, бот отвечает на основе базы знаний через Gemini.

Запуск локально:
    python bot.py

Требуются переменные окружения (см. .env.example):
    TELEGRAM_BOT_TOKEN
    GEMINI_API_KEY
"""

import logging
import os

from dotenv import load_dotenv
from telegram import Update
from telegram.ext import Application, CommandHandler, MessageHandler, ContextTypes, filters

from gemini_client import init_gemini, ask_gemini, reset_history

load_dotenv()

logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    level=logging.INFO,
)
logger = logging.getLogger(__name__)

TELEGRAM_BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN")
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")

WELCOME_MESSAGE = (
    "Привет! Я бот-помощник по здоровью птицы 🐔🦃🦆🦢\n\n"
    "Просто опишите словами, что происходит с птицей — симптомы, вид птицы, "
    "возраст, сколько особей затронуто. Например:\n"
    "«у курицы понос красный и вялая» или «индюшата, желтый пенистый помёт, отказываются от еды».\n\n"
    "Я задам уточняющие вопросы, если что-то важное не указано, и дам подробные рекомендации.\n\n"
    "⚠️ Я не заменяю очного ветеринара — при тяжёлых, массовых или неясных случаях "
    "обязательно обращайтесь к специалисту.\n\n"
    "Команда /reset — начать разговор заново, если хотите обсудить новый случай."
)


async def start_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    await update.message.reply_text(WELCOME_MESSAGE)


async def reset_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    reset_history(update.effective_chat.id)
    await update.message.reply_text("Хорошо, начинаем разговор заново. Расскажите, что случилось с птицей?")


async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    chat_id = update.effective_chat.id
    user_text = update.message.text

    await context.bot.send_chat_action(chat_id=chat_id, action="typing")

    try:
        reply = ask_gemini(chat_id, user_text)
    except Exception:
        logger.exception("Ошибка при обращении к Gemini")
        reply = (
            "Извините, у меня сейчас техническая проблема с обработкой запроса. "
            "Попробуйте ещё раз через минуту, а если срочно — не откладывайте обращение к ветеринару."
        )

    await update.message.reply_text(reply)


def main() -> None:
    if not TELEGRAM_BOT_TOKEN:
        raise RuntimeError("Не задан TELEGRAM_BOT_TOKEN в переменных окружения")
    if not GEMINI_API_KEY:
        raise RuntimeError("Не задан GEMINI_API_KEY в переменных окружения")

    init_gemini(GEMINI_API_KEY)

    application = Application.builder().token(TELEGRAM_BOT_TOKEN).build()

    application.add_handler(CommandHandler("start", start_command))
    application.add_handler(CommandHandler("reset", reset_command))
    application.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_message))

    logger.info("Бот запущен, начинаю polling...")
    application.run_polling(allowed_updates=Update.ALL_TYPES)


if __name__ == "__main__":
    main()
