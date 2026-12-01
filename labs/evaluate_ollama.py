"""Optional local LLM evaluation: python -m labs.evaluate_ollama --model qwen2.5:3b.
Requires locally running Ollama; never sends requests to a remote service.
"""

import argparse
import json
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from .ai_baseline import DATASET
import csv

ALLOWED = {"finance", "sales", "support", "other"}


def run(model, url):
    with DATASET.open(encoding="utf-8", newline="") as f:
        rows = list(csv.DictReader(f))
    results = []
    for row in rows:
        prompt = (
            "Отнеси учебный запрос к ровно одной категории: finance, sales, support, other. "
            "Ответ: только название категории. Запрос: " + row["text"]
        )
        data = json.dumps(
            {
                "model": model,
                "prompt": prompt,
                "stream": False,
                "options": {"temperature": 0},
            }
        ).encode("utf-8")
        req = urllib.request.Request(
            url + "/api/generate",
            data=data,
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with urllib.request.urlopen(req, timeout=120) as response:
            pred = json.load(response)["response"].strip().lower()
        pred = pred if pred in ALLOWED else "invalid"
        results.append(
            {
                "text": row["text"],
                "expected": row["expected"],
                "predicted": pred,
                "correct": pred == row["expected"],
            }
        )
    summary = {
        "model": model,
        "created_at": datetime.now(timezone.utc).isoformat(),
        "count": len(rows),
        "accuracy_percent": round(
            100 * sum(r["correct"] for r in results) / len(results), 2
        ),
        "examples": results,
    }
    output = Path("lab12_ollama_results.json")
    output.write_text(
        json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    print("Accuracy:", summary["accuracy_percent"], "%, results:", output)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--model", default="qwen2.5:3b")
    parser.add_argument(
        "--url",
        default="http://127.0.0.1:11434",
        help="Only use your own local Ollama endpoint",
    )
    args = parser.parse_args()
    if args.url.rstrip("/") != "http://127.0.0.1:11434":
        parser.error("This script accepts only the local Ollama server")
    run(args.model, args.url.rstrip("/"))
