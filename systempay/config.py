import os
from dotenv import load_dotenv

load_dotenv()

BOT_TOKEN = os.getenv("BOT_TOKEN")
ADMIN_IDS = [int(id) for id in os.getenv("ADMIN_IDS", "").split(",") if id]

# Твой Telegram ID (для админки)
YOUR_USER_ID = 

# Путь к базе данных
DB_PATH = "bot.db"

# Водяной знак
WATERMARK = "👾 @System_Paybot — принимай платежи без регистрации"

# Юзернейм бота (БЕЗ @)
BOT_USERNAME = "поставь имя своего бота"