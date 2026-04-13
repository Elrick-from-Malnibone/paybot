from loguru import logger
from aiogram.types import Message
from config import YOUR_USER_ID
import sqlite3
from database import get_user

def setup_logging():
    """Настройка логирования (уже в main.py, но оставим для совместимости)"""
    pass

def is_admin(user_id: int) -> bool:
    """Проверка, является ли пользователь админом"""
    return user_id == YOUR_USER_ID

async def check_ban(message: Message) -> bool:
    """Проверка, не забанен ли пользователь. Если забанен - кидает сообщение"""
    user_id = message.from_user.id
    
    # Для админа бан не работает
    if is_admin(user_id):
        return True
    
    # Получаем пользователя из БД
    conn = sqlite3.connect('bot.db')
    c = conn.cursor()
    c.execute("SELECT banned FROM users WHERE user_id = ?", (user_id,))
    result = c.fetchone()
    conn.close()
    
    if result and result[0] == 1:
        await message.answer("❌ Вы забанены в этом боте.")
        logger.warning(f"Заблокированный пользователь {user_id} попытался выполнить действие")
        return False
    return True

def format_price(price: int) -> str:
    """Форматирует цену со звездочкой"""
    return f"{price} ⭐"

def safe_int(value) -> int:
    """Безопасное преобразование в int"""
    try:
        return int(value)
    except (ValueError, TypeError):
        return 0