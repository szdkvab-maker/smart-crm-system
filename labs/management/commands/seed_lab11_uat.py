from django.core.management.base import BaseCommand, CommandError
from django.contrib.auth import get_user_model
from labs.models import UATCase

SAMPLES = [
    (
        "Создание клиента",
        "Войти → Клиенты → Добавить → Сохранить",
        "Клиент отображается в списке",
    ),
    (
        "Редактирование клиента",
        "Открыть клиента → изменить телефон → сохранить",
        "Новый телефон сохранён",
    ),
    (
        "Создание сделки",
        "Создать сделку и выбрать клиента",
        "Сделка отображается с верным клиентом",
    ),
    (
        "Изменение стадии сделки",
        "Открыть сделку → сменить статус",
        "Новый статус сохранён",
    ),
    ("Создание задачи", "Создать задачу с ответственным", "Задача видна в списке"),
    (
        "Авторизация",
        "Войти с верным логином и паролем",
        "Открывается личное рабочее пространство",
    ),
    (
        "Защита маршрутов",
        "Выйти → открыть защищённую страницу",
        "Переход на вход, данные недоступны",
    ),
    (
        "Agile WIP-лимит",
        "Создать спринт и занять все слоты Doing",
        "Перевод сверх WIP запрещён",
    ),
]


class Command(BaseCommand):
    help = "Создаёт 8 шаблонных UAT-кейсов, не помечая их пройденными"

    def add_arguments(self, parser):
        parser.add_argument("--username", required=True)

    def handle(self, *args, **opts):
        try:
            user = get_user_model().objects.get(username=opts["username"])
        except get_user_model().DoesNotExist:
            raise CommandError("Пользователь не найден")
        for title, steps, expected in SAMPLES:
            UATCase.objects.get_or_create(
                owner=user, title=title, defaults={"steps": steps, "expected": expected}
            )
        self.stdout.write(
            self.style.SUCCESS("8 UAT-сценариев готовы; результаты пока не заполнены")
        )
