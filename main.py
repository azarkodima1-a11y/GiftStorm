# GiftStorm Bot
# Telegram Casino + Cases Bot
# Admin ID: 1581076393

import asyncio
import random
import sqlite3
from datetime import datetime, timedelta
from typing import Optional

from aiogram import Bot, Dispatcher, F
from aiogram.filters import Command, CommandStart
from aiogram.types import (
    Message, CallbackQuery, 
    ReplyKeyboardMarkup, KeyboardButton,
    InlineKeyboardMarkup, InlineKeyboardButton
)
from aiogram.enums import ParseMode
from aiogram.client.default import DefaultBotProperties

# ==================== CONFIG ====================
BOT_TOKEN = "8948542258:AAGDR0LoAlijywGwD9Ri3QE_lFDcF0gDlPA"
ADMIN_IDS = [1581076393]

# ==================== DATABASE ====================
def init_db():
    conn = sqlite3.connect("giftstorm.db")
    cur = conn.cursor()
    cur.execute("""
        CREATE TABLE IF NOT EXISTS users (
            user_id INTEGER PRIMARY KEY,
            username TEXT,
            full_name TEXT,
            balance REAL DEFAULT 1000,
            referrer_id INTEGER,
            daily_case INTEGER DEFAULT 0,
            created_at TEXT
        )
    """)
    cur.execute("""
        CREATE TABLE IF NOT EXISTS inventory (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER,
            item_name TEXT,
            item_price REAL,
            rarity TEXT
        )
    """)
    conn.commit()
    conn.close()

def get_user(user_id: int):
    conn = sqlite3.connect("giftstorm.db")
    cur = conn.cursor()
    cur.execute("SELECT * FROM users WHERE user_id = ?", (user_id,))
    row = cur.fetchone()
    conn.close()
    return row

def create_user(user_id: int, username: str, full_name: str, referrer_id: int = None):
    conn = sqlite3.connect("giftstorm.db")
    cur = conn.cursor()
    cur.execute(
        "INSERT OR IGNORE INTO users (user_id, username, full_name, balance, referrer_id, created_at) VALUES (?, ?, ?, 1000, ?, ?)",
        (user_id, username, full_name, referrer_id, datetime.now().isoformat())
    )
    conn.commit()
    conn.close()

def update_balance(user_id: int, amount: float):
    conn = sqlite3.connect("giftstorm.db")
    cur = conn.cursor()
    cur.execute("UPDATE users SET balance = balance + ? WHERE user_id = ?", (amount, user_id))
    conn.commit()
    conn.close()

def get_balance(user_id: int) -> float:
    user = get_user(user_id)
    return user[3] if user else 0

def can_open_daily(user_id: int) -> bool:
    user = get_user(user_id)
    if not user:
        return False
    last = user[5]
    if last == 0:
        return True
    try:
        last_dt = datetime.fromisoformat(str(last))
    except:
        return True
    return datetime.now() - last_dt > timedelta(hours=24)

def set_daily_opened(user_id: int):
    conn = sqlite3.connect("giftstorm.db")
    cur = conn.cursor()
    cur.execute("UPDATE users SET daily_case = ? WHERE user_id = ?", (datetime.now().isoformat(), user_id))
    conn.commit()
    conn.close()

# ==================== CASES (20+) ====================
CASES = {
    "daily": {"name": "🎁 Ежедневный кейс", "price": 0, "emoji": "🎁", "items": [("Обычный подарок", 50, "common", 40), ("Серебряный подарок", 120, "rare", 30), ("Золотой подарок", 300, "epic", 20), ("Легендарный NFT", 800, "legendary", 10)]},
    "starter": {"name": "📦 Стартовый кейс", "price": 100, "emoji": "📦", "items": [("Маленький подарок", 40, "common", 45), ("Средний подарок", 90, "rare", 30), ("Большой подарок", 200, "epic", 18), ("Редкий NFT", 500, "legendary", 7)]},
    "bronze": {"name": "🥉 Бронзовый кейс", "price": 250, "emoji": "🥉", "items": [("Бронзовый приз", 80, "common", 40), ("Серебряный приз", 180, "rare", 30), ("Золотой приз", 400, "epic", 20), ("Бронзовый NFT", 900, "legendary", 10)]},
    "silver": {"name": "🥈 Серебряный кейс", "price": 500, "emoji": "🥈", "items": [("Серебряный подарок", 150, "common", 35), ("Золотой подарок", 350, "rare", 30), ("Платиновый", 700, "epic", 25), ("Серебряный NFT", 1500, "legendary", 10)]},
    "gold": {"name": "🥇 Золотой кейс", "price": 1000, "emoji": "🥇", "items": [("Золотой подарок", 300, "common", 30), ("Платиновый подарок", 600, "rare", 30), ("Алмазный", 1200, "epic", 25), ("Золотой NFT", 3000, "legendary", 15)]},
    "platinum": {"name": "💎 Платиновый кейс", "price": 2000, "emoji": "💎", "items": [("Платиновый приз", 500, "common", 25), ("Алмазный приз", 1000, "rare", 30), ("Мифический", 2200, "epic", 30), ("Платиновый NFT", 6000, "legendary", 15)]},
    "diamond": {"name": "💠 Алмазный кейс", "price": 3500, "emoji": "💠", "items": [("Алмазный подарок", 800, "common", 25), ("Мифический подарок", 1600, "rare", 30), ("Легендарный", 3500, "epic", 30), ("Алмазный NFT", 10000, "legendary", 15)]},
    "mythic": {"name": "🔮 Мифический кейс", "price": 5000, "emoji": "🔮", "items": [("Мифический приз", 1200, "common", 20), ("Легендарный приз", 2500, "rare", 30), ("Божественный", 5000, "epic", 30), ("Мифический NFT", 15000, "legendary", 20)]},
    "legendary": {"name": "👑 Легендарный кейс", "price": 8000, "emoji": "👑", "items": [("Легендарный подарок", 2000, "common", 20), ("Божественный подарок", 4000, "rare", 30), ("Космический", 8000, "epic", 30), ("Легендарный NFT", 25000, "legendary", 20)]},
    "cosmic": {"name": "🌌 Космический кейс", "price": 12000, "emoji": "🌌", "items": [("Космический приз", 3000, "common", 20), ("Галактический", 6000, "rare", 30), ("Вселенский", 12000, "epic", 30), ("Космический NFT", 40000, "legendary", 20)]},
    "neon": {"name": "💜 Neon кейс", "price": 750, "emoji": "💜", "items": [("Neon подарок", 200, "common", 35), ("Cyber подарок", 450, "rare", 30), ("Holo подарок", 900, "epic", 25), ("Neon NFT", 2500, "legendary", 10)]},
    "fire": {"name": "🔥 Огненный кейс", "price": 1500, "emoji": "🔥", "items": [("Огненный приз", 400, "common", 30), ("Лавовый", 800, "rare", 30), ("Вулканический", 1600, "epic", 25), ("Огненный NFT", 4500, "legendary", 15)]},
    "ice": {"name": "❄️ Ледяной кейс", "price": 1500, "emoji": "❄️", "items": [("Ледяной приз", 400, "common", 30), ("Морозный", 800, "rare", 30), ("Арктический", 1600, "epic", 25), ("Ледяной NFT", 4500, "legendary", 15)]},
    "shadow": {"name": "🌑 Теневой кейс", "price": 2500, "emoji": "🌑", "items": [("Теневой приз", 600, "common", 25), ("Тёмный", 1200, "rare", 30), ("Бездонный", 2500, "epic", 30), ("Теневой NFT", 7000, "legendary", 15)]},
    "royal": {"name": "🤴 Королевский кейс", "price": 4000, "emoji": "🤴", "items": [("Королевский приз", 1000, "common", 25), ("Императорский", 2000, "rare", 30), ("Царский", 4000, "epic", 30), ("Королевский NFT", 12000, "legendary", 15)]},
    "dragon": {"name": "🐉 Драконий кейс", "price": 6000, "emoji": "🐉", "items": [("Драконий приз", 1500, "common", 20), ("Огненный дракон", 3000, "rare", 30), ("Древний дракон", 6000, "epic", 30), ("Драконий NFT", 18000, "legendary", 20)]},
    "phoenix": {"name": "🐦 Феникс кейс", "price": 7000, "emoji": "🐦", "items": [("Перо феникса", 1800, "common", 20), ("Пламя феникса", 3500, "rare", 30), ("Возрождение", 7000, "epic", 30), ("Феникс NFT", 20000, "legendary", 20)]},
    "galaxy": {"name": "🌠 Галактический кейс", "price": 10000, "emoji": "🌠", "items": [("Звёздный приз", 2500, "common", 20), ("Туманность", 5000, "rare", 30), ("Чёрная дыра", 10000, "epic", 30), ("Галактический NFT", 30000, "legendary", 20)]},
    "godly": {"name": "⚡ Божественный кейс", "price": 15000, "emoji": "⚡", "items": [("Божественный приз", 4000, "common", 15), ("Небесный", 8000, "rare", 30), ("Олимпийский", 15000, "epic", 30), ("Божественный NFT", 50000, "legendary", 25)]},
    "ultimate": {"name": "🏆 Ультимативный кейс", "price": 25000, "emoji": "🏆", "items": [("Ультимативный приз", 6000, "common", 15), ("Абсолютный", 12000, "rare", 30), ("Бесконечный", 25000, "epic", 30), ("Ультимативный NFT", 100000, "legendary", 25)]},
}

RARITY_EMOJI = {"common": "⚪", "rare": "🔵", "epic": "🟣", "legendary": "🟡"}

def main_kb(is_admin: bool = False):
    buttons = [
        [KeyboardButton(text="🎁 Кейсы"), KeyboardButton(text="🎮 Игры")],
        [KeyboardButton(text="👤 Профиль"), KeyboardButton(text="💰 Баланс")],
        [KeyboardButton(text="📦 Инвентарь"), KeyboardButton(text="🔗 Реферал")],
    ]
    if is_admin:
        buttons.append([KeyboardButton(text="🛠 Админ-панель")])
    return ReplyKeyboardMarkup(keyboard=buttons, resize_keyboard=True)

def cases_kb():
    buttons = []
    row = []
    for case_id, case in CASES.items():
        text = f"{case['emoji']} {case['price']}" if case_id != "daily" else f"{case['emoji']} Ежедневный"
        row.append(InlineKeyboardButton(text=text, callback_data=f"case_{case_id}"))
        if len(row) == 2:
            buttons.append(row)
            row = []
    if row:
        buttons.append(row)
    buttons.append([InlineKeyboardButton(text="◀️ Назад", callback_data="back_main")])
    return InlineKeyboardMarkup(inline_keyboard=buttons)

def games_kb():
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="🚀 Crash", callback_data="game_crash")],
        [InlineKeyboardButton(text="🃏 Blackjack (21)", callback_data="game_bj")],
        [InlineKeyboardButton(text="⬆️ Апгрейд", callback_data="game_upgrade")],
        [InlineKeyboardButton(text="🐮 Коровка", callback_data="game_cow")],
        [InlineKeyboardButton(text="◀️ Назад", callback_data="back_main")],
    ])

def admin_kb():
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="➕ Начислить баланс", callback_data="admin_add_balance")],
        [InlineKeyboardButton(text="📊 Статистика", callback_data="admin_stats")],
        [InlineKeyboardButton(text="◀️ Назад", callback_data="back_main")],
    ])

bot = Bot(token=BOT_TOKEN, default=DefaultBotProperties(parse_mode=ParseMode.HTML))
dp = Dispatcher()

@dp.message(CommandStart())
async def cmd_start(message: Message):
    user_id = message.from_user.id
    username = message.from_user.username or ""
    full_name = message.from_user.full_name or ""
    referrer_id = None
    if message.text and len(message.text.split()) > 1:
        try:
            referrer_id = int(message.text.split()[1])
            if referrer_id == user_id:
                referrer_id = None
        except:
            pass
    create_user(user_id, username, full_name, referrer_id)
    if referrer_id and get_user(referrer_id):
        update_balance(referrer_id, 200)
        try:
            await bot.send_message(referrer_id, f"🎉 По твоей ссылке зашёл новый игрок! +200 монет")
        except:
            pass
    is_admin = user_id in ADMIN_IDS
    await message.answer(
        f"<b>🔥 Добро пожаловать в GiftStorm!</b>\n\nОткрывай кейсы, играй и выигрывай NFT-подарки.\n\n💰 Стартовый баланс: <b>1000</b> монет",
        reply_markup=main_kb(is_admin)
    )

@dp.message(F.text == "💰 Баланс")
async def show_balance(message: Message):
    await message.answer(f"💰 Твой баланс: <b>{get_balance(message.from_user.id):.0f}</b> монет")

@dp.message(F.text == "👤 Профиль")
async def show_profile(message: Message):
    user = get_user(message.from_user.id)
    if not user:
        await message.answer("Сначала /start")
        return
    await message.answer(f"<b>👤 Профиль</b>\n\nID: <code>{user[0]}</code>\nИмя: {user[2]}\nБаланс: <b>{user[3]:.0f}</b> монет")

@dp.message(F.text == "🎁 Кейсы")
async def show_cases(message: Message):
    await message.answer("<b>🎁 Выбери кейс:</b>", reply_markup=cases_kb())

@dp.message(F.text == "🎮 Игры")
async def show_games(message: Message):
    await message.answer("<b>🎮 Выбери игру:</b>", reply_markup=games_kb())

@dp.message(F.text == "📦 Инвентарь")
async def show_inventory(message: Message):
    conn = sqlite3.connect("giftstorm.db")
    cur = conn.cursor()
    cur.execute("SELECT item_name, item_price, rarity FROM inventory WHERE user_id = ? ORDER BY item_price DESC LIMIT 15", (message.from_user.id,))
    items = cur.fetchall()
    conn.close()
    if not items:
        await message.answer("Инвентарь пуст")
        return
    text = "<b>📦 Инвентарь:</b>\n\n"
    for name, price, rarity in items:
        text += f"{RARITY_EMOJI.get(rarity, '⚪')} {name} — {price:.0f}\n"
    await message.answer(text)

@dp.message(F.text == "🔗 Реферал")
async def show_ref(message: Message):
    bot_info = await bot.get_me()
    link = f"https://t.me/{bot_info.username}?start={message.from_user.id}"
    await message.answer(f"<b>🔗 Реферальная ссылка:</b>\n\n<code>{link}</code>\n\n+200 монет за друга")

@dp.message(F.text == "🛠 Админ-панель")
async def admin_panel(message: Message):
    if message.from_user.id not in ADMIN_IDS:
        return
    await message.answer("<b>🛠 Админ-панель</b>", reply_markup=admin_kb())

@dp.callback_query(F.data == "back_main")
async def back_main(callback: CallbackQuery):
    await callback.message.delete()
    await callback.answer()

@dp.callback_query(F.data.startswith("case_"))
async def open_case(callback: CallbackQuery):
    case_id = callback.data.split("_")[1]
    case = CASES.get(case_id)
    if not case:
        await callback.answer("Кейс не найден", show_alert=True)
        return
    user_id = callback.from_user.id
    bal = get_balance(user_id)
    if case_id == "daily":
        if not can_open_daily(user_id):
            await callback.answer("Уже открывал сегодня!", show_alert=True)
            return
        set_daily_opened(user_id)
    else:
        if bal < case["price"]:
            await callback.answer("Недостаточно монет!", show_alert=True)
            return
        update_balance(user_id, -case["price"])
    items = case["items"]
    weights = [i[3] for i in items]
    chosen = random.choices(items, weights=weights, k=1)[0]
    name, price, rarity, _ = chosen
    conn = sqlite3.connect("giftstorm.db")
    cur = conn.cursor()
    cur.execute("INSERT INTO inventory (user_id, item_name, item_price, rarity) VALUES (?, ?, ?, ?)", (user_id, name, price, rarity))
    conn.commit()
    conn.close()
    update_balance(user_id, price)
    await callback.message.edit_text(
        f"<b>{case['emoji']} {case['name']}</b>\n\nТы выбил:\n{RARITY_EMOJI[rarity]} <b>{name}</b>\n+{price:.0f} монет\n\n💰 Баланс: <b>{get_balance(user_id):.0f}</b>",
        reply_markup=InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="🎁 Ещё", callback_data=f"case_{case_id}")],
            [InlineKeyboardButton(text="◀️ Кейсы", callback_data="show_cases")]
        ])
    )
    await callback.answer()

@dp.callback_query(F.data == "show_cases")
async def show_cases_cb(callback: CallbackQuery):
    await callback.message.edit_text("<b>🎁 Выбери кейс:</b>", reply_markup=cases_kb())
    await callback.answer()

@dp.callback_query(F.data == "game_crash")
async def crash_start(callback: CallbackQuery):
    await callback.message.edit_text("<b>🚀 Crash</b>\n\nВыбери ставку:", reply_markup=InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="50", callback_data="crash_bet_50"), InlineKeyboardButton(text="100", callback_data="crash_bet_100"), InlineKeyboardButton(text="250", callback_data="crash_bet_250")],
        [InlineKeyboardButton(text="500", callback_data="crash_bet_500"), InlineKeyboardButton(text="1000", callback_data="crash_bet_1000")],
        [InlineKeyboardButton(text="◀️ Назад", callback_data="back_games")]
    ]))
    await callback.answer()

@dp.callback_query(F.data.startswith("crash_bet_"))
async def crash_play(callback: CallbackQuery):
    bet = int(callback.data.split("_")[2])
    user_id = callback.from_user.id
    if get_balance(user_id) < bet:
        await callback.answer("Недостаточно монет!", show_alert=True)
        return
    update_balance(user_id, -bet)
    crash_point = round(random.uniform(1.0, 8.0), 2)
    if random.random() < 0.2:
        crash_point = round(random.uniform(1.0, 1.4), 2)
    cashout = round(random.uniform(1.05, min(crash_point - 0.05, 4.5)), 2)
    if cashout >= crash_point:
        result = f"💥 Улетела на x{crash_point}"
        win = 0
    else:
        win = int(bet * cashout)
        update_balance(user_id, win)
        result = f"✅ Забрал x{cashout}\n+{win}"
    await callback.message.edit_text(f"<b>🚀 Crash</b>\n\nСтавка: {bet}\n{result}\n\n💰 {get_balance(user_id):.0f}", reply_markup=InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="🔄 Ещё", callback_data="game_crash")],
        [InlineKeyboardButton(text="◀️ Игры", callback_data="back_games")]
    ]))
    await callback.answer()

@dp.callback_query(F.data == "game_bj")
async def bj_start(callback: CallbackQuery):
    await callback.message.edit_text("<b>🃏 Blackjack</b>\n\nВыбери ставку:", reply_markup=InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="50", callback_data="bj_bet_50"), InlineKeyboardButton(text="100", callback_data="bj_bet_100"), InlineKeyboardButton(text="250", callback_data="bj_bet_250")],
        [InlineKeyboardButton(text="500", callback_data="bj_bet_500")],
        [InlineKeyboardButton(text="◀️ Назад", callback_data="back_games")]
    ]))
    await callback.answer()

@dp.callback_query(F.data.startswith("bj_bet_"))
async def bj_play(callback: CallbackQuery):
    bet = int(callback.data.split("_")[2])
    user_id = callback.from_user.id
    if get_balance(user_id) < bet:
        await callback.answer("Недостаточно!", show_alert=True)
        return
    update_balance(user_id, -bet)
    def card(): return random.randint(2, 11)
    player = sum([card(), card()])
    dealer = sum([card(), card()])
    while dealer < 17:
        dealer += card()
    if player > 21:
        result = f"Перебор ({player})"
        win = 0
    elif dealer > 21 or player > dealer:
        win = bet * 2
        update_balance(user_id, win)
        result = f"Победа! {player} vs {dealer} +{win}"
    elif player == dealer:
        update_balance(user_id, bet)
        result = f"Ничья {player}"
        win = bet
    else:
        result = f"Проигрыш {player} < {dealer}"
        win = 0
    await callback.message.edit_text(f"<b>🃏 Blackjack</b>\n\n{result}\n\n💰 {get_balance(user_id):.0f}", reply_markup=InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="🔄 Ещё", callback_data="game_bj")],
        [InlineKeyboardButton(text="◀️ Игры", callback_data="back_games")]
    ]))
    await callback.answer()

@dp.callback_query(F.data == "game_upgrade")
async def upgrade_start(callback: CallbackQuery):
    await callback.message.edit_text("<b>⬆️ Апгрейд</b>\n\nВыбери ставку:", reply_markup=InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="100", callback_data="up_bet_100"), InlineKeyboardButton(text="300", callback_data="up_bet_300"), InlineKeyboardButton(text="500", callback_data="up_bet_500")],
        [InlineKeyboardButton(text="1000", callback_data="up_bet_1000")],
        [InlineKeyboardButton(text="◀️ Назад", callback_data="back_games")]
    ]))
    await callback.answer()

@dp.callback_query(F.data.startswith("up_bet_"))
async def upgrade_choose(callback: CallbackQuery):
    bet = int(callback.data.split("_")[2])
    await callback.message.edit_text(f"Ставка {bet}. Выбери множитель:", reply_markup=InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="x1.5 (70%)", callback_data=f"up_do_{bet}_1.5"), InlineKeyboardButton(text="x2 (50%)", callback_data=f"up_do_{bet}_2")],
        [InlineKeyboardButton(text="x3 (30%)", callback_data=f"up_do_{bet}_3"), InlineKeyboardButton(text="x5 (15%)", callback_data=f"up_do_{bet}_5")],
        [InlineKeyboardButton(text="◀️", callback_data="game_upgrade")]
    ]))
    await callback.answer()

@dp.callback_query(F.data.startswith("up_do_"))
async def upgrade_do(callback: CallbackQuery):
    parts = callback.data.split("_")
    bet = int(parts[2])
    mult = float(parts[3])
    chance = {1.5: 70, 2.0: 50, 3.0: 30, 5.0: 15}.get(mult, 20)
    user_id = callback.from_user.id
    if get_balance(user_id) < bet:
        await callback.answer("Недостаточно!", show_alert=True)
        return
    update_balance(user_id, -bet)
    if random.randint(1, 100) <= chance:
        win = int(bet * mult)
        update_balance(user_id, win)
        result = f"✅ Успех x{mult} +{win}"
    else:
        result = f"❌ Не удалось"
    await callback.message.edit_text(f"<b>⬆️ Апгрейд</b>\n\n{result}\n\n💰 {get_balance(user_id):.0f}", reply_markup=InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="🔄 Ещё", callback_data="game_upgrade")],
        [InlineKeyboardButton(text="◀️ Игры", callback_data="back_games")]
    ]))
    await callback.answer()

@dp.callback_query(F.data == "game_cow")
async def cow_start(callback: CallbackQuery):
    await callback.message.edit_text("<b>🐮 Коровка</b>\n\nВыбери ставку:", reply_markup=InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="50", callback_data="cow_50"), InlineKeyboardButton(text="100", callback_data="cow_100"), InlineKeyboardButton(text="200", callback_data="cow_200")],
        [InlineKeyboardButton(text="500", callback_data="cow_500")],
        [InlineKeyboardButton(text="◀️ Назад", callback_data="back_games")]
    ]))
    await callback.answer()

@dp.callback_query(F.data.startswith("cow_"))
async def cow_play(callback: CallbackQuery):
    bet = int(callback.data.split("_")[1])
    user_id = callback.from_user.id
    if get_balance(user_id) < bet:
        await callback.answer("Недостаточно!", show_alert=True)
        return
    update_balance(user_id, -bet)
    roll = random.randint(1, 100)
    if roll <= 40:
        win = int(bet * random.uniform(0.4, 0.9))
        result = f"🐮 Мало молока +{win}"
    elif roll <= 80:
        win = int(bet * random.uniform(1.3, 2.2))
        result = f"🥛 Хороший удой +{win}"
    else:
        win = int(bet * random.uniform(2.8, 4.5))
        result = f"🎉 Отличный удой +{win}"
    update_balance(user_id, win)
    await callback.message.edit_text(f"<b>🐮 Коровка</b>\n\n{result}\n\n💰 {get_balance(user_id):.0f}", reply_markup=InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="🔄 Ещё", callback_data="game_cow")],
        [InlineKeyboardButton(text="◀️ Игры", callback_data="back_games")]
    ]))
    await callback.answer()

@dp.callback_query(F.data == "back_games")
async def back_games(callback: CallbackQuery):
    await callback.message.edit_text("<b>🎮 Выбери игру:</b>", reply_markup=games_kb())
    await callback.answer()

@dp.callback_query(F.data == "admin_add_balance")
async def admin_add_start(callback: CallbackQuery):
    if callback.from_user.id not in ADMIN_IDS:
        return
    await callback.message.edit_text("Отправь в чат:\n<code>ID сумма</code>\n\nПример:\n<code>1581076393 10000</code>")
    await callback.answer()

@dp.message(F.text.regexp(r"^\d+\s+\d+$"))
async def admin_add_balance_msg(message: Message):
    if message.from_user.id not in ADMIN_IDS:
        return
    try:
        target_id, amount = map(int, message.text.split())
        if not get_user(target_id):
            create_user(target_id, "", "User")
        update_balance(target_id, amount)
        await message.answer(f"✅ Начислено {amount} пользователю {target_id}")
        try:
            await bot.send_message(target_id, f"💰 Тебе начислено <b>{amount}</b> монет!")
        except:
            pass
    except:
        await message.answer("Ошибка формата")

@dp.callback_query(F.data == "admin_stats")
async def admin_stats(callback: CallbackQuery):
    if callback.from_user.id not in ADMIN_IDS:
        return
    conn = sqlite3.connect("giftstorm.db")
    cur = conn.cursor()
    cur.execute("SELECT COUNT(*), SUM(balance) FROM users")
    total, money = cur.fetchone()
    conn.close()
    await callback.message.edit_text(f"<b>📊 Статистика</b>\n\nПользователей: {total}\nВсего монет: {money or 0:.0f}", reply_markup=admin_kb())
    await callback.answer()

async def main():
    init_db()
    print("GiftStorm запущен!")
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())
