#!/usr/bin/env bash
# Запуск LevelUp одной командой: ./run.sh
set -e
cd "$(dirname "$0")"

if [ ! -d "venv" ]; then
    echo "Создаю виртуальное окружение..."
    python3 -m venv venv
fi

source venv/bin/activate
pip install -q -r requirements.txt

# Применяем миграции при каждом запуске — если их уже применяли, это no-op.
# База данных db.sqlite3 никуда не девается между запусками, весь прогресс сохраняется.
python3 manage.py migrate --noinput

echo ""
echo "Открывай http://127.0.0.1:8000/ в браузере"
echo "Для остановки — Ctrl+C"
echo ""

python3 manage.py runserver
