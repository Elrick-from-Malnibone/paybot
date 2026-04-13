from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton
from aiogram.utils.keyboard import InlineKeyboardBuilder

def confirm_keyboard() -> InlineKeyboardMarkup:
    """Клавиатура подтверждения (Да/Нет)"""
    builder = InlineKeyboardBuilder()
    builder.add(
        InlineKeyboardButton(text="✅ Да", callback_data="confirm_yes"),
        InlineKeyboardButton(text="❌ Нет", callback_data="confirm_no")
    )
    return builder.as_markup()

def product_actions_keyboard(product_id: int) -> InlineKeyboardMarkup:
    """Клавиатура действий с товаром"""
    builder = InlineKeyboardBuilder()
    builder.add(
        InlineKeyboardButton(text="📊 Статистика", callback_data=f"prod_stats_{product_id}"),
        InlineKeyboardButton(text="🗑 Удалить", callback_data=f"prod_del_{product_id}")
    )
    return builder.as_markup()