# FastAPI Microservices

Два независимых микросервиса на FastAPI с SQLite: список задач (ToDo) и сокращение URL (Short URL). Таблицы создаются при запуске приложения. Документация Swagger UI доступна по адресу `/docs`.

## Структура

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

## Запуск без Docker (Windows PowerShell)

Из корневой директории проекта, с установленным Python 3.12:

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe -m uvicorn todo_app.main:app --port 8000
```

В отдельном окне PowerShell, из той же директории:

```powershell
.\.venv\Scripts\python.exe -m uvicorn shorturl_app.main:app --port 8001
```

Базы: `todo_app/data/todo.db` и `shorturl_app/data/shorturl.db`. Директории создаются автоматически. Остановить сервер можно через Ctrl+C. Перед запуском Docker остановите локальные серверы, чтобы освободить порты.

## Запуск через Docker

Установите и запустите Docker Desktop (Linux containers). Все команды выполняются из корня проекта.

```powershell
docker version
docker volume create todo_data
docker volume create shorturl_data
docker build -t todo-service:latest todo_app/
docker build -t shorturl-service:latest shorturl_app/
docker run -d --name todo-service -p 8000:80 -v todo_data:/app/data todo-service:latest
docker run -d --name shorturl-service -p 8001:80 -v shorturl_data:/app/data shorturl-service:latest
docker ps
```

Документация: http://localhost:8000/docs и http://localhost:8001/docs.

При запуске контейнеров базы находятся в `/app/data/todo.db` и `/app/data/shorturl.db`. Именованные тома позволяют сохранить данные даже при удалении и повторном создании контейнеров. Не удаляйте тома, если нужны данные.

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
{"title": "Learn Docker", "description": "Complete homework", "completed": false}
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

## Проверка через PowerShell

Выполните после запуска контейнеров. Команды сохраняют ID созданных объектов, чтобы не угадывать их вручную.

```powershell
$todo = 'http://localhost:8000'
$short = 'http://localhost:8001'
$item = Invoke-RestMethod -Method Post -Uri "$todo/items" -ContentType 'application/json' -Body (@{title='Learn Docker'; description='Homework'; completed=$false} | ConvertTo-Json)
$item
Invoke-RestMethod -Uri "$todo/items"
Invoke-RestMethod -Uri "$todo/items/$($item.id)"
Invoke-RestMethod -Method Put -Uri "$todo/items/$($item.id)" -ContentType 'application/json' -Body (@{title='Learn Docker'; description='Homework'; completed=$true} | ConvertTo-Json)
$link = Invoke-RestMethod -Method Post -Uri "$short/shorten" -ContentType 'application/json' -Body (@{url='https://example.com/articles/fastapi'} | ConvertTo-Json)
$link
curl.exe -i "$short/$($link.short_id)"
Invoke-RestMethod -Uri "$short/stats/$($link.short_id)"
```

Редирект должен иметь статус 307 и заголовок `location` с исходным URL.

Проверка сохранности после перезапуска:

```powershell
docker restart todo-service shorturl-service
```

Дождитесь запуска сервисов (можно проверить `/docs` или `docker logs`). Затем в том же PowerShell:

```powershell
Invoke-RestMethod -Uri "$todo/items/$($item.id)"
Invoke-RestMethod -Uri "$short/stats/$($link.short_id)"
```

Проверка сохранности при пересоздании контейнеров (тома не удаляем):

```powershell
docker rm -f todo-service shorturl-service
docker run -d --name todo-service -p 8000:80 -v todo_data:/app/data todo-service:latest
docker run -d --name shorturl-service -p 8001:80 -v shorturl_data:/app/data shorturl-service:latest
```

После запуска повторите GET-запросы выше. Задача и ссылка должны сохраниться. Удаление задачи проверяется в самом конце:

```powershell
Invoke-RestMethod -Method Delete -Uri "$todo/items/$($item.id)"
Invoke-RestMethod -Uri "$todo/items"
```

## GitHub

Создайте пустой публичный репозиторий `my-fastapi-project` на https://github.com/new (без README, .gitignore и лицензии). Из корня проекта:

```powershell
git init
git add .
git commit -m "Implement FastAPI Todo and Short URL services"
git branch -M main
$githubUser = Read-Host 'GitHub username'
git remote add origin "https://github.com/$githubUser/my-fastapi-project.git"
git push -u origin main
```

Если Git запрашивает имя и email для коммита, настройте `git config user.name` и `git config user.email` на свои значения. Для push авторизуйтесь через браузер или Git Credential Manager. Не добавляйте токены в проект.

## Docker Hub

Создайте два публичных репозитория `todo-service` и `shorturl-service` на https://hub.docker.com/. Затем из корня проекта:

```powershell
$hub = Read-Host 'Docker Hub username'
docker login
docker build -t "${hub}/todo-service:latest" todo_app/
docker build -t "${hub}/shorturl-service:latest" shorturl_app/
docker push "${hub}/todo-service:latest"
docker push "${hub}/shorturl-service:latest"
```

Для запуска опубликованных образов на другом хосте (или после удаления локальных контейнеров, занимающих эти порты):

```powershell
docker volume create todo_data
docker volume create shorturl_data
docker run -d --name todo-service -p 8000:80 -v todo_data:/app/data "${hub}/todo-service:latest"
docker run -d --name shorturl-service -p 8001:80 -v shorturl_data:/app/data "${hub}/shorturl-service:latest"
```

Ожидаемые адреса для отчета (замените USERNAME на реальные логины):

- GitHub: https://github.com/USERNAME/my-fastapi-project
- ToDo: https://hub.docker.com/r/USERNAME/todo-service
- Short URL: https://hub.docker.com/r/USERNAME/shorturl-service

## Тестирование

`python -m pytest -q` из корня проекта запускает четыре теста: CRUD, сохранность задач, создание ссылок и редирект, сохранность ссылок. Используются временные SQLite-базы. Тесты не заменяют проверку реальных контейнеров и томов.
