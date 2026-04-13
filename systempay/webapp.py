from aiohttp import web
import json
import sqlite3
from loguru import logger
from config import DB_PATH, YOUR_USER_ID, BOT_USERNAME
from database import get_product, create_payment_link
from aiogram import Bot
from config import BOT_TOKEN

bot = Bot(token=BOT_TOKEN)

# CORS middleware
@web.middleware
async def cors_middleware(request, handler):
    response = await handler(request)
    response.headers['Access-Control-Allow-Origin'] = '*'
    response.headers['Access-Control-Allow-Methods'] = 'GET, POST, OPTIONS'
    response.headers['Access-Control-Allow-Headers'] = 'Content-Type'
    return response

routes = web.RouteTableDef()

@routes.options('/api/create_invoice')
async def options_create_invoice(request):
    """Preflight OPTIONS request"""
    return web.Response(status=200)

@routes.get('/api/products')
async def get_products(request):
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("SELECT id, name, price, content_type FROM products WHERE user_id = ? ORDER BY created_at DESC", (YOUR_USER_ID,))
    products = [{'id': row[0], 'name': row[1], 'price': row[2], 'type': row[3]} for row in c.fetchall()]
    conn.close()
    return web.json_response(products)

@routes.get('/api/donate')
async def get_donate(request):
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("SELECT name, thank_you FROM donate_buttons WHERE user_id = ? LIMIT 1", (YOUR_USER_ID,))
    row = c.fetchone()
    conn.close()
    return web.json_response({'name': row[0], 'thank_you': row[1]} if row else None)

@routes.post('/api/deliver')
async def deliver_product(request):
    data = await request.json()
    return web.json_response({'status': 'ok', 'message': 'Товар будет выдан после оплаты'})

@routes.post('/api/create_invoice')
async def create_invoice(request):
    try:
        data = await request.json()
        invoice_type = data.get('type', 'product')
        user_id = data.get('user_id')
        
        # Донат
        if invoice_type == 'donate':
            title = data.get('title')
            thank_you = data.get('thank_you')
            
            # Создаём инвойс с минимальной суммой (1 ⭐), пользователь сам укажет сумму
            invoice_link = await bot.create_invoice_link(
                title=title,
                description=thank_you,
                payload=f"donate_{user_id}",
                provider_token="",
                currency="XTR",
                prices=[{"label": title, "amount": 1}]
            )
            return web.json_response({'ok': True, 'invoice_link': invoice_link})
        
        # Товар
        else:
            product_id = data.get('product_id')
            amount = data.get('amount')
            title = data.get('title')
            
            invoice_link = await bot.create_invoice_link(
                title=title,
                description=f"Покупка: {title}",
                payload=f"pay_{product_id}_{user_id}",
                provider_token="",
                currency="XTR",
                prices=[{"label": title, "amount": amount}]
            )
            return web.json_response({'ok': True, 'invoice_link': invoice_link})
            
    except Exception as e:
        logger.error(f"Ошибка создания инвойса: {e}")
        return web.json_response({'ok': False, 'error': str(e)}, status=500)

async def start_webapp():
    app = web.Application(middlewares=[cors_middleware])
    app.add_routes(routes)
    runner = web.AppRunner(app)
    await runner.setup()
    site = web.TCPSite(runner, 'localhost', 8080)
    await site.start()
    logger.info()