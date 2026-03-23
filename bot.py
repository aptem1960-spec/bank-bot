import asyncio
import sqlite3
import logging
from aiogram import Bot, Dispatcher, types, F
from aiogram.filters import Command
from aiogram.types import ReplyKeyboardMarkup, KeyboardButton

# ==========================================
# ВСТАВЬ ТОКЕН СЮДА
TOKEN = "8779434869:AAHL4vjMz2E9IH973glMl91GHYn5B2V2Gzs"
# ==========================================

logging.basicConfig(level=logging.INFO)
bot = Bot(token=TOKEN)
dp = Dispatcher()
START_BALANCE = 1000

# === БАЗА ДАННЫХ ===
def db_start():
    conn = sqlite3.connect('bank.db')
    cur = conn.cursor()
    cur.execute("""
        CREATE TABLE IF NOT EXISTS users (
            user_id INTEGER PRIMARY KEY,
            username TEXT,
            balance INTEGER
        )
    """)
    conn.commit()
    conn.close()

def register_user(user_id, username):
    conn = sqlite3.connect('bank.db')
    cur = conn.cursor()
    cur.execute("SELECT user_id FROM users WHERE user_id = ?", (user_id,))
    if cur.fetchone() is None:
        cur.execute("INSERT INTO users VALUES (?, ?, ?)", (user_id, username, START_BALANCE))
        conn.commit()
        conn.close()
        return True
    conn.close()
    return False

def get_balance(user_id):
    conn = sqlite3.connect('bank.db')
    cur = conn.cursor()
    cur.execute("SELECT balance FROM users WHERE user_id = ?", (user_id,))
    result = cur.fetchone()
    conn.close()
    return result[0] if result else 0

def transfer_money(sender_id, receiver_username, amount):
    conn = sqlite3.connect('bank.db')
    cur = conn.cursor()
    cur.execute("SELECT balance FROM users WHERE user_id = ?", (sender_id,))
    sender_bal = cur.fetchone()
    
    if not sender_bal or sender_bal[0] < amount:
        conn.close()
        return "error_balance"
    
    receiver_username = receiver_username.replace("@", "")
    cur.execute("SELECT user_id FROM users WHERE username = ?", (receiver_username,))
    receiver = cur.fetchone()
    
    if not receiver:
        conn.close()
        return "error_user"
    
    receiver_id = receiver[0]
    if receiver_id == sender_id:
        conn.close()
        return "error_self"

    try:
        cur.execute("UPDATE users SET balance = balance - ? WHERE user_id = ?", (amount, sender_id))
        cur.execute("UPDATE users SET balance = balance + ? WHERE user_id = ?", (amount, receiver_id))
        conn.commit()
        conn.close()
        return "success"
    except Exception:
        conn.close()
        return "error_db"

# === КНОПКИ ===
main_kb = ReplyKeyboardMarkup(
    keyboard=[[KeyboardButton(text="💰 Мой кошелек")], [KeyboardButton(text="💸 Перевести Бубли")]],
    resize_keyboard=True
)

# === ЛОГИКА ===
@dp.message(Command("start"))
async def cmd_start(message: types.Message):
    is_new = register_user(message.from_user.id, message.from_user.username)
    db_start()
    if is_new:
        await message.answer(f"Привет! Твой счет открыт. Баланс: {START_BALANCE} бублей.", reply_markup=main_kb)
    else:
        await message.answer("С возвращением в Банк!", reply_markup=main_kb)

@dp.message(F.text == "💰 Мой кошелек")
async def show_balance(message: types.Message):
    bal = get_balance(message.from_user.id)
    await message.answer(f"💳 Твой баланс: {bal} Бублей")

@dp.message(F.text == "💸 Перевести Бубли")
async def ask_transfer(message: types.Message):
    await message.answer("Пиши: /pay @друг 100")

@dp.message(Command("pay"))
async def process_transfer(message: types.Message):
    try:
        args = message.text.split()
        if len(args) != 3:
            await message.answer("Ошибка! Пиши так: /pay @друг 100")
            return
        res = transfer_money(message.from_user.id, args[1], int(args[2]))
        if res == "success": await message.answer("✅ Успешно!")
        elif res == "error_balance": await message.answer("❌ Мало денег!")
        elif res == "error_user": await message.answer("❌ Друг не найден!")
        else: await message.answer("❌ Ошибка.")
    except:
        await message.answer("Сумма должна быть числом!")

async def main():
    db_start()
    print("Бот запущен на серверах GitHub!")
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())
