# Uptime Monitor

Учебный проект для мониторинга доступности сайтов и API. В первой версии доступен маршрут `GET /health` для проверки запуска API.

## Запуск в Windows PowerShell

В корне проекта создайте виртуальное окружение и установите зависимости:

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -e ".[test]"
.\.venv\Scripts\python.exe -m uvicorn app.main:app --reload
```

Откройте http://127.0.0.1:8000/docs для просмотра API. Запрос к http://127.0.0.1:8000/health возвращает `{"status":"ok"}`. Для остановки нажмите Ctrl+C.

## Проверка

```powershell
.\.venv\Scripts\python.exe -m pytest
```
