"""
Обёртка над Gemini 1.5 Flash (бесплатный уровень Google AI Studio).

Хранит историю переписки в памяти процесса, отдельно по каждому chat_id
Telegram. Это самый простой вариант "памяти" — без базы данных, полностью
бесплатно, но история теряется при перезапуске бота (для этого проекта
на первых стадиях этого достаточно).
"""

import logging
import google.generativeai as genai

from knowledge_base import build_system_prompt

logger = logging.getLogger(__name__)

MODEL_NAME = "gemini-1.5-flash"
MAX_HISTORY_MESSAGES = 20  # сколько последних сообщений держим в памяти на чат

# chat_id -> список сообщений в формате Gemini [{role, parts}, ...]
_chat_histories: dict[int, list] = {}

_model = None


def init_gemini(api_key: str) -> None:
    global _model
    genai.configure(api_key=api_key)
    _model = genai.GenerativeModel(
        model_name=MODEL_NAME,
        system_instruction=build_system_prompt(),
        generation_config={
            "temperature": 0.6,
            "top_p": 0.9,
            "max_output_tokens": 1024,
        },
    )
    logger.info("Gemini модель инициализирована: %s", MODEL_NAME)


def reset_history(chat_id: int) -> None:
    _chat_histories.pop(chat_id, None)


def ask_gemini(chat_id: int, user_message: str) -> str:
    if _model is None:
        raise RuntimeError("Gemini не инициализирован. Вызови init_gemini() перед использованием.")

    history = _chat_histories.get(chat_id, [])

    chat = _model.start_chat(history=history)
    response = chat.send_message(user_message)

    # Обновляем и обрезаем историю, чтобы не раздувать контекст бесконечно
    new_history = chat.history[-MAX_HISTORY_MESSAGES:]
    _chat_histories[chat_id] = new_history

    return response.text
