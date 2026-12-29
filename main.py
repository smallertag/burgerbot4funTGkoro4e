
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

TOKEN = os.getenv("BOT_TOKEN", "9140669630:AAG-dzTr5-VntMwj-1mqoI1YZoT7aehzhdc")  # Токен можно переопределить через BOT_TOKEN

bot = Bot(token=TOKEN)
dp = Dispatcher()

MOSCOW_TZ = timezone(timedelta(hours=3))
# В контейнере база лежит в /app/data, локально — рядом с main.py.
DB_NAME = os.getenv("DB_NAME") or ("/app/data/cards.db" if os.path.isdir("/app/data") else "cards.db")
BOT_LOCK = None

PROMO_CODES = {
    "NEWYEAR2027": {"rolls": 3, "active": False, "label": "Новогодний промокод"},
    "GIFT2027": {"rolls": 5, "active": True, "label": "Новогодняя щедрость"},
    "BACK": {
        "rolls": 5,
        "candies": 500,
        "roulette_spins": 2,
        "active": True,
        "label": "Возвращение",
    },
}
CANDY_ROLL_PRICE = 500
ROULETTE_COOLDOWN = 12 * 60 * 60
ROULETTE_PRICE = 300
# Сумма шансов = 100%. Божественная карточка: 0,1% на любую из двух.
ROULETTE_REWARDS = [
    (50, 20.0),
    (100, 20.0),
    (200, 20.0),
    (300, 10.0),
    (400, 10.0),
    (500, 10.0),
    (1000, 5.0),
    ("boost", 4.9),
    ("divine", 0.1),
]
ADMIN_IDS = {1841938493}  # Telegram ID администратора ДЕМЬЯН НЕ УДАЛЯЙ ПОЖАЛУЙСТА(((
DOUBLE_DROP_CHANCE = 0.005  # 0.5% шанс получить две карты за один ролл
BOOST_DROP_CHANCE = 0.03  # 3% шанс получить бустер за ролл
BOOST_TYPES = {
    "luck": {
        "name": "🍀 Удача ×2",
        "description": "Шанс карточек редкой редкости и выше ×2",
        "duration": 3 * 24 * 60 * 60,
    },
    "cooldown": {
        "name": "⏱ Быстрый кулдаун",
        "description": "Кулдаун ролла меньше на 1 час",
        "duration": 2 * 24 * 60 * 60,
    },
    "candy": {
        "name": "🍬 Двойные леденцы",
        "description": "Леденцы за карточки ×2",
        "duration": 24 * 60 * 60,
    },
}
INVENTORY_PER_PAGE = 8
ACHIEVEMENTS_EXCLUDED_FROM_PROGRESS = {"happy_new_year", "all_limited"}
ANNOUNCE_RARITIES = {"СЕКРЕТНАЯ", "БОЖЕСТВЕННАЯ"}
ANNOUNCE_LIMITED_MAX_CHANCE = 0.01  # лимитки реже 1% тоже идут в глобальные объявления
RARE_OR_HIGHER = {"Редкая", "Эпическая", "Легендарная", "СЕКРЕТНАЯ", "ЛИМИТКА", "БОЖЕСТВЕННАЯ"}
EPIC_OR_HIGHER = {"Эпическая", "Легендарная", "СЕКРЕТНАЯ", "ЛИМИТКА", "БОЖЕСТВЕННАЯ"}

NEW_YEAR = datetime(2027, 1, 1, 0, 0, 0, tzinfo=MOSCOW_TZ)


def current_cooldown(user_id=None):
    cooldown = 4 * 60 * 60 if datetime.now(MOSCOW_TZ) < NEW_YEAR else 6 * 60 * 60
    try:
        with db_connect() as conn:
            row = conn.execute("SELECT value FROM bot_settings WHERE setting='cooldown'").fetchone()
        if row and row[0] != "auto":
            cooldown = max(60, int(row[0]))
    except Exception:
        pass
    if user_id is not None and has_active_boost(user_id, "cooldown"):
        cooldown = max(60, cooldown - 3600)
    return cooldown


def currency_name():
    # До Нового 2027 года — новогодние леденцы, после — обычные монеты.
    if datetime.now(MOSCOW_TZ) < NEW_YEAR:
        return "новогодние леденцы"
    return "монеты"


def currency_name_for_amount():
    # Родительный падеж для фраз вроде «500 леденцов» / «500 монет».
    if "леденцы" in currency_name():
        return "новогодних леденцов"
    return "монет"


def currency_emoji():
    return "🍭" if "леденцы" in currency_name() else "🪙"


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
    },
    "БОЖЕСТВЕННАЯ": {
        "points": 100,
        "candies": 500
    }
}


# ==========================================
# 1. БУРГЕРЫ
# ==========================================

BURGER_IMAGES = [
    "https://i.ibb.co/Y7BMy096/image.jpg",
    "https://i.ibb.co/5xryV2B2/2.jpg",
    "https://i.ibb.co/9HLfg3MT/1.jpg"
]


@dp.message(Command("start"))
async def cmd_start(message: types.Message):
    currency = currency_name()
    await message.answer(
        "Привет! Я готов присылать бургеры и Соню. Просто напиши мне!\n\n"
        "🃏 Команды:\n"
        "/roll — выбить карточку\n"
        "/cards — посмотреть альбом\n"
        "/achievements — достижения\n"
        "/inventory — посмотреть коллекцию\n"
        "/tasks — задания\n"
        "/boosts — бустеры\n"
        "/roulette — рулетка раз в 12 часов\n"
        "/top — таблица лидеров\n"
        f"/candies — {currency} и очки\n"
        f"/buyroll — купить попытку за {currency}\n"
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
        "image": "https://i.ibb.co/1tD2L30g/burger-1.jpg"
    },
    {
        "id": "burger_2",
        "name": "Обычный бургер",
        "rarity": "Обычная",
        "emoji": "🍔",
        "weight": 16.67,
        "image": "https://i.ibb.co/jvygcvy5/engin-akyurt-burger-4165636-1920.jpg"
    },
    {
        "id": "burger_3",
        "name": "Чиизбургеер",
        "rarity": "Обычная",
        "emoji": "🍔",
        "weight": 16.67,
        "image": "https://i.ibb.co/C5p9sj0F/wikimediaimages-hamburger-2201744-1920.jpg"
    },
    {
        "id": "burger_13",
        "name": "Бургер с картошкой фриии",
        "rarity": "Обычная",
        "emoji": "🍔",
        "weight": 16.67,
        "image": "https://i.ibb.co/cSP7rwNv/fotorech-snack-2635035-1920.jpg"
    },

    # НЕОБЫЧНЫЕ

    {
        "id": "burger_4",
        "name": "Чикен-бургер",
        "rarity": "Необычная",
        "emoji": "🍗",
        "weight": 8.33,
        "image": "https://i.ibb.co/3LBPZSy/tehzeebkazmii-burger-10448255-1920.jpg"
    },
    {
        "id": "burger_5",
        "name": "Сочный бургер",
        "rarity": "Необычная",
        "emoji": "🍗",
        "weight": 8.33,
        "image": "https://i.ibb.co/mr3QbT2c/pngix-burger-10559506-1920.jpg"
    },
    {
        "id": "burger_6",
        "name": "Мини бургеры",
        "rarity": "Необычная",
        "emoji": "🍗",
        "weight": 8.33,
        "image": "https://i.ibb.co/5g3tqWs7/lorilorilo-burgers-6716291-1920.jpg"
    },
    {
        "id": "burger_14",
        "name": "Большие бургеры",
        "rarity": "Необычная",
        "emoji": "🍗",
        "weight": 8.33,
        "image": "https://i.ibb.co/C373vxFP/sstoyanov-burger-4953465-1920.jpg"
    },

    # РЕДКИЕ

    {
        "id": "burger_7",
        "name": "Двойной бургер",
        "rarity": "Редкая",
        "emoji": "🍔",
        "weight": 7.5,
        "image": "https://i.ibb.co/mrvTdZZ2/burger-3.jpg"
    },
    {
        "id": "burger_8",
        "name": "Большой сочный бургер",
        "rarity": "Редкая",
        "emoji": "💎",
        "weight": 7.5,
        "image": "https://i.ibb.co/v6TkW1vj/camilatpb-burger-9642130-1920.jpg"
    },
    {
        "id": "burger_15",
        "name": "Большой чииииизбургееер",
        "rarity": "Редкая",
        "emoji": "💎",
        "weight": 7.5,
        "image": "https://i.ibb.co/nqF2MSHc/jrmartins-hamburger-5630646-1920.jpg"
    },

    # ЭПИЧЕСКИЕ

    {
        "id": "burger_9",
        "name": "Золотой бургер",
        "rarity": "Эпическая",
        "emoji": "✨",
        "weight": 3.5,
        "image": "https://i.ibb.co/jvVGmvsB/burger-4.jpg"
    },
    {
        "id": "burger_10",
        "name": "Алмазный бургер",
        "rarity": "Эпическая",
        "emoji": "✨",
        "weight": 3.5,
        "image": "https://i.ibb.co/dJx9YnzS/f0fa56df-0cf8-4d2f-a2f1-4b749674cedd.png"
    },
    {
        "id": "burger_16",
        "name": "Эмеральдный бургер",
        "rarity": "Эпическая",
        "emoji": "✨",
        "weight": 3.5,
        "image": "https://i.ibb.co/RkJMS6r4/34d5c593-d769-4d3e-9c8e-dff59e73a751.png"
    },

    # ЛЕГЕНДАРНЫЕ

    {
        "id": "burger_11",
        "name": "Мистический бургер",
        "rarity": "Легендарная",
        "emoji": "🔥",
        "weight": 1.5,
        "image": "https://raw.githubusercontent.com/smallertag/burgerbot4funTGkoro4e/main/card_images/mystic_burger.jpg"
    },
    {
        "id": "burger_12",
        "name": "Лавовый бургер",
        "rarity": "Легендарная",
        "emoji": "🔥",
        "weight": 1.5,
        "image": "https://i.ibb.co/vChhyZKt/b092e5b2-9d0e-494e-84cb-1ac367b636c9.png"
    },
    {
        "id": "burger_17",
        "name": "Водяной бургер",
        "rarity": "Легендарная",
        "emoji": "🔥",
        "weight": 1.5,
        "image": "https://i.ibb.co/3mt0gdW7/d93a6a5f-59f1-4948-a166-09f8d9908f4d.png"
    },

    # СЕКРЕТНЫЕ

    {
        "id": "sonya",
        "name": "Соня",
        "rarity": "СЕКРЕТНАЯ",
        "emoji": "👑",
        "weight": 0.8,
        "image": "https://i.ibb.co/cSN3fmy5/photo-2026-11-29-19-33-5.jpg"
    },
    {
        "id": "secret_2",
        "name": "Андрей в ГТА 6",
        "rarity": "СЕКРЕТНАЯ",
        "emoji": "👑",
        "weight": 0.8,
        "image": "https://i.ibb.co/FktHkBcd/photo-2026-11-29-19-32-42.jpg"
    },
    {
        "id": "secret_3",
        "name": "Каспер бургееер. мяу",
        "rarity": "СЕКРЕТНАЯ",
        "emoji": "👑",
        "weight": 0.8,
        "image": "https://i.ibb.co/N2dTjdzK/photo-2026-12-03-20-52-23.jpg"
    },

    # БОЖЕСТВЕННАЯ — два слота
    {
        "id": "divine_burger",
        "name": "Бублик с колбасой. (я был голоден)",
        "rarity": "БОЖЕСТВЕННАЯ",
        "emoji": "🌌",
        "weight": 0.02,
        "image": "https://i.ibb.co/sv5nfGpN/photo-2026-12-05-12-16-01.jpg"
    },
    {
        "id": "divine_burger_2",
        "name": "Кирилл и Каспер",
        "rarity": "БОЖЕСТВЕННАЯ",
        "emoji": "🌌",
        "weight": 0.02,
        "image": "https://i.ibb.co/6cPb3z7F/photo-2026-12-05-19-12-21.jpg"
    },

    # ЛИМИТКИ 27 ГОДА — это НЕ отдельная редкость.
    # Все карточки ниже входят в обычную редкость "ЛИМИТКА"
    # и доступны только до 1 января 2027 года (NEW_YEAR).
    {
        "id": "new_year_2027",
        "name": "Лимитка 27 года: Новогодний стол",
        "rarity": "ЛИМИТКА",
        "emoji": "🎄",
        "weight": 1.5,
        "image": "https://i.ibb.co/sdpKCpV4/photo-2026-12-03-20-56-15.jpg",
        "limited": True
    },
    {
        "id": "limited_2",
        "name": "Лимитка 27 года: Пельмени и оливье",
        "rarity": "ЛИМИТКА",
        "emoji": "🎄",
        "weight": 1.5,
        "image": "https://i.ibb.co/rRCzk1tB/photo-2026-12-05-12-42-54.jpg",
        "limited": True
    },
    # Добавь ссылки на изображения вместо пустых строк, когда подготовишь картинки.
    {
        "id": "ny27_common_1",
        "name": "Лимитка 27 года: Мандариновый бургер",
        "rarity": "ЛИМИТКА",
        "emoji": "🍭",
        "weight": 16.67,
        "image": "https://raw.githubusercontent.com/smallertag/burgerbot4funTGkoro4e/main/card_images/mandarin_burger.jpg",
        "limited": True
    },
    {
        "id": "ny27_common_2",
        "name": "Лимитка 27 года: Снежный бургер",
        "rarity": "ЛИМИТКА",
        "emoji": "🍭",
        "weight": 16.67,
        "image": "https://res.cloudinary.com/n5grbdke/image/upload/f_auto,q_auto/photo_2026-12-05_03-33-09",
        "limited": True
    },
    {
        "id": "ny27_rare_1",
        "name": "Лимитка 27 года: Праздничный бургер",
        "rarity": "ЛИМИТКА",
        "emoji": "🍭",
        "weight": 7.5,
        "image": "https://res.cloudinary.com/n5grbdke/image/upload/f_auto,q_auto/photo_2026-12-05_03-33-13",
        "limited": True
    },
    {
        "id": "ny27_rare_2",
        "name": "Лимитка 27 года: Северное сияние",
        "rarity": "ЛИМИТКА",
        "emoji": "🍭",
        "weight": 7.5,
        "image": "https://res.cloudinary.com/n5grbdke/image/upload/f_auto,q_auto/photo_2026-12-05_03-33-16",
        "limited": True
    },
    {
        "id": "ny27_epic",
        "name": "Лимитка 27 года: Золотая ёлка",
        "rarity": "ЛИМИТКА",
        "emoji": "🍭",
        "weight": 3.5,
        "image": "https://res.cloudinary.com/n5grbdke/image/upload/f_auto,q_auto/photo_2026-12-05_03-33-19",
        "limited": True
    },
    {
        "id": "ny27_legendary",
        "name": "Лимитка 27 года: Королевский праздник",
        "rarity": "ЛИМИТКА",
        "emoji": "🍭",
        "weight": 1.5,
        "image": "https://i.ibb.co/4ydwGWp/photo-2026-12-05-03-33-23.jpg",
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
    total_weight = sum(get_effective_weight(c) for c in available)
    weight = get_effective_weight(card)
    if card not in available or total_weight <= 0:
        return "Недоступна"
    chance = weight / total_weight
    percent = chance * 100
    denominator = max(1, round(1 / chance))
    return f"≈ 1 из {denominator} ({percent:.3f}%)"


def get_random_card(user_id=None):
    available = get_available_cards()
    luck = user_id is not None and has_active_boost(user_id, "luck")
    weights = []
    for card in available:
        weight = get_effective_weight(card)
        if luck and card["rarity"] in RARE_OR_HIGHER:
            weight *= 2
        weights.append(weight)

    return random.choices(available, weights=weights, k=1)[0]


# ==========================================
# 6. БАЗА ДАННЫХ
# ==========================================

def acquire_instance_lock():
    """Не даёт запустить два локальных экземпляра бота одновременно."""
    lock_path = f"{DB_NAME}.lock"
    try:
        lock_file = open(lock_path, "a+")
    except OSError as exc:
        logging.warning("Не удалось открыть lock-файл %s: %s", lock_path, exc)
        return None

    try:
        if os.name == "nt":
            import msvcrt
            lock_file.seek(0)
            lock_file.write("lock")
            lock_file.flush()
            lock_file.seek(0)
            msvcrt.locking(lock_file.fileno(), msvcrt.LK_NBLCK, 1)
        else:
            import fcntl
            fcntl.flock(lock_file.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError as exc:
        lock_file.close()
        raise RuntimeError(
            "Бот уже запущен в другом окне или процессе. "
            "Закрой второй экземпляр и запусти снова."
        ) from exc

    return lock_file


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

        # Дополнительные таблицы обновления 3.5
        conn.execute("""CREATE TABLE IF NOT EXISTS achievements (
            user_id INTEGER, achievement_id TEXT, earned_at INTEGER,
            PRIMARY KEY(user_id, achievement_id))""")
        conn.execute("""CREATE TABLE IF NOT EXISTS user_progress (
            user_id INTEGER PRIMARY KEY, total_rolls INTEGER DEFAULT 0,
            candies_spent INTEGER DEFAULT 0, common_streak INTEGER DEFAULT 0,
            high_streak INTEGER DEFAULT 0, rolls_since_secret INTEGER DEFAULT 0)""")
        conn.execute("""CREATE TABLE IF NOT EXISTS admin_users (
            user_id INTEGER PRIMARY KEY)""")
        conn.execute("""CREATE TABLE IF NOT EXISTS bot_settings (
            setting TEXT PRIMARY KEY, value TEXT)""")
        # Таблицы обновления 4.0
        conn.execute("""CREATE TABLE IF NOT EXISTS user_tasks (
            user_id INTEGER, period TEXT, slot INTEGER, template_id TEXT,
            title TEXT, metric TEXT, target INTEGER, reward INTEGER,
            progress INTEGER DEFAULT 0, claimed INTEGER DEFAULT 0,
            PRIMARY KEY (user_id, period, slot))""")
        conn.execute("""CREATE TABLE IF NOT EXISTS user_boosts (
            id INTEGER PRIMARY KEY AUTOINCREMENT, user_id INTEGER,
            boost_type TEXT, obtained_at INTEGER,
            activated_at INTEGER, expires_at INTEGER)""")
        # Отдельная история бесплатной и бонусных прокруток рулетки.
        conn.execute("""CREATE TABLE IF NOT EXISTS roulette_data (
            user_id INTEGER PRIMARY KEY,
            last_spin INTEGER DEFAULT 0,
            bonus_spins INTEGER DEFAULT 0
        )""")
        # Миграция старой базы без удаления коллекций и статистики
        columns = {row[1] for row in conn.execute("PRAGMA table_info(user_stats)")}
        for column, definition in (
            ("username", "TEXT"), ("full_name", "TEXT"),
            ("free_rolls", "INTEGER DEFAULT 0")
        ):
            if column not in columns:
                conn.execute(f"ALTER TABLE user_stats ADD COLUMN {column} {definition}")

        # В старых версиях known_chats была без chat_title.
        chat_columns = {row[1] for row in conn.execute("PRAGMA table_info(known_chats)")}
        for column, definition in (("chat_type", "TEXT"), ("chat_title", "TEXT")):
            if column not in chat_columns:
                conn.execute(f"ALTER TABLE known_chats ADD COLUMN {column} {definition}")

        for admin_id in ADMIN_IDS:
            conn.execute("INSERT OR IGNORE INTO admin_users(user_id) VALUES (?)", (admin_id,))
        conn.execute("INSERT OR IGNORE INTO bot_settings(setting, value) VALUES ('cooldown', 'auto')")
        conn.execute("INSERT OR IGNORE INTO bot_settings(setting, value) VALUES ('double_drop', '0.005')")
        # Один раз сбрасываем старые задания после переработки экономики 4.0
        task_version_row = conn.execute(
            "SELECT value FROM bot_settings WHERE setting='task_version'"
        ).fetchone()
        try:
            task_version = int(task_version_row[0]) if task_version_row else 0
        except (TypeError, ValueError):
            task_version = 0
        if task_version < 2:
            conn.execute("DELETE FROM user_tasks")
            conn.execute(
                "INSERT OR REPLACE INTO bot_settings(setting, value) VALUES ('task_version', '2')"
            )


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


def get_reward(user_id, rarity):
    reward = REWARDS.get(rarity, {"points": 100, "candies": 500})
    candies = reward["candies"]
    if has_active_boost(user_id, "candy"):
        candies *= 2
    return {"points": reward["points"], "candies": candies}


def add_rewards(user_id, rarity):
    reward = get_reward(user_id, rarity)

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

    return current_cooldown(user_id) - (now - last_roll)


# ==========================================
# 6.5 БУСТЫ И ЗАДАНИЯ
# ==========================================

def has_active_boost(user_id, boost_type):
    now = int(datetime.now(timezone.utc).timestamp())
    with db_connect() as conn:
        row = conn.execute(
            """SELECT 1 FROM user_boosts
               WHERE user_id=? AND boost_type=?
                 AND activated_at IS NOT NULL AND expires_at > ?
               LIMIT 1""",
            (user_id, boost_type, now)
        ).fetchone()
    return row is not None


def add_boost(user_id, boost_type):
    with db_connect() as conn:
        conn.execute(
            "INSERT INTO user_boosts(user_id, boost_type, obtained_at) VALUES (?, ?, ?)",
            (user_id, boost_type, int(datetime.now(timezone.utc).timestamp()))
        )


def activate_boost(user_id, boost_id):
    now = int(datetime.now(timezone.utc).timestamp())
    with db_connect() as conn:
        row = conn.execute(
            "SELECT boost_type, activated_at FROM user_boosts WHERE id=? AND user_id=?",
            (boost_id, user_id)
        ).fetchone()
        if not row:
            return None
        boost_type, activated_at = row
        if activated_at is not None:
            return None
        info = BOOST_TYPES.get(boost_type)
        if not info:
            return None
        conn.execute(
            "UPDATE user_boosts SET activated_at=?, expires_at=? WHERE id=? AND user_id=?",
            (now, now + info["duration"], boost_id, user_id)
        )
    return boost_type


def format_duration(seconds):
    seconds = max(0, int(seconds))
    days, rem = divmod(seconds, 86400)
    hours, rem = divmod(rem, 3600)
    minutes = rem // 60
    parts = []
    if days:
        parts.append(f"{days}д")
    if hours:
        parts.append(f"{hours}ч")
    if minutes and not days:
        parts.append(f"{minutes}м")
    return " ".join(parts) if parts else "меньше минуты"


def render_boosts(user_id):
    now = int(datetime.now(timezone.utc).timestamp())
    with db_connect() as conn:
        inactive = conn.execute(
            """SELECT id, boost_type FROM user_boosts
               WHERE user_id=? AND activated_at IS NULL
               ORDER BY id""",
            (user_id,)
        ).fetchall()
        active = conn.execute(
            """SELECT boost_type, expires_at FROM user_boosts
               WHERE user_id=? AND activated_at IS NOT NULL AND expires_at > ?
               ORDER BY expires_at""",
            (user_id, now)
        ).fetchall()

    lines = ["🎁 БУСТЫ", "━━━━━━━━━━━━━━", ""]
    rows = []
    if not inactive and not active:
        lines.append("У тебя пока нет бустеров.")
        lines.append("Крути /roll — шанс выбить бустер 3%.")
    else:
        if inactive:
            lines.append("📦 Неактивные:")
            for boost_id, boost_type in inactive:
                info = BOOST_TYPES.get(boost_type)
                if not info:
                    continue
                lines.append(f"• {info['name']} — {info['description']}")
                rows.append([types.InlineKeyboardButton(
                    text=f"Активировать {info['name']}",
                    callback_data=f"boost:activate:{boost_id}:{user_id}"
                )])
            lines.append("")
        if active:
            lines.append("✅ Активные:")
            for boost_type, expires_at in active:
                info = BOOST_TYPES.get(boost_type)
                if not info:
                    continue
                lines.append(
                    f"• {info['name']} — ещё {format_duration(expires_at - now)}"
                )
            lines.append("")
    rows.append([types.InlineKeyboardButton(
        text="🔄 Обновить",
        callback_data=f"boost:refresh:{user_id}"
    )])
    return "\n".join(lines), types.InlineKeyboardMarkup(inline_keyboard=rows)


TASK_TEMPLATES = {
    "easy": [
        {"id": "easy_rolls_3", "title": "Сделай 3 ролла", "metric": "rolls", "target": 3},
        {"id": "easy_rolls_5", "title": "Сделай 5 роллов", "metric": "rolls", "target": 5},
        {"id": "easy_cards_3", "title": "Выбей 3 карточки", "metric": "cards", "target": 3},
        {"id": "easy_cards_5", "title": "Выбей 5 карточек", "metric": "cards", "target": 5},
        {"id": "easy_rare_1", "title": "Выбей карточку редкости Редкая или выше", "metric": "rare_cards", "target": 1},
    ],
    "hard": [
        {"id": "hard_rolls_6", "title": "Сделай 6 роллов", "metric": "rolls", "target": 6},
        {"id": "hard_cards_5", "title": "Выбей 5 карточек", "metric": "cards", "target": 5},
        {"id": "hard_rare_2", "title": "Выбей 2 карточки редкости Редкая или выше", "metric": "rare_cards", "target": 2},
        {"id": "hard_rare_3", "title": "Выбей 3 карточки редкости Редкая или выше", "metric": "rare_cards", "target": 3},
        {"id": "hard_epic_1", "title": "Выбей карточку редкости Эпическая или выше", "metric": "epic_cards", "target": 1},
    ],
    "very_hard": [
        {"id": "very_rare_4", "title": "Выбей 4 карточки редкости Редкая или выше", "metric": "rare_cards", "target": 4},
        {"id": "very_rare_5", "title": "Выбей 5 карточек редкости Редкая или выше", "metric": "rare_cards", "target": 5},
        {"id": "very_epic_2", "title": "Выбей 2 карточки редкости Эпическая или выше", "metric": "epic_cards", "target": 2},
        {"id": "very_epic_3", "title": "Выбей 3 карточки редкости Эпическая или выше", "metric": "epic_cards", "target": 3},
        {"id": "very_limited_1", "title": "Выбей лимитированную карточку", "metric": "limited_cards", "target": 1},
    ],
    "weekly": [
        {"id": "weekly_rolls_30", "title": "Сделай 30 роллов за неделю", "metric": "rolls", "target": 30},
        {"id": "weekly_cards_20", "title": "Выбей 20 карточек за неделю", "metric": "cards", "target": 20},
        {"id": "weekly_rare_10", "title": "Выбей 10 карточек редкости Редкая или выше за неделю", "metric": "rare_cards", "target": 10},
        {"id": "weekly_epic_5", "title": "Выбей 5 карточек редкости Эпическая или выше за неделю", "metric": "epic_cards", "target": 5},
        {"id": "weekly_limited_3", "title": "Выбей 3 лимитированные карточки за неделю", "metric": "limited_cards", "target": 3},
    ],
}
TASK_REWARDS = {
    "easy": 100,
    "hard": 200,
    "very_hard": 350,
    "weekly": 500,
}


def current_task_periods():
    now = datetime.now(MOSCOW_TZ)
    daily = now.date().isoformat()
    iso = now.isocalendar()
    weekly = f"{iso.year}-W{iso.week:02d}"
    return daily, weekly


def ensure_tasks(user_id):
    daily, weekly = current_task_periods()
    with db_connect() as conn:
        for slot, difficulty in enumerate(("easy", "hard", "very_hard")):
            exists = conn.execute(
                "SELECT 1 FROM user_tasks WHERE user_id=? AND period=? AND slot=?",
                (user_id, daily, slot)
            ).fetchone()
            if exists:
                continue
            template = random.choice(TASK_TEMPLATES[difficulty])
            conn.execute(
                """INSERT OR IGNORE INTO user_tasks
                   (user_id, period, slot, template_id, title, metric, target, reward)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
                (
                    user_id, daily, slot, template["id"], template["title"],
                    template["metric"], template["target"], TASK_REWARDS[difficulty]
                )
            )
        exists = conn.execute(
            "SELECT 1 FROM user_tasks WHERE user_id=? AND period=? AND slot=0",
            (user_id, weekly)
        ).fetchone()
        if not exists:
            template = random.choice(TASK_TEMPLATES["weekly"])
            conn.execute(
                """INSERT OR IGNORE INTO user_tasks
                   (user_id, period, slot, template_id, title, metric, target, reward)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
                (
                    user_id, weekly, 0, template["id"], template["title"],
                    template["metric"], template["target"], TASK_REWARDS["weekly"]
                )
            )


def update_task_progress(user_id, metric, amount=1):
    ensure_tasks(user_id)
    daily, weekly = current_task_periods()
    with db_connect() as conn:
        conn.execute(
            """UPDATE user_tasks
               SET progress = MIN(progress + ?, target)
               WHERE user_id=? AND metric=? AND claimed=0 AND period IN (?, ?)""",
            (amount, user_id, metric, daily, weekly)
        )


def render_tasks(user_id):
    ensure_tasks(user_id)
    daily, weekly = current_task_periods()
    with db_connect() as conn:
        daily_rows = conn.execute(
            """SELECT slot, title, target, reward, progress, claimed
               FROM user_tasks WHERE user_id=? AND period=? ORDER BY slot""",
            (user_id, daily)
        ).fetchall()
        weekly_rows = conn.execute(
            """SELECT slot, title, target, reward, progress, claimed
               FROM user_tasks WHERE user_id=? AND period=? ORDER BY slot""",
            (user_id, weekly)
        ).fetchall()

    lines = ["🎯 ЗАДАНИЯ", "━━━━━━━━━━━━━━", "", "📅 ЕЖЕДНЕВНЫЕ:"]
    rows = []
    for period, tasks in ((daily, daily_rows), (weekly, weekly_rows)):
        if period == weekly:
            lines += ["", "🗓 ЕЖЕНЕДЕЛЬНОЕ:"]
        for slot, title, target, reward, progress, claimed in tasks:
            progress = min(progress, target)
            status = "✅" if progress >= target else "⏳"
            suffix = " · получено" if claimed else ""
            lines.append(
                f"{status} {title} — {progress}/{target} · "
                f"{reward} {currency_emoji()}{suffix}"
            )
            if progress >= target and not claimed:
                rows.append([types.InlineKeyboardButton(
                    text=f"🎁 Забрать {reward}",
                    callback_data=f"task:claim:{period}:{slot}:{user_id}"
                )])
    lines += ["", "Выполняй задания и забирай награды."]
    rows.append([types.InlineKeyboardButton(
        text="🔄 Обновить",
        callback_data=f"task:refresh:{user_id}"
    )])
    return "\n".join(lines), types.InlineKeyboardMarkup(inline_keyboard=rows)


# ==========================================
# 7. ГЛОБАЛЬНОЕ ОБЪЯВЛЕНИЕ
# ==========================================

def is_really_rare_card(card):
    """Объявляем только божественные, секретные и реально редкие лимитки."""
    if card["rarity"] in ANNOUNCE_RARITIES:
        return True
    if card["rarity"] != "ЛИМИТКА":
        return False

    available = get_available_cards()
    if card not in available:
        return False

    total_weight = sum(get_effective_weight(c) for c in available)
    if total_weight <= 0:
        return False

    chance = get_effective_weight(card) / total_weight
    return chance <= ANNOUNCE_LIMITED_MAX_CHANCE


async def broadcast_rare_card(user, card):
    if not is_really_rare_card(card):
        return

    username = (
        user.username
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

def get_effective_weight(card):
    try:
        with db_connect() as conn:
            row = conn.execute("SELECT value FROM bot_settings WHERE setting=?", (f"weight:{card['id']}",)).fetchone()
        return max(0.0001, float(row[0])) if row else float(card["weight"])
    except Exception:
        return float(card["weight"])


def award_achievement(user_id, achievement_id):
    with db_connect() as conn:
        cur = conn.execute(
            "INSERT OR IGNORE INTO achievements(user_id, achievement_id, earned_at) VALUES (?, ?, ?)",
            (user_id, achievement_id, int(datetime.now(timezone.utc).timestamp()))
        )
        return cur.rowcount > 0


ACHIEVEMENTS = [
    ("rumor", "IT'S JUST A RUMOR", "Выбить карточку божественной редкости", True),
    ("full_roster", "FULL ROSTER", "Собрать все обычные карточки, кроме лимиток", True),
    ("better_luck", "BETTER LUCK NEXT TIME", "Выбить три обычные карточки подряд", True),
    ("triple", "OHH BABY A TRIPLE", "Выбить три особые (будь то лимитка,божественная или секретная карточка) карточки подряд", True),
    ("luck_draw", "LUCK OF THE DRAW", "Выбить любую лимитированную карточку", True),
    ("spender", "LITTLE SPENDER", "Потратить 2000 {currency_amount} за всё время", True),
    ("at_what_cost", "AT WHAT COST", "После 10 неудачных роллов выбить секретную карточку", True),
    ("happy_new_year", "HAPPY NEW YEAR", "Выбить новогоднюю лимитку", False),
    ("all_limited", "WHO THE HELL ARE YOU?", "Собрать все лимитированные карточки", False),
]


def achievement_info(achievement_id):
    for aid, title, description, counts in ACHIEVEMENTS:
        if aid == achievement_id:
            return title, description, counts
    return None


async def notify_new_achievements(message, achievement_ids):
    unique_ids = list(dict.fromkeys(achievement_ids or []))
    if not unique_ids:
        return
    currency_amount = currency_name_for_amount()
    lines = []
    for achievement_id in unique_ids:
        info = achievement_info(achievement_id)
        if not info:
            continue
        title, description, counts = info
        description = description.replace("{currency_amount}", currency_amount)
        suffix = "" if counts else " · сезонное"
        lines.append(f"• {title}{suffix}\n  {description}")
    if not lines:
        return
    header = "🏆 НОВАЯ АЧИВКА!" if len(lines) == 1 else "🏆 НОВЫЕ АЧИВКИ!"
    await message.answer(
        f"{header}\n"
        "━━━━━━━━━━━━━━\n\n"
        + "\n\n".join(lines)
        + "\n\nПосмотреть все: /achievements"
    )


def check_collection_achievements(user_id):
    new_achievements = []
    inv = get_inventory(user_id)
    # Божественная карточка не входит в обычный ростер — она для отдельной ачивки.
    normal_cards = [
        c for c in CARDS
        if not c.get("limited") and c["rarity"] != "БОЖЕСТВЕННАЯ"
    ]
    if normal_cards and all(inv.get(c["id"], 0) > 0 for c in normal_cards):
        if award_achievement(user_id, "full_roster"):
            new_achievements.append("full_roster")
    limited = [c for c in CARDS if c.get("limited")]
    if limited and all(inv.get(c["id"], 0) > 0 for c in limited):
        if award_achievement(user_id, "all_limited"):
            new_achievements.append("all_limited")
    return new_achievements


def update_roll_progress(user_id, card, count_spin=True):
    new_achievements = []
    with db_connect() as conn:
        conn.execute("INSERT OR IGNORE INTO user_progress(user_id) VALUES (?)", (user_id,))
        row = conn.execute("""SELECT total_rolls, common_streak, high_streak, rolls_since_secret
                              FROM user_progress WHERE user_id=?""", (user_id,)).fetchone()
        total, common_streak, high_streak, since_secret = row
        if count_spin:
            total += 1
        common_streak = common_streak + 1 if card["rarity"] == "Обычная" else 0
        high_rarities = {"Легендарная", "СЕКРЕТНАЯ", "ЛИМИТКА", "БОЖЕСТВЕННАЯ"}
        high_streak = high_streak + 1 if card["rarity"] in high_rarities else 0
        since_secret = 0 if card["rarity"] == "СЕКРЕТНАЯ" else since_secret + 1
        conn.execute("""UPDATE user_progress SET total_rolls=?, common_streak=?,
                        high_streak=?, rolls_since_secret=? WHERE user_id=?""",
                     (total, common_streak, high_streak, since_secret, user_id))
    if card["rarity"] == "БОЖЕСТВЕННАЯ":
        if award_achievement(user_id, "rumor"):
            new_achievements.append("rumor")
    if common_streak >= 3:
        if award_achievement(user_id, "better_luck"):
            new_achievements.append("better_luck")
    if high_streak >= 3:
        if award_achievement(user_id, "triple"):
            new_achievements.append("triple")
    if card.get("limited"):
        if award_achievement(user_id, "luck_draw"):
            new_achievements.append("luck_draw")
        if card["id"].startswith("ny27_") or card["id"] in {"new_year_2027", "limited_2"}:
            if award_achievement(user_id, "happy_new_year"):
                new_achievements.append("happy_new_year")
    if card["rarity"] == "СЕКРЕТНАЯ" and total >= 10:
        if award_achievement(user_id, "at_what_cost"):
            new_achievements.append("at_what_cost")
    new_achievements.extend(check_collection_achievements(user_id))
    return list(dict.fromkeys(new_achievements))


@dp.message(Command("tasks"))
async def cmd_tasks(message: types.Message):
    text, keyboard = render_tasks(message.from_user.id)
    await message.answer(text, reply_markup=keyboard)


@dp.callback_query(F.data.startswith("task:"))
async def task_callback(callback: types.CallbackQuery):
    parts = callback.data.split(":")
    if len(parts) < 3:
        await callback.answer("Кнопка устарела.", show_alert=True)
        return
    try:
        owner_id = int(parts[-1])
    except (ValueError, IndexError):
        await callback.answer("Некорректная кнопка.", show_alert=True)
        return
    if callback.from_user.id != owner_id:
        await callback.answer("Это меню открыл не ты 🙂", show_alert=True)
        return
    if parts[1] == "refresh":
        text, keyboard = render_tasks(owner_id)
        try:
            await callback.message.edit_text(text, reply_markup=keyboard)
        except Exception:
            pass
        await callback.answer()
        return
    if parts[1] == "claim":
        if len(parts) != 5:
            await callback.answer("Некорректная кнопка.", show_alert=True)
            return
        period = parts[2]
        try:
            slot = int(parts[3])
        except ValueError:
            await callback.answer("Некорректная кнопка.", show_alert=True)
            return
        daily, weekly = current_task_periods()
        if period not in (daily, weekly):
            await callback.answer("Задание уже неактуально.", show_alert=True)
            text, keyboard = render_tasks(owner_id)
            try:
                await callback.message.edit_text(text, reply_markup=keyboard)
            except Exception:
                pass
            return
        with db_connect() as conn:
            row = conn.execute(
                """SELECT reward, progress, target, claimed
                   FROM user_tasks WHERE user_id=? AND period=? AND slot=?""",
                (owner_id, period, slot)
            ).fetchone()
            if not row:
                await callback.answer("Задание не найдено.", show_alert=True)
                return
            reward, progress, target, claimed = row
            if claimed:
                await callback.answer("Награда уже получена.", show_alert=True)
            elif progress < target:
                await callback.answer("Задание ещё не выполнено.", show_alert=True)
            else:
                cur = conn.execute(
                    """UPDATE user_tasks SET claimed=1
                       WHERE user_id=? AND period=? AND slot=?
                         AND claimed=0 AND progress>=target""",
                    (owner_id, period, slot)
                )
                if cur.rowcount:
                    conn.execute(
                        "INSERT OR IGNORE INTO user_stats(user_id) VALUES (?)",
                        (owner_id,)
                    )
                    conn.execute(
                        "UPDATE user_stats SET candies=candies+? WHERE user_id=?",
                        (reward, owner_id)
                    )
                    await callback.answer(f"Получено: {reward} {currency_emoji()}")
                else:
                    await callback.answer("Награда уже получена.", show_alert=True)
        text, keyboard = render_tasks(owner_id)
        try:
            await callback.message.edit_text(text, reply_markup=keyboard)
        except Exception:
            pass
        return
    await callback.answer()


@dp.message(Command("boosts"))
async def cmd_boosts(message: types.Message):
    text, keyboard = render_boosts(message.from_user.id)
    await message.answer(text, reply_markup=keyboard)


@dp.callback_query(F.data.startswith("boost:"))
async def boost_callback(callback: types.CallbackQuery):
    parts = callback.data.split(":")
    if len(parts) < 3:
        await callback.answer("Кнопка устарела.", show_alert=True)
        return
    try:
        owner_id = int(parts[-1])
    except (ValueError, IndexError):
        await callback.answer("Некорректная кнопка.", show_alert=True)
        return
    if callback.from_user.id != owner_id:
        await callback.answer("Это меню открыл не ты 🙂", show_alert=True)
        return
    if parts[1] == "refresh":
        text, keyboard = render_boosts(owner_id)
        try:
            await callback.message.edit_text(text, reply_markup=keyboard)
        except Exception:
            pass
        await callback.answer()
        return
    if parts[1] == "activate":
        if len(parts) != 4:
            await callback.answer("Некорректная кнопка.", show_alert=True)
            return
        try:
            boost_id = int(parts[2])
        except ValueError:
            await callback.answer("Некорректная кнопка.", show_alert=True)
            return
        boost_type = activate_boost(owner_id, boost_id)
        if boost_type is None:
            await callback.answer(
                "Этот бустер уже активирован или не найден.",
                show_alert=True
            )
        else:
            await callback.answer(
                f"Бустер активирован: {BOOST_TYPES[boost_type]['name']}"
            )
        text, keyboard = render_boosts(owner_id)
        try:
            await callback.message.edit_text(text, reply_markup=keyboard)
        except Exception:
            pass
        return
    await callback.answer()


# ==========================================
# 8. 🎰 РУЛЕТКА
# ==========================================

def get_roulette_data(user_id):
    with db_connect() as conn:
        conn.execute("""
            INSERT OR IGNORE INTO roulette_data (user_id, last_spin, bonus_spins)
            VALUES (?, 0, 0)
        """, (user_id,))
        row = conn.execute(
            "SELECT last_spin, bonus_spins FROM roulette_data WHERE user_id=?",
            (user_id,)
        ).fetchone()
    return {"last_spin": int(row[0] or 0), "bonus_spins": int(row[1] or 0)}


def get_roulette_remaining(user_id):
    data = get_roulette_data(user_id)
    now = int(datetime.now(timezone.utc).timestamp())
    return max(0, ROULETTE_COOLDOWN - (now - data["last_spin"]))


def render_roulette(user_id):
    data = get_roulette_data(user_id)
    stats = get_user_stats(user_id)
    remaining = get_roulette_remaining(user_id)
    currency = currency_name_for_amount()
    emoji = currency_emoji()

    lines = [
        "🎰 РУЛЕТКА",
        "━━━━━━━━━━━━━━",
        "",
        f"{emoji} Твои средства: {stats['candies']} {currency}",
        f"🎟 Бонусные прокрутки: {data['bonus_spins']}",
        "",
        "🎁 ВОЗМОЖНЫЕ НАГРАДЫ:",
        "",
        "🍬 50 / 100 / 200 конфет — 60%",
        "🍬 300 / 400 / 500 конфет — 30%",
        "💰 1000 конфет — 5%",
        "🎁 Случайный бустер — 4,9%",
        "🌌 Божественная карточка — 0,1%",
        "",
        "━━━━━━━━━━━━━━",
    ]
    buttons = []

    if data["bonus_spins"] > 0:
        lines += ["", "🎟 У тебя есть бонусная прокрутка!"]
        buttons.append([types.InlineKeyboardButton(
            text="🎰 Использовать бонусную прокрутку",
            callback_data=f"roulette:spin:{user_id}"
        )])
    elif remaining <= 0:
        lines += ["", "✅ Бесплатная прокрутка доступна!"]
        buttons.append([types.InlineKeyboardButton(
            text="🎰 КРУТИТЬ РУЛЕТКУ",
            callback_data=f"roulette:spin:{user_id}"
        )])
    else:
        hours = remaining // 3600
        minutes = (remaining % 3600) // 60
        seconds = remaining % 60
        lines += ["", "⏳ Бесплатная прокрутка через:",
                  f"{hours} ч. {minutes} мин. {seconds} сек."]
        if stats["candies"] >= ROULETTE_PRICE:
            buttons.append([types.InlineKeyboardButton(
                text=f"🍬 Купить прокрутку за {ROULETTE_PRICE}",
                callback_data=f"roulette:buy:{user_id}"
            )])

    buttons.append([types.InlineKeyboardButton(
        text="🔄 Обновить", callback_data=f"roulette:refresh:{user_id}"
    )])
    return "\n".join(lines), types.InlineKeyboardMarkup(inline_keyboard=buttons)


def take_roulette_spin(user_id, paid=False):
    """Атомарно списывает покупку или отмечает использованную прокрутку."""
    now = int(datetime.now(timezone.utc).timestamp())
    with db_connect() as conn:
        conn.execute(
            "INSERT OR IGNORE INTO roulette_data (user_id, last_spin, bonus_spins) VALUES (?, 0, 0)",
            (user_id,)
        )
        row = conn.execute(
            "SELECT last_spin, bonus_spins FROM roulette_data WHERE user_id=?",
            (user_id,)
        ).fetchone()
        last_spin, bonus_spins = int(row[0] or 0), int(row[1] or 0)
        remaining = ROULETTE_COOLDOWN - (now - last_spin)

        if paid:
            if remaining <= 0:
                return "free_available"
            cur = conn.execute(
                "UPDATE user_stats SET candies=candies-? WHERE user_id=? AND candies>=?",
                (ROULETTE_PRICE, user_id, ROULETTE_PRICE)
            )
            if cur.rowcount == 0:
                return "no_candies"
            return "paid"

        if bonus_spins > 0:
            cur = conn.execute(
                "UPDATE roulette_data SET bonus_spins=bonus_spins-1 "
                "WHERE user_id=? AND bonus_spins>0", (user_id,)
            )
            return "bonus" if cur.rowcount else "cooldown"

        if remaining > 0:
            return "cooldown"

        conn.execute(
            "UPDATE roulette_data SET last_spin=? WHERE user_id=?",
            (now, user_id)
        )
        return "free"


def get_roulette_reward():
    return random.choices(
        [item[0] for item in ROULETTE_REWARDS],
        weights=[item[1] for item in ROULETTE_REWARDS],
        k=1
    )[0]


async def give_roulette_reward(message, user):
    reward = get_roulette_reward()

    if reward == "divine":
        divine_cards = [card for card in CARDS if card.get("rarity") == "БОЖЕСТВЕННАЯ"]
        if not divine_cards:
            logging.error("В рулетке нет карточек редкости БОЖЕСТВЕННАЯ.")
            await message.answer("❌ Божественные карточки пока не найдены. Обратись к администратору.")
            return
        card = random.choice(divine_cards)
        await message.answer(
            "🌌 НЕВЕРОЯТНОЕ ВЫПАДЕНИЕ!\n"
            "━━━━━━━━━━━━━━\n\n"
            "Тебе выпала божественная карточка!"
        )
        await deliver_card(
            message, user, card,
            duplicate_note="🎰 ВЫПАЛА ИЗ РУЛЕТКИ!",
            count_spin=False
        )
        return

    if reward == "boost":
        boost_type = random.choice(list(BOOST_TYPES.keys()))
        add_boost(user.id, boost_type)
        info = BOOST_TYPES[boost_type]
        await message.answer(
            "🎁 РУЛЕТКА ВЫДАЛА БУСТЕР!\n"
            "━━━━━━━━━━━━━━\n\n"
            f"{info['name']}\n{info['description']}\n\n"
            "Активировать его можно через /boosts."
        )
        return

    amount = int(reward)
    add_roulette_candies(user.id, amount)
    stats = get_user_stats(user.id)
    await message.answer(
        "🎉 ТЫ ВЫИГРАЛ В РУЛЕТКЕ!\n"
        "━━━━━━━━━━━━━━\n\n"
        f"🍬 Награда: +{amount} конфет\n\n"
        f"{currency_emoji()} Теперь у тебя: {stats['candies']} {currency_name_for_amount()}."
    )


def add_roulette_candies(user_id, amount):
    with db_connect() as conn:
        conn.execute(
            "UPDATE user_stats SET candies=candies+? WHERE user_id=?",
            (amount, user_id)
        )


@dp.message(Command("roulette"))
async def cmd_roulette(message: types.Message):
    text, keyboard = render_roulette(message.from_user.id)
    await message.answer(text, reply_markup=keyboard)


@dp.callback_query(F.data.startswith("roulette:"))
async def roulette_callback(callback: types.CallbackQuery):
    parts = callback.data.split(":")
    if len(parts) != 3:
        await callback.answer("Кнопка устарела.", show_alert=True)
        return
    try:
        owner_id = int(parts[2])
    except ValueError:
        await callback.answer("Некорректная кнопка.", show_alert=True)
        return
    if callback.from_user.id != owner_id:
        await callback.answer("Это меню открыл не ты 🙂", show_alert=True)
        return

    action = parts[1]
    if action == "refresh":
        text, keyboard = render_roulette(owner_id)
        try:
            await callback.message.edit_text(text, reply_markup=keyboard)
        except Exception:
            pass
        await callback.answer()
        return

    if action not in ("spin", "buy"):
        await callback.answer("Неизвестное действие.", show_alert=True)
        return

    result = take_roulette_spin(owner_id, paid=(action == "buy"))
    errors = {
        "cooldown": "⏳ Бесплатная прокрутка ещё не восстановилась!",
        "no_candies": f"Недостаточно конфет! Нужно {ROULETTE_PRICE}.",
        "free_available": "Бесплатная прокрутка уже доступна! Нажми обычную кнопку.",
    }
    if result in errors:
        await callback.answer(errors[result], show_alert=True)
        return

    await callback.answer("🎰 Рулетка крутится!")
    try:
        await callback.message.edit_text(
            "🎰 РУЛЕТКА КРУТИТСЯ...\n"
            "━━━━━━━━━━━━━━\n\n"
            "🍀 Удачи! Ожидаем результат..."
        )
    except Exception:
        pass

    await give_roulette_reward(callback.message, callback.from_user)
    text, keyboard = render_roulette(owner_id)
    await callback.message.answer(text, reply_markup=keyboard)


async def deliver_card(message, user, card, duplicate_note="", count_spin=True, extra_achievements=None):
    user_id = user.id
    previous_amount = get_card_count(user_id, card["id"])
    add_card(user_id, card["id"])
    add_rewards(user_id, card["rarity"])
    update_task_progress(user_id, "cards", 1)
    if card["rarity"] in RARE_OR_HIGHER:
        update_task_progress(user_id, "rare_cards", 1)
    if card["rarity"] in EPIC_OR_HIGHER:
        update_task_progress(user_id, "epic_cards", 1)
    if card.get("limited"):
        update_task_progress(user_id, "limited_cards", 1)
    new_achievements = update_roll_progress(user_id, card, count_spin=count_spin)
    if extra_achievements:
        new_achievements.extend(extra_achievements)
    stats = get_user_stats(user_id)
    reward = get_reward(user_id, card["rarity"])
    odds = get_card_odds(card)
    currency = currency_name()
    caption = (
        f"{card['emoji']} ТЕБЕ ВЫПАЛА КАРТОЧКА!\n"
        "━━━━━━━━━━━━━━\n\n"
        f"📌 Название: {card['name']}\n"
        f"💎 Редкость: {card['rarity']}\n"
        f"🎲 Шанс выпадения: {odds}\n\n"
        f"{'🔁 ПОВТОРКА!' if previous_amount else '✨ НОВАЯ КАРТОЧКА!'} {duplicate_note}\n"
        f"📦 Теперь у тебя таких: {previous_amount + 1}\n\n"
        f"⭐ Очки: +{reward['points']}\n"
        f"{currency_emoji()} {currency.capitalize()}: +{reward['candies']}\n\n"
        f"🏆 Всего очков: {stats['points']}\n"
        f"{currency_emoji()} Всего {currency_name_for_amount()}: {stats['candies']}"
    )
    image = card.get("image", "")
    if image.startswith(("https://", "http://")):
        try:
            await message.answer_photo(photo=image, caption=caption)
        except Exception as e:
            logging.warning(f"Не удалось отправить изображение {card['id']}: {e}")
            await message.answer(caption)
    else:
        await message.answer(caption + "\n\n🖼 Изображение карточки скоро появится.")
    try:
        await notify_new_achievements(message, new_achievements)
    except Exception as e:
        logging.warning(f"Не удалось отправить уведомление о достижениях: {e}")
    await broadcast_rare_card(user, card)


async def perform_roll(message, free_roll=False, bought_roll=False):
    user = message.from_user
    user_id = user.id
    now = int(datetime.now(timezone.utc).timestamp())
    stats = get_user_stats(user_id)
    extra_achievements = []

    if free_roll:
        with db_connect() as conn:
            cur = conn.execute("UPDATE user_stats SET free_rolls=free_rolls-1 WHERE user_id=? AND free_rolls>0", (user_id,))
            if cur.rowcount == 0:
                await message.answer("У тебя нет бесплатных попыток.")
                return
    elif bought_roll:
        if stats["candies"] < CANDY_ROLL_PRICE:
            await message.answer(f"Недостаточно {currency_name_for_amount()}!")
            return
        with db_connect() as conn:
            conn.execute("UPDATE user_stats SET candies=candies-? WHERE user_id=?", (CANDY_ROLL_PRICE, user_id))
            conn.execute("INSERT OR IGNORE INTO user_progress(user_id) VALUES (?)", (user_id,))
            conn.execute("UPDATE user_progress SET candies_spent=candies_spent+? WHERE user_id=?", (CANDY_ROLL_PRICE, user_id))
        with db_connect() as conn:
            spent = conn.execute("SELECT candies_spent FROM user_progress WHERE user_id=?", (user_id,)).fetchone()[0]
        if spent >= 2000:
            if award_achievement(user_id, "spender"):
                extra_achievements.append("spender")
    else:
        set_last_roll(user_id, now)

    card = get_random_card(user_id)
    await deliver_card(message, user, card, extra_achievements=extra_achievements)

    # Очень редкий шанс получить вторую карточку в том же ролле.
    chance = DOUBLE_DROP_CHANCE
    try:
        with db_connect() as conn:
            row = conn.execute("SELECT value FROM bot_settings WHERE setting='double_drop'").fetchone()
        if row:
            chance = max(0.0, min(0.25, float(row[0])))
    except Exception:
        pass
    if random.random() < chance:
        second = get_random_card(user_id)
        await deliver_card(message, user, second, "🎉 ДВОЙНОЕ ВЫПАДЕНИЕ! Вторая карточка!", count_spin=False)

    update_task_progress(user_id, "rolls", 1)

    if random.random() < BOOST_DROP_CHANCE:
        boost_type = random.choice(list(BOOST_TYPES))
        add_boost(user_id, boost_type)
        info = BOOST_TYPES[boost_type]
        await message.answer(
            "🎁 ТЕБЕ ВЫПАЛ БУСТЕР!\n"
            "━━━━━━━━━━━━━━\n\n"
            f"{info['name']}\n{info['description']}\n\n"
            "Открой /boosts, чтобы активировать."
        )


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
            f"{currency_emoji()} Можно купить дополнительную попытку за {CANDY_ROLL_PRICE} {currency_name_for_amount()}: "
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
            f"{currency_emoji()} Недостаточно {currency_name_for_amount()}!\n\n"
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
        active = [(code, data) for code, data in PROMO_CODES.items() if data["active"]]
        expired = [(code, data) for code, data in PROMO_CODES.items() if not data["active"]]
        lines = ["🎁 ПРОМОКОДЫ", "━━━━━━━━━━━━━━", ""]
        if active:
            lines.append("✅ Активные:")
            for code, data in active:
                lines.append(f"• {code} — {data.get('rolls', 0)} роллов")
                if data.get("candies", 0):
                    lines.append(f"  🍬 +{data['candies']} конфет")
                if data.get("roulette_spins", 0):
                    lines.append(f"  🎰 +{data['roulette_spins']} прокрутки рулетки")
        if expired:
            lines += ["", "❌ Истёкшие:"]
            for code, data in expired:
                lines.append(f"• {code}")
        lines += ["", "Использование: /promo КОД"]
        await message.answer("\n".join(lines))
        return

    code = parts[1].strip().upper()
    data = PROMO_CODES.get(code)
    if data is None:
        await message.answer("❌ Неверный промокод.")
        return
    if not data["active"]:
        await message.answer("❌ Этот промокод истёк.")
        return

    rolls = int(data.get("rolls", 0))
    candies = int(data.get("candies", 0))
    roulette_spins = int(data.get("roulette_spins", 0))

    with db_connect() as conn:
        conn.execute("INSERT OR IGNORE INTO user_stats (user_id) VALUES (?)", (user_id,))
        conn.execute("""INSERT OR IGNORE INTO roulette_data (user_id, last_spin, bonus_spins)
                      VALUES (?, 0, 0)""", (user_id,))
        try:
            conn.execute(
                "INSERT INTO promo_uses (user_id, promo_code) VALUES (?, ?)",
                (user_id, code)
            )
        except sqlite3.IntegrityError:
            await message.answer("❌ Ты уже активировал этот промокод!")
            return

        conn.execute(
            "UPDATE user_stats SET free_rolls=free_rolls+?, candies=candies+? WHERE user_id=?",
            (rolls, candies, user_id)
        )
        conn.execute(
            "UPDATE roulette_data SET bonus_spins=bonus_spins+? WHERE user_id=?",
            (roulette_spins, user_id)
        )

    await message.answer(
        "🎁 ПРОМОКОД АКТИВИРОВАН!\n"
        "━━━━━━━━━━━━━━\n\n"
        f"🃏 Бесплатные роллы: +{rolls}\n"
        f"🍬 Конфеты: +{candies}\n"
        f"🎰 Прокрутки рулетки: +{roulette_spins}\n\n"
        "Приятной игры! 🍔"
    )


# ==========================================
# 11. КОНФЕТЫ И ОЧКИ
# ==========================================

@dp.message(Command("candies"))
async def cmd_candies(message: types.Message):
    stats = get_user_stats(message.from_user.id)
    currency = currency_name()
    emoji = currency_emoji()
    await message.answer(
        f"{emoji} ТВОИ РЕСУРСЫ\n"
        "━━━━━━━━━━━━━━\n\n"
        f"⭐ Очки: {stats['points']}\n"
        f"{emoji} {currency.capitalize()}: {stats['candies']}\n"
        f"🎁 Бесплатные попытки: {stats['free_rolls']}\n\n"
        "━━━━━━━━━━━━━━\n"
        f"🛒 Дополнительная попытка: {CANDY_ROLL_PRICE} {currency_name_for_amount()}\n"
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
            name = username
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

def inventory_keyboard(page, total_pages, owner_id):
    nav = []
    if page > 0:
        nav.append(types.InlineKeyboardButton(text="⬅️", callback_data=f"inv:{page-1}:{owner_id}"))
    nav.append(types.InlineKeyboardButton(text=f"{page+1}/{total_pages}", callback_data=f"inv:noop:{owner_id}"))
    if page < total_pages - 1:
        nav.append(types.InlineKeyboardButton(text="➡️", callback_data=f"inv:{page+1}:{owner_id}"))
    return types.InlineKeyboardMarkup(inline_keyboard=[nav])


def render_inventory(user_id, page=0):
    inventory = get_inventory(user_id)
    owned = [c for c in CARDS if inventory.get(c["id"], 0) > 0]
    total_pages = max(1, (len(owned) + INVENTORY_PER_PAGE - 1) // INVENTORY_PER_PAGE)
    page = max(0, min(page, total_pages - 1))
    selected = owned[page * INVENTORY_PER_PAGE:(page + 1) * INVENTORY_PER_PAGE]
    lines = ["📦 ТВОЯ КОЛЛЕКЦИЯ", "━━━━━━━━━━━━━━", ""]
    if not owned:
        lines += ["Коллекция пока пуста.", "Используй /roll, чтобы выбить первую карточку."]
    else:
        for card in selected:
            lines.append(f"{card['emoji']} {card['name']} ×{inventory[card['id']]}")
            lines.append(f"   💎 {card['rarity']}")
        lines += ["", f"📊 Карточек: {len(owned)}/{len(CARDS)}"]
    lines += ["", f"📄 Страница {page+1}/{total_pages}"]
    return "\n".join(lines), inventory_keyboard(page, total_pages, user_id)


@dp.message(Command("inventory"))
async def cmd_inventory(message: types.Message):
    text, keyboard = render_inventory(message.from_user.id, 0)
    await message.answer(text, reply_markup=keyboard)


@dp.callback_query(F.data.startswith("inv:"))
async def inventory_callback(callback: types.CallbackQuery):
    parts = callback.data.split(":")
    if len(parts) < 3:
        await callback.answer("Кнопка устарела.", show_alert=True)
        return
    try:
        owner_id = int(parts[-1])
    except (ValueError, IndexError):
        await callback.answer("Некорректная кнопка.", show_alert=True)
        return
    if callback.from_user.id != owner_id:
        await callback.answer("Это меню открыл не ты 🙂", show_alert=True)
        return
    if parts[1] == "noop":
        await callback.answer()
        return
    try:
        page = int(parts[1])
    except ValueError:
        await callback.answer("Некорректная кнопка.", show_alert=True)
        return
    text, keyboard = render_inventory(owner_id, page)
    try:
        await callback.message.edit_text(text, reply_markup=keyboard)
    except Exception:
        pass
    await callback.answer()


# ==========================================
# 14. АЛЬБОМ — редактирование одного сообщения
# ==========================================

CARDS_PER_PAGE = 5


def get_album_cards():
    return CARDS


def album_keyboard(page, owner_id):
    cards = get_album_cards()
    total_pages = max(1, (len(cards) + CARDS_PER_PAGE - 1) // CARDS_PER_PAGE)
    page = max(0, min(page, total_pages - 1))
    buttons = []
    for card in cards[page * CARDS_PER_PAGE:(page + 1) * CARDS_PER_PAGE]:
        buttons.append([types.InlineKeyboardButton(
            text=f"{card['emoji']} {card['name'][:35]}",
            callback_data=f"album:view:{card['id']}:{page}:{owner_id}"
        )])
    nav = []
    if page > 0:
        nav.append(types.InlineKeyboardButton(text="⬅️ Назад", callback_data=f"album:page:{page-1}:{owner_id}"))
    nav.append(types.InlineKeyboardButton(text=f"{page+1}/{total_pages}", callback_data=f"album:noop:{owner_id}"))
    if page < total_pages - 1:
        nav.append(types.InlineKeyboardButton(text="Вперёд ➡️", callback_data=f"album:page:{page+1}:{owner_id}"))
    buttons.append(nav)
    return types.InlineKeyboardMarkup(inline_keyboard=buttons), total_pages


def album_page_caption(user_id, page):
    inventory = get_inventory(user_id)
    cards = get_album_cards()
    keyboard, total_pages = album_keyboard(page, user_id)
    lines = ["🃏 КОЛЛЕКЦИОННЫЙ АЛЬБОМ", "━━━━━━━━━━━━━━"]
    for card in cards[page*CARDS_PER_PAGE:(page+1)*CARDS_PER_PAGE]:
        amount = inventory.get(card["id"], 0)
        status = f"✅ Есть: {amount} шт." if amount else "🔒 Не получена"
        lines.append(f"{card['emoji']} {card['name']} — {status}")
    lines.append(f"\n📄 Страница {page+1}/{total_pages}")
    return "\n".join(lines), keyboard


def album_detail_caption(user_id, card_index, page):
    card = CARDS[card_index]
    amount = get_card_count(user_id, card["id"])
    odds = get_card_odds(card)
    if card.get("limited") and not is_limited_available():
        odds = "Событие завершено"
    text = (f"{card['emoji']} {card['name']}\n━━━━━━━━━━━━━━\n"
            f"💎 Редкость: {card['rarity']}\n🎲 Шанс: {odds}\n"
            f"📦 В коллекции: {amount} шт.\n🃏 Карточка {card_index+1}/{len(CARDS)}")
    rows = []
    nav = []
    if card_index > 0:
        nav.append(types.InlineKeyboardButton(text="⬅️ Предыдущая", callback_data=f"album:detail:{card_index-1}:{page}:{user_id}"))
    if card_index < len(CARDS)-1:
        nav.append(types.InlineKeyboardButton(text="Следующая ➡️", callback_data=f"album:detail:{card_index+1}:{page}:{user_id}"))
    if nav:
        rows.append(nav)
    rows.append([types.InlineKeyboardButton(text="📚 К списку карточек", callback_data=f"album:page:{page}:{user_id}")])
    return text, types.InlineKeyboardMarkup(inline_keyboard=rows)


@dp.message(Command("cards"))
async def cmd_cards(message: types.Message):
    user_id = message.from_user.id
    inventory = get_inventory(user_id)
    rarities = ["Обычная", "Необычная", "Редкая", "Эпическая", "Легендарная", "СЕКРЕТНАЯ", "БОЖЕСТВЕННАЯ", "ЛИМИТКА"]
    rarity_labels = {"ЛИМИТКА": "Лимитки 27 года"}
    collected = sum(1 for c in CARDS if inventory.get(c["id"], 0) > 0)
    lines = ["🃏 КОЛЛЕКЦИОННЫЙ АЛЬБОМ", "━━━━━━━━━━━━━━"]
    for rarity in rarities:
        subset = [c for c in CARDS if c["rarity"] == rarity]
        if subset:
            got = sum(1 for c in subset if inventory.get(c["id"], 0) > 0)
            lines.append(f"💎 {rarity_labels.get(rarity, rarity)}: {got}/{len(subset)}")
    lines += ["", f"📊 Собрано: {collected}/{len(CARDS)}", "Нажми кнопку, чтобы открыть карточки."]
    caption = "\n".join(lines)
    keyboard = types.InlineKeyboardMarkup(inline_keyboard=[[
        types.InlineKeyboardButton(text="🖼 Открыть карточки", callback_data=f"album:page:0:{user_id}")
    ]])
    cover = CARDS[0].get("image", "")
    if cover.startswith(("http://", "https://")):
        try:
            await message.answer_photo(photo=cover, caption=caption, reply_markup=keyboard)
            return
        except Exception:
            pass
    await message.answer(caption, reply_markup=keyboard)


@dp.callback_query(F.data.startswith("album:"))
async def album_callback(callback: types.CallbackQuery):
    parts = callback.data.split(":")
    try:
        owner_id = int(parts[-1])
    except (ValueError, IndexError):
        await callback.answer("Кнопка устарела.", show_alert=True)
        return
    if callback.from_user.id != owner_id:
        await callback.answer("Это меню открыл не ты 🙂", show_alert=True)
        return
    action = parts[1]
    if action == "noop":
        await callback.answer()
        return
    try:
        if action == "page":
            page = int(parts[2])
            text, keyboard = album_page_caption(owner_id, page)
            cover = CARDS[min(page * CARDS_PER_PAGE, len(CARDS) - 1)].get("image", "")
        elif action == "view":
            card_id, page = parts[2], int(parts[3])
            index = next(i for i, c in enumerate(CARDS) if c["id"] == card_id)
            text, keyboard = album_detail_caption(owner_id, index, page)
            cover = CARDS[index].get("image", "")
        elif action == "detail":
            index, page = int(parts[2]), int(parts[3])
            text, keyboard = album_detail_caption(owner_id, index, page)
            cover = CARDS[index].get("image", "")
        else:
            await callback.answer()
            return
        if callback.message.photo:
            if cover.startswith(("http://", "https://")):
                try:
                    await callback.message.edit_media(
                        media=types.InputMediaPhoto(media=cover, caption=text),
                        reply_markup=keyboard
                    )
                except Exception:
                    await callback.message.edit_caption(caption=text, reply_markup=keyboard)
            else:
                await callback.message.edit_caption(caption=text + "\n\n🖼 Изображение пока не добавлено.", reply_markup=keyboard)
        else:
            await callback.message.edit_text(text, reply_markup=keyboard)
        await callback.answer()
    except Exception as e:
        logging.warning(f"Album callback error: {e}")
        await callback.answer("Не удалось обновить альбом.", show_alert=True)




# ==========================================
# 14.5 ДОСТИЖЕНИЯ И АДМИН-ПАНЕЛЬ 3.5
# ==========================================

ADMIN_STATES = {}
ADMIN_PANEL_ACTIONS = {"broadcast", "give_card", "give_rolls", "give_currency"}
ADMIN_PANEL_INPUT_ACTIONS = {"broadcast", "give_card_target", "give_rolls", "give_currency"}


def is_owner(user_id):
    return user_id in ADMIN_IDS


def is_admin(user_id):
    if is_owner(user_id):
        return True
    with db_connect() as conn:
        return conn.execute("SELECT 1 FROM admin_users WHERE user_id=?", (user_id,)).fetchone() is not None


@dp.message(Command("achievements"))
async def cmd_achievements(message: types.Message):
    user_id = message.from_user.id
    with db_connect() as conn:
        earned = {r[0] for r in conn.execute(
            "SELECT achievement_id FROM achievements WHERE user_id=?", (user_id,)
        )}
    visible = [a for a in ACHIEVEMENTS if a[0] != "scoundrel"]
    countable = [a for a in visible if a[3]]
    done = sum(1 for a in countable if a[0] in earned)
    lines = ["🏆 ДОСТИЖЕНИЯ", "━━━━━━━━━━━━━━", f"📊 Прогресс: {done}/{len(countable)}", ""]
    currency_amount = currency_name_for_amount()
    for aid, title, description, counts in visible:
        status = "✅" if aid in earned else "🔒"
        suffix = "" if counts else " · сезонное"
        description = description.replace("{currency_amount}", currency_amount)
        lines.append(f"{status} **{title}**{suffix}\n{description}")
    await message.answer("\n\n".join(lines), parse_mode="Markdown")


@dp.message(Command("okakset"))
async def cmd_okakset(message: types.Message):
    # Скрытая ачивка: не показывается в списке и не входит в прогресс.
    award_achievement(message.from_user.id, "scoundrel")
    await message.answer("ну окак")


ADMIN_CARD_PAGE_SIZE = 8


def admin_card_catalog(action, uid, page, owner_id):
    inventory = get_inventory(uid) if action == "take" else {}
    cards = [
        card for card in CARDS
        if action == "give" or inventory.get(card["id"], 0) > 0
    ]
    title = "🃏 Выдать карточку" if action == "give" else "🗑 Забрать карточку"
    header = f"{title}\n━━━━━━━━━━━━━━\n👤 Пользователь: {uid}\n\n"
    cancel = [types.InlineKeyboardButton(
        text="❌ Отмена",
        callback_data=f"admcard:cancel:{owner_id}"
    )]
    if not cards:
        return (
            header + "У пользователя нет карточек.",
            types.InlineKeyboardMarkup(inline_keyboard=[cancel])
        )
    total_pages = max(1, (len(cards) + ADMIN_CARD_PAGE_SIZE - 1) // ADMIN_CARD_PAGE_SIZE)
    page = max(0, min(page, total_pages - 1))
    rows = []
    for card in cards[page * ADMIN_CARD_PAGE_SIZE:(page + 1) * ADMIN_CARD_PAGE_SIZE]:
        if action == "take":
            label = f"{card['emoji']} {card['name']} ×{inventory[card['id']]}"
        else:
            label = f"{card['emoji']} {card['name']}"
        rows.append([types.InlineKeyboardButton(
            text=label[:60],
            callback_data=f"admcard:card:{action}:{card['id']}:{uid}:{page}:{owner_id}"
        )])
    nav = []
    if page > 0:
        nav.append(types.InlineKeyboardButton(
            text="⬅️",
            callback_data=f"admcard:page:{action}:{uid}:{page - 1}:{owner_id}"
        ))
    nav.append(types.InlineKeyboardButton(
        text=f"{page + 1}/{total_pages}",
        callback_data=f"admcard:noop:{owner_id}"
    ))
    if page < total_pages - 1:
        nav.append(types.InlineKeyboardButton(
            text="➡️",
            callback_data=f"admcard:page:{action}:{uid}:{page + 1}:{owner_id}"
        ))
    rows.append(nav)
    rows.append(cancel)
    return header + "Выбери карточку (один клик — 1 шт.):", types.InlineKeyboardMarkup(inline_keyboard=rows)


ADMIN_ACHIEVEMENT_PAGE_SIZE = 8


def admin_achievement_catalog(action, uid, page, owner_id):
    if action == "take":
        with db_connect() as conn:
            earned = {row[0] for row in conn.execute(
                "SELECT achievement_id FROM achievements WHERE user_id=?",
                (uid,)
            )}
    else:
        earned = set()
    achievements = [
        achievement for achievement in ACHIEVEMENTS
        if action == "give" or achievement[0] in earned
    ]
    title = "🏆 Выдать ачивку" if action == "give" else "🚫 Забрать ачивку"
    header = f"{title}\n━━━━━━━━━━━━━━\n👤 Пользователь: {uid}\n\n"
    cancel = [types.InlineKeyboardButton(
        text="❌ Отмена",
        callback_data=f"admach:cancel:{owner_id}"
    )]
    if not achievements:
        return (
            header + "У пользователя нет ачивок.",
            types.InlineKeyboardMarkup(inline_keyboard=[cancel])
        )
    total_pages = max(
        1,
        (len(achievements) + ADMIN_ACHIEVEMENT_PAGE_SIZE - 1) // ADMIN_ACHIEVEMENT_PAGE_SIZE
    )
    page = max(0, min(page, total_pages - 1))
    rows = []
    for aid, title_text, description, counts in achievements[
        page * ADMIN_ACHIEVEMENT_PAGE_SIZE:(page + 1) * ADMIN_ACHIEVEMENT_PAGE_SIZE
    ]:
        label = title_text if counts else title_text + " · сезонное"
        rows.append([types.InlineKeyboardButton(
            text=label[:60],
            callback_data=f"admach:item:{action}:{aid}:{uid}:{page}:{owner_id}"
        )])
    nav = []
    if page > 0:
        nav.append(types.InlineKeyboardButton(
            text="⬅️",
            callback_data=f"admach:page:{action}:{uid}:{page - 1}:{owner_id}"
        ))
    nav.append(types.InlineKeyboardButton(
        text=f"{page + 1}/{total_pages}",
        callback_data=f"admach:noop:{owner_id}"
    ))
    if page < total_pages - 1:
        nav.append(types.InlineKeyboardButton(
            text="➡️",
            callback_data=f"admach:page:{action}:{uid}:{page + 1}:{owner_id}"
        ))
    rows.append(nav)
    rows.append(cancel)
    return header + "Выбери ачивку (один клик — 1 шт.):", types.InlineKeyboardMarkup(inline_keyboard=rows)


def admin_keyboard(owner_id, full=False):
    if full:
        rows = [
            [
                ("give_card", "🃏 + Карточка"),
                ("take_card", "🗑 − Карточка"),
            ],
            [
                ("give_points", "⭐ + Очки"),
                ("take_points", "➖ − Очки"),
            ],
            [
                ("give_currency", f"{currency_emoji()} + Валюта"),
                ("take_currency", "➖ − Валюта"),
            ],
            [
                ("give_rolls", "🎲 + Роллы"),
                ("take_rolls", "➖ − Роллы"),
            ],
            [
                ("give_achievement", "🏆 + Ачивка"),
                ("take_achievement", "🚫 − Ачивка"),
            ],
            [
                ("grant_admin", "🛡 + Админка"),
                ("revoke_admin", "❌ − Админка"),
            ],
            [("broadcast", "📢 Объявление")],
            [
                ("reset_cd", "⏱ Сброс КД"),
                ("cooldown", "🌐 КД всем"),
            ],
            [
                ("weights", "🎯 Шансы"),
                ("double", "🎁 Двойной дроп"),
            ],
        ]
    else:
        rows = [
            [
                ("give_card", "🃏 + Карточка"),
                ("give_rolls", "🎲 + Роллы"),
            ],
            [
                ("give_currency", f"{currency_emoji()} + Валюта"),
                ("broadcast", "📢 Объявление"),
            ],
        ]
    keyboard = [
        [types.InlineKeyboardButton(
            text=label,
            callback_data=f"adm:{action}:{owner_id}"
        ) for action, label in row]
        for row in rows
    ]
    return types.InlineKeyboardMarkup(inline_keyboard=keyboard)


@dp.message(Command("adminpanel"))
async def cmd_adminpanel(message: types.Message):
    if not is_admin(message.from_user.id):
        await message.answer("⛔ У тебя нет доступа к админ-панели.")
        return
    if is_owner(message.from_user.id):
        title = (
            "🛠 АДМИН-ПАНЕЛЬ СОЗДАТЕЛЯ\n"
            f"👑 ID создателя: {message.from_user.id}\n\n"
            "Выбери действие:"
        )
        keyboard = admin_keyboard(message.from_user.id, full=True)
    else:
        title = (
            "🛠 АДМИН-ПАНЕЛЬ АДМИНА\n"
            f"👤 ID админа: {message.from_user.id}\n\n"
            "Выбери действие:"
        )
        keyboard = admin_keyboard(message.from_user.id, full=False)
    await message.answer(title, reply_markup=keyboard)


@dp.callback_query(F.data.startswith("adm:"))
async def admin_callback(callback: types.CallbackQuery):
    parts = callback.data.split(":")
    try:
        owner_id = int(parts[-1])
    except (ValueError, IndexError):
        await callback.answer("Некорректная кнопка.", show_alert=True)
        return
    if callback.from_user.id != owner_id or not is_admin(owner_id):
        await callback.answer("Эта админ-панель принадлежит другому пользователю.", show_alert=True)
        return
    action = parts[1]
    if not is_owner(owner_id) and action not in ADMIN_PANEL_ACTIONS:
        await callback.answer("⛔ Это действие доступно только создателю.", show_alert=True)
        return
    if action in {"give_card", "take_card"}:
        mode = "give" if action == "give_card" else "take"
        ADMIN_STATES[owner_id] = f"{action}_target"
        await callback.answer()
        if mode == "give":
            prompt = "🃏 Выдача карточки\n\nОтправь ID пользователя или self.\n\nДля отмены /canceladmin"
        else:
            prompt = "🗑 Списание карточки\n\nОтправь ID пользователя или self.\n\nДля отмены /canceladmin"
        try:
            await callback.message.edit_text(prompt)
        except Exception:
            await callback.message.answer(prompt)
        return
    if action in {"give_achievement", "take_achievement"}:
        mode = "give" if action == "give_achievement" else "take"
        ADMIN_STATES[owner_id] = f"{action}_target"
        await callback.answer()
        if mode == "give":
            prompt = "🏆 Выдача ачивки\n\nОтправь ID пользователя или self.\n\nДля отмены /canceladmin"
        else:
            prompt = "🚫 Списание ачивки\n\nОтправь ID пользователя или self.\n\nДля отмены /canceladmin"
        try:
            await callback.message.edit_text(prompt)
        except Exception:
            await callback.message.answer(prompt)
        return
    prompts = {
        "give_points": "Отправь: ID_пользователя_или_self количество\nПример: 123456 100",
        "take_points": "Отправь: ID_пользователя_или_self количество\nПример: 123456 100",
        "give_currency": "Отправь: ID_пользователя_или_self количество",
        "take_currency": "Отправь: ID_пользователя_или_self количество",
        "give_rolls": "Отправь: ID_пользователя_или_self количество",
        "take_rolls": "Отправь: ID_пользователя_или_self количество",
        "reset_cd": "Отправь ID пользователя или слово self",
        "broadcast": "Напиши текст глобального объявления. Оно будет отправлено во все известные чаты бота.",
        "grant_admin": "Отправь Telegram ID пользователя, которому выдать админку.",
        "revoke_admin": "Отправь Telegram ID пользователя, у которого забрать админку.",
        "cooldown": "Укажи новый общий кулдаун в часах. Например: 5",
        "weights": "Укажи редкость и новый вес: Обычная 16.67\nРедкая 7.5\nЭпическая 3.5\nЛегендарная 1.5\nСЕКРЕТНАЯ 0.8\nБОЖЕСТВЕННАЯ 0.02",
        "double": "Укажи шанс двойного выпадения в процентах (например 0.5). Максимум 25."
    }
    if action not in prompts:
        await callback.answer("Неизвестное действие.", show_alert=True)
        return
    ADMIN_STATES[owner_id] = action
    await callback.answer()
    try:
        await callback.message.edit_text(
            f"🛠 Действие: {action}\n\n{prompts[action]}\n\nДля отмены отправь /canceladmin"
        )
    except Exception:
        await callback.message.answer(f"{prompts[action]}\n\nДля отмены отправь /canceladmin")


@dp.callback_query(F.data.startswith("admcard:"))
async def admin_card_callback(callback: types.CallbackQuery):
    parts = callback.data.split(":")
    if len(parts) < 2:
        await callback.answer()
        return
    try:
        owner_id = int(parts[-1])
    except (ValueError, IndexError):
        await callback.answer("Некорректная кнопка.", show_alert=True)
        return
    if callback.from_user.id != owner_id or not is_admin(owner_id):
        await callback.answer("Эта админ-панель принадлежит другому пользователю.", show_alert=True)
        return
    if parts[1] == "noop":
        await callback.answer()
        return
    if parts[1] == "cancel":
        try:
            await callback.message.edit_text("Действие отменено.")
        except Exception:
            pass
        await callback.answer()
        return
    if parts[1] == "page":
        if len(parts) != 6:
            await callback.answer("Некорректная кнопка.", show_alert=True)
            return
        action, uid, page = parts[2], int(parts[3]), int(parts[4])
        if action == "take" and not is_owner(owner_id):
            await callback.answer("⛔ Это действие доступно только создателю.", show_alert=True)
            return
        text, keyboard = admin_card_catalog(action, uid, page, owner_id)
        try:
            await callback.message.edit_text(text, reply_markup=keyboard)
        except Exception:
            pass
        await callback.answer()
        return
    if parts[1] == "card":
        if len(parts) != 7:
            await callback.answer("Некорректная кнопка.", show_alert=True)
            return
        action, card_id = parts[2], parts[3]
        uid, page = int(parts[4]), int(parts[5])
        if action == "take" and not is_owner(owner_id):
            await callback.answer("⛔ Это действие доступно только создателю.", show_alert=True)
            return
        card = next((c for c in CARDS if c["id"] == card_id), None)
        if card is None:
            await callback.answer("Карточка не найдена.", show_alert=True)
            return
        if action == "give":
            add_card(uid, card_id)
            await callback.answer(f"Выдано: {card['name']} ×1")
            return
        if action == "take":
            with db_connect() as conn:
                row = conn.execute(
                    "SELECT amount FROM user_cards WHERE user_id=? AND card_id=?",
                    (uid, card_id)
                ).fetchone()
                current = row[0] if row else 0
                if current > 0:
                    if current == 1:
                        conn.execute(
                            "DELETE FROM user_cards WHERE user_id=? AND card_id=?",
                            (uid, card_id)
                        )
                    else:
                        conn.execute(
                            "UPDATE user_cards SET amount=amount-1 WHERE user_id=? AND card_id=?",
                            (uid, card_id)
                        )
            if current > 0:
                await callback.answer(f"Забрано: {card['name']} ×1")
            else:
                await callback.answer("У пользователя нет этой карточки.", show_alert=True)
            text, keyboard = admin_card_catalog("take", uid, page, owner_id)
            try:
                await callback.message.edit_text(text, reply_markup=keyboard)
            except Exception:
                pass
            return
        await callback.answer("Неизвестное действие.", show_alert=True)
        return
    await callback.answer()


@dp.callback_query(F.data.startswith("admach:"))
async def admin_achievement_callback(callback: types.CallbackQuery):
    parts = callback.data.split(":")
    if len(parts) < 2:
        await callback.answer()
        return
    try:
        owner_id = int(parts[-1])
    except (ValueError, IndexError):
        await callback.answer("Некорректная кнопка.", show_alert=True)
        return
    if callback.from_user.id != owner_id or not is_admin(owner_id):
        await callback.answer("Эта админ-панель принадлежит другому пользователю.", show_alert=True)
        return
    if not is_owner(owner_id):
        await callback.answer("⛔ Это действие доступно только создателю.", show_alert=True)
        return
    if parts[1] == "noop":
        await callback.answer()
        return
    if parts[1] == "cancel":
        try:
            await callback.message.edit_text("Действие отменено.")
        except Exception:
            pass
        await callback.answer()
        return
    if parts[1] == "page":
        if len(parts) != 6:
            await callback.answer("Некорректная кнопка.", show_alert=True)
            return
        action, uid, page = parts[2], int(parts[3]), int(parts[4])
        text, keyboard = admin_achievement_catalog(action, uid, page, owner_id)
        try:
            await callback.message.edit_text(text, reply_markup=keyboard)
        except Exception:
            pass
        await callback.answer()
        return
    if parts[1] == "item":
        if len(parts) != 7:
            await callback.answer("Некорректная кнопка.", show_alert=True)
            return
        action, achievement_id = parts[2], parts[3]
        uid, page = int(parts[4]), int(parts[5])
        info = achievement_info(achievement_id)
        if info is None:
            await callback.answer("Ачивка не найдена.", show_alert=True)
            return
        title = info[0]
        if action == "give":
            if award_achievement(uid, achievement_id):
                await callback.answer(f"Выдано: {title}")
            else:
                await callback.answer(f"Уже есть: {title}", show_alert=True)
            return
        if action == "take":
            with db_connect() as conn:
                cur = conn.execute(
                    "DELETE FROM achievements WHERE user_id=? AND achievement_id=?",
                    (uid, achievement_id)
                )
            if cur.rowcount:
                await callback.answer(f"Забрано: {title}")
            else:
                await callback.answer("У пользователя нет этой ачивки.", show_alert=True)
            text, keyboard = admin_achievement_catalog("take", uid, page, owner_id)
            try:
                await callback.message.edit_text(text, reply_markup=keyboard)
            except Exception:
                pass
            return
        await callback.answer("Неизвестное действие.", show_alert=True)
        return
    await callback.answer()


@dp.message(Command("canceladmin"))
async def cancel_admin(message: types.Message):
    ADMIN_STATES.pop(message.from_user.id, None)
    await message.answer("Действие админ-панели отменено.")


@dp.message(lambda message: message.from_user is not None and message.from_user.id in ADMIN_STATES)
async def admin_input_handler(message: types.Message):
    user_id = message.from_user.id if message.from_user else None
    if not user_id or user_id not in ADMIN_STATES:
        return
    if not is_admin(user_id):
        ADMIN_STATES.pop(user_id, None)
        return
    action = ADMIN_STATES.pop(user_id)
    raw = (message.text or "").strip()
    if not is_owner(user_id) and action not in ADMIN_PANEL_INPUT_ACTIONS:
        await message.answer("⛔ Это действие доступно только создателю.")
        return
    try:
        if action in {"give_card_target", "take_card_target"}:
            uid = user_id if raw.lower() == "self" else int(raw)
            mode = "give" if action == "give_card_target" else "take"
            text, keyboard = admin_card_catalog(mode, uid, 0, user_id)
            await message.answer(text, reply_markup=keyboard)
            return
        if action in {"give_achievement_target", "take_achievement_target"}:
            uid = user_id if raw.lower() == "self" else int(raw)
            mode = "give" if action == "give_achievement_target" else "take"
            text, keyboard = admin_achievement_catalog(mode, uid, 0, user_id)
            await message.answer(text, reply_markup=keyboard)
            return
        if action == "broadcast":
            with db_connect() as conn:
                chats = [r[0] for r in conn.execute("SELECT chat_id FROM known_chats").fetchall()]
            header = (
                "📢 ОБЪЯВЛЕНИЕ ОТ СОЗДАТЕЛЯ"
                if is_owner(user_id)
                else "📢 ОБЪЯВЛЕНИЕ ОТ АДМИНА"
            )
            sent = 0
            for chat_id in chats:
                try:
                    await bot.send_message(chat_id, header + "\n\n" + raw)
                    sent += 1
                    await asyncio.sleep(0.04)
                except Exception:
                    pass
            await message.answer(f"Готово. Отправлено в {sent} чатов из {len(chats)}.")
        elif action in {"give_points", "give_currency", "give_rolls"}:
            uid, amount = raw.split()
            uid = user_id if uid.lower() == "self" else int(uid)
            amount = int(amount)
            if amount < 0:
                raise ValueError("Количество не может быть отрицательным.")
            column = {"give_points": "points", "give_currency": "candies", "give_rolls": "free_rolls"}[action]
            with db_connect() as conn:
                conn.execute("INSERT OR IGNORE INTO user_stats(user_id) VALUES (?)", (uid,))
                conn.execute(f"UPDATE user_stats SET {column}={column}+? WHERE user_id=?", (amount, uid))
            await message.answer(f"Готово: {amount} добавлено пользователю {uid}.")
        elif action in {"take_points", "take_currency", "take_rolls"}:
            uid, amount = raw.split()
            uid = user_id if uid.lower() == "self" else int(uid)
            amount = int(amount)
            if amount <= 0:
                raise ValueError("Количество должно быть положительным.")
            column = {"take_points": "points", "take_currency": "candies", "take_rolls": "free_rolls"}[action]
            with db_connect() as conn:
                conn.execute("INSERT OR IGNORE INTO user_stats(user_id) VALUES (?)", (uid,))
                current = conn.execute(
                    f"SELECT {column} FROM user_stats WHERE user_id=?",
                    (uid,)
                ).fetchone()[0]
                removed = min(amount, max(0, current))
                if removed:
                    conn.execute(
                        f"UPDATE user_stats SET {column}={column}-? WHERE user_id=?",
                        (removed, uid)
                    )
            if removed:
                await message.answer(f"Забрано: {removed} у пользователя {uid}.")
            else:
                await message.answer(f"У пользователя {uid} нечего забирать.")
        elif action == "reset_cd":
            uid = user_id if raw.lower() == "self" else int(raw)
            with db_connect() as conn:
                conn.execute("DELETE FROM card_cooldowns WHERE user_id=?", (uid,))
            await message.answer(f"Кулдаун сброшен для {uid}.")
        elif action == "grant_admin":
            uid = int(raw)
            with db_connect() as conn:
                cur = conn.execute("INSERT OR IGNORE INTO admin_users(user_id) VALUES (?)", (uid,))
            if cur.rowcount:
                await message.answer(f"Пользователь {uid} получил админку.")
            else:
                await message.answer(f"У пользователя {uid} уже есть админка.")
        elif action == "revoke_admin":
            uid = int(raw)
            if is_owner(uid):
                raise ValueError("Нельзя забрать админку у создателя.")
            with db_connect() as conn:
                cur = conn.execute("DELETE FROM admin_users WHERE user_id=?", (uid,))
            if cur.rowcount:
                await message.answer(f"У пользователя {uid} админка забрана.")
            else:
                await message.answer(f"У пользователя {uid} нет админки.")
        elif action == "cooldown":
            hours = float(raw)
            if not 0.1 <= hours <= 720:
                raise ValueError("Допустимый диапазон: от 0.1 до 720 часов.")
            with db_connect() as conn:
                conn.execute("INSERT OR REPLACE INTO bot_settings(setting,value) VALUES ('cooldown',?)", (str(int(hours*3600)),))
            await message.answer(f"Общий кулдаун установлен: {hours:g} ч.")
        elif action == "weights":
            rarity, weight = raw.rsplit(maxsplit=1)
            weight = float(weight)
            if weight <= 0 or weight > 10000:
                raise ValueError("Вес должен быть больше 0 и не больше 10000.")
            matched = [c for c in CARDS if c["rarity"].lower() == rarity.lower()]
            if not matched:
                raise ValueError("Такой редкости нет.")
            with db_connect() as conn:
                for card in matched:
                    conn.execute("INSERT OR REPLACE INTO bot_settings(setting,value) VALUES (?,?)",
                                 (f"weight:{card['id']}", str(weight)))
            await message.answer(f"Вес карточек редкости «{rarity}» изменён на {weight:g}.")
        elif action == "double":
            percent = float(raw)
            if not 0 <= percent <= 25:
                raise ValueError("Укажи значение от 0 до 25%.")
            with db_connect() as conn:
                conn.execute("INSERT OR REPLACE INTO bot_settings(setting,value) VALUES ('double_drop',?)",
                             (str(percent/100),))
            await message.answer(f"Шанс двойного выпадения теперь {percent:g}%.")
    except Exception as e:
        await message.answer(f"❌ Не получилось выполнить действие: {e}\nОткрой /adminpanel и попробуй снова.")


# ==========================================
# 15. ПОМОЩЬ
# ==========================================

@dp.message(Command("help"))
async def cmd_help(message: types.Message):
    currency = currency_name()
    await message.answer(
        "📚 СПИСОК КОМАНД\n"
        "━━━━━━━━━━━━━━\n\n"

        "🃏 КАРТОЧКИ\n"
        "/roll — выбить карточку\n"
        "/cards — прогресс коллекции\n"
        "/inventory — твои карточки\n"
        "/achievements — достижения\n\n"

        "🏆 ЭКОНОМИКА\n"
        "/top — таблица лидеров\n"
        f"/candies — {currency} и очки\n"
        f"/buyroll — купить попытку за {currency}\n"
        "/promo — активировать промокод\n\n"

        "🎯 ЗАДАНИЯ И БУСТЫ\n"
        "/tasks — ежедневные и еженедельные задания\n"
        "/boosts — бустеры и их активация\n"
        "/roulette — открыть рулетку\n\n"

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
        "🎰 ОБНОВЛЕНИЕ 4.1 — «РУЛЕТКА»\n"
        "━━━━━━━━━━━━━━\n\n"
        "🆕 ДОБАВЛЕНО:\n"
        "• Новая рулетка с наградами!\n"
        "• Бесплатная прокрутка доступна раз в 12 часов\n"
        "• Повторную прокрутку можно купить за 300 конфет\n"
        "• В рулетке можно выиграть 50, 100, 200, 300, 400, 500 или 1000 конфет\n"
        "• Также может выпасть случайный бустер\n"
        "• С шансом 0,1% можно получить одну из двух карточек божественной редкости\n"
        "• Добавлен новый промокод BACK\n\n"
        "🎁 ПРОМОКОД BACK:\n"
        "• 2 дополнительные прокрутки рулетки\n"
        "• 500 конфет\n"
        "• 5 обычных роллов карточек\n\n"
        "🎯 Открыть рулетку: /roulette\n"
        "🎟 Активировать промокод: /promo BACK\n\n"
        "━━━━━━━━━━━━━━\n"
        "Удачи в рулетке! 🍀"
    )


# ==========================================
# 17. ЗАПУСК
# ==========================================

async def main():
    logging.basicConfig(level=logging.INFO)

    if not TOKEN or ":" not in TOKEN:
        raise RuntimeError(
            "Задай токен в TOKEN или через переменную окружения BOT_TOKEN."
        )

    global BOT_LOCK
    BOT_LOCK = acquire_instance_lock()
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
            description="Валюта и очки"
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
        ),
        types.BotCommand(
            command="achievements",
            description="Достижения"
        ),
        types.BotCommand(
            command="tasks",
            description="Задания"
        ),
        types.BotCommand(
            command="boosts",
            description="Бустеры"
        ),
        types.BotCommand(
            command="roulette",
            description="Рулетка и награды"
        )
    ])

    await bot.delete_webhook(drop_pending_updates=True)
    await dp.start_polling(bot)


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("Бот выключен")
