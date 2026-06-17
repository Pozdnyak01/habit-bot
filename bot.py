import logging
import os
from datetime import datetime, date
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import (
    Application, CommandHandler, CallbackQueryHandler,
    MessageHandler, filters, ContextTypes, ConversationHandler
)
from database import Database

# Логи — чтобы видеть что происходит
logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO
)
logger = logging.getLogger(__name__)

# Состояния для разговора с ботом
WAITING_HABIT_NAME = 1
WAITING_DELETE_CHOICE = 2

db = Database()


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Команда /start — приветствие"""
    user = update.effective_user
    db.add_user(user.id, user.first_name)

    keyboard = [
        [InlineKeyboardButton("➕ Добавить привычку", callback_data="add")],
        [InlineKeyboardButton("📋 Мои привычки", callback_data="list")],
        [InlineKeyboardButton("✅ Отметить выполненную", callback_data="done")],
        [InlineKeyboardButton("📊 Статистика", callback_data="stats")],
        [InlineKeyboardButton("🗑 Удалить привычку", callback_data="delete")],
    ]
    reply_markup = InlineKeyboardMarkup(keyboard)

    await update.message.reply_text(
        f"👋 Привет, {user.first_name}!\n\n"
        "Я помогу тебе отслеживать ежедневные привычки.\n"
        "Каждый день отмечай что ты сделал — и следи за прогрессом! 🔥\n\n"
        "Выбери действие:",
        reply_markup=reply_markup
    )


async def menu(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Показать главное меню"""
    keyboard = [
        [InlineKeyboardButton("➕ Добавить привычку", callback_data="add")],
        [InlineKeyboardButton("📋 Мои привычки", callback_data="list")],
        [InlineKeyboardButton("✅ Отметить выполненную", callback_data="done")],
        [InlineKeyboardButton("📊 Статистика", callback_data="stats")],
        [InlineKeyboardButton("🗑 Удалить привычку", callback_data="delete")],
    ]
    reply_markup = InlineKeyboardMarkup(keyboard)
    await update.message.reply_text("📱 Главное меню:", reply_markup=reply_markup)


# ───────── ДОБАВИТЬ ПРИВЫЧКУ ─────────

async def add_start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Начало добавления привычки"""
    query = update.callback_query
    await query.answer()
    await query.edit_message_text(
        "✍️ Напиши название привычки.\n\n"
        "Примеры:\n"
        "• Пить воду 💧\n"
        "• Зарядка 🏃\n"
        "• Читать книгу 📚\n"
        "• Не есть сладкое 🚫\n\n"
        "Или напиши /cancel чтобы отменить."
    )
    return WAITING_HABIT_NAME


async def add_habit_name(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Сохраняем название привычки"""
    user_id = update.effective_user.id
    habit_name = update.message.text.strip()

    if len(habit_name) > 100:
        await update.message.reply_text("❌ Слишком длинное название. Попробуй короче (до 100 символов).")
        return WAITING_HABIT_NAME

    db.add_habit(user_id, habit_name)

    keyboard = [[InlineKeyboardButton("🏠 В главное меню", callback_data="main_menu")]]
    await update.message.reply_text(
        f"✅ Привычка добавлена!\n\n"
        f"📌 «{habit_name}»\n\n"
        f"Теперь каждый день отмечай её выполнение!",
        reply_markup=InlineKeyboardMarkup(keyboard)
    )
    return ConversationHandler.END


# ───────── СПИСОК ПРИВЫЧЕК ─────────

async def list_habits(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Показать список всех привычек"""
    query = update.callback_query
    await query.answer()

    user_id = update.effective_user.id
    habits = db.get_habits(user_id)

    if not habits:
        keyboard = [[InlineKeyboardButton("➕ Добавить привычку", callback_data="add")]]
        await query.edit_message_text(
            "📋 У тебя пока нет привычек.\n\nДобавь первую!",
            reply_markup=InlineKeyboardMarkup(keyboard)
        )
        return

    today = date.today().isoformat()
    text = "📋 Твои привычки на сегодня:\n\n"

    for habit in habits:
        done_today = db.is_done_today(habit['id'], today)
        icon = "✅" if done_today else "⬜"
        text += f"{icon} {habit['name']}\n"

    keyboard = [
        [InlineKeyboardButton("✅ Отметить выполненную", callback_data="done")],
        [InlineKeyboardButton("🏠 В главное меню", callback_data="main_menu")],
    ]
    await query.edit_message_text(text, reply_markup=InlineKeyboardMarkup(keyboard))


# ───────── ОТМЕТИТЬ ВЫПОЛНЕННУЮ ─────────

async def done_start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Показываем кнопки с привычками для отметки"""
    query = update.callback_query
    await query.answer()

    user_id = update.effective_user.id
    habits = db.get_habits(user_id)
    today = date.today().isoformat()

    if not habits:
        keyboard = [[InlineKeyboardButton("➕ Добавить привычку", callback_data="add")]]
        await query.edit_message_text(
            "У тебя нет привычек. Сначала добавь!",
            reply_markup=InlineKeyboardMarkup(keyboard)
        )
        return

    keyboard = []
    for habit in habits:
        done_today = db.is_done_today(habit['id'], today)
        icon = "✅" if done_today else "⬜"
        keyboard.append([InlineKeyboardButton(
            f"{icon} {habit['name']}",
            callback_data=f"toggle_{habit['id']}"
        )])

    keyboard.append([InlineKeyboardButton("🏠 В главное меню", callback_data="main_menu")])

    await query.edit_message_text(
        "Нажми на привычку чтобы отметить/снять отметку:\n\n"
        "✅ = выполнено сегодня\n"
        "⬜ = ещё не выполнено",
        reply_markup=InlineKeyboardMarkup(keyboard)
    )


async def toggle_habit(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Отметить/снять отметку привычки"""
    query = update.callback_query
    await query.answer()

    habit_id = int(query.data.split("_")[1])
    user_id = update.effective_user.id
    today = date.today().isoformat()

    was_done = db.is_done_today(habit_id, today)
    if was_done:
        db.unmark_habit(habit_id, today)
    else:
        db.mark_habit(habit_id, today)

    # Обновляем кнопки
    habits = db.get_habits(user_id)
    keyboard = []
    for habit in habits:
        done_today = db.is_done_today(habit['id'], today)
        icon = "✅" if done_today else "⬜"
        keyboard.append([InlineKeyboardButton(
            f"{icon} {habit['name']}",
            callback_data=f"toggle_{habit['id']}"
        )])

    keyboard.append([InlineKeyboardButton("🏠 В главное меню", callback_data="main_menu")])

    await query.edit_message_reply_markup(reply_markup=InlineKeyboardMarkup(keyboard))


# ───────── СТАТИСТИКА ─────────

async def stats(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Статистика за последние 7 дней"""
    query = update.callback_query
    await query.answer()

    user_id = update.effective_user.id
    habits = db.get_habits(user_id)

    if not habits:
        keyboard = [[InlineKeyboardButton("🏠 В главное меню", callback_data="main_menu")]]
        await query.edit_message_text(
            "📊 Нет привычек — нет статистики 😅",
            reply_markup=InlineKeyboardMarkup(keyboard)
        )
        return

    text = "📊 Статистика за последние 7 дней:\n\n"

    for habit in habits:
        count = db.get_week_count(habit['id'])
        bar = "🟩" * count + "⬜" * (7 - count)
        text += f"📌 {habit['name']}\n{bar} {count}/7\n\n"

    keyboard = [[InlineKeyboardButton("🏠 В главное меню", callback_data="main_menu")]]
    await query.edit_message_text(text, reply_markup=InlineKeyboardMarkup(keyboard))


# ───────── УДАЛИТЬ ПРИВЫЧКУ ─────────

async def delete_start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Показываем список привычек для удаления"""
    query = update.callback_query
    await query.answer()

    user_id = update.effective_user.id
    habits = db.get_habits(user_id)

    if not habits:
        keyboard = [[InlineKeyboardButton("🏠 В главное меню", callback_data="main_menu")]]
        await query.edit_message_text(
            "Нечего удалять — список пуст!",
            reply_markup=InlineKeyboardMarkup(keyboard)
        )
        return

    keyboard = []
    for habit in habits:
        keyboard.append([InlineKeyboardButton(
            f"🗑 {habit['name']}",
            callback_data=f"del_{habit['id']}"
        )])
    keyboard.append([InlineKeyboardButton("❌ Отмена", callback_data="main_menu")])

    await query.edit_message_text(
        "Выбери привычку которую хочешь удалить:",
        reply_markup=InlineKeyboardMarkup(keyboard)
    )


async def delete_confirm(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Удаляем привычку"""
    query = update.callback_query
    await query.answer()

    habit_id = int(query.data.split("_")[1])
    habit = db.get_habit_by_id(habit_id)
    db.delete_habit(habit_id)

    keyboard = [[InlineKeyboardButton("🏠 В главное меню", callback_data="main_menu")]]
    await query.edit_message_text(
        f"🗑 Привычка «{habit['name']}» удалена.",
        reply_markup=InlineKeyboardMarkup(keyboard)
    )


# ───────── ГЛАВНОЕ МЕНЮ (кнопка) ─────────

async def main_menu_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()

    keyboard = [
        [InlineKeyboardButton("➕ Добавить привычку", callback_data="add")],
        [InlineKeyboardButton("📋 Мои привычки", callback_data="list")],
        [InlineKeyboardButton("✅ Отметить выполненную", callback_data="done")],
        [InlineKeyboardButton("📊 Статистика", callback_data="stats")],
        [InlineKeyboardButton("🗑 Удалить привычку", callback_data="delete")],
    ]
    await query.edit_message_text("📱 Главное меню:", reply_markup=InlineKeyboardMarkup(keyboard))


async def cancel(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text("❌ Отменено. Напиши /start чтобы начать заново.")
    return ConversationHandler.END


def main():
    token = os.environ.get("BOT_TOKEN")
    if not token:
        raise ValueError("Нет BOT_TOKEN! Проверь переменные окружения.")

    app = Application.builder().token(token).build()

    # Диалог для добавления привычки
    conv_handler = ConversationHandler(
        entry_points=[CallbackQueryHandler(add_start, pattern="^add$")],
        states={
            WAITING_HABIT_NAME: [MessageHandler(filters.TEXT & ~filters.COMMAND, add_habit_name)],
        },
        fallbacks=[CommandHandler("cancel", cancel)],
    )

    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("menu", menu))
    app.add_handler(conv_handler)
    app.add_handler(CallbackQueryHandler(list_habits, pattern="^list$"))
    app.add_handler(CallbackQueryHandler(done_start, pattern="^done$"))
    app.add_handler(CallbackQueryHandler(toggle_habit, pattern="^toggle_"))
    app.add_handler(CallbackQueryHandler(stats, pattern="^stats$"))
    app.add_handler(CallbackQueryHandler(delete_start, pattern="^delete$"))
    app.add_handler(CallbackQueryHandler(delete_confirm, pattern="^del_"))
    app.add_handler(CallbackQueryHandler(main_menu_callback, pattern="^main_menu$"))

    logger.info("Бот запущен!")
    app.run_polling(allowed_updates=Update.ALL_TYPES)


if __name__ == "__main__":
    main()
