# 🤖 Habit Tracker Bot

Telegram-бот для отслеживания ежедневных привычек.

## Возможности

- ➕ Добавление привычек
- 📋 Просмотр списка привычек
- ✅ Отметка выполненных привычек
- 📊 Статистика за 7 дней
- 🗑 Удаление привычек

## Команды

| Команда | Описание |
|---------|----------|
| `/start` | Запустить бота |
| `/menu` | Главное меню |

## Технологии

- Python 3.10+
- python-telegram-bot 20.7
- SQLite

## Запуск локально

```bash
pip install -r requirements.txt
export BOT_TOKEN=your_token_here
python bot.py
```

## Деплой на Railway

1. Создать аккаунт на [railway.app](https://railway.app)
2. Создать новый проект из GitHub репозитория
3. Добавить переменную окружения `BOT_TOKEN`
4. Deploy!
