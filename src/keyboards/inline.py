from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton
from aiogram.utils.keyboard import InlineKeyboardBuilder

from src.texts import BTNS

def get_queue_keyboard(subject_id: int = None) -> InlineKeyboardMarkup:
    """
    Генерирует инлайн-клавиатуру для управления очередью (запись, выход, обновление).
    ID предмета добавляется в callback_data для идентификации конкретной очереди.

    Args:
        subject_id(int | None): Уникальный ID предмета из базы данных. Если None, суффикс не добавляется.

    Returns:
            InlineKeyboardMarkup: Объект инлайн-клавиатуры.
    """

    suffix = f"_{subject_id}" if subject_id else ""

    builder = InlineKeyboardBuilder()
    builder.row(
        InlineKeyboardButton(text=BTNS.JOIN, callback_data=f"q_join{suffix}"),
        InlineKeyboardButton(text=BTNS.LEAVE, callback_data=f"q_leave{suffix}")
    )
    builder.row(
        InlineKeyboardButton(text=BTNS.REFRESH, callback_data=f"q_refresh{suffix}")
    )
    
    return builder.as_markup()
