from aiogram import Bot

from src.database.base import async_session_maker
from src.database.models import Subject
from src.database.requests import queues, topics, schedule as schedule_req
from src.logger import functions_logger
from src.keyboards.inline import get_queue_keyboard
from src.texts import NOTIFY


async def task_open_queue(bot: Bot, subject_id: int):
    """
    Задача планировщика: открытие очереди для записи (обычно за 24 часа до пары).
    1. Проверяет, не было ли уже отправлено сообщение.
    2. Открывает статус очереди в БД.
    3. Отправляет сообщение о начале записи.
    4. Закрепляет сообщение.
    5. Сохраняет ID сообщения в БД для последующего удаления.

    Args:
        bot(Bot): Объект бота для отправки сообщений.
        subject_id(int): ID предмета.

    Returns:
        None.
    """

    async with async_session_maker() as session:
        subject = await session.get(Subject, subject_id)
        if not subject: return

        # Если сообщение уже висит (есть ID) — выходим, чтобы не спамить.
        if subject.active_message_id:
            return

        event = await schedule_req.get_next_event(session, subject_id)
        date_str = event.event_date.strftime("%d.%m") if event else "???"
        time_str = event.start_time.strftime("%H:%M") if event else "???"

        if not subject.is_queue_open:
            await topics.set_queue_status(session, subject_id, True)
        
        try:
            # Формируем текст из шаблона
            text_body = f"{NOTIFY.OPEN_TITLE.format(title=subject.title)}\n\n" \
                        f"{NOTIFY.OPEN_BODY.format(date=date_str, time=time_str)}"
            
            msg = await bot.send_message(
                chat_id=subject.chat_id,
                message_thread_id=subject.message_thread_id,
                text=text_body,
                reply_markup=get_queue_keyboard(subject_id)
            )
            
            try:
                await bot.pin_chat_message(chat_id=subject.chat_id, message_id=msg.message_id)
            except Exception: pass

            await topics.set_active_message_id(session, subject_id, msg.message_id)
            
        except Exception as e:
            functions_logger.error(f"Error sending open msg: {e}")


async def task_close_and_clear_queue(bot: Bot, subject_id: int):
    """
    Задача планировщика: закрытие очереди и очистка списка (после окончания пары).
    1. Удаляет закрепленное сообщение с кнопкой записи.
    2. Очищает поле active_message_id в БД.
    3. Полностью удаляет всех пользователей из очереди.
    4. Закрывает статус очереди.

    Args:
        bot(Bot): Объект бота.
        subject_id(int): ID предмета.

    Returns:
        None.
    """

    async with async_session_maker() as session:
        subject = await session.get(Subject, subject_id)
        if not subject: return

        if subject.active_message_id:
            try:
                await bot.delete_message(chat_id=subject.chat_id, message_id=subject.active_message_id)
            except Exception: pass
            
            await topics.set_active_message_id(session, subject_id, None)

        await queues.clear_queue(session, subject_id)
        await topics.set_queue_status(session, subject_id, False)
        