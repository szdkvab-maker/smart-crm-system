import re
from decimal import Decimal, localcontext


def package_key(value):
    text = value.strip().casefold()
    match = re.fullmatch(r"(\d+(?:[.,]\d+)?)\s*(л|литр(?:а|ов)?|l|мл|миллилитр(?:а|ов)?|ml|кг|килограмм(?:а|ов)?|kg|г|грамм(?:а|ов)?|g)\.?", text)
    if not match:
        return text
    number, unit = match.groups()
    large = unit in ("л", "l", "кг", "kg") or unit.startswith(("литр", "килограмм"))
    volume = unit.startswith(("л", "мл", "миллилитр")) or unit in ("l", "ml")
    with localcontext() as ctx:
        ctx.prec = len(number) + 4
        amount = Decimal(number.replace(",", ".")) * (1000 if large else 1)
        return format(amount.normalize(), "f") + (" мл" if volume else " г")
