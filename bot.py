import asyncio
import re
import time
from collections import defaultdict
from aiogram import Bot, Dispatcher, F, Router, types
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode, ChatType
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.types import (
    Message,
    CallbackQuery,
    InlineKeyboardMarkup,
    InlineKeyboardButton
)
from aiogram.filters.callback_data import CallbackData

from config import Config
from services.sql import DataBase


# --- Инициализация ---
storage = MemoryStorage()
bot = Bot(token=Config.token, default=DefaultBotProperties(parse_mode=ParseMode.HTML))
dp = Dispatcher(storage=storage)
router = Router()
dp.include_router(router)

user_messages = defaultdict(lambda: {"last_message": "", "timestamp": 0})
db = DataBase(db_file="base.db")
class BtnCallback(CallbackData, prefix="btn"):
    type: str
    id: int
settings_cache = {}


# --- Состояния администратора ---
class Admin(StatesGroup):
    edit_interval = State()
    add_word = State()
    delete_word = State()
    add_link = State()
    delete_link = State()


# --- Кэш настроек ---
async def update_settings_cache():
    while True:
        words = await db.get_words()
        interval = await db.get_interval()

        settings_cache["blacklist"] = [w[1].lower() for w in words]
        settings_cache["anti_spam_interval"] = interval[0]
        await asyncio.sleep(60)


# --- Команда /start ---
@router.message(Command("start"))
async def start(message: Message, state: FSMContext):
    if await db.is_admin(message.from_user.id):
        await state.clear()
        kb = InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="Слова", callback_data="words")],
        ])
        await message.answer("Выбери действие", reply_markup=kb)


# === РАБОТА С ИНТЕРВАЛОМ ===
@router.callback_query(F.data == "interval")
async def show_interval(callback: CallbackQuery, state: FSMContext):
    interval = await db.get_interval()
    kb = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="Изменить", callback_data="edit_interval")]
    ])
    await callback.message.answer(f"Сейчас стоит следующий интервал:\n\n<b>{interval[0]} секунд</b>", reply_markup=kb)


@router.callback_query(F.data == "edit_interval")
async def edit_interval_start(callback: CallbackQuery, state: FSMContext):
    await state.set_state(Admin.edit_interval)
    await callback.message.answer("Введите интервал в <b>секундах!</b>")


@router.message(Admin.edit_interval)
async def edit_interval_set(message: Message, state: FSMContext):
    if any(char.isalpha() for char in message.text):
        await message.answer("Введите число, без букв.")
        return

    await db.edit_interval(int(message.text))
    await message.answer("✅ Новый интервал сохранён, вступит в силу в течение 1 минуты.")
    await state.clear()


# === РАБОТА СО СЛОВАМИ ===
@router.callback_query(F.data == "words")
async def show_words(callback: CallbackQuery, state: FSMContext):
    words = await db.get_words()
    msg = "Черный список:\n"

    for n, word in enumerate(words, start=1):
        msg += f"<i>#{n}</i> — <b>{word[1]}</b>\n"

    kb = InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="Добавить слово", callback_data="add_word")],
            [InlineKeyboardButton(text="Удалить слово", callback_data="delete_word")],
        ]
    )

    await callback.message.answer(
        text=f"{msg}\nВыберите действие",
        reply_markup=kb
    )


@router.callback_query(F.data == "add_word")
async def add_word_start(callback: CallbackQuery, state: FSMContext):
    await state.set_state(Admin.add_word)
    await callback.message.answer("Введите слово, которое нужно добавить в черный список.")


@router.message(Admin.add_word)
async def add_word_finish(message: Message, state: FSMContext):
    await db.add_word(message.text)
    await message.answer(f"Добавил <b>{message.text}</b> в черный список.")
    await state.clear()


@router.callback_query(F.data == "delete_word")
async def delete_word_list(callback: CallbackQuery, state: FSMContext):
    words = await db.get_words()
    kb = InlineKeyboardMarkup(
        inline_keyboard=[[InlineKeyboardButton(text=w[1], callback_data=f"btn:delete_word:{w[0]}")] for w in words]
    )
    await callback.message.answer("Выберите слово для удаления:", reply_markup=kb)


@router.callback_query(BtnCallback.filter(F.type == "delete_word"))
async def delete_word(callback: CallbackQuery, callback_data: BtnCallback):
    word_id = callback_data.id
    await db.delete_words(word_id)
    words = await db.get_words()
    kb = InlineKeyboardMarkup(
        inline_keyboard=[[InlineKeyboardButton(text=w[1], callback_data=f"btn:delete_word:{w[0]}")] for w in words]
    )
    await callback.message.edit_reply_markup(reply_markup=kb)


# === РАБОТА С ССЫЛКАМИ ===
@router.callback_query(F.data == "except")
async def show_links(callback: CallbackQuery, state: FSMContext):
    links = await db.get_link()
    msg = "Белый список:\n"
    for n, link in enumerate(links, start=1):
        msg += f"<i>#{n}</i> — <b>{link[1]}</b>\n"
    kb = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="Добавить ссылку", callback_data="add_link")],
        [InlineKeyboardButton(text="Удалить ссылку", callback_data="delete_link")]
    ])
    await callback.message.answer(msg + "Выберите действие", reply_markup=kb)


@router.callback_query(F.data == "add_link")
async def add_link_start(callback: CallbackQuery, state: FSMContext):
    await state.set_state(Admin.add_link)
    await callback.message.answer("Введите ссылку, которую нужно добавить в белый список.")


@router.message(Admin.add_link)
async def add_link_finish(message: Message, state: FSMContext):
    await db.add_link(message.text)
    await message.answer(f"Добавил {message.text} в белый список.")
    await state.clear()


@router.callback_query(F.data == "delete_link")
async def delete_link_list(callback: CallbackQuery, state: FSMContext):
    links = await db.get_link()
    kb = InlineKeyboardMarkup(
        inline_keyboard=[[InlineKeyboardButton(text=l[1], callback_data=f"btn:delete_link:{l[0]}")] for l in links]
    )
    await callback.message.answer("Выберите ссылку для удаления:", reply_markup=kb)




# === АНТИСПАМ В ГРУППЕ ===
@router.message(F.chat.type == ChatType.SUPERGROUP, F.content_type == "text")
async def group_message_handler(message: types.Message):
    user_id = message.from_user.id
    text = message.text.lower().strip()
    current_time = time.time()

    # Проверка на слова
    if any(bad_word.lower() in text for bad_word in settings_cache["blacklist"]):
        await message.delete()
        return

    # Проверка антиспама
    last_message_data = user_messages[user_id]
    if (
        last_message_data["last_message"] == text and
        current_time - last_message_data["timestamp"] <= settings_cache["anti_spam_interval"]
    ):
        await message.delete()
        return

    # Обновляем кэш сообщений
    user_messages[user_id]["last_message"] = text
    user_messages[user_id]["timestamp"] = current_time


# --- MAIN ---
async def main():
    asyncio.create_task(update_settings_cache())
    await dp.start_polling(bot)


if __name__ == "__main__":
    try:
        print("🚀 Bot started")
        asyncio.run(main())
    except (KeyboardInterrupt, SystemExit):
        print("🛑 Bot stopped")
