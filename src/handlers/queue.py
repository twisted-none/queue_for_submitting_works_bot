from aiogram import Router, F
from aiogram.types import Message, CallbackQuery, InlineKeyboardButton, User
from aiogram.filters import Command
from aiogram.utils.keyboard import InlineKeyboardBuilder
from sqlalchemy.ext.asyncio import AsyncSession
from datetime import datetime

from src.database.requests import queues as queue_db
from src.database.requests import topics as topic_db
from src.database.requests import schedule as schedule_db
from src.database.models import Subject, OneTimeEvent
from src.keyboards.inline import get_queue_keyboard
from src.functions.queue_utils import format_queue_text
from src.texts import MSG


router = Router()


async def handle_join_action(callback: CallbackQuery, session: AsyncSession, user: User, subject: Subject):
    """
    Обрабатывает логику записи пользователя в очередь.
    Проверяет, открыта ли очередь, и добавляет запись в БД.

    Args:
        callback(CallbackQuery): Объект callback-запроса.
        session(AsyncSession): Сессия базы данных.
        user(User): Объект пользователя Telegram.
        subject(Subject): Объект предмета.

    Returns:
        None.
    """

    if not subject.is_queue_open:
        await callback.answer(MSG.QUEUE_CLOSED_ALERT, show_alert=True)
    else:
        name = f"@{user.username}" if user.username else user.first_name
        success = await queue_db.add_user_to_queue(session, user.id, name, subject.id)
        if success:
            await callback.answer(MSG.JOIN_SUCCESS)
        else:
            await callback.answer(MSG.ALREADY_IN, show_alert=True)


async def handle_leave_action(callback: CallbackQuery, session: AsyncSession, user: User, subject: Subject):
    """
    Обрабатывает логику выхода пользователя из очереди.
    Удаляет запись из БД.

    Args:
        callback(CallbackQuery): Объект callback-запроса.
        session(AsyncSession): Сессия базы данных.
        user(User): Объект пользователя Telegram.
        subject(Subject): Объект предмета.

    Returns:
        None.
    """

    await queue_db.remove_user_from_queue(session, user.id, subject.id)
    await callback.answer(MSG.LEFT_QUEUE)


async def handle_refresh_action(callback: CallbackQuery):
    """
    Обрабатывает нажатие кнопки обновления.
    Показывает всплывающее уведомление пользователю.

    Args:
        callback(CallbackQuery): Объект callback-запроса.

    Returns:
        None.
    """

    await callback.answer(MSG.REFRESHED)


async def update_queue_message(callback: CallbackQuery, session: AsyncSession, subject: Subject, event: OneTimeEvent | None):
    """
    Обновляет текст сообщения и клавиатуру актуальными данными из БД.
    Проверяет, изменился ли текст, чтобы избежать ошибок Telegram API.

    Args:
        callback(CallbackQuery): Объект callback-запроса.
        session(AsyncSession): Сессия базы данных.
        subject(Subject): Объект предмета.
        event(OneTimeEvent | None): Текущее или следующее событие (пара).

    Returns:
        None.
    """

    queue_list = await queue_db.get_queue_list(session, subject.id)
    new_text = format_queue_text(subject, queue_list, event)
    markup = get_queue_keyboard(subject_id=subject.id)
    
    if new_text != callback.message.text and callback.message.html_text != new_text:
        try:
            await callback.message.edit_text(new_text, reply_markup=markup, disable_web_page_preview=True)
        except Exception:
            pass


async def check_and_fix_queue_status(session: AsyncSession, subject: Subject, event: OneTimeEvent | None):
    """
    Проверяет статус очереди относительно времени пары ("самолечение").
    Если пара идет прямо сейчас, но очередь в БД закрыта — открывает её принудительно.

    Args:
        session(AsyncSession): Сессия базы данных.
        subject(Subject): Объект предмета.
        event(OneTimeEvent | None): Актуальное событие (пара).

    Returns:
        None.
    """

    if event and not subject.is_queue_open:
        now = datetime.now()
        start_dt = datetime.combine(event.event_date, event.start_time)
        end_dt = datetime.combine(event.event_date, event.end_time)
        
        if start_dt <= now <= end_dt:
            await topic_db.set_queue_status(session, subject.id, True)
            subject.is_queue_open = True


@router.message(Command("queue"))
async def show_queue_command(message: Message, session: AsyncSession):
    """
    Обработчик команды /queue.
    Показывает список очереди. Если предметов несколько — предлагает клавиатуру для выбора.

    Args:
        message(Message): Объект сообщения.
        session(AsyncSession): Сессия базы данных.

    Returns:
        None.
    """

    thread_id = message.message_thread_id
    chat_id = message.chat.id
    
    subjects = await topic_db.get_subjects_by_thread_id(session, chat_id, thread_id)
    
    if not subjects:
        await message.answer(MSG.NO_SUBJECTS)
        return

    # Если предмет один
    if len(subjects) == 1:
        subject = subjects[0]
        event = await schedule_db.get_actual_event(session, subject.id)
        
        await check_and_fix_queue_status(session, subject, event)

        queue_list = await queue_db.get_queue_list(session, subject.id)
        text = format_queue_text(subject, queue_list, event)
        
        await message.answer(
            text, 
            reply_markup=get_queue_keyboard(subject.id), 
            disable_web_page_preview=True
        )
        return

    # Если предметов несколько
    builder = InlineKeyboardBuilder()
    for subj in subjects:
        builder.row(InlineKeyboardButton(text=subj.title, callback_data=f"select_subj_{subj.id}"))
    
    await message.answer(MSG.CHOOSE_SUBJECT, reply_markup=builder.as_markup())


@router.callback_query(F.data.startswith("select_subj_"))
async def select_subject_callback(callback: CallbackQuery, session: AsyncSession):
    """
    Обработчик выбора предмета из списка (когда в топике > 1 предмета).
    Заменяет сообщение выбора на сообщение с очередью выбранного предмета.

    Args:
        callback(CallbackQuery): Объект callback-запроса.
        session(AsyncSession): Сессия базы данных.

    Returns:
        None.
    """

    try:
        subj_id = int(callback.data.split("_")[2])
    except (IndexError, ValueError):
        return
    
    subject = await topic_db.get_subject_by_id(session, subj_id)
    if not subject:
        await callback.answer(MSG.SUBJECT_NOT_FOUND, show_alert=True)
        return

    event = await schedule_db.get_actual_event(session, subject.id)
    await check_and_fix_queue_status(session, subject, event)

    queue_list = await queue_db.get_queue_list(session, subject.id)
    text = format_queue_text(subject, queue_list, event)
    markup = get_queue_keyboard(subject_id=subject.id)
    
    await callback.message.edit_text(text, reply_markup=markup, disable_web_page_preview=True)


@router.callback_query(F.data.startswith(("q_join_", "q_leave_", "q_refresh_")))
async def handle_queue_buttons(callback: CallbackQuery, session: AsyncSession):
    """
    Маршрутизатор для кнопок управления очередью (Записаться, Выйти, Обновить).
    Определяет действие и вызывает соответствующую вспомогательную функцию.

    Args:
        callback(CallbackQuery): Объект callback-запроса.
        session(AsyncSession): Сессия базы данных.

    Returns:
        None.
    """

    try:
        parts = callback.data.split("_")
        action = f"{parts[0]}_{parts[1]}"
        subject_id = int(parts[2])
    except (IndexError, ValueError):
        return
    
    user = callback.from_user
    subject = await topic_db.get_subject_by_id(session, subject_id)
    
    if not subject:
        await callback.answer(MSG.SUBJECT_NOT_FOUND, show_alert=True)
        return

    event = await schedule_db.get_actual_event(session, subject.id)
    await check_and_fix_queue_status(session, subject, event)

    # Логика действий
    if action == "q_join":
        await handle_join_action(callback, session, user, subject)
    elif action == "q_leave":
        await handle_leave_action(callback, session, user, subject)
    elif action == "q_refresh":
        await handle_refresh_action(callback)

    # Обновление сообщения
    await update_queue_message(callback, session, subject, event)
