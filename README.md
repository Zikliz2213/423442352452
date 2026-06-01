# 🎵 67 Music — Social Music Platform

Социальная платформа для поиска и прослушивания музыки из SoundCloud.

## 🚀 Быстрый старт

```bash
# 1. Установить зависимости
pip install -r requirements.txt

# 2. Запустить сервер
python main.py

# 3. Открыть http://localhost:8000
```

## ⚠️ Если регистрация не работает

Удалите старую базу данных:
```bash
rm -f data/*.db
```

И перезапустите сервер.

## 📁 Структура

```
67-music/
├── main.py          # FastAPI app
├── config.py        # Settings
├── database.py      # SQLAlchemy
├── models.py        # DB models
├── schemas.py       # Pydantic schemas
├── auth.py          # JWT auth
├── soundcloud.py    # SC API
├── routers/         # API routes
├── static/          # Frontend
├── data/            # SQLite DB
└── requirements.txt
```

## 🌐 Деплой на Railway

1. Push to GitHub
2. Create project in Railway
3. Add volume mounted to `/data`
4. Set env: `SECRET_KEY`, `DATA_DIR=/data`
