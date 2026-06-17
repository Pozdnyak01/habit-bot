import sqlite3
from datetime import date, timedelta
import os


class Database:
    def __init__(self):
        # Файл базы данных — хранится рядом с ботом
        db_path = os.environ.get("DB_PATH", "habits.db")
        self.conn = sqlite3.connect(db_path, check_same_thread=False)
        self.conn.row_factory = sqlite3.Row  # чтобы результаты были как словари
        self._create_tables()

    def _create_tables(self):
        """Создаём таблицы если их нет"""
        self.conn.executescript("""
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY,
                name TEXT,
                created_at TEXT DEFAULT (date('now'))
            );

            CREATE TABLE IF NOT EXISTS habits (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER,
                name TEXT,
                created_at TEXT DEFAULT (date('now')),
                FOREIGN KEY (user_id) REFERENCES users(id)
            );

            CREATE TABLE IF NOT EXISTS completions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                habit_id INTEGER,
                done_date TEXT,
                UNIQUE(habit_id, done_date),
                FOREIGN KEY (habit_id) REFERENCES habits(id)
            );
        """)
        self.conn.commit()

    def add_user(self, user_id: int, name: str):
        """Добавляем пользователя если его нет"""
        self.conn.execute(
            "INSERT OR IGNORE INTO users (id, name) VALUES (?, ?)",
            (user_id, name)
        )
        self.conn.commit()

    def add_habit(self, user_id: int, name: str):
        """Добавляем новую привычку"""
        self.conn.execute(
            "INSERT INTO habits (user_id, name) VALUES (?, ?)",
            (user_id, name)
        )
        self.conn.commit()

    def get_habits(self, user_id: int) -> list:
        """Получаем все привычки пользователя"""
        cursor = self.conn.execute(
            "SELECT id, name FROM habits WHERE user_id = ? ORDER BY created_at",
            (user_id,)
        )
        return [dict(row) for row in cursor.fetchall()]

    def get_habit_by_id(self, habit_id: int) -> dict:
        """Получаем привычку по ID"""
        cursor = self.conn.execute(
            "SELECT id, name FROM habits WHERE id = ?",
            (habit_id,)
        )
        row = cursor.fetchone()
        return dict(row) if row else None

    def is_done_today(self, habit_id: int, today: str) -> bool:
        """Проверяем — выполнена ли привычка сегодня?"""
        cursor = self.conn.execute(
            "SELECT 1 FROM completions WHERE habit_id = ? AND done_date = ?",
            (habit_id, today)
        )
        return cursor.fetchone() is not None

    def mark_habit(self, habit_id: int, done_date: str):
        """Отмечаем привычку как выполненную"""
        self.conn.execute(
            "INSERT OR IGNORE INTO completions (habit_id, done_date) VALUES (?, ?)",
            (habit_id, done_date)
        )
        self.conn.commit()

    def unmark_habit(self, habit_id: int, done_date: str):
        """Снимаем отметку"""
        self.conn.execute(
            "DELETE FROM completions WHERE habit_id = ? AND done_date = ?",
            (habit_id, done_date)
        )
        self.conn.commit()

    def get_week_count(self, habit_id: int) -> int:
        """Сколько раз за последние 7 дней выполнена привычка"""
        today = date.today()
        week_ago = (today - timedelta(days=6)).isoformat()
        today_str = today.isoformat()

        cursor = self.conn.execute(
            "SELECT COUNT(*) FROM completions WHERE habit_id = ? AND done_date BETWEEN ? AND ?",
            (habit_id, week_ago, today_str)
        )
        return cursor.fetchone()[0]

    def delete_habit(self, habit_id: int):
        """Удаляем привычку и все её отметки"""
        self.conn.execute("DELETE FROM completions WHERE habit_id = ?", (habit_id,))
        self.conn.execute("DELETE FROM habits WHERE id = ?", (habit_id,))
        self.conn.commit()
