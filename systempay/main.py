import asyncio
from aiogram import Bot, Dispatcher
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.enums.parse_mode import ParseMode
from aiogram.client.default import DefaultBotProperties
from webapp import start_webapp
from loguru import logger
import sys

from config import BOT_TOKEN
from database import init_db
from handlers import start, products, donate, payments, admin, stats

# Настройка Loguru
logger.remove()
logger.add(
    sys.stdout,
    format="<green>{time:YYYY-MM-DD HH:mm:ss}</green> | <level>{level: <8}</level> | <cyan>{name}</cyan>:<cyan>{function}</cyan>:<cyan>{line}</cyan> - <level>{message}</level>",
    level="INFO"
)
logger.add(
    "logs/bot.log",
    rotation="10 MB",
    retention="30 days",
    format="{time} | {level} | {name}:{function}:{line} - {message}",
    level="DEBUG"
)

# Инициализация бота
bot = Bot(
    token=BOT_TOKEN, 
    default=DefaultBotProperties(parse_mode=ParseMode.HTML)
)
storage = MemoryStorage()
dp = Dispatcher(storage=storage)

# Регистрируем роутеры
dp.include_router(donate.router)
dp.include_router(payments.router)
dp.include_router(products.router)
dp.include_router(admin.router)
dp.include_router(stats.router)
dp.include_router(start.router)

async def main():
    logger.info("🚀 Запуск System_Pay_Bot...")
    
    try:
        init_db()
        logger.success("✅ База данных инициализирована")
    except Exception as e:
        logger.error(f"❌ Ошибка БД: {e}")
        return
    
    # Запускаем API для Mini App (в фоне)
    await start_webapp()
    
    await bot.delete_webhook(drop_pending_updates=True)
    logger.info("🔄 Старые апдейты сброшены")
    
    try:
        logger.info("🤖 Бот запущен и ждет команды...")
        await dp.start_polling(bot, allowed_updates=dp.resolve_used_update_types())
    except Exception as e:
        logger.error(f"❌ Ошибка при работе: {e}")
    finally:
        logger.info("🛑 Бот остановлен")
        await bot.session.close()

if __name__ == "__main__":
    asyncio.run(main())