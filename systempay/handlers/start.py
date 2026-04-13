from aiogram import Router
from aiogram.filters import CommandStart, Command
from aiogram.types import Message
from aiogram.utils.deep_linking import create_start_link
from aiogram.filters import CommandObject
from loguru import logger
import re

from database import get_user, get_product_by_code, get_donate_by_code
from utils.helpers import check_ban, format_price
from config import BOT_USERNAME
from handlers.payments import show_product
from handlers.donate import start_donate_process
from aiogram.fsm.context import FSMContext

router = Router()

@router.message(CommandStart())
async def cmd_start(message: Message, command: CommandObject, state: FSMContext):
    """Единый обработчик /start"""
    user_id = message.from_user.id
    full_name = message.from_user.full_name
    args = command.args
    
    logger.info(f"/start от {user_id} с параметром: {args}")
    
    if not await check_ban(message):
        return
    
    # --- 1. Обработка разных параметров ---
    if args:
        # Донаты
        if args.startswith('donate_'):
            try:
                code = args
                donate = get_donate_by_code(code)
                
                if not donate:
                    await message.answer("❌ Донат-кнопка не найдена")
                    return
                
                await start_donate_process(message, donate, state)
                return
            except Exception as e:
                logger.error(f"Ошибка доната: {e}")
                await message.answer("❌ Ошибка обработки доната")
                return
        
        # Покупка товара по уникальному коду (prod_XXX)
        if args.startswith('prod_'):
            try:
                code = args
                product = get_product_by_code(code)
                
                if not product:
                    await message.answer("❌ Ссылка недействительна или товар удалён.")
                    return
                
                product_id = product[0]
                await show_product(message, product_id, user_id)
                return
                
            except Exception as e:
                logger.error(f"Ошибка при обработке prod_ ссылки: {e}")
                await message.answer("❌ Неверная ссылка на товар")
                return
    
    # --- 2. Если параметров нет или это просто /start ---
    get_user(user_id)
    
    welcome_text = (
        f"👋 Привет, {full_name}!\n\n"
        f"Это бот для приема платежей в Telegram Stars.\n\n"
        f"📌 Твой ID: <code>{user_id}</code>\n\n"
        f"📱 Доступные команды:\n"
        f"/add_product — добавить товар\n"
        f"/add_donate — создать донат-кнопку\n"
        f"/my_products — мои товары\n"
        f"/stats — статистика\n"
        f"/help — помощь"
    )
    
    await message.answer(welcome_text, parse_mode="HTML")

@router.message(Command("help"))
async def cmd_help(message: Message):
    """Справка по боту"""
    help_text = (
        "📚 <b>Справка по боту</b>\n\n"
        "<b>Товары:</b>\n"
        "/add_product — добавить новый товар\n"
        "/my_products — список ваших товаров\n"
        "/delete_product ID — удалить товар (ID из /my_products)\n\n"
        "<b>Донаты:</b>\n"
        "/add_donate — создать донат-кнопку\n\n"
        "<b>Другое:</b>\n"
        "/help — эта справка"
    )
    await message.answer(help_text, parse_mode="HTML")