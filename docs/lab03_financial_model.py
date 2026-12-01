"""Учебная модель пилота SmartCRM на 36 месяцев."""
from math import ceil

MONTHS = 36
DEVELOPMENT = 250_000
TRAINING = 35_000
INFRASTRUCTURE_PER_MONTH = 4_000
SUPPORT_PER_MONTH = 15_000
REQUESTS_PER_MONTH = 60
MINUTES_SAVED = 20
HOURLY_COST = 2_000


def evaluate(cost_factor, benefit_factor):
    initial = (DEVELOPMENT + TRAINING) * cost_factor
    operating = (INFRASTRUCTURE_PER_MONTH + SUPPORT_PER_MONTH) * cost_factor
    benefit = REQUESTS_PER_MONTH * MINUTES_SAVED / 60 * HOURLY_COST * benefit_factor
    tco = initial + MONTHS * operating
    savings = MONTHS * benefit
    roi = (savings - tco) / tco
    monthly_net = benefit - operating
    payback = ceil(initial / monthly_net) if monthly_net > 0 else None
    return tco, savings, roi, payback


if __name__ == "__main__":
    for label, cost, benefit in [
        ("Базовый", 1, 1),
        ("Расходы +30%", 1.3, 1),
        ("Эффект 50%", 1, 0.5),
        ("Оба отклонения", 1.3, 0.5),
    ]:
        tco, savings, roi, payback = evaluate(cost, benefit)
        print(f"{label}: TCO {tco:,.0f} KZT, выгода {savings:,.0f} KZT, "
              f"ROI {roi:.1%}, окупаемость (месяцы): {payback or 'нет'}")
