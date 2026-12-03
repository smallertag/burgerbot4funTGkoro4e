
import asyncio
import logging
import os
import random
import sqlite3
from datetime import datetime, timezone, timedelta

from aiogram import Bot, Dispatcher, types, F
from aiogram.filters.command import Command
from aiogram.dispatcher.middlewares.base import BaseMiddleware

# ==========================================
# НАСТРОЙКИ
# ==========================================

TOKEN = os.getenv(
    "BOT_TOKEN",
    "привет"
)

bot = Bot(token=TOKEN)
dp = Dispatcher()

MOSCOW_TZ = timezone(timedelta(hours=3))
DB_NAME = "/app/data/cards.db"

PROMO_CODE = "NEWYEAR2027"
PROMO_FREE_ROLLS = 3
CANDY_ROLL_PRICE = 500

NEW_YEAR = datetime(2027, 1, 1, 0, 0, 0, tzinfo=MOSCOW_TZ)


def current_cooldown():
    if datetime.now(MOSCOW_TZ) < NEW_YEAR:
        return 4 * 60 * 60
    return 6 * 60 * 60


# ==========================================
# НАГРАДЫ
# ==========================================

REWARDS = {
    "Обычная": {
        "points": 1,
        "candies": 5
    },
    "Необычная": {
        "points": 3,
        "candies": 10
    },
    "Редкая": {
        "points": 5,
        "candies": 25
    },
    "Эпическая": {
        "points": 10,
        "candies": 50
    },
    "Легендарная": {
        "points": 25,
        "candies": 100
    },
    "СЕКРЕТНАЯ": {
        "points": 50,
        "candies": 250
    },
    "ЛИМИТКА": {
        "points": 35,
        "candies": 150
    }
}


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
        "/top — таблица лидеров\n"
        "/candies — конфеты и очки\n"
        "/buyroll — купить попытку\n"
        "/promo — активировать промокод\n"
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
# 4. КАРТОЧКИ
# ==========================================

CARDS = [

    # ОБЫЧНЫЕ

    {
        "id": "burger_1",
        "name": "Классический бургер",
        "rarity": "Обычная",
        "emoji": "🍔",
        "weight": 16.67,
        "image": "https://ibb.co/S4hvP26j"
    },
    {
        "id": "burger_2",
        "name": "Обычный бургер",
        "rarity": "Обычная",
        "emoji": "🍔",
        "weight": 16.67,
        "image": "https://ibb.co/LzxnLzxP"
    },
    {
        "id": "burger_3",
        "name": "Чиизбургеер",
        "rarity": "Обычная",
        "emoji": "🍔",
        "weight": 16.67,
        "image": "https://ibb.co/XZkXDwqN"
    },
    {
        "id": "burger_13",
        "name": "Бургер с картошкой фриии",
        "rarity": "Обычная",
        "emoji": "🍔",
        "weight": 16.67,
        "image": "https://ibb.co/ycDbQp8R"
    },

    # НЕОБЫЧНЫЕ

    {
        "id": "burger_4",
        "name": "Чикен-бургер",
        "rarity": "Необычная",
        "emoji": "🍗",
        "weight": 8.33,
        "image": "https://ibb.co/Xrd12qSj"
    },
    {
        "id": "burger_5",
        "name": "Сочный бургер",
        "rarity": "Необычная",
        "emoji": "🍗",
        "weight": 8.33,
        "image": "https://ibb.co/ZR0yGXFM"
    },
    {
        "id": "burger_6",
        "name": "Мини бургеры",
        "rarity": "Необычная",
        "emoji": "🍗",
        "weight": 8.33,
        "image": "https://ibb.co/KpgRCjV1"
    },
    {
        "id": "burger_14",
        "name": "Большие бургеры",
        "rarity": "Необычная",
        "emoji": "🍗",
        "weight": 8.33,
        "image": "https://ibb.co/HfzfYmQh"
    },

    # РЕДКИЕ

    {
        "id": "burger_7",
        "name": "Двойной бургер",
        "rarity": "Редкая",
        "emoji": "🍔",
        "weight": 7.5,
        "image": "https://ibb.co/CpJ84CCY"
    },
    {
        "id": "burger_8",
        "name": "Большой сочный бургер",
        "rarity": "Редкая",
        "emoji": "💎",
        "weight": 7.5,
        "image": "https://ibb.co/9k1W0n3r"
    },
    {
        "id": "burger_15",
        "name": "Большой чииииизбургееер",
        "rarity": "Редкая",
        "emoji": "💎",
        "weight": 7.5,
        "image": "https://ibb.co/TDkZs4N9"
    },

    # ЭПИЧЕСКИЕ

    {
        "id": "burger_9",
        "name": "Золотой бургер",
        "rarity": "Эпическая",
        "emoji": "✨",
        "weight": 3.5,
        "image": "https://ibb.co/4ZsMzZ39"
    },
    {
        "id": "burger_10",
        "name": "Алмазный бургер",
        "rarity": "Эпическая",
        "emoji": "✨",
        "weight": 3.5,
        "image": "https://ibb.co/Vp5y4XPd"
    },
    {
        "id": "burger_16",
        "name": "Эмеральдный бургер",
        "rarity": "Эпическая",
        "emoji": "✨",
        "weight": 3.5,
        "image": "https://ibb.co/XrGd450k"
    },

    # ЛЕГЕНДАРНЫЕ

    {
        "id": "burger_11",
        "name": "Мистический бургер",
        "rarity": "Легендарная",
        "emoji": "🔥",
        "weight": 1.5,
        "image": "https://ibb.co/HLLMs8bq"
    },
    {
        "id": "burger_12",
        "name": "Лавовый бургер",
        "rarity": "Легендарная",
        "emoji": "🔥",
        "weight": 1.5,
        "image": "https://ibb.co/Q7kkSr15"
    },
    {
        "id": "burger_17",
        "name": "Водяной бургер",
        "rarity": "Легендарная",
        "emoji": "🔥",
        "weight": 1.5,
        "image": "https://ibb.co/jPnjp7bw"
    },

    # СЕКРЕТНЫЕ

    {
        "id": "sonya",
        "name": "Соня",
        "rarity": "СЕКРЕТНАЯ",
        "emoji": "👑",
        "weight": 0.8,
        "image": "https://ibb.co/MxRSwXgT"
    },
    {
        "id": "secret_2",
        "name": "Андрей в ГТА 6",
        "rarity": "СЕКРЕТНАЯ",
        "emoji": "👑",
        "weight": 0.8,
        "image": "https://ibb.co/MyLByRKJ"
    },
    {
        "id": "secret_3",
        "name": "Каспер бургееер. мяу",
        "rarity": "СЕКРЕТНАЯ",
        "emoji": "👑",
        "weight": 0.8,
        "image": "https://ibb.co/m5VNqV74"
    },

    # ЛИМИТКИ

    {
        "id": "new_year_2027",
        "name": "НОВОГОДНИЙ СТОЛ. оно жаждает пищи 4 (2023)",
        "rarity": "ЛИМИТКА",
        "emoji": "🎄",
        "weight": 1.5,
        "image": "https://ibb.co/Ndg9rgyq",
        "limited": True
    },
    {
        "id": "limited_2",
        "name": "ТАМ ПЕЛЬМЕНИ И ОЛИВЬЕ. оно жаждает пищи 4 (2023)",
        "rarity": "ЛИМИТКА",
        "emoji": "🎄",
        "weight": 1.5,
        "image": "https://ibb.co/vCc9YnmK",
        "limited": True
    }
]


# ==========================================
# 5. ДОСТУПНОСТЬ КАРТОЧЕК И ШАНСЫ
# ==========================================

def is_limited_available():
    return datetime.now(MOSCOW_TZ) < NEW_YEAR


def get_available_cards():
    return [
        card for card in CARDS
        if not card.get("limited", False) or is_limited_available()
    ]


def get_card_odds(card):
    available = get_available_cards()
    total_weight = sum(c["weight"] for c in available)

    if card not in available or total_weight <= 0:
        return "Недоступна"

    chance = card["weight"] / total_weight
    percent = chance * 100
    denominator = round(1 / chance)

    return f"≈ 1 из {denominator} ({percent:.3f}%)"


def get_random_card():
    available = get_available_cards()

    return random.choices(
        available,
        weights=[card["weight"] for card in available],
        k=1
    )[0]


# ==========================================
# 6. БАЗА ДАННЫХ
# ==========================================

def db_connect():
    return sqlite3.connect(DB_NAME)


def init_cards_db():
    with db_connect() as conn:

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

        conn.execute("""
            CREATE TABLE IF NOT EXISTS user_stats (
                user_id INTEGER PRIMARY KEY,
                points INTEGER DEFAULT 0,
                candies INTEGER DEFAULT 0,
                free_rolls INTEGER DEFAULT 0,
                username TEXT,
                full_name TEXT
            )
        """)

        conn.execute("""
            CREATE TABLE IF NOT EXISTS promo_uses (
                user_id INTEGER,
                promo_code TEXT,
                PRIMARY KEY (user_id, promo_code)
            )
        """)

        conn.execute("""
            CREATE TABLE IF NOT EXISTS known_chats (
                chat_id INTEGER PRIMARY KEY,
                chat_type TEXT,
                chat_title TEXT
            )
        """)


def register_user(user):
    if user is None:
        return

    with db_connect() as conn:
        conn.execute("""
            INSERT INTO user_stats (
                user_id, username, full_name
            )
            VALUES (?, ?, ?)
            ON CONFLICT(user_id)
            DO UPDATE SET
                username = excluded.username,
                full_name = excluded.full_name
        """, (
            user.id,
            user.username,
            user.full_name
        ))


def register_chat(chat):
    if chat is None:
        return

    title = (
        getattr(chat, "title", None)
        or getattr(chat, "full_name", None)
        or "Личный чат"
    )

    with db_connect() as conn:
        conn.execute("""
            INSERT INTO known_chats (
                chat_id, chat_type, chat_title
            )
            VALUES (?, ?, ?)
            ON CONFLICT(chat_id)
            DO UPDATE SET
                chat_type = excluded.chat_type,
                chat_title = excluded.chat_title
        """, (
            chat.id,
            chat.type,
            title
        ))


class ChatTrackerMiddleware(BaseMiddleware):

    async def __call__(self, handler, event, data):
        user = getattr(event, "from_user", None)

        chat = getattr(event, "chat", None)

        if chat is None:
            message = getattr(event, "message", None)
            chat = getattr(message, "chat", None)

        register_user(user)
        register_chat(chat)

        return await handler(event, data)


dp.message.middleware(ChatTrackerMiddleware())
dp.callback_query.middleware(ChatTrackerMiddleware())


def get_card_count(user_id, card_id):
    with db_connect() as conn:
        row = conn.execute(
            """
            SELECT amount FROM user_cards
            WHERE user_id = ? AND card_id = ?
            """,
            (user_id, card_id)
        ).fetchone()

        return row[0] if row else 0


def add_card(user_id, card_id):
    with db_connect() as conn:
        conn.execute("""
            INSERT INTO user_cards (user_id, card_id, amount)
            VALUES (?, ?, 1)
            ON CONFLICT(user_id, card_id)
            DO UPDATE SET amount = amount + 1
        """, (user_id, card_id))


def get_inventory(user_id):
    with db_connect() as conn:
        rows = conn.execute(
            """
            SELECT card_id, amount FROM user_cards
            WHERE user_id = ?
            """,
            (user_id,)
        ).fetchall()

        return dict(rows)


def get_last_roll(user_id):
    with db_connect() as conn:
        row = conn.execute(
            """
            SELECT last_roll FROM card_cooldowns
            WHERE user_id = ?
            """,
            (user_id,)
        ).fetchone()

        return row[0] if row else 0


def set_last_roll(user_id, timestamp):
    with db_connect() as conn:
        conn.execute("""
            INSERT INTO card_cooldowns (user_id, last_roll)
            VALUES (?, ?)
            ON CONFLICT(user_id)
            DO UPDATE SET last_roll = excluded.last_roll
        """, (user_id, timestamp))


def get_user_stats(user_id):
    with db_connect() as conn:
        row = conn.execute("""
            SELECT points, candies, free_rolls
            FROM user_stats
            WHERE user_id = ?
        """, (user_id,)).fetchone()

        if row is None:
            conn.execute("""
                INSERT OR IGNORE INTO user_stats (user_id)
                VALUES (?)
            """, (user_id,))
            return {
                "points": 0,
                "candies": 0,
                "free_rolls": 0
            }

        return {
            "points": row[0],
            "candies": row[1],
            "free_rolls": row[2]
        }


def add_rewards(user_id, rarity):
    reward = REWARDS[rarity]

    with db_connect() as conn:
        conn.execute("""
            INSERT OR IGNORE INTO user_stats (user_id)
            VALUES (?)
        """, (user_id,))

        conn.execute("""
            UPDATE user_stats
            SET points = points + ?,
                candies = candies + ?
            WHERE user_id = ?
        """, (
            reward["points"],
            reward["candies"],
            user_id
        ))


def get_remaining_cooldown(user_id):
    now = int(datetime.now(timezone.utc).timestamp())
    last_roll = get_last_roll(user_id)

    return current_cooldown() - (now - last_roll)


# ==========================================
# 7. ГЛОБАЛЬНОЕ ОБЪЯВЛЕНИЕ
# ==========================================

async def broadcast_rare_card(user, card):
    if card["rarity"] not in ("СЕКРЕТНАЯ", "ЛИМИТКА"):
        return

    username = (
        f"@{user.username}"
        if user.username
        else user.full_name
    )

    odds = get_card_odds(card)

    announcement = (
        "🚨 РЕДКОЕ ВЫПАДЕНИЕ!\n"
        "━━━━━━━━━━━━━━\n\n"
        f"👤 Игрок: {username}\n"
        f"🃏 Карточка: {card['name']}\n"
        f"💎 Редкость: {card['rarity']}\n"
        f"🎲 Шанс: {odds}\n\n"
        "━━━━━━━━━━━━━━"
    )

    with db_connect() as conn:
        chats = conn.execute(
            "SELECT chat_id FROM known_chats"
        ).fetchall()

    for row in chats:
        chat_id = row[0]

        try:
            await bot.send_message(
                chat_id=chat_id,
                text=announcement
            )
            await asyncio.sleep(0.05)

        except Exception as e:
            logging.warning(
                f"Не удалось отправить объявление в {chat_id}: {e}"
            )


# ==========================================
# 8. ВЫБИВАНИЕ КАРТОЧКИ
# ==========================================

async def perform_roll(message, free_roll=False, bought_roll=False):
    user = message.from_user
    user_id = user.id

    now = int(datetime.now(timezone.utc).timestamp())

    stats = get_user_stats(user_id)

    if free_roll:
        if stats["free_rolls"] <= 0:
            await message.answer("У тебя нет бесплатных попыток.")
            return

        with db_connect() as conn:
            conn.execute("""
                UPDATE user_stats
                SET free_rolls = free_rolls - 1
                WHERE user_id = ? AND free_rolls > 0
            """, (user_id,))

    elif bought_roll:
        if stats["candies"] < CANDY_ROLL_PRICE:
            await message.answer("Недостаточно конфет!")
            return

        with db_connect() as conn:
            conn.execute("""
                UPDATE user_stats
                SET candies = candies - ?
                WHERE user_id = ?
            """, (CANDY_ROLL_PRICE, user_id))

    else:
        set_last_roll(user_id, now)

    card = get_random_card()

    previous_amount = get_card_count(user_id, card["id"])
    duplicate = previous_amount > 0

    add_card(user_id, card["id"])
    add_rewards(user_id, card["rarity"])

    stats = get_user_stats(user_id)

    if duplicate:
        result_text = "🔁 ПОВТОРКА! Такая карточка уже есть."
    else:
        result_text = "✨ НОВАЯ КАРТОЧКА! Поздравляем!"

    reward = REWARDS[card["rarity"]]
    odds = get_card_odds(card)

    if free_roll:
        roll_text = "🎁 Использована бесплатная попытка"
    elif bought_roll:
        roll_text = "🍬 Куплена за 500 конфет"
    else:
        roll_text = (
            f"⏳ Следующая попытка через "
            f"{current_cooldown() // 3600} часов"
        )

    caption = (
        f"{card['emoji']} ТЕБЕ ВЫПАЛА КАРТОЧКА!\n"
        "━━━━━━━━━━━━━━\n\n"
        f"📌 Название: {card['name']}\n"
        f"💎 Редкость: {card['rarity']}\n"
        f"🎲 Шанс выпадения: {odds}\n\n"
        f"{result_text}\n"
        f"📦 Теперь у тебя таких: {previous_amount + 1}\n\n"
        f"⭐ Очки: +{reward['points']}\n"
        f"🍬 Конфеты: +{reward['candies']}\n\n"
        f"🏆 Всего очков: {stats['points']}\n"
        f"🍬 Всего конфет: {stats['candies']}\n\n"
        f"{roll_text}"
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

    await broadcast_rare_card(user, card)


@dp.message(Command("roll"))
async def cmd_roll(message: types.Message):
    user_id = message.from_user.id
    stats = get_user_stats(user_id)

    # Бесплатные попытки используются первыми

    if stats["free_rolls"] > 0:
        await perform_roll(message, free_roll=True)
        return

    remaining = get_remaining_cooldown(user_id)

    if remaining > 0:
        hours = remaining // 3600
        minutes = (remaining % 3600) // 60

        await message.answer(
            "⏳ Ты уже выбивал карточку!\n\n"
            f"Следующая попытка через: {hours} ч. {minutes} мин.\n\n"
            "🍬 Можно купить дополнительную попытку за 500 конфет: "
            "/buyroll"
        )
        return

    await perform_roll(message)


# ==========================================
# 9. ПОКУПКА ПОПЫТКИ
# ==========================================

@dp.message(Command("buyroll"))
async def cmd_buyroll(message: types.Message):
    user_id = message.from_user.id
    stats = get_user_stats(user_id)

    remaining = get_remaining_cooldown(user_id)

    if remaining <= 0:
        await message.answer(
            "У тебя уже доступна обычная попытка!\n"
            "Используй /roll."
        )
        return

    if stats["candies"] < CANDY_ROLL_PRICE:
        await message.answer(
            "🍬 Недостаточно конфет!\n\n"
            f"Нужно: {CANDY_ROLL_PRICE}\n"
            f"У тебя: {stats['candies']}"
        )
        return

    await perform_roll(message, bought_roll=True)


# ==========================================
# 10. ПРОМОКОД
# ==========================================

@dp.message(Command("promo"))
async def cmd_promo(message: types.Message):
    user_id = message.from_user.id
    parts = message.text.split(maxsplit=1)

    if len(parts) < 2:
        await message.answer(
            "🎁 Использование:\n"
            "/promo NEWYEAR2027"
        )
        return

    code = parts[1].strip().upper()

    if code != PROMO_CODE:
        await message.answer("❌ Неверный промокод.")
        return

    with db_connect() as conn:
        try:
            conn.execute("""
                INSERT INTO promo_uses (user_id, promo_code)
                VALUES (?, ?)
            """, (user_id, PROMO_CODE))

        except sqlite3.IntegrityError:
            await message.answer(
                "❌ Ты уже активировал этот промокод!"
            )
            return

        conn.execute("""
            INSERT OR IGNORE INTO user_stats (user_id)
            VALUES (?)
        """, (user_id,))

        conn.execute("""
            UPDATE user_stats
            SET free_rolls = free_rolls + ?
            WHERE user_id = ?
        """, (PROMO_FREE_ROLLS, user_id))

    await message.answer(
        "🎄 ПРОМОКОД АКТИВИРОВАН!\n\n"
        "🎁 Ты получил 3 бесплатные попытки!\n"
        "Используй /roll."
    )


# ==========================================
# 11. КОНФЕТЫ И ОЧКИ
# ==========================================

@dp.message(Command("candies"))
async def cmd_candies(message: types.Message):
    stats = get_user_stats(message.from_user.id)

    await message.answer(
        "🍬 ТВОИ РЕСУРСЫ\n"
        "━━━━━━━━━━━━━━\n\n"
        f"⭐ Очки: {stats['points']}\n"
        f"🍬 Конфеты: {stats['candies']}\n"
        f"🎁 Бесплатные попытки: {stats['free_rolls']}\n\n"
        "━━━━━━━━━━━━━━\n"
        f"🛒 Дополнительная попытка: {CANDY_ROLL_PRICE} конфет\n"
        "Команда: /buyroll"
    )


# ==========================================
# 12. ТАБЛИЦА ЛИДЕРОВ
# ==========================================

@dp.message(Command("top"))
async def cmd_top(message: types.Message):
    with db_connect() as conn:
        rows = conn.execute("""
            SELECT user_id, points, username, full_name
            FROM user_stats
            ORDER BY points DESC
            LIMIT 10
        """).fetchall()

    if not rows:
        await message.answer("Пока нет игроков в рейтинге.")
        return

    result = (
        "🏆 ГЛОБАЛЬНЫЙ РЕЙТИНГ\n"
        "━━━━━━━━━━━━━━\n\n"
    )

    medals = ["🥇", "🥈", "🥉"]

    for index, row in enumerate(rows):
        user_id, points, username, full_name = row

        if username:
            name = f"@{username}"
        elif full_name:
            name = full_name
        else:
            name = f"Игрок {user_id}"

        medal = (
            medals[index]
            if index < 3
            else f"{index + 1}."
        )

        result += (
            f"{medal} {name}\n"
            f"⭐ Очки: {points}\n\n"
        )

    result += "━━━━━━━━━━━━━━"

    await message.answer(result)


# ==========================================
# 13. ИНВЕНТАРЬ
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

    result = (
        "📦 ТВОЯ КОЛЛЕКЦИЯ\n"
        "━━━━━━━━━━━━━━\n\n"
    )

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
# 14. АЛЬБОМ
# ==========================================

CARDS_PER_PAGE = 5


def get_album_cards():
    # В альбоме остаются и завершившиеся лимитки.
    return CARDS


def album_keyboard(page=0):
    cards = get_album_cards()

    total_pages = max(
        1,
        (len(cards) + CARDS_PER_PAGE - 1) // CARDS_PER_PAGE
    )

    page = max(0, min(page, total_pages - 1))

    start = page * CARDS_PER_PAGE
    page_cards = cards[start:start + CARDS_PER_PAGE]

    buttons = []
    row = []

    for card in page_cards:
        row.append(
            types.InlineKeyboardButton(
                text=f"{card['emoji']} {card['name']}",
                callback_data=f"album:view:{card['id']}:{page}"
            )
        )

        if len(row) == 2:
            buttons.append(row)
            row = []

    if row:
        buttons.append(row)

    navigation = []

    if page > 0:
        navigation.append(
            types.InlineKeyboardButton(
                text="⬅️ Назад",
                callback_data=f"album:page:{page - 1}"
            )
        )

    if page < total_pages - 1:
        navigation.append(
            types.InlineKeyboardButton(
                text="Вперёд ➡️",
                callback_data=f"album:page:{page + 1}"
            )
        )

    if navigation:
        buttons.append(navigation)

    return (
        types.InlineKeyboardMarkup(inline_keyboard=buttons),
        page,
        total_pages
    )


def card_detail_keyboard(card_index, page):
    cards = get_album_cards()
    buttons = []
    navigation = []

    if card_index > 0:
        navigation.append(
            types.InlineKeyboardButton(
                text="⬅️ Предыдущая",
                callback_data=f"album:detail:{card_index - 1}:{page}"
            )
        )

    if card_index < len(cards) - 1:
        navigation.append(
            types.InlineKeyboardButton(
                text="Следующая ➡️",
                callback_data=f"album:detail:{card_index + 1}:{page}"
            )
        )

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

    result = (
        "🃏 КОЛЛЕКЦИОННЫЙ АЛЬБОМ\n"
        "━━━━━━━━━━━━━━\n"
        "Нажми на карточку, чтобы посмотреть её изображение.\n\n"
    )

    start = page * CARDS_PER_PAGE

    for card in cards[start:start + CARDS_PER_PAGE]:
        amount = inventory.get(card["id"], 0)

        status = (
            f"✅ Есть: {amount} шт."
            if amount
            else "🔒 Пока не получена"
        )

        if card.get("limited") and not is_limited_available():
            status += " | ⌛ Событие завершено"

        result += (
            f"{card['emoji']} {card['name']} — {status}\n"
        )

    result += f"\n📄 Страница {page + 1}/{total_pages}"

    await target.answer(result, reply_markup=keyboard)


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

    result = (
        "🃏 КОЛЛЕКЦИОННЫЙ АЛЬБОМ\n"
        "━━━━━━━━━━━━━━\n\n"
    )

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
            result += (
                f"{emoji} {rarity}: {collected}/{total}\n"
            )

    result += (
        "\n━━━━━━━━━━━━━━\n"
        f"📊 Всего собрано: {total_collected}/{total_cards}\n\n"
        "Нажми кнопку ниже, чтобы открыть карточки."
    )

    keyboard = types.InlineKeyboardMarkup(
        inline_keyboard=[[
            types.InlineKeyboardButton(
                text="🖼 Открыть карточки",
                callback_data="album:page:0"
            )
        ]]
    )

    await message.answer(result, reply_markup=keyboard)


@dp.callback_query(F.data.startswith("album:"))
async def album_callback(callback: types.CallbackQuery):
    user_id = callback.from_user.id
    parts = callback.data.split(":")

    try:
        action = parts[1]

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

        if action == "view":
            card_id = parts[2]
            page = int(parts[3])

            cards = get_album_cards()

            card_index = next(
                (
                    i for i, card in enumerate(cards)
                    if card["id"] == card_id
                ),
                None
            )

            if card_index is None:
                await callback.answer(
                    "Эта карточка недоступна.",
                    show_alert=True
                )
                return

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

        odds = get_card_odds(card)

        if card.get("limited") and not is_limited_available():
            odds = "Событие завершено"

        caption = (
            f"{card['emoji']} {card['name']}\n"
            "━━━━━━━━━━━━━━\n"
            f"💎 Редкость: {card['rarity']}\n"
            f"🎲 Шанс: {odds}\n"
            f"📦 {ownership}\n"
            f"🃏 Карточка {card_index + 1}/{len(cards)}"
        )

        keyboard = card_detail_keyboard(card_index, page)

        await callback.answer()
        await callback.message.delete()

        image = card["image"]

        if image.startswith(("https://", "http://")):
            try:
                await callback.message.answer_photo(
                    photo=image,
                    caption=caption,
                    reply_markup=keyboard
                )
                return

            except Exception as e:
                logging.error(
                    f"Album card image error ({card['id']}): {e}"
                )

        await callback.message.answer(
            caption + "\n\n⚠️ Изображение пока не добавлено.",
            reply_markup=keyboard
        )

    except (ValueError, IndexError):
        await callback.answer(
            "Не удалось открыть карточку. Попробуй ещё раз.",
            show_alert=True
        )


# ==========================================
# 15. ПОМОЩЬ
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

        "🏆 ЭКОНОМИКА\n"
        "/top — таблица лидеров\n"
        "/candies — конфеты и очки\n"
        "/buyroll — купить попытку за конфеты\n"
        "/promo — активировать промокод\n\n"

        "🍔 ДРУГОЕ\n"
        "/start — приветствие\n"
        "/help — список команд\n"
        "/whatsnew — последние обновления\n\n"

        "━━━━━━━━━━━━━━\n"
        "Приятной игры! 🍔"
    )


# ==========================================
# 16. ПОСЛЕДНИЕ ОБНОВЛЕНИЯ
# ==========================================

@dp.message(Command("whatsnew"))
async def cmd_whatsnew(message: types.Message):
    await message.answer(
        "🎄 НОВОГОДНЕЕ ОБНОВЛЕНИЕ — ВЕРСИЯ 3.0\n"
        "━━━━━━━━━━━━━━\n\n"

        "🆕 ДОБАВЛЕНО:\n"
        "• 7 новых карточек\n"
        "• Глобальные объявления о секретках и лимитках\n"
        "• Шансы выпадения карточек\n"
        "• Система очков\n"
        "• Глобальная таблица лидеров /top\n"
        "• Конфеты за выбивание карточек\n"
        "• Покупка попытки за 500 конфет\n"
        "• Промокод NEWYEAR2027 на 3 попытки\n\n"

        "🔧 ИЗМЕНЕНО:\n"
        "• Кулдаун до 1 января — 4 часа\n"
        "• После 1 января — 6 часов\n"
        "• Повышены шансы легендарных, секретных и лимитированных карточек\n"
        "• Обновлён альбом карточек\n\n"

        "🍬 НАГРАДЫ:\n"
        "• Обычная — 5 конфет\n"
        "• Необычная — 10 конфет\n"
        "• Редкая — 25 конфет\n"
        "• Эпическая — 50 конфет\n"
        "• Легендарная — 100 конфет\n"
        "• Секретная — 250 конфет\n"
        "• Лимитка — 150 конфет\n\n"

        "━━━━━━━━━━━━━━\n"
        "Приятной игры и удачи с карточками! 🎄"
    )


# ==========================================
# 17. ЗАПУСК
# ==========================================

async def main():
    logging.basicConfig(level=logging.INFO)

    if "PASTE_YOUR_BOT_TOKEN" in TOKEN:
        raise RuntimeError(
            "Вставь токен бота в TOKEN или задай переменную BOT_TOKEN."
        )

    init_cards_db()

    await bot.set_my_commands([
        types.BotCommand(
            command="start",
            description="Запустить бота"
        ),
        types.BotCommand(
            command="roll",
            description="Выбить карточку"
        ),
        types.BotCommand(
            command="cards",
            description="Открыть альбом карточек"
        ),
        types.BotCommand(
            command="inventory",
            description="Посмотреть коллекцию"
        ),
        types.BotCommand(
            command="top",
            description="Таблица лидеров"
        ),
        types.BotCommand(
            command="candies",
            description="Конфеты и очки"
        ),
        types.BotCommand(
            command="buyroll",
            description="Купить дополнительную попытку"
        ),
        types.BotCommand(
            command="promo",
            description="Активировать промокод"
        ),
        types.BotCommand(
            command="help",
            description="Список команд"
        ),
        types.BotCommand(
            command="whatsnew",
            description="Последние обновления"
        )
    ])

    await bot.delete_webhook(drop_pending_updates=True)
    await dp.start_polling(bot)


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("Бот выключен")
