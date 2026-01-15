class BTNS:
    JOIN = "✅ Записаться"
    LEAVE = "❌ Выйти"
    REFRESH = "🔄 Обновить список"


class MSG:
    # Очередь
    QUEUE_HEADER = "📚 <b>Предмет: {title}</b>"
    QUEUE_DATE = "📅 Дата пары: <b>{date}</b> ({time})"
    QUEUE_NEXT = "📅 Следующая пара: <b>{date}</b> ({start} - {end})"
    EVENT_NOW = "🔥 <b>ПАРА ИДЕТ СЕЙЧАС!</b> (до {end})"
    NO_EVENTS = "📅 Расписание: <i>Нет ближайших пар</i>"
    
    STATUS_OPEN = "Статус: 🟢 <b>Запись открыта</b>"
    STATUS_OPEN_LATE = "Статус: 🟢 <b>Запись открыта (опоздавшие)</b>"
    STATUS_CLOSED = "Статус: 🔴 <b>Запись закрыта</b>"
    
    EMPTY_QUEUE = "<i>Очередь пуста. Будьте первым!</i>"
    QUEUE_LIST_HEADER = "<b>📋 Текущая очередь:</b>"
    # {index} - номер, {link} - ссылка на юзера
    LIST_ITEM = "{index}. {link}" 
    LAST_UPDATE = "🕒 <i>Обновлено: {time}</i>"

    # Выбор предмета
    CHOOSE_SUBJECT = "📋 <b>Выберите предмет/очередь:</b>"
    NO_SUBJECTS = (
        "⚠️ <b>В этом топике нет настроенных очередей.</b>\n"
        "Создайте предмет командой: <code>/create_subject Название</code>"
    )

    # Ответы на кнопки
    JOIN_SUCCESS = "Вы записались!"
    ALREADY_IN = "Вы уже в очереди!"
    QUEUE_CLOSED_ALERT = "⛔ Очередь сейчас закрыта!"
    LEFT_QUEUE = "Вы вышли из очереди."
    REFRESHED = "Список обновлен"
    SUBJECT_NOT_FOUND = "Ошибка: Предмет удален или не настроен."


class NOTIFY:
    # Уведомления планировщика
    OPEN_TITLE = "🔔 <b>{title}</b>"
    OPEN_BODY = (
        "✅ <b>Открыта запись на завтра!</b>\n"
        "📅 Дата: {date} в {time}\n\n"
        "👇 Нажмите кнопку, чтобы занять место."
    )
    
    CLOSE_TITLE = "🏁 <b>{title}</b>"
    CLOSE_BODY = "Пара окончена, очередь очищена и закрыта."


class ADMIN:
    # Админка / Расписание
    CMD_ADD_COURSE_ERROR = (
        "⚠️ <b>Ошибка формата</b>\n"
        "Используйте:\n"
        "<code>/add_course Название ДД.ММ.ГГГГ ЧЧ:ММ-ЧЧ:ММ Интервал ДД.ММ.ГГГГ</code>"
    )
    COURSE_CREATED = (
        "✅ <b>Расписание создано!</b>\n"
        "Предмет: {title}\n"
        "Период: {start} — {end}\n"
        "Интервал: {interval} нед.\n"
        "Всего пар: {count}"
    )
    
    CMD_ADD_EVENT_ERROR = "Формат: <code>/add_event Название ДД.ММ.ГГГГ ЧЧ:ММ-ЧЧ:ММ</code>"
    EVENT_CREATED = "✅ Добавлена пара по <b>{title}</b> на {date} ({time})"
    
    CMD_DEL_EVENT_ERROR = "Формат: <code>/del_event Название ДД.ММ.ГГГГ</code>"
    EVENT_DELETED = "🗑 Удалено пар: {count} для предмета <b>{title}</b> на {date}."
    EVENT_NOT_FOUND = "🤔 На {date} пар по предмету <b>{title}</b> не найдено."
    
    SUBJECT_CREATED = "🆕 Создан новый предмет: <b>{title}</b>"
