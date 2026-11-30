# SmartCRM — подтверждение email через SMTP

1. После регистрации пользователь создаётся неактивным (`is_active=False`).
2. На его email отправляется шестизначный одноразовый код. Код хранится **только в виде хеша**.
3. На `/verify-email/` он вводит код в течение 10 минут (максимум 5 попыток).
4. После подтверждения пользователь активируется и автоматически попадает в кабинет клиента. Администратор не подтверждает регистрацию.
5. Повторная отправка доступна не чаще 1 раза в 60 секунд.

## Конфигурация

Переменные окружения для локальной разработки или Vercel:

```
DJANGO_SECRET_KEY=<strong-unique-secret>
DJANGO_DEBUG=0
DJANGO_ALLOWED_HOSTS=your-project.vercel.app
DATABASE_URL=postgresql://<user>:<password>@<host>:5432/<db>
EMAIL_HOST=smtp.example.com
EMAIL_PORT=587
EMAIL_USE_TLS=1
EMAIL_USE_SSL=0
EMAIL_HOST_USER=<smtp-username>
EMAIL_HOST_PASSWORD=<smtp-app-password-or-provider-secret>
DEFAULT_FROM_EMAIL=<verified-sender-address>
```

Для Gmail обычно `smtp.gmail.com`, 587, TLS=1 и пароль приложения (не обычный пароль аккаунта), если этот способ поддерживается аккаунтом.
Не присылайте реальные SMTP-пароли в чат и не коммитьте их в репозиторий.

### Важно для Vercel

- Django поддерживается, но SQLite-файл не подходит для постоянного хранения пользователей на Vercel. **До публикации** подключите внешнюю PostgreSQL и выполните `python manage.py migrate` в среде, которая имеет доступ к ней. В этой сборке подключение активируется переменной окружения `DATABASE_URL` (PostgreSQL URL от выбранного провайдера).
- Секреты задавайте в Vercel Project Settings → Environment Variables. Порт 25 не используется.
- На Vercel не запускайте Ollama локально внутри serverless-приложения: для AI нужна отдельная доступная модель/API.
- Чтобы тестировать письма без реальной SMTP-учётной записи, используйте `EMAIL_BACKEND=django.core.mail.backends.console.EmailBackend` только локально: код появится в консоли.

Команды:
```
python manage.py migrate
python manage.py test crm
python manage.py runserver
```
