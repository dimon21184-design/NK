"""
Telegram бот "Вахта Нижнекамск"
Исправленная версия с защитой от множественной отправки
"""

import telebot
from datetime import datetime, timedelta
import time
import threading
import pytz

# ========== НАСТРОЙКИ БОТА ==========
TOKEN = '7790369780:AAF5gOlS-axJfvZtmoToS6kgHtCvYgQGntw'
TIMEZONE_MOSCOW = pytz.timezone('Europe/Moscow')
SEND_TIME = "12:00"
# =====================================

bot = telebot.TeleBot(TOKEN)

class BotState:
    def __init__(self):
        self.chat_id = None
        self.active = True
        self.last_sent_date = None
        self.sent_today = False  # Флаг для отслеживания отправки сегодня
        self.lock = threading.Lock()  # Блокировка для потокобезопасности

state = BotState()

def get_moscow_time():
    return datetime.now(TIMEZONE_MOSCOW)

def is_next_day_working(current_date=None):
    """Определяет следующий рабочий день"""
    if current_date is None:
        current_date = get_moscow_time().date()
    
    weekday = current_date.weekday()
    
    if weekday == 4:  # Пятница
        return False, current_date + timedelta(days=3), "Понедельник"
    elif weekday == 5:  # Суббота
        return False, current_date + timedelta(days=2), "Понедельник"
    elif weekday == 6:  # Воскресенье
        return True, current_date + timedelta(days=1), "Понедельник"
    else:  # Понедельник-Четверг
        return True, current_date + timedelta(days=1), ["Понедельник", "Вторник", "Среда", "Четверг", "Пятница", "Суббота", "Воскресенье"][current_date.weekday() + 1]

def generate_messages():
    """Создает сообщения с расписанием"""
    moscow_time = get_moscow_time()
    is_working, next_date, next_day_name = is_next_day_working(moscow_time.date())
    
    date_str = next_date.strftime('%d.%m.%Y')
    
    messages = [f"🚐 Вахта Нижнекамск на {next_day_name.lower()} {date_str}"]
    
    stops = [
        "ГК Автомобилист (ул. Вокзальная)",
        "ул. Юности 1",
        "Тихая аллея (пр. Химиков)",
        "Чабьинская (ул. Гагарина)",
        "Хыял (ул. Гагарина)",
        "Проспект Вахитова",
        "Городской суд (пр. Вахитова)",
        "Детский сад (пр. Шинников)",
        "Мойка на Лесной (ул. Лесная)",
        "20-й мкрн (ул. Мурадьяна)",
        "Шифалы (ул. Мурадьяна)",
        "Дом спортсменов (ул. Сююмбике)",
        "Молодежная (пр. Мира)",
        "Мира 73 (пр. Мира)",
        "44-й мкрн (пр. Мира)",
        "45-й мкрн (пр. Мира)",
        "ул. Студенческая 34",
        "Проспект Химиков 2",
        "улица Южная"
    ]
    
    for i, stop in enumerate(stops, 1):
        messages.append(f"{i}. {stop}")
    
    return messages

def send_all_messages(is_auto=True):
    """Отправляет все сообщения"""
    if not state.chat_id:
        print("❌ Не установлен chat_id")
        return False
    
    # Используем блокировку для предотвращения одновременной отправки
    with state.lock:
        try:
            messages = generate_messages()
            print(f"📤 Отправка {len(messages)} сообщений...")
            
            for msg in messages:
                try:
                    bot.send_message(state.chat_id, msg)
                    print(f"✅ {msg[:40]}...")
                    time.sleep(1)
                except Exception as e:
                    print(f"❌ Ошибка отправки: {e}")
                    time.sleep(2)
            
            if is_auto:
                today = get_moscow_time().date()
                state.last_sent_date = today
                state.sent_today = True
                print(f"📅 Автоотправка выполнена: {today}")
            
            return True
            
        except Exception as e:
            print(f"💥 Ошибка при отправке: {e}")
            return False

def scheduler():
    """Планировщик отправки с надежной защитой от множественной отправки"""
    print(f"⏰ Планировщик запущен. Отправка в {SEND_TIME} по Москве")
    
    # Время последней проверки
    last_check_date = None
    last_send_time = None
    
    while True:
        try:
            # Получаем текущее московское время
            moscow_time = get_moscow_time()
            current_date = moscow_time.date()
            current_time_str = moscow_time.strftime("%H:%M")
            
            # Сбрасываем флаг отправки в полночь
            if last_check_date != current_date:
                print(f"📅 Новый день: {current_date}")
                state.sent_today = False
                last_check_date = current_date
                last_send_time = None
            
            # Проверяем, нужно ли отправить сообщение
            if (current_time_str == SEND_TIME and  # Совпадает время отправки
                not state.sent_today and            # Еще не отправляли сегодня
                state.active and                     # Бот активен
                state.chat_id):                      # Есть chat_id
                
                # Проверяем, не отправляли ли мы в эту минуту
                current_minute = moscow_time.strftime("%H:%M")
                if last_send_time != current_minute:
                    
                    # Проверяем, рабочий ли следующий день
                    is_working, next_date, next_day_name = is_next_day_working(current_date)
                    
                    if is_working:
                        print(f"🎯 Время {SEND_TIME}! Отправка расписания на {next_day_name}")
                        
                        # Отправляем сообщение
                        send_all_messages(is_auto=True)
                        
                        # Запоминаем время отправки
                        last_send_time = current_minute
                        
                        # Ждем 65 секунд, чтобы пропустить следующую проверку
                        time.sleep(65)
                        continue
                    else:
                        print(f"⏸️ Сегодня выходной, следующий рабочий день - {next_day_name}")
                        # Помечаем как отправленное, чтобы не проверять сегодня
                        state.sent_today = True
                        last_send_time = current_minute
                        time.sleep(65)
                        continue
            
            # Ждем 30 секунд перед следующей проверкой
            time.sleep(30)
            
        except Exception as e:
            print(f"🚨 Ошибка планировщика: {e}")
            time.sleep(30)

# ========== КОМАНДЫ БОТА ==========

@bot.message_handler(commands=['start'])
def start_command(message):
    """Инициализация бота"""
    if message.chat.type in ['group', 'supergroup']:
        with state.lock:
            state.chat_id = message.chat.id
        
        moscow_time = get_moscow_time()
        is_working, next_date, next_day_name = is_next_day_working(moscow_time.date())
        
        response = (
            f"✅ <b>Бот 'Вахта Нижнекамск' активирован!</b>\n\n"
            f"<b>Информация:</b>\n"
            f"• Чат ID: <code>{message.chat.id}</code>\n"
            f"• Дата: {moscow_time.strftime('%d.%m.%Y')}\n"
            f"• День: {moscow_time.strftime('%A')}\n"
            f"• След. рабочий день: {next_day_name}\n"
            f"• Автоотправка: {'ВКЛ' if state.active else 'ВЫКЛ'}\n"
            f"• Время отправки: {SEND_TIME}\n"
            f"• Статус сегодня: {'✅ Отправлено' if state.sent_today else '⏳ Ожидание'}\n\n"
            f"<b>Команды:</b>\n"
            f"/enable - включить автоотправку\n"
            f"/disable - выключить\n"
            f"/send - отправить сейчас\n"
            f"/status - статус бота\n"
            f"/reset - сбросить флаг отправки (если завис)"
        )
        
        bot.send_message(message.chat.id, response, parse_mode='HTML')
        print(f"🤖 Бот инициализирован в чате {message.chat.id}")

@bot.message_handler(commands=['enable'])
def enable_command(message):
    """Включить автоотправку"""
    with state.lock:
        state.active = True
    bot.reply_to(message, "✅ Автоотправка включена", parse_mode='HTML')

@bot.message_handler(commands=['disable'])
def disable_command(message):
    """Выключить автоотправку"""
    with state.lock:
        state.active = False
    bot.reply_to(message, "❌ Автоотправка выключена", parse_mode='HTML')

@bot.message_handler(commands=['reset'])
def reset_command(message):
    """Сбросить флаг отправки"""
    with state.lock:
        state.sent_today = False
        state.last_sent_date = None
    bot.reply_to(message, "🔄 Флаг отправки сброшен. Бот отправит сообщение в следующее время.", parse_mode='HTML')

@bot.message_handler(commands=['send'])
def send_command(message):
    """Ручная отправка"""
    if not state.chat_id:
        bot.reply_to(message, "❌ Сначала добавьте бота в группу командой /start", parse_mode='HTML')
        return
    
    bot.reply_to(message, "🔄 Отправляю расписание...", parse_mode='HTML')
    
    def send_manual():
        success = send_all_messages(is_auto=False)
        if success:
            bot.send_message(message.chat.id, "✅ Расписание успешно отправлено!")
    
    threading.Thread(target=send_manual).start()

@bot.message_handler(commands=['status'])
def status_command(message):
    """Статус бота"""
    moscow_time = get_moscow_time()
    is_working, next_date, next_day_name = is_next_day_working(moscow_time.date())
    
    with state.lock:
        response = (
            f"📊 <b>Статус бота</b>\n\n"
            f"<b>Настройки:</b>\n"
            f"• Чат ID: <code>{state.chat_id}</code>\n"
            f"• Автоотправка: {'✅ ВКЛ' if state.active else '❌ ВЫКЛ'}\n"
            f"• Время отправки: {SEND_TIME}\n"
            f"• Отправлено сегодня: {'✅ Да' if state.sent_today else '❌ Нет'}\n"
            f"• Последняя отправка: {state.last_sent_date or 'Не было'}\n\n"
            f"<b>Время:</b>\n"
            f"• МСК: {moscow_time.strftime('%H:%M:%S')}\n"
            f"• Дата: {moscow_time.strftime('%d.%m.%Y')}\n"
            f"• День: {moscow_time.strftime('%A')}\n\n"
            f"<b>Следующий рабочий день:</b>\n"
            f"• {next_day_name} ({next_date.strftime('%d.%m.%Y')})\n"
            f"• Отправка: {'✅ БУДЕТ' if is_working else '❌ НЕ БУДЕТ'}"
        )
    
    bot.reply_to(message, response, parse_mode='HTML')

@bot.message_handler(commands=['help'])
def help_command(message):
    """Помощь"""
    response = (
        f"ℹ️ <b>Команды бота:</b>\n\n"
        f"/start - активировать в группе\n"
        f"/enable - включить автоотправку\n"
        f"/disable - выключить автоотправку\n"
        f"/send - отправить сейчас\n"
        f"/status - статус бота\n"
        f"/reset - сбросить флаг отправки\n\n"
        f"<b>Логика работы:</b>\n"
        f"• Отправка: каждый день в {SEND_TIME}\n"
        f"• Пн-Чт: на следующий день\n"
        f"• Пт-Сб: пропуск\n"
        f"• Вс: на понедельник\n\n"
        f"<b>Защита от дублирования:</b>\n"
        f"• Бот отправляет ТОЛЬКО ОДИН раз в день\n"
        f"• После отправки ждет 65 секунд\n"
        f"• Есть ручной сброс /reset"
    )
    
    bot.reply_to(message, response, parse_mode='HTML')

# ========== ЗАПУСК ==========

def main():
    """Запуск бота"""
    print("=" * 50)
    print("🤖 БОТ 'ВАХТА НИЖНЕКАМСК' ЗАПУЩЕН")
    print("=" * 50)
    
    moscow_time = get_moscow_time()
    print(f"📅 Дата: {moscow_time.strftime('%d.%m.%Y')}")
    print(f"📅 День: {moscow_time.strftime('%A')}")
    print(f"⏰ МСК: {moscow_time.strftime('%H:%M:%S')}")
    print(f"🚀 Автоотправка: {SEND_TIME}")
    
    is_working, next_date, next_day_name = is_next_day_working(moscow_time.date())
    print(f"📋 След. рабочий день: {next_day_name}")
    print(f"🎯 Отправка сегодня: {'ДА' if is_working else 'НЕТ'}")
    print(f"🛡️ Защита от дублирования: АКТИВНА")
    print("=" * 50)
    
    # Запуск планировщика
    scheduler_thread = threading.Thread(target=scheduler, daemon=True)
    scheduler_thread.start()
    print("✅ Планировщик запущен")
    print("=" * 50)
    
    # Бесконечный цикл с перезапуском при ошибках
    while True:
        try:
            bot.polling(none_stop=True, interval=1, timeout=30)
        except Exception as e:
            print(f"🔄 Перезапуск из-за ошибки: {e}")
            time.sleep(5)

if __name__ == '__main__':
    main()
