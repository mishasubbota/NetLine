"""Локальний запуск КП №3. Лише навчальний режим."""
import os
import uvicorn

if __name__ == '__main__':
    # Відомий тестовий пароль тільки для локальної демонстрації; не для продакшену.
    os.environ.setdefault('NETLINE_ADMIN_PASSWORD','DemoAdmin123')
    uvicorn.run('app:app',host='127.0.0.1',port=8000)
