# NetLine — КП №3: тестування ПЗ
Продовження КП №2 від 04.12.2026 (Python, FastAPI, SQLite, HTML/CSS, Fetch). Потрібен Python 3.10+. Код сайту та схема БД збережені; у app.py виправлено BUG-01 (надмірний ID викликав 500).

## Windows / PowerShell (у папці KP3)
```powershell
py -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements-test.txt
.venv\Scripts\python.exe -m pytest
.venv\Scripts\python.exe start.py
```
## Linux / Codespaces (у папці KP3)
```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements-test.txt
python -m pytest
python start.py
```
Відкрити http://127.0.0.1:8000/; у Codespaces вкладка Ports → 8000 → Open in Browser (Private). Для Swagger — /docs. Зупинка Ctrl+C. Тести не потребують запущеного сервера. Запуск лише unit: `python -m pytest tests/test_unit.py`; лише API: `python -m pytest tests/test_api.py`. Після тестів `coverage_html/index.html` містить звіт покриття. Фікстура створює окрему SQLite БД для кожного API-тесту. Звичайна `netline.db` не змінюється.

## Демонстрація
Каталог, деталі тарифу, реєстрація, вхід, профіль та вихід. Для CRUD через Swagger: POST /api/login з локальним тестовим admin@netline.example / DemoAdmin123; скопіювати access_token у Authorize, без префікса Bearer. Створити категорію, прочитати, змінити, видалити. Не використовувати реальні паролі та публічний порт. Стандартний Swagger завантажує ресурси з CDN. Унікальна тестова пошта потрібна при повторній реєстрації.

## Результати та документація
- 13 unit + 13 API (26 виконань Pytest), 26 Passed; statement coverage app.py 94%, db.py 97%, разом 95%. Журнал `docs/kp3/evidence/pytest.txt`, зображення фактичного виводу `pytest_output.png`.
- `docs/kp3/test_plan.md`, `manual_cases.md`, `bug_report.md`, `defense.md` — тест-план, ручні кейси, дефект, підготовка до захисту.
- HTTP-перевірки `http_observations.json`; браузерні сценарії TC-01–07 заблоковано політикою середовища, їх потрібно виконати вручну на ПК. TC-08 підтверджено HTTP-клієнтом, повторіть у Swagger. Не плутати перевірку API з ручною перевіркою UI.
- Jira: https://netine.atlassian.net/jira/software/projects/KAN/boards/2. Реальні Git-коміти, посилання репозиторію і картку BUG-01 внесіть у спільний проєкт; у цьому комплекті Jira не змінювалась.
- Попередні матеріали КП2 у docs/ поза kp3/ є історичними, а не новими доказами КП3.
