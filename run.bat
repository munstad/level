@echo off
REM Запуск LevelUp одним двойным кликом
cd /d "%~dp0"

if not exist venv (
    echo Создаю виртуальное окружение...
    python -m venv venv
)

call venv\Scripts\activate.bat
pip install -q -r requirements.txt

REM Применяем миграции при каждом запуске - прогресс в db.sqlite3 сохраняется между запусками
python manage.py migrate --noinput

echo.
echo Открывай http://127.0.0.1:8000/ в браузере
echo Для остановки закрой это окно
echo.

python manage.py runserver
pause
