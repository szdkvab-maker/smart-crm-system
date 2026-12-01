"""Local, deterministic, offline baseline for Lab 12. Not an LLM."""

import csv
from pathlib import Path

DATASET = Path(__file__).parent / "eval_30.csv"
LABELS = {
    "счёт": "finance",
    "платёж": "finance",
    "оплата": "finance",
    "бюджет": "finance",
    "сумма": "finance",
    "сделка": "sales",
    "клиент": "sales",
    "продажа": "sales",
    "заказ": "sales",
    "лид": "sales",
    "ошибка": "support",
    "не работает": "support",
    "сбой": "support",
    "пароль": "support",
    "вход": "support",
}


def classify(message):
    message = message.casefold()
    for word, category in LABELS.items():
        if word in message:
            return category
    return "other"


def evaluate():
    with DATASET.open(encoding="utf-8", newline="") as f:
        rows = list(csv.DictReader(f))
    results = [dict(r, predicted=classify(r["text"])) for r in rows]
    correct = sum(x["expected"] == x["predicted"] for x in results)
    by_label = {
        name: {
            "total": sum(x["expected"] == name for x in results),
            "correct": sum(
                x["expected"] == name and x["predicted"] == name for x in results
            ),
        }
        for name in ["finance", "sales", "support", "other"]
    }
    return {
        "total": len(results),
        "correct": correct,
        "accuracy": round(correct / len(results) * 100, 1) if results else 0,
        "results": results,
        "by_label": by_label,
    }
