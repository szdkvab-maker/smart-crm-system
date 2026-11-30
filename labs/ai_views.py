from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import redirect, render
from django.views.decorators.http import require_POST
from django.utils import timezone
from .ai_baseline import evaluate
from .ai_service import (
    customer_insight,
    copilot_reply,
    sales_snapshot,
    ollama_status,
    pm_assistant,
    local_ollama,
    copilot_chat,
)
from .models import AIInteraction, PMReport


@login_required
def workspace(request):
    return render(
        request,
        "labs/ai_workspace.html",
        {
            "title": "AI Workspace",
            "recent": AIInteraction.objects.filter(owner=request.user)[:8],
            "ollama": ollama_status(),
        },
    )


@login_required
def customer(request):
    result = None
    if request.method == "POST":
        text = (request.POST.get("message") or "").strip()[:500]
        if text:
            result = customer_insight(text)
            if (
                request.POST.get("local_ai_consent") == "on"
                and ollama_status()["enabled"]
            ):
                extra = local_ollama(
                    "Ты помощник службы поддержки. Дай краткую безопасную рекомендацию, не обещай действия. Запрос пользователя: "
                    + text
                )
                if extra:
                    result["local_ai_suggestion"] = extra
                    result["engine"] = "Правила + локальная Ollama"
            AIInteraction.objects.create(
                owner=request.user,
                mode="customer",
                input_text=text,
                output_text=result["suggestion"],
                details=result,
            )
        else:
            messages.error(request, "Введите текст обращения.")
    return render(
        request,
        "labs/ai_customer.html",
        {
            "title": "AI Customer Intelligence",
            "result": result,
            "assessment": evaluate(),
            "recent": AIInteraction.objects.filter(owner=request.user, mode="customer")[
                :12
            ],
        },
    )


@login_required
def sales(request):
    return render(
        request,
        "labs/ai_sales.html",
        {"title": "AI Sales Analyst", "sales": sales_snapshot(request.user)},
    )


@login_required
def copilot(request):
    reply = None
    if request.method == "POST":
        question = (request.POST.get("question") or "").strip()[:1200]
        if question:
            history = list(
                AIInteraction.objects.filter(
                    owner=request.user, mode="copilot"
                ).order_by("-created_at")[:3]
            )
            reply, engine = copilot_chat(
                request.user,
                question,
                reversed(history),
                mode=request.POST.get("mode", "auto"),
            )
            AIInteraction.objects.create(
                owner=request.user,
                mode="copilot",
                input_text=question,
                output_text=reply,
                engine=engine,
            )
        else:
            messages.error(request, "Введите вопрос.")
    return render(
        request,
        "labs/ai_copilot.html",
        {
            "title": "AI Copilot",
            "reply": reply,
            "recent": AIInteraction.objects.filter(owner=request.user, mode="copilot")[
                :20
            ],
            "ollama": ollama_status(),
        },
    )


@login_required
@require_POST
def pm_generate_ai(request):
    snapshot, report, engine = pm_assistant(request.user)
    PMReport.objects.create(
        owner=request.user,
        sprint_ids=",".join(str(s["id"]) for s in snapshot["sprints"]),
        snapshot=snapshot,
        report=report,
    )
    AIInteraction.objects.create(
        owner=request.user,
        mode="pm",
        output_text=report,
        engine=engine,
        details={"sprint_ids": [s["id"] for s in snapshot["sprints"]]},
    )
    messages.success(request, "Отчёт сохранён. Проверьте его по данным Agile.")
    return redirect("lab13_pm")


@login_required
@require_POST
def delete_ai_history(request):
    AIInteraction.objects.filter(owner=request.user).delete()
    messages.success(request, "Ваша история AI-обращений очищена.")
    return redirect("ai_workspace")
