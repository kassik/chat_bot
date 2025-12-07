#!/usr/bin/env bash
set -e

echo "🚀 Установка виртуального окружения и зависимостей..."

# 1️⃣ Проверяем Python
PY_VER=$(python3 -V | awk '{print $2}')
echo "🧠 Найден Python $PY_VER"

# 2️⃣ Создаем окружение
python3 -m venv .venv
source .venv/bin/activate

# 3️⃣ Устанавливаем зависимости
pip install --upgrade pip wheel setuptools
pip install -r requirements.txt

# 4️⃣ Проверка MySQL
echo "🔍 Проверка соединения с MySQL..."
python3 - <<'PYCODE'
import os, pymysql
from dotenv import load_dotenv
load_dotenv()
try:
    conn = pymysql.connect(
        host=os.getenv("MYSQL_HOST", "localhost"),
        user=os.getenv("MYSQL_USER", "root"),
        password=os.getenv("MYSQL_PASSWORD", "root"),
        database=os.getenv("MYSQL_DB", "modbot"),
        port=int(os.getenv("MYSQL_PORT", 3306)),
        connect_timeout=5
    )
    with conn.cursor() as cur:
        cur.execute("SELECT VERSION()")
        print(f"✅ MySQL подключен: {cur.fetchone()[0]}")
    conn.close()
except Exception as e:
    print(f"❌ Ошибка подключения к MySQL: {e}")
    exit(1)
PYCODE

# 5️⃣ Подсказки
echo ""
echo "✅ Установка завершена."
echo ""
echo "👉 Активируйте окружение: source .venv/bin/activate"
echo "👉 Запуск бота: python bot/main.py"
echo "👉 Запуск inference API: uvicorn inference.app:app --host 0.0.0.0 --port 8000"
echo "👉 Запуск decay-воркера: python worker_warn_decay.py"
