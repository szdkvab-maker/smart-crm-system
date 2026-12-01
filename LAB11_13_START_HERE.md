# SmartCRM — ЛЗ 11–13, обновление без смены дизайна

## Начать (Windows PowerShell в папке проекта)

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe manage.py migrate
.\.venv\Scripts\python.exe manage.py check
.\.venv\Scripts\python.exe manage.py test
.\.venv\Scripts\python.exe manage.py runserver
```

Если `.venv` уже настроено, повторно создавать окружение не требуется. Открыть `/labs/quality/`, `/labs/ai/`, `/labs/pm/` после входа.

## Лаб 11
Создать 8 пустых шаблонов UAT (не отмечаются как выполненные):

```powershell
.\.venv\Scripts\python.exe manage.py seed_lab11_uat --username Gala
```

Замените `Gala` вашим именем входа Django. Протестируйте сценарии вручную и отметьте статусы в интерфейсе. Запишите реальный инцидент или отдельно обозначенный учебный кейс, затем протокол postmortem с тремя действиями. План и runbook: `docs/LAB11_TEST_PLAN.md`, `docs/LAB11_RUNBOOK.md`.

## Лаб 12
`/labs/ai/` — классификатор обращений без внешнего API, 30 проверяемых записей. **Это локальный baseline, не LLM**. Для полной лабораторной нужно отдельно измерить настоящую AI-модель, рассчитать цены по актуальным тарифам и сравнить результаты. См. `docs/LAB12_AI_PLAN.md`.

## Лаб 13
`/labs/pm/` — создание проверяемого PM-отчёта из собственных Agile-данных. Отметьте качество, ошибки и время проверки. **Нейросеть/расписание не подключены**; требования и план дополнения изложены в `docs/LAB13_PM_ASSISTANT.md`.

## GitHub
Копировать проект в клонированный репозиторий, не переносить `.venv`, `db.sqlite3`, `.env` и секреты. Затем проверить `git diff`, `python manage.py test` и публиковать через git push. Workflow расширен проверкой `labs`.

### Дополнительно: LLM (лабораторная 12)
Если установлен Ollama: `ollama pull qwen2.5:3b`, затем `python -m labs.evaluate_ollama --model qwen2.5:3b`. Результат `lab12_ollama_results.json` содержит реальные ответы и accuracy. Наличие файла в ZIP **не означает, что этот тест проведён**.
