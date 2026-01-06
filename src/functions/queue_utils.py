from datetime import datetime
from typing import List

from src.database.models import QueueItem, Subject, OneTimeEvent
from src.texts import MSG

def format_queue_text(subject: Subject, queue_list: List[QueueItem], event: OneTimeEvent | None = None) -> str:
    """
    Формирует отформатированный текст сообщения с очередью, используя шаблоны.
    Включает информацию о предмете, статус (открыто/закрыто), дату ближайшей пары
    и список записавшихся пользователей.

    Args:
        subject(Subject): Объект предмета из базы данных.
        queue_list(List[QueueItem]): Список записей пользователей в очереди.
        event(OneTimeEvent | None): Объект события (пары), если есть. По умолчанию None.

    Returns:
        str: Сформированный текст сообщения с HTML-разметкой.
    """
    
    # 1. Заголовок
    lines = [MSG.QUEUE_HEADER.format(title=subject.title)]
    
    now = datetime.now()
    is_active_now = False

    # 2. Дата и время
    if event:
        start_dt = datetime.combine(event.event_date, event.start_time)
        end_dt = datetime.combine(event.event_date, event.end_time)
        
        date_str = event.event_date.strftime("%d.%m.%Y")
        start_str = event.start_time.strftime("%H:%M")
        end_str = event.end_time.strftime("%H:%M")
        
        if start_dt <= now <= end_dt:
            is_active_now = True
            lines.append(MSG.EVENT_NOW.format(end=end_str))
        else:
            lines.append(MSG.QUEUE_NEXT.format(date=date_str, start=start_str, end=end_str))
    else:
        lines.append(MSG.NO_EVENTS)

    # 3. Статус
    if subject.is_queue_open:
        if is_active_now:
            lines.append(MSG.STATUS_OPEN_LATE)
        else:
            lines.append(MSG.STATUS_OPEN)
    else:
        lines.append(MSG.STATUS_CLOSED)
    
    lines.append("") # Пустая строка для отступа

    # 4. Список людей
    if not queue_list:
        lines.append(MSG.EMPTY_QUEUE)
    else:
        lines.append(MSG.QUEUE_LIST_HEADER)
        for idx, item in enumerate(queue_list, start=1):
            user_link = f"<a href='tg://user?id={item.user_id}'>{item.user_name}</a>"
            lines.append(MSG.LIST_ITEM.format(index=idx, link=user_link))
            
    # 5. Время обновления
    lines.append("")
    lines.append(MSG.LAST_UPDATE.format(time=now.strftime("%H:%M:%S")))
    
    return "\n".join(lines)
