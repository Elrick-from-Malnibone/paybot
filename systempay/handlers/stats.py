from aiogram import Router, F
from aiogram.filters import Command
from aiogram.types import Message
from loguru import logger
import sqlite3

from database import get_user
from utils.helpers import check_ban, format_price
from config import DB_PATH

router = Router()

@router.message(Command("stats"))
async def cmd_stats(message: Message):
    """Показать статистику продаж"""
    user_id = message.from_user.id
    
    if not await check_ban(message):
        return
    
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    
    # Общая статистика
    c.execute("""
        SELECT 
            COUNT(*) as total_sales,
            COALESCE(SUM(amount), 0) as total_earned
        FROM transactions 
        WHERE to_user = ? AND status = 'paid'
    """, (user_id,))
    
    total_sales, total_earned = c.fetchone()
    
    # Последние 5 продаж
    c.execute("""
        SELECT from_user, amount, created_at, type
        FROM transactions 
        WHERE to_user = ? AND status = 'paid'
        ORDER BY created_at DESC
        LIMIT 5
    """, (user_id,))
    
    last_sales = c.fetchall()
    conn.close()
    
    # Формируем текст
    text = f"📊 <b>Твоя статистика</b>\n\n"
    text += f"💰 Продаж: {total_sales}\n"
    text += f"⭐ Заработано: {format_price(total_earned)}\n\n"
    
    if last_sales:
        text += "<b>Последние продажи:</b>\n"
        for sale in last_sales:
            buyer_id, amount, created_at, sale_type = sale
            # Пробуем получить имя покупателя
            try:
                buyer_chat = await message.bot.get_chat(buyer_id)
                buyer_name = buyer_chat.full_name or f"ID {buyer_id}"
            except:
                buyer_name = f"ID {buyer_id}"
            
            # Обрезаем имя если слишком длинное
            if len(buyer_name) > 20:
                buyer_name = buyer_name[:17] + "..."
            
            type_emoji = "🎁" if sale_type == 'donate' else "🛒"
            text += f"\n{type_emoji} {buyer_name}: {format_price(amount)}"
    else:
        text += "<i>Пока нет продаж</i>"
    
    await message.answer(text, parse_mode="HTML")