from aiogram import Router
from aiogram.filters import Command
from aiogram.types import Message
from loguru import logger
import sqlite3

from database import ban_user, unban_user
from utils.helpers import format_price
from config import DB_PATH, YOUR_USER_ID

router = Router()

# Проверка админа
def is_admin(user_id: int) -> bool:
    return user_id == YOUR_USER_ID

@router.message(Command("admin_stats"))
async def cmd_admin_stats(message: Message):
    """Общая статистика бота (только админ)"""
    if not is_admin(message.from_user.id):
        await message.answer("❌ Нет доступа")
        return
    
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    
    c.execute("SELECT COUNT(*) FROM users")
    total_users = c.fetchone()[0]
    
    c.execute("""
        SELECT 
            COUNT(*) as total_sales,
            COALESCE(SUM(amount), 0) as total_earned
        FROM transactions WHERE status = 'paid'
    """)
    total_sales, total_earned = c.fetchone()
    
    c.execute("SELECT COUNT(*) FROM products")
    total_products = c.fetchone()[0]
    
    c.execute("SELECT COUNT(*) FROM donate_buttons")
    total_donates = c.fetchone()[0]
    
    c.execute("SELECT COUNT(*) FROM users WHERE banned = 1")
    total_banned = c.fetchone()[0]
    
    conn.close()
    
    text = (
        f"📊 <b>Общая статистика бота</b>\n\n"
        f"👥 Пользователей: {total_users}\n"
        f"🚫 Забанено: {total_banned}\n"
        f"🛒 Товаров: {total_products}\n"
        f"💰 Донат-кнопок: {total_donates}\n\n"
        f"💸 Продаж: {total_sales}\n"
        f"⭐ Оборот: {format_price(total_earned)}"
    )
    
    await message.answer(text, parse_mode="HTML")

@router.message(Command("admin_users"))
async def cmd_admin_users(message: Message):
    """Список пользователей (только админ)"""
    if not is_admin(message.from_user.id):
        await message.answer("❌ Нет доступа")
        return
    
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("SELECT user_id, registered_at, banned FROM users ORDER BY registered_at DESC LIMIT 20")
    users = c.fetchall()
    conn.close()
    
    if not users:
        await message.answer("Нет пользователей")
        return
    
    text = "👥 <b>Последние 20 пользователей:</b>\n\n"
    for user in users:
        user_id, registered_at, banned = user
        status = "🚫" if banned else "✅"
        text += f"{status} <code>{user_id}</code> — {registered_at[:10]}\n"
    
    await message.answer(text, parse_mode="HTML")

@router.message(Command("admin_broadcast"))
async def cmd_admin_broadcast(message: Message):
    """Рассылка (только админ)"""
    if not is_admin(message.from_user.id):
        await message.answer("❌ Нет доступа")
        return
    
    text = message.text.replace("/admin_broadcast", "").strip()
    
    if not text:
        await message.answer("❌ Напиши текст рассылки после команды\nПример: /admin_broadcast Всем привет!")
        return
    
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("SELECT user_id FROM users WHERE banned = 0")
    users = c.fetchall()
    conn.close()
    
    sent = 0
    failed = 0
    
    await message.answer(f"📢 Начинаю рассылку {len(users)} пользователям...")
    
    for user in users:
        try:
            await message.bot.send_message(user[0], text, parse_mode="HTML")
            sent += 1
        except Exception as e:
            failed += 1
            logger.error(f"Ошибка рассылки {user[0]}: {e}")
    
    await message.answer(f"✅ Отправлено: {sent}\n❌ Не доставлено: {failed}")

@router.message(Command("admin_ban"))
async def cmd_admin_ban(message: Message):
    """Забанить пользователя (только админ)"""
    if not is_admin(message.from_user.id):
        await message.answer("❌ Нет доступа")
        return
    
    args = message.text.split()
    if len(args) < 2:
        await message.answer("❌ Укажи ID пользователя\nПример: /admin_ban 123456789")
        return
    
    try:
        target_id = int(args[1])
    except ValueError:
        await message.answer("❌ ID должен быть числом")
        return
    
    if target_id == YOUR_USER_ID:
        await message.answer("❌ Нельзя забанить админа")
        return
    
    ban_user(target_id, message.from_user.id)
    await message.answer(f"✅ Пользователь {target_id} забанен")

@router.message(Command("admin_unban"))
async def cmd_admin_unban(message: Message):
    """Разбанить пользователя (только админ)"""
    if not is_admin(message.from_user.id):
        await message.answer("❌ Нет доступа")
        return
    
    args = message.text.split()
    if len(args) < 2:
        await message.answer("❌ Укажи ID пользователя\nПример: /admin_unban 123456789")
        return
    
    try:
        target_id = int(args[1])
    except ValueError:
        await message.answer("❌ ID должен быть числом")
        return
    
    unban_user(target_id, message.from_user.id)
    await message.answer(f"✅ Пользователь {target_id} разбанен")