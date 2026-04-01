import telebot
import sqlite3
import random
import time
import threading
import re
from datetime import datetime, timedelta
from telebot.types import InlineKeyboardMarkup, InlineKeyboardButton

# Токен бота
TOKEN = "7991920232:AAFgSw82BeYdJ0imvYoaNkashAtoMd9gyC0"
bot = telebot.TeleBot(TOKEN)

# Константы
START_BALANCE = 2500
BONUS_AMOUNT = 2500
BONUS_COOLDOWN = 5 * 3600  # 5 часов в секундах
ROBBERY_COOLDOWN = 5 * 60  # 5 минут в секундах
REFERRAL_BOT = "@NunetizmBot"
CHAT_LINK = "https://t.me/AlIynQgYuB84OTY6"
CHANNEL_LINK = "https://t.me/adecvtek"

# Инициализация базы данных
def init_db():
    conn = sqlite3.connect('tonn_bot.db')
    cursor = conn.cursor()
    
    # Таблица пользователей
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS users (
            user_id INTEGER PRIMARY KEY,
            username TEXT,
            balance INTEGER DEFAULT 2500,
            last_bonus INTEGER DEFAULT 0,
            last_robbery INTEGER DEFAULT 0,
            games_played INTEGER DEFAULT 0,
            wins INTEGER DEFAULT 0,
            losses INTEGER DEFAULT 0,
            created_at INTEGER DEFAULT 0
        )
    ''')
    
    # Таблица для игр
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS game_history (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER,
            game_type TEXT,
            bet INTEGER,
            win_amount INTEGER,
            played_at INTEGER
        )
    ''')
    
    conn.commit()
    conn.close()

init_db()

# Вспомогательные функции
def get_user(user_id, username=None):
    conn = sqlite3.connect('tonn_bot.db')
    cursor = conn.cursor()
    
    cursor.execute('SELECT * FROM users WHERE user_id = ?', (user_id,))
    user = cursor.fetchone()
    
    if not user:
        current_time = int(time.time())
        cursor.execute('''
            INSERT INTO users (user_id, username, balance, last_bonus, last_robbery, created_at)
            VALUES (?, ?, ?, ?, ?, ?)
        ''', (user_id, username, START_BALANCE, 0, 0, current_time))
        conn.commit()
        cursor.execute('SELECT * FROM users WHERE user_id = ?', (user_id,))
        user = cursor.fetchone()
    
    conn.close()
    return user

def update_balance(user_id, amount):
    conn = sqlite3.connect('tonn_bot.db')
    cursor = conn.cursor()
    cursor.execute('UPDATE users SET balance = balance + ? WHERE user_id = ?', (amount, user_id))
    conn.commit()
    conn.close()

def get_balance(user_id):
    conn = sqlite3.connect('tonn_bot.db')
    cursor = conn.cursor()
    cursor.execute('SELECT balance FROM users WHERE user_id = ?', (user_id,))
    result = cursor.fetchone()
    conn.close()
    return result[0] if result else START_BALANCE

def update_stats(user_id, game_type, bet, win_amount):
    conn = sqlite3.connect('tonn_bot.db')
    cursor = conn.cursor()
    
    # Обновляем статистику игрока
    cursor.execute('UPDATE users SET games_played = games_played + 1 WHERE user_id = ?', (user_id,))
    if win_amount > bet:
        cursor.execute('UPDATE users SET wins = wins + 1 WHERE user_id = ?', (user_id,))
    else:
        cursor.execute('UPDATE users SET losses = losses + 1 WHERE user_id = ?', (user_id,))
    
    # Добавляем в историю
    current_time = int(time.time())
    cursor.execute('''
        INSERT INTO game_history (user_id, game_type, bet, win_amount, played_at)
        VALUES (?, ?, ?, ?, ?)
    ''', (user_id, game_type, bet, win_amount, current_time))
    
    conn.commit()
    conn.close()

def save_game_state(user_id, game_type, data):
    conn = sqlite3.connect('tonn_bot.db')
    cursor = conn.cursor()
    
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS game_states (
            user_id INTEGER PRIMARY KEY,
            game_type TEXT,
            game_data TEXT,
            updated_at INTEGER
        )
    ''')
    
    cursor.execute('''
        INSERT OR REPLACE INTO game_states (user_id, game_type, game_data, updated_at)
        VALUES (?, ?, ?, ?)
    ''', (user_id, game_type, data, int(time.time())))
    
    conn.commit()
    conn.close()

def get_game_state(user_id):
    conn = sqlite3.connect('tonn_bot.db')
    cursor = conn.cursor()
    
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS game_states (
            user_id INTEGER PRIMARY KEY,
            game_type TEXT,
            game_data TEXT,
            updated_at INTEGER
        )
    ''')
    
    cursor.execute('SELECT game_type, game_data FROM game_states WHERE user_id = ?', (user_id,))
    result = cursor.fetchone()
    conn.close()
    return result

def clear_game_state(user_id):
    conn = sqlite3.connect('tonn_bot.db')
    cursor = conn.cursor()
    cursor.execute('DELETE FROM game_states WHERE user_id = ?', (user_id,))
    conn.commit()
    conn.close()

# Генерация игровых полей
def generate_cards_level():
    """Генерирует уровень для игры Карты: 1 бомба, 2 правильные"""
    buttons = ['💣', '✅', '✅']
    random.shuffle(buttons)
    return buttons

def generate_field_mines():
    """Генерирует поле 5x5 с 5 минами"""
    field = [['?' for _ in range(5)] for _ in range(5)]
    mines = []
    positions = list(range(25))
    random.shuffle(positions)
    
    for i in range(5):
        pos = positions[i]
        row = pos // 5
        col = pos % 5
        mines.append((row, col))
    
    return field, mines

def get_multiplier(level):
    """Возвращает множитель для уровня"""
    multipliers = {1: 1.33, 2: 1.66, 3: 2.0, 4: 3.0, 5: 5.0}
    return multipliers.get(level, 1.0)

# Клавиатуры
def main_menu_keyboard():
    keyboard = InlineKeyboardMarkup(row_width=2)
    btn_cards = InlineKeyboardButton("🎴 КАРТЫ", callback_data="menu_cards")
    btn_field = InlineKeyboardButton("🎲 ПОЛЕ", callback_data="menu_field")
    btn_casino = InlineKeyboardButton("🎰 КАЗИНО", callback_data="menu_casino")
    btn_robbery = InlineKeyboardButton("💰 ОГРАБИТЬ", callback_data="menu_robbery")
    btn_balance = InlineKeyboardButton("💎 БАЛАНС", callback_data="menu_balance")
    btn_top = InlineKeyboardButton("🏆 ТОП", callback_data="menu_top")
    keyboard.add(btn_cards, btn_field, btn_casino, btn_robbery, btn_balance, btn_top)
    return keyboard

def get_balance_keyboard():
    keyboard = InlineKeyboardMarkup(row_width=1)
    btn_bonus = InlineKeyboardButton("🎁 БОНУС 2500", callback_data="get_bonus")
    keyboard.add(btn_bonus)
    return keyboard

# Команды
@bot.message_handler(commands=['start'])
def start_command(message):
    user = get_user(message.from_user.id, message.from_user.username)
    bot.send_message(
        message.chat.id,
        f"🎲 Добро пожаловать в TONN Casino! 🎲\n\n"
        f"Ваш баланс: {user[2]} TONN\n\n"
        f"Доступные команды:\n"
        f"🎴 карты [ставка] - игра Карты\n"
        f"🎲 поле [ставка] - игра Поле\n"
        f"🎰 казино [ставка] - слот-машина\n"
        f"💰 ограбить казну - ограбление\n"
        f"💎 б / баланс - проверить баланс\n"
        f"🏆 топ - топ игроков\n"
        f"📤 т [сумма] - перевод (ответом на сообщение)",
        reply_markup=main_menu_keyboard()
    )

@bot.message_handler(commands=['б', 'баланс'])
def balance_command(message):
    user = get_user(message.from_user.id, message.from_user.username)
    balance = user[2]
    bot.send_message(
        message.chat.id,
        f"💰 Ваш баланс: {balance} TONN",
        reply_markup=get_balance_keyboard()
    )

@bot.message_handler(commands=['топ'])
def top_command(message):
    conn = sqlite3.connect('tonn_bot.db')
    cursor = conn.cursor()
    cursor.execute('SELECT user_id, username, balance FROM users ORDER BY balance DESC LIMIT 10')
    top_users = cursor.fetchall()
    conn.close()
    
    if not top_users:
        bot.send_message(message.chat.id, "🏆 ТОП ИГРОКОВ TONN 🏆\n\nПока нет игроков. Стань первым!")
        return
    
    text = "🏆 ТОП ИГРОКОВ TONN 🏆\n\n"
    for i, user in enumerate(top_users, 1):
        username = user[1] or f"user{user[0]}"
        text += f"{i}. @{username} — {user[2]} TONN\n"
    
    bot.send_message(message.chat.id, text)

@bot.message_handler(commands=['т'])
def transfer_command(message):
    if not message.reply_to_message:
        bot.send_message(message.chat.id, "❌ Ответьте на сообщение пользователя, которому хотите перевести TONN!\n\nПример: т 500 (ответом на сообщение)")
        return
    
    try:
        amount = int(message.text.split()[1])
    except (IndexError, ValueError):
        bot.send_message(message.chat.id, "❌ Укажите сумму!\n\nПример: т 500 (ответом на сообщение)")
        return
    
    if amount <= 0:
        bot.send_message(message.chat.id, "🚫 НУ БЛЯДЬ БОЛЬШЕ СТАВЬ 🚫")
        return
    
    sender_id = message.from_user.id
    receiver_id = message.reply_to_message.from_user.id
    receiver_name = message.reply_to_message.from_user.username or f"user{receiver_id}"
    
    if sender_id == receiver_id:
        bot.send_message(message.chat.id, "🚫 ТЫ ДАЛБАЕБ? 🚫")
        return
    
    sender_balance = get_balance(sender_id)
    
    if sender_balance < amount:
        bot.send_message(message.chat.id, f"❌ Недостаточно средств!\n\n💰 Ваш баланс: {sender_balance} TONN\n📤 Требуется: {amount} TONN")
        return
    
    update_balance(sender_id, -amount)
    update_balance(receiver_id, amount)
    
    sender_new_balance = get_balance(sender_id)
    
    bot.send_message(
        message.chat.id,
        f"✅ Перевод выполнен!\n\n"
        f"📤 Отправитель: @{message.from_user.username}\n"
        f"📥 Получатель: @{receiver_name}\n"
        f"💵 Сумма: {amount} TONN\n\n"
        f"💰 Баланс отправителя: {sender_new_balance} TONN"
    )

@bot.message_handler(commands=['карты'])
def cards_game(message):
    try:
        bet = int(message.text.split()[1])
    except (IndexError, ValueError):
        bot.send_message(message.chat.id, "❌ Укажите ставку!\n\nПример: карты 200")
        return
    
    if bet <= 0:
        bot.send_message(message.chat.id, "🚫 НУ БЛЯДЬ БОЛЬШЕ СТАВЬ 🚫")
        return
    
    balance = get_balance(message.from_user.id)
    
    if bet > balance:
        bot.send_message(message.chat.id, f"❌ Недостаточно средств!\n\n💰 Ваш баланс: {balance} TONN\n🎲 Ставка: {bet} TONN")
        return
    
    update_balance(message.from_user.id, -bet)
    
    # Сохраняем состояние игры
    game_data = f"{bet}|1|0"  # ставка|уровень|выигрыш
    save_game_state(message.from_user.id, "cards", game_data)
    
    buttons = generate_cards_level()
    keyboard = InlineKeyboardMarkup(row_width=3)
    
    for i, btn in enumerate(buttons):
        keyboard.add(InlineKeyboardButton(btn, callback_data=f"cards_{i}_{bet}_1"))
    
    keyboard.add(InlineKeyboardButton("💰 ЗАБРАТЬ ВЫИГРЫШ", callback_data="cards_collect"))
    
    bot.send_message(
        message.chat.id,
        f"🎴 Карты {bet}\n\n"
        f"TONN\n"
        f"@{message.from_user.username}, вы начали игру карты!\n\n"
        f"Уровень 1 | Множитель x1.33\n"
        f"💰 Ставка: {bet} TONN",
        reply_markup=keyboard
    )

@bot.message_handler(commands=['поле'])
def field_game(message):
    try:
        bet = int(message.text.split()[1])
    except (IndexError, ValueError):
        bot.send_message(message.chat.id, "❌ Укажите ставку!\n\nПример: поле 100")
        return
    
    if bet <= 0:
        bot.send_message(message.chat.id, "🚫 НУ БЛЯДЬ БОЛЬШЕ СТАВЬ 🚫")
        return
    
    balance = get_balance(message.from_user.id)
    
    if bet > balance:
        bot.send_message(message.chat.id, f"❌ Недостаточно средств!\n\n💰 Ваш баланс: {balance} TONN\n🎲 Ставка: {bet} TONN")
        return
    
    update_balance(message.from_user.id, -bet)
    
    field, mines = generate_field_mines()
    
    # Сохраняем состояние
    import json
    game_data = json.dumps({
        'bet': bet,
        'field': field,
        'mines': mines,
        'win': 0,
        'opened': []
    })
    save_game_state(message.from_user.id, "field", game_data)
    
    keyboard = InlineKeyboardMarkup(row_width=5)
    for row in range(5):
        row_buttons = []
        for col in range(5):
            row_buttons.append(InlineKeyboardButton("?", callback_data=f"field_{row}_{col}"))
        keyboard.add(*row_buttons)
    
    keyboard.add(InlineKeyboardButton("💰 ЗАБРАТЬ ВЫИГРЫШ", callback_data="field_collect"))
    
    bot.send_message(
        message.chat.id,
        f"🎲 Поле {bet}\n\n"
        f"TONN\n"
        f"@{message.from_user.username}, вы начали игру поле!\n"
        f"💰 Ставка: {bet} TONN\n\n"
        f"5 мин спрятаны на поле. Найди сокровища!",
        reply_markup=keyboard
    )

@bot.message_handler(commands=['казино'])
def casino_game(message):
    try:
        bet = int(message.text.split()[1])
    except (IndexError, ValueError):
        bot.send_message(message.chat.id, "❌ Укажите ставку!\n\nПример: казино 200")
        return
    
    if bet <= 0:
        bot.send_message(message.chat.id, "🚫 НУ БЛЯДЬ БОЛЬШЕ СТАВЬ 🚫")
        return
    
    balance = get_balance(message.from_user.id)
    
    if bet > balance:
        bot.send_message(message.chat.id, f"❌ Недостаточно средств!\n\n💰 Ваш баланс: {balance} TONN\n🎰 Ставка: {bet} TONN")
        return
    
    update_balance(message.from_user.id, -bet)
    
    msg = bot.send_message(
        message.chat.id,
        f"🎰 КРУЧУ КАЗИНО 🎰\n\n"
        f"💵 Ваша ставка: {bet} TONN\n\n"
        f"Крутим... крутим... крутим..."
    )
    
    def casino_result(chat_id, msg_id, bet_amount):
        time.sleep(3)
        
        result = random.random()
        
        if result < 0.7:  # 70% проигрыш
            win_amount = 0
            text = f"🎰 КРУЧУ КАЗИНО 🎰\n\n"
            text += f"❌ ВЫ ПРОИГРАЛИ ❌\n\n"
            text += f"💵 Ваша ставка: {bet_amount} TONN"
            
            update_stats(message.from_user.id, "casino", bet_amount, win_amount)
            
            keyboard = InlineKeyboardMarkup(row_width=1)
            keyboard.add(InlineKeyboardButton("🎲 ИГРАТЬ СНОВА", callback_data="play_casino"))
            
            bot.edit_message_text(text, chat_id, msg_id, reply_markup=keyboard)
            
        elif result < 0.9:  # 20% обычный выигрыш
            multiplier = random.choice([2, 3, 5])
            win_amount = int(bet_amount * multiplier)
            update_balance(message.from_user.id, win_amount)
            
            text = f"🎰 КРУЧУ КАЗИНО 🎰\n\n"
            text += f"🎉 ВЫ ВЫИГРАЛИ! 🎉\n\n"
            text += f"💵 Выиграно: {win_amount} TONN\n"
            text += f"📌 Поставлено: {bet_amount} TONN\n"
            text += f"✨ Множитель: x{multiplier}"
            
            update_stats(message.from_user.id, "casino", bet_amount, win_amount)
            
            keyboard = InlineKeyboardMarkup(row_width=1)
            keyboard.add(InlineKeyboardButton("🎲 ИГРАТЬ СНОВА", callback_data="play_casino"))
            
            bot.edit_message_text(text, chat_id, msg_id, reply_markup=keyboard)
            
        else:  # 10% джекпот
            multiplier = 10
            win_amount = int(bet_amount * multiplier)
            update_balance(message.from_user.id, win_amount)
            
            text = f"🎰 КРУЧУ КАЗИНО 🎰\n\n"
            text += f"🔥 ДЖЕКПОТ! 🔥\n"
            text += f"🎉 ВЫ ВЫИГРАЛИ ДЖЕКПОТ! 🎉\n\n"
            text += f"💵 Выиграно: {win_amount} TONN\n"
            text += f"📌 Поставлено: {bet_amount} TONN\n"
            text += f"✨ Множитель: x{multiplier}"
            
            update_stats(message.from_user.id, "casino", bet_amount, win_amount)
            
            keyboard = InlineKeyboardMarkup(row_width=1)
            keyboard.add(InlineKeyboardButton("🎲 ИГРАТЬ СНОВА", callback_data="play_casino"))
            
            bot.edit_message_text(text, chat_id, msg_id, reply_markup=keyboard)
    
    threading.Thread(target=casino_result, args=(message.chat.id, msg.message_id, bet)).start()

@bot.message_handler(commands=['ограбить', 'ограбить казну'])
def robbery_command(message):
    user = get_user(message.from_user.id, message.from_user.username)
    current_time = int(time.time())
    last_robbery = user[4] or 0
    
    if current_time - last_robbery < ROBBERY_COOLDOWN:
        remaining = ROBBERY_COOLDOWN - (current_time - last_robbery)
        minutes = remaining // 60
        seconds = remaining % 60
        bot.send_message(
            message.chat.id,
            f"⏰ Подождите {minutes} мин {seconds} сек до следующего ограбления!"
        )
        return
    
    # Обновляем время последнего ограбления
    conn = sqlite3.connect('tonn_bot.db')
    cursor = conn.cursor()
    cursor.execute('UPDATE users SET last_robbery = ? WHERE user_id = ?', (current_time, message.from_user.id))
    conn.commit()
    conn.close()
    
    # Разные сценарии провала
    fail_scenarios = [
        "вас заметили когда заходили в сейф",
        "вас заметили когда перерезали провода",
        "вас заметили когда отключали сигнализацию",
        "вас заметили когда выходили из казны",
        "сработала скрытая камера",
        "охранник услышал шум",
        "собака вас учуяла",
        "вы наступили на лазерную ловушку",
        "дверь захлопнулась и вы застряли"
    ]
    
    success = random.choice([True, False])
    
    if success:
        win_amount = random.randint(100, 10000)
        update_balance(message.from_user.id, win_amount)
        
        text = f"🏃‍♀️ ВЫ УКРАЛИ АЛМАЗ 🏃‍♀️\n\n"
        text += f"👮‍♂️ Полиция вас не смогла догнать\n\n"
        text += f"💵 Получено от алмаза: {win_amount} TONN"
        
        update_stats(message.from_user.id, "robbery", 0, win_amount)
    else:
        scenario = random.choice(fail_scenarios)
        text = f"👮‍♂️ ВАС ПОЙМАЛИ 👮‍♂️\n\n"
        text += f"Не смог ограбить :( 0 TONN\n\n"
        text += f"Как заметили: {scenario}"
        
        update_stats(message.from_user.id, "robbery", 0, 0)
    
    bot.send_message(message.chat.id, text)

@bot.callback_query_handler(func=lambda call: True)
def callback_handler(call):
    if call.data == "menu_balance":
        user = get_user(call.from_user.id, call.from_user.username)
        bot.edit_message_text(
            f"💰 Ваш баланс: {user[2]} TONN",
            call.message.chat.id,
            call.message.message_id,
            reply_markup=get_balance_keyboard()
        )
    
    elif call.data == "get_bonus":
        user = get_user(call.from_user.id, call.from_user.username)
        current_time = int(time.time())
        last_bonus = user[3] or 0
        
        if current_time - last_bonus < BONUS_COOLDOWN:
            remaining = BONUS_COOLDOWN - (current_time - last_bonus)
            hours = remaining // 3600
            minutes = (remaining % 3600) // 60
            bot.answer_callback_query(
                call.id,
                f"Бонус будет доступен через {hours}ч {minutes}мин",
                show_alert=True
            )
            return
        
        update_balance(call.from_user.id, BONUS_AMOUNT)
        
        conn = sqlite3.connect('tonn_bot.db')
        cursor = conn.cursor()
        cursor.execute('UPDATE users SET last_bonus = ? WHERE user_id = ?', (current_time, call.from_user.id))
        conn.commit()
        conn.close()
        
        bot.answer_callback_query(call.id, f"✅ Получено {BONUS_AMOUNT} TONN!", show_alert=True)
        
        bot.edit_message_text(
            f"💰 Ваш баланс: {get_balance(call.from_user.id)} TONN\n\n🎁 Бонус {BONUS_AMOUNT} TONN получен!",
            call.message.chat.id,
            call.message.message_id,
            reply_markup=get_balance_keyboard()
        )
    
    elif call.data == "menu_top":
        conn = sqlite3.connect('tonn_bot.db')
        cursor = conn.cursor()
        cursor.execute('SELECT user_id, username, balance FROM users ORDER BY balance DESC LIMIT 10')
        top_users = cursor.fetchall()
        conn.close()
        
        if not top_users:
            bot.edit_message_text(
                "🏆 ТОП ИГРОКОВ TONN 🏆\n\nПока нет игроков. Стань первым!",
                call.message.chat.id,
                call.message.message_id,
                reply_markup=main_menu_keyboard()
            )
            return
        
        text = "🏆 ТОП ИГРОКОВ TONN 🏆\n\n"
        for i, user in enumerate(top_users, 1):
            username = user[1] or f"user{user[0]}"
            text += f"{i}. @{username} — {user[2]} TONN\n"
        
        bot.edit_message_text(text, call.message.chat.id, call.message.message_id, reply_markup=main_menu_keyboard())
    
    elif call.data == "play_casino":
        bot.edit_message_text(
            "🎰 Введите команду снова:\nказино [сумма]",
            call.message.chat.id,
            call.message.message_id,
            reply_markup=main_menu_keyboard()
        )
    
    elif call.data.startswith("cards_"):
        if call.data == "cards_collect":
            state = get_game_state(call.from_user.id)
            if state and state[0] == "cards":
                _, bet, level, win = state[1].split('|')
                bet = int(bet)
                level = int(level)
                win_amount = int(win)
                
                if win_amount > 0:
                    update_balance(call.from_user.id, win_amount)
                    update_stats(call.from_user.id, "cards", bet, win_amount)
                
                clear_game_state(call.from_user.id)
                
                bot.edit_message_text(
                    f"💰 Вы забрали выигрыш: {win_amount} TONN",
                    call.message.chat.id,
                    call.message.message_id,
                    reply_markup=main_menu_keyboard()
                )
            return
        
        parts = call.data.split('_')
        idx = int(parts[1])
        bet = int(parts[2])
        level = int(parts[3])
        
        state = get_game_state(call.from_user.id)
        if not state or state[0] != "cards":
            bot.answer_callback_query(call.id, "Игра не найдена! Начните новую.", show_alert=True)
            return
        
        buttons = generate_cards_level()
        
        if buttons[idx] == '💣':
            # Проигрыш
            clear_game_state(call.from_user.id)
            update_stats(call.from_user.id, "cards", bet, 0)
            
            bot.edit_message_text(
                f"💣 ВЫ ПРОИГРАЛИ! 💣\n\n"
                f"Ставка: {bet} TONN\n"
                f"Выигрыш: 0 TONN\n\n"
                f"@{call.from_user.username}, вы проиграли...",
                call.message.chat.id,
                call.message.message_id,
                reply_markup=main_menu_keyboard()
            )
        else:
            # Победа на уровне
            multiplier = get_multiplier(level)
            current_win = int(bet * multiplier)
            
            if level == 5:
                # Последний уровень - победа
                update_balance(call.from_user.id, current_win)
                update_stats(call.from_user.id, "cards", bet, current_win)
                clear_game_state(call.from_user.id)
                
                bot.edit_message_text(
                    f"🎉 ПОБЕДА! 🎉\n\n"
                    f"Ставка: {bet} TONN\n"
                    f"Выигрыш: {current_win} TONN\n"
                    f"Множитель: x{multiplier}\n\n"
                    f"@{call.from_user.username}, вы прошли все уровни!",
                    call.message.chat.id,
                    call.message.message_id,
                    reply_markup=main_menu_keyboard()
                )
            else:
                # Переход на следующий уровень
                next_level = level + 1
                game_data = f"{bet}|{next_level}|{current_win}"
                save_game_state(call.from_user.id, "cards", game_data)
                
                next_buttons = generate_cards_level()
                keyboard = InlineKeyboardMarkup(row_width=3)
                
                for i, btn in enumerate(next_buttons):
                    keyboard.add(InlineKeyboardButton(btn, callback_data=f"cards_{i}_{bet}_{next_level}"))
                
                keyboard.add(InlineKeyboardButton("💰 ЗАБРАТЬ ВЫИГРЫШ", callback_data="cards_collect"))
                
                bot.edit_message_text(
                    f"✅ Уровень {level} пройден!\n\n"
                    f"Текущий выигрыш: {current_win} TONN\n"
                    f"Уровень {next_level} | Множитель x{get_multiplier(next_level)}",
                    call.message.chat.id,
                    call.message.message_id,
                    reply_markup=keyboard
                )
    
    elif call.data.startswith("field_"):
        if call.data == "field_collect":
            state = get_game_state(call.from_user.id)
            if state and state[0] == "field":
                import json
                game_data = json.loads(state[1])
                win_amount = game_data['win']
                
                if win_amount > 0:
                    update_balance(call.from_user.id, win_amount)
                    update_stats(call.from_user.id, "field", game_data['bet'], win_amount)
                
                clear_game_state(call.from_user.id)
                
                bot.edit_message_text(
                    f"💰 Вы забрали выигрыш: {win_amount} TONN",
                    call.message.chat.id,
                    call.message.message_id,
                    reply_markup=main_menu_keyboard()
                )
            return
        
        parts = call.data.split('_')
        row = int(parts[1])
        col = int(parts[2])
        
        state = get_game_state(call.from_user.id)
        if not state or state[0] != "field":
            bot.answer_callback_query(call.id, "Игра не найдена! Начните новую.", show_alert=True)
            return
        
        import json
        game_data = json.loads(state[1])
        field = game_data['field']
        mines = game_data['mines']
        bet = game_data['bet']
        win = game_data['win']
        opened = game_data.get('opened', [])
        
        if (row, col) in mines:
            # Проигрыш
            clear_game_state(call.from_user.id)
            update_stats(call.from_user.id, "field", bet, 0)
            
            # Показываем все мины
            keyboard = InlineKeyboardMarkup(row_width=5)
            for r in range(5):
                row_buttons = []
                for c in range(5):
                    if (r, c) in mines:
                        row_buttons.append(InlineKeyboardButton("💣", callback_data="noop"))
                    else:
                        row_buttons.append(InlineKeyboardButton("✅", callback_data="noop"))
                keyboard.add(*row_buttons)
            
            bot.edit_message_text(
                f"💣 ВЫ ПРОИГРАЛИ! 💣\n\n"
                f"Ставка: {bet} TONN\n"
                f"Выигрыш: 0 TONN\n\n"
                f"@{call.from_user.username}, вы наступили на мину!",
                call.message.chat.id,
                call.message.message_id,
                reply_markup=keyboard
            )
        else:
            # Победа - открываем клетку
            if (row, col) not in opened:
                opened.append((row, col))
                win += 20
                field[row][col] = '✅'
                game_data['win'] = win
                game_data['opened'] = opened
                save_game_state(call.from_user.id, "field", json.dumps(game_data))
            
            # Обновляем клавиатуру
            keyboard = InlineKeyboardMarkup(row_width=5)
            for r in range(5):
                row_buttons = []
                for c in range(5):
                    if (r, c) in opened:
                        if (r, c) in mines:
                            row_buttons.append(InlineKeyboardButton("💣", callback_data="noop"))
                        else:
                            row_buttons.append(InlineKeyboardButton("✅", callback_data="noop"))
                    else:
                        row_buttons.append(InlineKeyboardButton("?", callback_data=f"field_{r}_{c}"))
                keyboard.add(*row_buttons)
            
            keyboard.add(InlineKeyboardButton("💰 ЗАБРАТЬ ВЫИГРЫШ", callback_data="field_collect"))
            
            bot.edit_message_text(
                f"✅ +20 TONN!\n\n"
                f"Текущий выигрыш: {win} TONN\n"
                f"Ставка: {bet} TONN\n"
                f"Открыто клеток: {len(opened)}/20",
                call.message.chat.id,
                call.message.message_id,
                reply_markup=keyboard
            )
    
    elif call.data == "noop":
        bot.answer_callback_query(call.id)

# Авто-реклама
def auto_ad():
    ad_count = 0
    while True:
        time.sleep(5 * 3600)  # 5 часов
        
        try:
            # Получаем всех пользователей
            conn = sqlite3.connect('tonn_bot.db')
            cursor = conn.cursor()
            cursor.execute('SELECT user_id FROM users')
            users = cursor.fetchall()
            conn.close()
            
            if ad_count % 2 == 0:
                text = f"📢 РЕКЛАМА 📢\n\n🔥 ЗАХОДИ В ЧАТ! 🔥\nОбщайся, играй, выигрывай!\n\n👉 {CHAT_LINK}"
            else:
                text = f"📢 РЕКЛАМА 📢\n\n📢 ПОДПИШИСЬ НА КАНАЛ! 📢\nНовости, обновления, бонусы!\n\n👉 {CHANNEL_LINK}"
            
            for user in users:
                try:
                    bot.send_message(user[0], text)
                except:
                    pass
            
            ad_count += 1
            
        except Exception as e:
            logger.error(f"Ошибка в авто-рекламе: {e}")

# Запуск авто-рекламы в отдельном потоке
ad_thread = threading.Thread(target=auto_ad, daemon=True)
ad_thread.start()

# Запуск бота
if __name__ == "__main__":
    print("Бот TONN запущен!")
    bot.infinity_polling()