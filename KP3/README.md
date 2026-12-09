# NetLine — КП №3

Тестування сайту інтернет-провайдера.

## Запуск у GitHub Codespaces

1. У репозиторії натиснути Code → Codespaces → відкрити або створити Codespace.
2. Відкрити термінал та виконати команди:

```bash
cd /workspaces/NetLine/KP3
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements-test.txt
python start.py
```

3. У вкладці Ports відкрити порт 8000 (Open in Browser). Залишити порт Private.
4. Для Swagger додати `/docs` до адреси сайту.

Зупинка сервера — Ctrl+C.

## Тести

В іншому терміналі:

```bash
cd /workspaces/NetLine/KP3
source .venv/bin/activate
python -m pytest
```

Попередній запуск: 26 тестів пройдено (13 unit і 13 API), покриття серверного коду — 95%. Тести використовують окрему БД.

## Документація

- [Тест-план](docs/kp3/test_plan.md)
- [Ручні тести](docs/kp3/manual_cases.md)
- [Баг-репорт](docs/kp3/bug_report.md)
- [Postman](docs/Postman_інструкція.md)
- [Jira](https://netine.atlassian.net/jira/software/projects/KAN/boards/2)
