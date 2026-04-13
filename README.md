# PayBot

Telegram-бот для приёма платежей с веб-интерфейсом. Продаёт товары, обрабатывает донаты, админку и статистику.

## Установка

```bash
git clone https://github.com/yourname/paybot.git
cd paybot
python -m venv venv
source venv/bin/activate  # venv\Scripts\activate на Windows
pip install -r requirements.txt
```

Создай `.env`:
```env
BOT_TOKEN=your_telegram_bot_token
```

## Запуск

```bash
python main.py
```

Бот запустится с логами в консоли и файле `logs/bot.log`. Веб-интерфейс доступен на `localhost:8000`.

## Использование

- `/start` — меню
- `/products` — каталог товаров
- `/donate` — донаты
- Админ-команды — управление товарами и статистикой

Платежи через Telegram Payments. Данные в SQLite.