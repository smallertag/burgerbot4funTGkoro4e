
import asyncio
import logging
import random
import sqlite3
from datetime import datetime, timezone, timedelta

from aiogram import Bot, Dispatcher, types, F
from aiogram.filters.command import Command

# ==========================================
# НАСТРОЙКИ
# ==========================================

TOKEN = "не"

bot = Bot(token=TOKEN)
dp = Dispatcher()

MOSCOW_TZ = timezone(timedelta(hours=3))


# ==========================================
# 1. БУРГЕРЫ
# ==========================================

BURGER_IMAGES = [
    "https://ibb.co/5WhynKDd",
    "https://ibb.co/prf8pnJn",
    "https://ibb.co/ZzPwX1Z8"
]


@dp.message(Command("start"))
async def cmd_start(message: types.Message):
    await message.answer(
        "Привет! Я готов присылать бургеры и Соню. Просто напиши мне!\n\n"
        "🃏 Команды:\n"
        "/roll — выбить карточку\n"
        "/cards — посмотреть альбом\n"
        "/inventory — посмотреть коллекцию\n"
        "/help — список команд\n"
        "/whatsnew — последние обновления"
    )


@dp.message(F.text.lower().contains("бургер"))
async def send_burger(message: types.Message):
    random_burger = random.choice(BURGER_IMAGES)

    try:
        await message.answer_photo(
            photo=random_burger,
            caption="бургер🍔"
        )
    except Exception as e:
        await message.answer("Ошибка при загрузке бургера :(")
        logging.error(f"Burger error: {e}")


# ==========================================
# 2. СОНЯ
# ==========================================

@dp.message(F.text.lower().regexp(r"(соня|соне|соню|сонечка)"))
async def send_sonya(message: types.Message):
    sonya_direct_link = "https://i.ibb.co/ccb0JXwq/photo.jpg"

    try:
        await message.answer_photo(
            photo=sonya_direct_link,
            caption="соня"
        )
    except Exception as e:
        await message.answer(
            "Не удалось загрузить фото Сони по ссылке. Проверь её актуальность!"
        )
        logging.error(f"Sonya error: {e}")


# ==========================================
# 3. ОТВЕТ НА ОПРЕДЕЛЁННЫЕ СЛОВА
# ==========================================

@dp.message(F.text.regexp(r"(?i)(?<!\w)(пидор|пидар|питар)(?!\w)"))
async def answer_insult(message: types.Message):
    await message.answer("нет ты")


# ==========================================
# 4. КОЛЛЕКЦИОННЫЕ КАРТОЧКИ
# ==========================================

DB_NAME = "cards.db"
CARD_COOLDOWN = 6 * 60 * 60

CARDS = [

    # ОБЫЧНЫЕ

    {
        "id": "burger_1",
        "name": "Классический бургер",
        "rarity": "Обычная",
        "emoji": "🍔",
        "weight": 50 / 3,
        "image": "https://ibb.co/S4hvP26j"
    },
    {
        "id": "burger_2",
        "name": "Обычный бургер",
        "rarity": "Обычная",
        "emoji": "🍔",
        "weight": 50 / 3,
        "image": "https://ibb.co/LzxnLzxP"
    },
    {
        "id": "burger_3",
        "name": "Чиизбургеер",
        "rarity": "Обычная",
        "emoji": "🍔",
        "weight": 50 / 3,
        "image": "https://ibb.co/XZkXDwqNУ"
    },

    # НЕОБЫЧНЫЕ

    {
        "id": "burger_4",
        "name": "Чикен-бургер",
        "rarity": "Необычная",
        "emoji": "🍗",
        "weight": 25 / 3,
        "image": "https://ibb.co/Xrd12qSj"
    },
    {
        "id": "burger_5",
        "name": "Сочный бургер",
        "rarity": "Необычная",
        "emoji": "🍗",
        "weight": 25 / 3,
        "image": "https://ibb.co/ZR0yGXFM"
    },
    {
        "id": "burger_6",
        "name": "Мини бургеры",
        "rarity": "Необычная",
        "emoji": "🍗",
        "weight": 25 / 3,
        "image": "https://ibb.co/KpgRCjV1"
    },

    # РЕДКИЕ

    {
        "id": "burger_7",
        "name": "Двойной бургер",
        "rarity": "Редкая",
        "emoji": "🍔",
        "weight": 15 / 2,
        "image": "https://ibb.co/CpJ84CCY"
    },
    {
        "id": "burger_8",
        "name": "Большой сочный бургер",
        "rarity": "Редкая",
        "emoji": "💎",
        "weight": 15 / 2,
        "image": "https://ibb.co/9k1W0n3r"
    },

    # ЭПИЧЕСКИЕ

    {
        "id": "burger_9",
        "name": "Золотой бургер",
        "rarity": "Эпическая",
        "emoji": "✨",
        "weight": 7 / 2,
        "image": "https://ibb.co/4ZsMzZ39"
    },
    {
        "id": "burger_10",
        "name": "Алмазный бургер",
        "rarity": "Эпическая",
        "emoji": "✨",
        "weight": 7 / 2,
        "image": "https://ibb.co/Vp5y4XPd"
    },

    # ЛЕГЕНДАРНЫЕ

    {
        "id": "burger_11",
        "name": "Мистический бургер",
        "rarity": "Легендарная",
        "emoji": "🔥",
        "weight": 2 / 2,
        "image": "https://ibb.co/HLLMs8bq"
    },
    {
        "id": "burger_12",
        "name": "Лавовый бургер",
        "rarity": "Легендарная",
        "emoji": "🔥",
        "weight": 2 / 2,
        "image": "https://ibb.co/Q7kkSr15"
    },

    # СЕКРЕТНЫЕ

    {
        "id": "sonya",
        "name": "Соня",
        "rarity": "СЕКРЕТНАЯ",
        "emoji": "👑",
        "weight": 1 / 2,
        "image": "https://ibb.co/MxRSwXgT"
    },
    {
        "id": "secret_2",
        "name": "Андрей в ГТА 6",
        "rarity": "СЕКРЕТНАЯ",
        "emoji": "👑",
        "weight": 1 / 2,
        "image": "https://ibb.co/MyLByRKJ"
    },

    # ЛИМИТКА

    {
        "id": "new_year_2027",
        "name": "оно жаждает пищи 4 (2023)",
        "rarity": "ЛИМИТКА",
        "emoji": "🎄",
        "weight": 1,
        "image": "https://ibb.co/VYnsJpT9",
        "limited": True
    }
]


# ==========================================
# 5. ДОСТУПНОСТЬ ЛИМИТКИ
# ==========================================

def is_limited_available():
    now = datetime.now(MOSCOW_TZ)

    expiration_date = datetime(
        2027, 1, 1, 0, 0, 0,
        tzinfo=MOSCOW_TZ
    )

    return now < expiration_date


def get_available_cards():
    available = []

    for card in CARDS:
        if card.get("limited", False):
            if not is_limited_available():
                continue

        available.append(card)

    return available


# ==========================================
# 6. БАЗА ДАННЫХ КАРТОЧЕК
# ==========================================

def init_cards_db():
    with sqlite3.connect(DB_NAME) as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS user_cards (
                user_id INTEGER,
                card_id TEXT,
                amount INTEGER DEFAULT 0,
                PRIMARY KEY (user_id, card_id)
            )
        """)

        conn.execute("""
            CREATE TABLE IF NOT EXISTS card_cooldowns (
                user_id INTEGER PRIMARY KEY,
                last_roll INTEGER
            )
        """)


def get_card_count(user_id, card_id):
    with sqlite3.connect(DB_NAME) as conn:
        row = conn.execute(
            "SELECT amount FROM user_cards WHERE user_id = ? AND card_id = ?",
            (user_id, card_id)
        ).fetchone()

        return row[0] if row else 0


def add_card(user_id, card_id):
    with sqlite3.connect(DB_NAME) as conn:
        conn.execute("""
            INSERT INTO user_cards (user_id, card_id, amount)
            VALUES (?, ?, 1)
            ON CONFLICT(user_id, card_id)
            DO UPDATE SET amount = amount + 1
        """, (user_id, card_id))


def get_inventory(user_id):
    with sqlite3.connect(DB_NAME) as conn:
        rows = conn.execute(
            "SELECT card_id, amount FROM user_cards WHERE user_id = ?",
            (user_id,)
        ).fetchall()

        return dict(rows)


def get_last_roll(user_id):
    with sqlite3.connect(DB_NAME) as conn:
        row = conn.execute(
            "SELECT last_roll FROM card_cooldowns WHERE user_id = ?",
            (user_id,)
        ).fetchone()

        return row[0] if row else 0


def set_last_roll(user_id, timestamp):
    with sqlite3.connect(DB_NAME) as conn:
        conn.execute("""
            INSERT INTO card_cooldowns (user_id, last_roll)
            VALUES (?, ?)
            ON CONFLICT(user_id)
            DO UPDATE SET last_roll = excluded.last_roll
        """, (user_id, timestamp))


# ==========================================
# 7. ВЫБИВАНИЕ КАРТОЧКИ
# ==========================================

def get_random_card():
    available_cards = get_available_cards()

    return random.choices(
        available_cards,
        weights=[card["weight"] for card in available_cards],
        k=1
    )[0]


@dp.message(Command("roll"))
async def cmd_roll(message: types.Message):
    user_id = message.from_user.id
    now = int(datetime.now(timezone.utc).timestamp())

    last_roll = get_last_roll(user_id)
    remaining = CARD_COOLDOWN - (now - last_roll)

    if remaining > 0:
        hours = remaining // 3600
        minutes = (remaining % 3600) // 60

        await message.answer(
            "⏳ Ты уже выбивал карточку!\n\n"
            f"Следующая попытка через: {hours} ч. {minutes} мин."
        )
        return

    card = get_random_card()

    previous_amount = get_card_count(user_id, card["id"])
    duplicate = previous_amount > 0

    add_card(user_id, card["id"])
    set_last_roll(user_id, now)

    if duplicate:
        result_text = "🔁 ПОВТОРКА! Такая карточка уже есть в твоей коллекции."
    else:
        result_text = "✨ НОВАЯ КАРТОЧКА! Поздравляем!"

    caption = (
        f"{card['emoji']} ТЕБЕ ВЫПАЛА КАРТОЧКА!\n"
        f"━━━━━━━━━━━━━━\n\n"
        f"📌 Название: {card['name']}\n"
        f"💎 Редкость: {card['rarity']}\n\n"
        f"{result_text}\n"
        f"📦 Теперь у тебя таких: {previous_amount + 1}\n"
        f"━━━━━━━━━━━━━━\n"
        f"⏳ Следующая попытка через {CARD_COOLDOWN // 3600} часов"
    )

    image = card["image"]

    if image.startswith(("https://", "http://")):
        try:
            await message.answer_photo(
                photo=image,
                caption=caption
            )
        except Exception as e:
            logging.error(f"Card image error: {e}")
            await message.answer(caption)
    else:
        await message.answer(caption)


# ==========================================
# 8. ИНВЕНТАРЬ
# ==========================================

@dp.message(Command("inventory"))
async def cmd_inventory(message: types.Message):
    user_id = message.from_user.id
    inventory = get_inventory(user_id)

    if not inventory:
        await message.answer(
            "📦 Твоя коллекция пока пуста!\n\n"
            "Используй /roll, чтобы выбить первую карточку."
        )
        return

    result = "📦 ТВОЯ КОЛЛЕКЦИЯ\n"
    result += "━━━━━━━━━━━━━━\n\n"

    for card in CARDS:
        amount = inventory.get(card["id"], 0)

        if amount > 0:
            result += (
                f"{card['emoji']} {card['name']}\n"
                f"💎 {card['rarity']}\n"
                f"📦 Количество: {amount}\n\n"
            )

    result += "━━━━━━━━━━━━━━"
    await message.answer(result)


# ==========================================
# 9. АЛЬБОМ С ПРОСМОТРОМ КАРТОЧЕК
# ==========================================

CARDS_PER_PAGE = 5


def get_card_by_id(card_id):
    return next((card for card in CARDS if card["id"] == card_id), None)


def get_album_cards():
    return get_available_cards()


def album_keyboard(page=0):
    cards = get_album_cards()
    total_pages = max(1, (len(cards) + CARDS_PER_PAGE - 1) // CARDS_PER_PAGE)
    page = max(0, min(page, total_pages - 1))

    start = page * CARDS_PER_PAGE
    page_cards = cards[start:start + CARDS_PER_PAGE]
    buttons = []

    # Кнопки карточек располагаются по две в одном ряду
    row = []

    for card in page_cards:
        row.append(types.InlineKeyboardButton(
            text=f"{card['emoji']} {card['name']}",
            callback_data=f"album:view:{card['id']}:{page}"
        ))

        if len(row) == 2:
            buttons.append(row)
            row = []

    if row:
        buttons.append(row)

    navigation = []

    if page > 0:
        navigation.append(types.InlineKeyboardButton(
            text="⬅️ Назад",
            callback_data=f"album:page:{page - 1}"
        ))

    if page < total_pages - 1:
        navigation.append(types.InlineKeyboardButton(
            text="Вперёд ➡️",
            callback_data=f"album:page:{page + 1}"
        ))

    if navigation:
        buttons.append(navigation)

    return types.InlineKeyboardMarkup(inline_keyboard=buttons), page, total_pages


def card_detail_keyboard(card_index, page):
    cards = get_album_cards()
    buttons = []
    navigation = []

    if card_index > 0:
        navigation.append(types.InlineKeyboardButton(
            text="⬅️ Предыдущая",
            callback_data=f"album:detail:{card_index - 1}:{page}"
        ))

    if card_index < len(cards) - 1:
        navigation.append(types.InlineKeyboardButton(
            text="Следующая ➡️",
            callback_data=f"album:detail:{card_index + 1}:{page}"
        ))

    if navigation:
        buttons.append(navigation)

    buttons.append([
        types.InlineKeyboardButton(
            text="📚 К списку карточек",
            callback_data=f"album:page:{page}"
        )
    ])

    return types.InlineKeyboardMarkup(inline_keyboard=buttons)


async def show_album_page(target, user_id, page=0):
    inventory = get_inventory(user_id)
    cards = get_album_cards()

    keyboard, page, total_pages = album_keyboard(page)

    text = (
        "🃏 КОЛЛЕКЦИОННЫЙ АЛЬБОМ\n"
        "━━━━━━━━━━━━━━\n"
        "Нажми на карточку, чтобы посмотреть её изображение и описание.\n\n"
    )

    start = page * CARDS_PER_PAGE

    for card in cards[start:start + CARDS_PER_PAGE]:
        amount = inventory.get(card["id"], 0)

        status = (
            f"✅ Есть: {amount} шт."
            if amount
            else "🔒 Пока не получена"
        )

        text += f"{card['emoji']} {card['name']} — {status}\n"

    text += f"\n📄 Страница {page + 1}/{total_pages}"

    await target.answer(text, reply_markup=keyboard)


@dp.message(Command("cards"))
async def cmd_cards(message: types.Message):
    user_id = message.from_user.id
    inventory = get_inventory(user_id)

    rarities = [
        ("Обычная", "🍔"),
        ("Необычная", "🍗"),
        ("Редкая", "💎"),
        ("Эпическая", "✨"),
        ("Легендарная", "🔥"),
        ("СЕКРЕТНАЯ", "👑"),
        ("ЛИМИТКА", "🎄")
    ]

    available_cards = get_album_cards()

    result = "🃏 КОЛЛЕКЦИОННЫЙ АЛЬБОМ\n"
    result += "━━━━━━━━━━━━━━\n\n"

    total_collected = 0
    total_cards = len(available_cards)

    for rarity, emoji in rarities:
        rarity_cards = [
            card for card in available_cards
            if card["rarity"] == rarity
        ]

        total = len(rarity_cards)

        collected = sum(
            1 for card in rarity_cards
            if inventory.get(card["id"], 0) > 0
        )

        total_collected += collected

        if total:
            result += f"{emoji} {rarity}: {collected}/{total}\n"

    result += (
        "\n━━━━━━━━━━━━━━\n"
        f"📊 Всего собрано: {total_collected}/{total_cards}\n\n"
        "Нажми кнопку ниже, чтобы открыть карточки и посмотреть их изображения."
    )

    keyboard = types.InlineKeyboardMarkup(inline_keyboard=[
        [
            types.InlineKeyboardButton(
                text="🖼 Открыть карточки",
                callback_data="album:page:0"
            )
        ]
    ])

    await message.answer(result, reply_markup=keyboard)


@dp.callback_query(F.data.startswith("album:"))
async def album_callback(callback: types.CallbackQuery):
    user_id = callback.from_user.id
    parts = callback.data.split(":")

    try:
        action = parts[1]

        # ПЕРЕХОД МЕЖДУ СТРАНИЦАМИ

        if action == "page":
            page = int(parts[2])

            await callback.answer()
            await callback.message.delete()

            await show_album_page(
                callback.message,
                user_id,
                page
            )
            return

        # ОТКРЫТИЕ ОТДЕЛЬНОЙ КАРТОЧКИ

        if action == "view":
            card_id = parts[2]
            page = int(parts[3])

            cards = get_album_cards()

            card_index = next(
                (i for i, c in enumerate(cards) if c["id"] == card_id),
                None
            )

            if card_index is None:
                await callback.answer(
                    "Эта карточка сейчас недоступна.",
                    show_alert=True
                )
                return

        # ПЕРЕЛИСТЫВАНИЕ КАРТОЧЕК

        elif action == "detail":
            card_index = int(parts[2])
            page = int(parts[3])

            cards = get_album_cards()

            if card_index < 0 or card_index >= len(cards):
                await callback.answer(
                    "Карточка не найдена.",
                    show_alert=True
                )
                return

        else:
            await callback.answer()
            return

        card = cards[card_index]

        amount = get_card_count(user_id, card["id"])

        ownership = (
            f"✅ В коллекции: {amount} шт."
            if amount
            else "🔒 Пока не получена"
        )

        caption = (
            f"{card['emoji']} {card['name']}\n"
            "━━━━━━━━━━━━━━\n"
            f"💎 Редкость: {card['rarity']}\n"
            f"📦 {ownership}\n"
            f"🃏 Карточка {card_index + 1}/{len(cards)}"
        )

        keyboard = card_detail_keyboard(card_index, page)

        await callback.answer()
        await callback.message.delete()

        try:
            await callback.message.answer_photo(
                photo=card["image"],
                caption=caption,
                reply_markup=keyboard
            )

        except Exception as e:
            logging.error(
                f"Album card image error ({card['id']}): {e}"
            )

            await callback.message.answer(
                caption +
                "\n\n⚠️ Не удалось загрузить изображение. "
                "Проверь, что в поле image указана прямая ссылка на файл картинки.",
                reply_markup=keyboard
            )

    except (ValueError, IndexError):
        await callback.answer(
            "Не удалось открыть карточку. Попробуй ещё раз.",
            show_alert=True
        )


# ==========================================
# 10. ПОМОЩЬ
# ==========================================

@dp.message(Command("help"))
async def cmd_help(message: types.Message):
    await message.answer(
        "📚 СПИСОК КОМАНД\n"
        "━━━━━━━━━━━━━━\n\n"

        "🃏 КАРТОЧКИ\n"
        "/roll — выбить карточку\n"
        "/cards — прогресс коллекции\n"
        "/inventory — твои карточки\n\n"

        "🍔 ДРУГОЕ\n"
        "/start — приветствие\n"
        "/help — список команд\n"
        "/whatsnew — последние обновления\n\n"

        "━━━━━━━━━━━━━━\n"
        "Приятной игры! 🍔"
    )


# ==========================================
# 11. ПОСЛЕДНИЕ ОБНОВЛЕНИЯ
# ==========================================

@dp.message(Command("whatsnew"))
async def cmd_whatsnew(message: types.Message):
    await message.answer(
        "📋 ПОСЛЕДНИЕ ОБНОВЛЕНИЯ\n"
        "━━━━━━━━━━━━━━\n\n"

        "🆕 Версия 2.0\n\n"

        "➕ ДОБАВЛЕНО:\n"
        "• Новые карточки\n"
        "• Новая редкость — лимитка\n"
        "• Команда /help\n"
        "• Команда /whatsnew\n\n"

        "➖ УДАЛЕНО:\n"
        "• Система погоды\n"
        "• Обратный отсчёт\n\n"

        "🔧 ИЗМЕНЕНО:\n"
        "• Компактный альбом карточек\n"
        "• Кулдаун на выбивание карточек — 6 часов вместо 12\n\n"

        "━━━━━━━━━━━━━━\n"
        "ыыы авторы кодер chatgpt.com,ну типа идеи @r0mezx,хостинг @cloudpassword"
    )


# ==========================================
# 12. ЗАПУСК БОТА И МЕНЮ КОМАНД
# ==========================================

async def main():
    logging.basicConfig(level=logging.INFO)

    init_cards_db()

    # РЕГИСТРАЦИЯ КОМАНД В МЕНЮ TELEGRAM
    await bot.set_my_commands([
        types.BotCommand(command="start", description="Запустить бота"),
        types.BotCommand(command="roll", description="Выбить новую карточку"),
        types.BotCommand(command="cards", description="Открыть альбом карточек"),
        types.BotCommand(command="inventory", description="Посмотреть свою коллекцию"),
        types.BotCommand(command="help", description="Список всех команд"),
        types.BotCommand(command="whatsnew", description="Последние обновления"),
    ])

    await bot.delete_webhook(drop_pending_updates=True)
    await dp.start_polling(bot)


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("Бот выключен")
