# Прогрессоры

Telegram-бот и Mini App для построения персонального трека онлайн-обучения.

Пользователь указывает учебную цель, проходит короткую диагностику уровня и получает маршрут по этапам: с материалами, прогрессом и возможностью адаптировать сложность.

Бот: [@progresshackbot](https://t.me/progresshackbot)

## Как работает

1. Проверка цели: система оценивает реалистичность и масштаб запроса.
2. Специализация: широкую цель можно уточнить до конкретного направления.
3. Диагностика уровня: 4 вопроса помогают определить стартовую точку.
4. Персональный трек: этапы учитывают уровень, время, мотивацию и формат материалов.
5. Материалы: подборки из YouTube и Stepik.
6. Адаптация: этап можно упростить, усложнить или заменить альтернативными материалами.
7. Память: понравившиеся этапы сохраняются и учитываются в следующих маршрутах.
8. Mini App: визуальная карта прогресса по учебному треку.

## Команды

| Команда | Описание |
|---|---|
| `/start` | Начать или продолжить трек |
| `/progress` | Показать прогресс текущего трека |
| `/export` | Экспортировать трек текстом |
| `/cancel` | Сбросить текущее состояние |
| `/help` | Открыть справку |

## Стек

| Компонент | Технология |
|---|---|
| Бот | Python 3.13, aiogram 3.13.1 |
| Backend Mini App | FastAPI, uvicorn |
| Контентный сервис | HTTP API с основным и резервным профилем |
| База данных | Supabase PostgreSQL |
| FSM / кэш | Redis |
| Видео | YouTube Data API v3 |
| Курсы | Stepik Public API |
| Деплой | Render или Railway: бот + Mini App |

## Переменные окружения

Создай файл `.env`:

```env
TELEGRAM_BOT_TOKEN=...
PROGRESSORS_API_KEY=...
PROGRESSORS_API_BASE_URL=...
PROGRESSORS_ENGINE=...
PROGRESSORS_ENGINE_FALLBACK=...
YOUTUBE_API_KEY=...
SUPABASE_URL=...
SUPABASE_SECRET_KEY=...
REDIS_URL=...
WEBAPP_URL=http://localhost:8000
```

`REDIS_URL` необязателен. Без него состояние диалога хранится в памяти и сбрасывается при перезапуске.

`RAILWAY_PUBLIC_DOMAIN` нужен только для production webhook. Локально бот запускается в polling-режиме.

## Локальный запуск

Установить зависимости:

```bash
pip install -r requirements.txt
```

Запустить бота:

```bash
python bot.py
```

Запустить сервер Mini App в отдельном терминале:

```bash
uvicorn server:app --reload
```

## Структура проекта

```text
bot.py                — хендлеры, FSM и логика бота
content_templates.py  — шаблоны запросов к контентному сервису
content_service.py    — HTTP-клиент контентного сервиса
server.py             — FastAPI backend для Mini App
supabase_client.py    — слой работы с Supabase
youtube.py            — интеграция с YouTube Data API
stepik.py             — интеграция со Stepik Public API
level.py              — разбор вопросов диагностики
static/index.html     — Telegram Mini App
```
