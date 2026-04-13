from aiogram import Router, F
from aiogram.filters import Command
from aiogram.types import Message, LabeledPrice
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.filters import CommandObject
from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton

from loguru import logger

from database import save_donate_button, get_donate_button_by_id, create_donate_link, save_pending
from utils.helpers import check_ban, format_price
from config import BOT_USERNAME

router = Router()

# Состояния
class DonatePaymentStates(StatesGroup):
    waiting_for_amount = State()

class DonateStates(StatesGroup):
    waiting_for_name = State()
    waiting_for_thanks = State()

@router.message(Command("add_donate"))
async def cmd_add_donate(message: Message, state: FSMContext):
    """Создание донат-кнопки"""
    if not await check_ban(message):
        return
    
    await message.answer(
        "💰 <b>Создание донат-кнопки</b>\n\n"
        "Введи <b>название</b> (например: 'Поддержать канал'):",
        parse_mode="HTML"
    )
    await state.set_state(DonateStates.waiting_for_name)

@router.message(DonateStates.waiting_for_name)
async def process_donate_name(message: Message, state: FSMContext):
    """Название"""
    name = message.text.strip()
    
    if len(name) > 100:
        await message.answer("❌ Слишком длинное название. Попробуй короче:")
        return
    
    await state.update_data(name=name)
    
    await message.answer(
        "📝 Введи <b>текст благодарности</b>\n"
        "Что отправить человеку после доната?\n\n"
        "<i>Например: Спасибо за поддержку! ❤️</i>",
        parse_mode="HTML"
    )
    await state.set_state(DonateStates.waiting_for_thanks)

@router.message(DonateStates.waiting_for_thanks)
async def process_donate_thanks(message: Message, state: FSMContext):
    """Благодарность и сохранение"""
    thanks = message.text.strip()
    
    if len(thanks) > 500:
        await message.answer("❌ Слишком длинный текст (максимум 500 символов). Сделай короче:")
        return
    
    data = await state.get_data()
    name = data['name']
    user_id = message.from_user.id
    
    # Сохраняем (старая кнопка удалится автоматически)
    donate_id = save_donate_button(user_id, name, thanks)
    
    # Создаём уникальную ссылку
    code = create_donate_link(donate_id, user_id)
    pay_link = f"https://t.me/{BOT_USERNAME}?start={code}"
    
    # Создаём клавиатуру с кнопкой
    keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="💰 Задонатить", url=pay_link)]
    ])
    
    # 1. Техническое сообщение (только для админа)
    await message.answer(
        f"✅ <b>Донат-кнопка создана!</b>\n\n"
        f"📌 <b>Название:</b> {name}",
        parse_mode="HTML"
    )

# 2. Красивое сообщение для пересылки в канал
    keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="💰 Задонатить", url=pay_link)]
    ])

    await message.answer(
        f"💰 <b>{name}</b>",
        reply_markup=keyboard,
        parse_mode="HTML"
)

@router.message(DonatePaymentStates.waiting_for_amount)
async def process_donate_amount(message: Message, state: FSMContext):
    """Получаем сумму и создаём инвойс"""
    try:
        amount = int(message.text.strip())
    except ValueError:
        await message.answer("❌ Введи число, например: 100")
        return
    
    if amount < 1 or amount > 2500:
        await message.answer("❌ Сумма от 1 до 2500 ⭐")
        return
    
    data = await state.get_data()
    donate_id = data['donate_id']
    seller_id = data['seller_id']
    thanks = data['thanks']
    
    # Сохраняем в pending (без комиссии)
    save_pending(
        user_id=message.from_user.id,
        product_id=0,
        seller_id=seller_id,
        price=amount,
        content_type='donate',
        content=thanks
    )
    
    # Создаём инвойс (сумма без комиссии)
    prices = [LabeledPrice(label="Донат", amount=amount)]
    
    await message.answer_invoice(
        title="Донат",
        description="Поддержка",
        payload=f"donate_{donate_id}_{message.from_user.id}",
        provider_token="",
        currency="XTR",
        prices=prices,
        start_parameter="donate"
    )
    
    await state.clear()

async def start_donate_process(message: Message, donate: tuple, state: FSMContext):
    """Запуск процесса доната"""
    # donate: (id, user_id, name, thank_you, created_at, seller_id)
    donate_id, user_id, name, thank_you, created_at, seller_id = donate
    
    await state.update_data(
        donate_id=donate_id,
        seller_id=seller_id,
        thanks=thank_you
    )
    
    await message.answer(
        f"💰 <b>{name}</b>\n\n"
        f"Введи сумму доната в ⭐ (целое число, от 1 до 2500):",
        parse_mode="HTML"
    )
    await state.set_state(DonatePaymentStates.waiting_for_amount)