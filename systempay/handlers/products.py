from aiogram import Router, types, F
from aiogram.filters import Command
from aiogram.types import Message, CallbackQuery
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from loguru import logger

from database import add_product, get_user_products, delete_product, save_file_info, get_product, create_payment_link
from utils.helpers import check_ban, format_price
from keyboards.inline import confirm_keyboard
from config import BOT_USERNAME

router = Router()

# Состояния для добавления товара
class AddProductStates(StatesGroup):
    waiting_for_name = State()
    waiting_for_price = State()
    waiting_for_content_type = State()
    waiting_for_text_content = State()
    waiting_for_file_content = State()

# Состояния для удаления товара
class DeleteProductStates(StatesGroup):
    waiting_for_confirmation = State()

@router.message(Command("add_product"))
async def cmd_add_product(message: Message, state: FSMContext):
    """Начало добавления товара"""
    if not await check_ban(message):
        return
    
    user_id = message.from_user.id
    logger.info(f"Пользователь {user_id} начал добавление товара")
    
    await message.answer(
        "📦 <b>Добавление нового товара</b>\n\n"
        "Введи <b>название товара</b> (максимум 100 символов):",
        parse_mode="HTML"
    )
    await state.set_state(AddProductStates.waiting_for_name)

@router.message(AddProductStates.waiting_for_name)
async def process_product_name(message: Message, state: FSMContext):
    """Обработка названия товара"""
    name = message.text.strip()
    
    if len(name) > 100:
        await message.answer("❌ Название слишком длинное (максимум 100 символов). Попробуй еще раз:")
        return
    if len(name) < 3:
        await message.answer("❌ Слишком короткое название (минимум 3 символа). Попробуй еще раз:")
        return
    
    await state.update_data(name=name)
    logger.debug(f"Название товара: {name}")
    
    await message.answer(
        "💰 Введи <b>цену в Stars</b> (только число, например: 100):",
        parse_mode="HTML"
    )
    await state.set_state(AddProductStates.waiting_for_price)

@router.message(AddProductStates.waiting_for_price)
async def process_product_price(message: Message, state: FSMContext):
    """Обработка цены товара"""
    price_text = message.text.strip()
    
    if not price_text.isdigit():
        await message.answer("❌ Цена должна быть числом. Попробуй еще раз:")
        return
    
    price = int(price_text)
    
    if price < 1:
        await message.answer("❌ Минимальная цена — 1 Star. Введи другую цену:")
        return
    if price > 2500:
        await message.answer("❌ Максимальная цена — 2500 Stars. Введи другую цену:")
        return
    
    await state.update_data(price=price)
    logger.debug(f"Цена товара: {price}")
    
    # Спрашиваем, что будет контентом
    keyboard = types.InlineKeyboardMarkup(inline_keyboard=[
        [types.InlineKeyboardButton(text="📝 Текст / ссылка", callback_data="content_text")],
        [types.InlineKeyboardButton(text="📎 Файл", callback_data="content_file")]
    ])
    
    await message.answer(
        "📦 <b>Что получит покупатель после оплаты?</b>",
        parse_mode="HTML",
        reply_markup=keyboard
    )
    await state.set_state(AddProductStates.waiting_for_content_type)

@router.callback_query(AddProductStates.waiting_for_content_type, F.data.in_(["content_text", "content_file"]))
async def process_content_type(callback: CallbackQuery, state: FSMContext):
    """Выбор типа контента"""
    await callback.answer()
    
    if callback.data == "content_text":
        await callback.message.edit_text(
            "📝 <b>Введи текст или ссылку</b>\n\n"
            "Это может быть:\n"
            "- ссылка на файл в Telegram\n"
            "- ссылка на Google Drive\n"
            "- любой текст (промокод, инструкция)\n"
            "- секретный код и т.д.",
            parse_mode="HTML"
        )
        await state.set_state(AddProductStates.waiting_for_text_content)
    else:
        await callback.message.edit_text(
            "📎 <b>Загрузи файл</b>\n\n"
            "Отправь мне файл (документ, фото, видео, аудио), который получит покупатель.\n\n"
            "<i>Поддерживаются любые форматы.</i>",
            parse_mode="HTML"
        )
        await state.set_state(AddProductStates.waiting_for_file_content)

@router.message(AddProductStates.waiting_for_text_content)
async def process_text_content(message: Message, state: FSMContext):
    """Обработка текстового контента"""
    content = message.text.strip()
    
    if len(content) > 2000:
        await message.answer("❌ Слишком длинный текст (максимум 2000 символов). Попробуй короче:")
        return
    
    data = await state.get_data()
    name = data.get('name')
    price = data.get('price')
    user_id = message.from_user.id
    
    try:
        product_id = add_product(user_id, name, price, 'text', content)
        logger.success(f"Товар (текст) добавлен: ID {product_id}")
        
        code = create_payment_link(product_id, user_id)
        pay_link = f"https://t.me/{BOT_USERNAME}?start={code}"
        
        await message.answer(
            f"✅ <b>Товар успешно добавлен!</b>\n\n"
            f"📦 <b>Название:</b> {name}\n"
            f"💰 <b>Цена:</b> {format_price(price)}\n"
            f"📝 <b>Тип:</b> Текст\n\n"
            f"🔗 <b>Ссылка на оплату:</b>\n"
            f"<code>{pay_link}</code>",
            parse_mode="HTML"
        )
        
    except Exception as e:
        logger.error(f"Ошибка при сохранении товара: {e}")
        await message.answer("❌ Произошла ошибка при сохранении.")
    
    await state.clear()

@router.message(AddProductStates.waiting_for_file_content, F.document | F.photo | F.video | F.audio)
async def process_file_content(message: Message, state: FSMContext):
    """Обработка файлового контента"""
    data = await state.get_data()
    name = data.get('name')
    price = data.get('price')
    user_id = message.from_user.id
    
    # Определяем тип файла и получаем file_id
    if message.document:
        file_id = message.document.file_id
        file_name = message.document.file_name or "document"
        mime_type = message.document.mime_type or "application/octet-stream"
    elif message.photo:
        file_id = message.photo[-1].file_id
        file_name = f"photo_{file_id}.jpg"
        mime_type = "image/jpeg"
    elif message.video:
        file_id = message.video.file_id
        file_name = message.video.file_name or f"video_{file_id}.mp4"
        mime_type = "video/mp4"
    elif message.audio:
        file_id = message.audio.file_id
        file_name = message.audio.file_name or f"audio_{file_id}.mp3"
        mime_type = message.audio.mime_type or "audio/mpeg"    
    else:
        await message.answer("❌ Неподдерживаемый тип файла. Отправь документ, фото, видео или аудио.")
        return
    
    try:
        save_file_info(file_id, file_name, mime_type, user_id)
        product_id = add_product(user_id, name, price, 'file', file_id)
        
        logger.success(f"Товар (файл) добавлен: ID {product_id}, файл: {file_name}")
        
        code = create_payment_link(product_id, user_id)
        pay_link = f"https://t.me/{BOT_USERNAME}?start={code}"
        
        await message.answer(
            f"✅ <b>Товар успешно добавлен!</b>\n\n"
            f"📦 <b>Название:</b> {name}\n"
            f"💰 <b>Цена:</b> {format_price(price)}\n"
            f"📎 <b>Тип:</b> Файл ({file_name})\n\n"
            f"🔗 <b>Ссылка на оплату:</b>\n"
            f"<code>{pay_link}</code>",
            parse_mode="HTML"
        )
        
    except Exception as e:
        logger.error(f"Ошибка при сохранении товара с файлом: {e}")
        await message.answer("❌ Произошла ошибка при сохранении.")
    
    await state.clear()

@router.message(AddProductStates.waiting_for_file_content)
async def process_file_content_invalid(message: Message):
    """Если вместо файла прислали что-то другое"""
    await message.answer(
        "❌ Пожалуйста, отправь <b>файл</b> (документ, фото, видео или аудио).\n"
        "Или используй /cancel для отмены.",
        parse_mode="HTML"
    )

@router.message(Command("my_products"))
async def cmd_my_products(message: Message):
    """Список товаров пользователя"""
    if not await check_ban(message):
        return
    
    user_id = message.from_user.id
    products = get_user_products(user_id)
    
    if not products:
        await message.answer(
            "📭 <b>У тебя пока нет товаров.</b>\n\n"
            "Добавь первый товар командой /add_product",
            parse_mode="HTML"
        )
        return
    
    lines = ["📦 <b>Твои товары:</b>\n"]
    
    for p in products[:10]:
        product_id, uid, name, price, content_type, content, created_at = p
        code = create_payment_link(product_id, uid)  # на самом деле тут надо получать существующий код, но для простоты оставим
        pay_link = f"https://t.me/{BOT_USERNAME}?start={code}"
        
        type_emoji = "📝" if content_type == 'text' else "📎"
        type_text = "Текст" if content_type == 'text' else "Файл"
        
        lines.append(
            f"\n{type_emoji} <b>{name}</b>\n"
            f"   💰 {format_price(price)} ({type_text})\n"
            f"   🔗 <code>{pay_link}</code>\n"
            f"   🆔 ID: {product_id}"
        )
    
    if len(products) > 10:
        lines.append(f"\n... и еще {len(products) - 10} товаров")
    
    lines.append("\n<i>Для удаления товара используй /delete_product ID</i>")
    
    await message.answer("\n".join(lines), parse_mode="HTML")

@router.message(Command("delete_product"))
async def cmd_delete_product(message: Message, state: FSMContext):
    """Удаление товара по ID"""
    if not await check_ban(message):
        return
    
    args = message.text.split()
    if len(args) < 2:
        await message.answer(
            "❌ <b>Укажи ID товара</b>\n\n"
            "Пример: /delete_product 5\n"
            "ID можно посмотреть в /my_products",
            parse_mode="HTML"
        )
        return
    
    try:
        product_id = int(args[1])
    except ValueError:
        await message.answer("❌ ID должен быть числом")
        return
    
    product = get_product(product_id)
    
    if not product or product[1] != message.from_user.id:
        await message.answer("❌ Товар с таким ID не найден или это не твой товар.")
        return
    
    await state.update_data(product_id=product_id, product_name=product[2])
    
    await message.answer(
        f"🗑 <b>Точно удалить товар?</b>\n\n"
        f"📦 {product[2]} — {format_price(product[3])}\n\n"
        f"Это действие нельзя отменить.",
        parse_mode="HTML",
        reply_markup=confirm_keyboard()
    )
    await state.set_state(DeleteProductStates.waiting_for_confirmation)

@router.callback_query(DeleteProductStates.waiting_for_confirmation, F.data.startswith("confirm_"))
async def process_delete_confirmation(callback: CallbackQuery, state: FSMContext):
    """Подтверждение удаления товара"""
    action = callback.data.split("_")[1]
    
    if action == "yes":
        data = await state.get_data()
        product_id = data.get('product_id')
        
        try:
            delete_product(product_id, callback.from_user.id)
            await callback.message.edit_text(
                f"✅ <b>Товар успешно удален!</b>",
                parse_mode="HTML"
            )
            logger.info(f"Товар {product_id} удален пользователем {callback.from_user.id}")
        except Exception as e:
            logger.error(f"Ошибка при удалении товара: {e}")
            await callback.message.edit_text("❌ Ошибка при удалении.")
    else:
        await callback.message.edit_text("❌ Удаление отменено.")
    
    await state.clear()
    await callback.answer()

@router.message(Command("cancel"))
async def cmd_cancel(message: Message, state: FSMContext):
    """Отмена текущего действия"""
    current_state = await state.get_state()
    if current_state is None:
        await message.answer("❌ Нечего отменять.")
        return
    
    await state.clear()
    await message.answer("✅ Действие отменено.")