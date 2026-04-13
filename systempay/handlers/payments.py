from aiogram import Router, types, F
from aiogram.filters import Command, CommandObject
from aiogram.types import Message, PreCheckoutQuery, LabeledPrice
from loguru import logger

from database import get_product, save_pending, get_pending, delete_pending, save_transaction
from utils.helpers import check_ban, format_price
from config import WATERMARK

router = Router()

async def show_product(message: Message, product_id: int, user_id: int):
    """Показать товар и кнопку оплаты"""
    product = get_product(product_id)
    
    if not product:
        await message.answer("❌ Товар не найден")
        return
    
    prod_id, seller_id, name, price, content, created_at, content_type = product
    
    if seller_id == user_id:
        await message.answer("❌ Это твой собственный товар. Купить нельзя.")
        return
    
    save_pending(
        user_id=user_id,
        product_id=product_id,
        seller_id=seller_id,
        price=price,
        content_type=content_type,
        content=content
    )
    
    type_emoji = "📝" if content_type == 'text' else "📎"
    type_text = "Текст/ссылка" if content_type == 'text' else "Файл"
    
    text = (
        f"🛒 <b>{name}</b>\n\n"
        f"{type_emoji} Тип: {type_text}\n"
        f"💰 Цена: {format_price(price)}\n\n"
        f"<i>После оплаты товар придёт сразу в этот чат</i>"
    )
    
    prices = [LabeledPrice(label=f"Товар: {name}", amount=price)]
    
    await message.answer_invoice(
        title=name,
        description=f"Покупка товара: {name}",
        payload=f"pay_{product_id}_{user_id}",
        provider_token="",
        currency="XTR",
        prices=prices,
        start_parameter="pay",
        need_email=False,
        need_phone_number=False,
        need_shipping_address=False,
        is_flexible=False,
        reply_markup=None
    )
    
    logger.info(f"Счёт выставлен: пользователь {user_id} покупает товар {product_id} за {price} ⭐")

@router.pre_checkout_query()
async def pre_checkout_handler(pre_checkout_q: PreCheckoutQuery):
    await pre_checkout_q.answer(ok=True)
    logger.info(f"PreCheckout подтверждён: {pre_checkout_q.id}")

@router.message(F.successful_payment)
async def successful_payment_handler(message: Message):
    """Обработка успешного платежа"""
    user_id = message.from_user.id
    payment = message.successful_payment
    
    payload = payment.invoice_payload
    
    try:
        _, product_id_str, buyer_id_str = payload.split('_')
        product_id = int(product_id_str)
        buyer_id = int(buyer_id_str)
    except:
        logger.error(f"Неверный формат payload: {payload}")
        await message.answer("❌ Ошибка обработки платежа.")
        return
    
    pending = get_pending(buyer_id)
    
    # ===== ДОНАТ =====
    if pending and pending['content_type'] == 'donate':
        seller_id = pending['seller_id']
        amount = pending['price']
        thanks = pending['content']
        
        await message.answer(thanks, parse_mode="HTML")
        await notify_seller(message.bot, seller_id, user_id, amount, product_id=0)
        save_transaction(
            from_user=user_id,
            to_user=seller_id,
            type='donate',
            item_id=0,
            amount=amount,
            telegram_payment_id=payment.telegram_payment_charge_id
        )
        logger.success(f"Донат: {user_id} -> {seller_id} за {amount} ⭐")
        delete_pending(buyer_id)
        return
    
    # ===== ТОВАР =====
    if pending and pending['product_id'] == product_id:
        seller_id = pending['seller_id']
        price = pending['price']
        content_type = pending['content_type']
        content = pending['content']
    else:
        product = get_product(product_id)
        if not product:
            await message.answer("❌ Товар не найден.")
            return
        seller_id = product[1]
        price = product[3]
        content_type = product[6]
        content = product[4]
    
    # Универсальная выдача
    await deliver_product(message, content_type, content)
    
    await notify_seller(message.bot, seller_id, user_id, price, product_id)
    save_transaction(
        from_user=user_id,
        to_user=seller_id,
        type='product',
        item_id=product_id,
        amount=price,
        telegram_payment_id=payment.telegram_payment_charge_id
    )
    delete_pending(buyer_id)
    logger.success(f"Платёж успешен: {user_id} -> {seller_id} за {price} ⭐")

async def deliver_product(message: Message, content_type: str, content: str):
    """Выдача товара — универсально для любых файлов"""
    full_message = f"{WATERMARK}\n\n👇 <b>Твой товар:</b>"
    
    if content_type == 'text':
        await message.answer(f"{full_message}\n\n{content}", parse_mode="HTML")
    else:
        # Пробуем разные методы
        try:
            await message.answer_document(document=content, caption=full_message, parse_mode="HTML")
        except:
            try:
                await message.answer_photo(photo=content, caption=full_message, parse_mode="HTML")
            except:
                try:
                    await message.answer_video(video=content, caption=full_message, parse_mode="HTML")
                except:
                    try:
                        await message.answer_audio(audio=content, caption=full_message, parse_mode="HTML")
                    except:
                        try:
                            await message.answer_voice(voice=content, caption=full_message, parse_mode="HTML")
                        except Exception as e:
                            logger.error(f"Ошибка отправки файла: {e}")
                            await message.answer(f"{full_message}\n\n❌ Не удалось загрузить файл.", parse_mode="HTML")

async def notify_seller(bot, seller_id: int, buyer_id: int, amount: int, product_id: int):
    """Уведомление продавца"""
    try:
        buyer_chat = await bot.get_chat(buyer_id)
        buyer_name = buyer_chat.full_name or f"ID {buyer_id}"
    except:
        buyer_name = f"ID {buyer_id}"
    
    text = f"💰 <b>У вас продажа!</b>\n\nПокупатель: {buyer_name}\nТовар ID: {product_id}\nСумма: {format_price(amount)}"
    
    try:
        await bot.send_message(seller_id, text, parse_mode="HTML")
        logger.info(f"Уведомление отправлено продавцу {seller_id}")
    except Exception as e:
        logger.error(f"Не удалось уведомить продавца {seller_id}: {e}")