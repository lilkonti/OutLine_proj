# Базовий образ з Python
FROM python:3.11-slim

# Змінні середовища
ENV PYTHONDONTWRITEBYTECODE 1
ENV PYTHONUNBUFFERED 1

# Робоча директорія
WORKDIR /app

# Встановимо залежності
COPY requirements.txt /app/
RUN pip install --no-cache-dir -r requirements.txt

# Копіюємо код
COPY . /app/

# Команда запуску (буде перевизначена у docker-compose)
CMD ["gunicorn", "myOffWhite.wsgi:application", "--bind", "0.0.0.0:8000"]
