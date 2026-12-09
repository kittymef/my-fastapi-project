# FastAPI Microservices

Два независимых микросервиса на FastAPI с SQLite: список задач (ToDo) и сокращение URL (Short URL). Таблицы создаются при запуске приложения. Документация Swagger UI доступна по адресу `/docs`.

## Структура проекта

```text
my-fastapi-project/
├── todo_app/
│   ├── main.py
│   ├── requirements.txt
│   ├── Dockerfile
│   └── .dockerignore
├── shorturl_app/
│   ├── main.py
│   ├── requirements.txt
│   ├── Dockerfile
│   └── .dockerignore
├── tests/test_services.py
├── requirements-dev.txt
├── .gitignore
└── README.md
```

## Локальный запуск

Из корневой директории проекта, с установленным Python 3.12:

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
.\.venv\Scripts\python.exe -m uvicorn todo_app.main:app --port 8000
```

В отдельном окне PowerShell, из той же директории:

```powershell
.\.venv\Scripts\python.exe -m uvicorn shorturl_app.main:app --port 8001
```

Базы: `todo_app/data/todo.db` и `shorturl_app/data/shorturl.db`. Директории создаются автоматически. Остановить сервер можно через Ctrl+C. Перед запуском Docker остановите локальные серверы, чтобы освободить порты.

## Запуск через Docker

Требуется Docker с поддержкой Linux-контейнеров. Команды выполняются из корня проекта.

```powershell
docker volume create todo_data
docker volume create shorturl_data
docker build -t todo-service:latest todo_app/
docker build -t shorturl-service:latest shorturl_app/
docker run -d --name todo-container -p 8000:80 -v todo_data:/app/data todo-service:latest
docker run -d --name shorturl-container -p 8001:80 -v shorturl_data:/app/data shorturl-service:latest
docker ps
```

Документация: http://localhost:8000/docs и http://localhost:8001/docs.

При запуске контейнеров базы находятся в `/app/data/todo.db` и `/app/data/shorturl.db`. Именованные тома позволяют сохранить данные даже при удалении и повторном создании контейнеров. Удаление тома приводит к потере соответствующей базы данных.

## API

### ToDo

| Метод | Путь | Результат |
| --- | --- | --- |
| POST | /items | Создание задачи, 201 |
| GET | /items | Список задач, 200 |
| GET | /items/{item_id} | Задача по ID, 200 |
| PUT | /items/{item_id} | Полная замена полей задачи, 200 |
| DELETE | /items/{item_id} | Удаление, 204 |

Пример JSON для POST:

```json
{"title": "Learn Docker", "description": "Read the documentation", "completed": false}
```

Для PUT передайте title и, при необходимости, description и completed. Пропущенные необязательные поля получают значения по умолчанию. Если ID отсутствует, сервис возвращает 404; некорректные данные дают 422.

### Short URL

| Метод | Путь | Результат |
| --- | --- | --- |
| POST | /shorten | Создание ссылки, 201 |
| GET | /{short_id} | HTTP-редирект 307 |
| GET | /stats/{short_id} | JSON с short_id, full_url и short_url, 200 |

Пример JSON:

```json
{"url": "https://example.com/articles/fastapi"}
```

Поддерживаются HTTP и HTTPS. Идентификаторы генерируются случайно; при совпадении выполняется повторная генерация. Если ссылка не найдена, сервис возвращает 404; некорректный URL дает 422.

## Тестирование

```powershell
.\.venv\Scripts\python.exe -m pytest -q
```

Автоматические тесты проверяют CRUD-операции, создание коротких ссылок, перенаправление и сохранность записей в SQLite при повторном запуске приложения. Для тестов используются временные базы данных.

Сохранность данных в Docker проверяется перезапуском контейнеров:

```powershell
docker restart todo-container shorturl-container
```

Записи, созданные до перезапуска, остаются доступными через соответствующие GET-эндпоинты.
