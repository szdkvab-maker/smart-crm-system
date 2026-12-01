from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST
from .models import UATCase, Incident, PMReport
from .forms import UATForm, IncidentForm, ReportReviewForm
from .ai_baseline import classify, evaluate
from .pm import build_summary


@login_required
def qa(request):
    return render(
        request,
        "labs/qa.html",
        {
            "title": "Качество · ЛЗ 11",
            "cases": UATCase.objects.filter(owner=request.user).order_by("pk"),
            "incidents": Incident.objects.filter(owner=request.user).order_by(
                "-occurred_at"
            ),
        },
    )


@login_required
def case_edit(request, pk=None):
    case = get_object_or_404(UATCase, pk=pk, owner=request.user) if pk else None
    form = UATForm(request.POST or None, instance=case)
    if request.method == "POST" and form.is_valid():
        obj = form.save(commit=False)
        obj.owner = request.user
        if obj.status != "planned":
            obj.tested_at = timezone.now()
        obj.save()
        messages.success(request, "UAT-сценарий сохранён")
        return redirect("lab11_qa")
    return render(
        request,
        "labs/form.html",
        {"title": "UAT-сценарий", "form": form, "back": "lab11_qa"},
    )


@login_required
def incident_edit(request, pk=None):
    incident = get_object_or_404(Incident, pk=pk, owner=request.user) if pk else None
    form = IncidentForm(request.POST or None, instance=incident)
    if request.method == "POST" and form.is_valid():
        obj = form.save(commit=False)
        obj.owner = request.user
        obj.save()
        messages.success(request, "Инцидент сохранён")
        return redirect("lab11_qa")
    return render(
        request,
        "labs/form.html",
        {"title": "Postmortem инцидента", "form": form, "back": "lab11_qa"},
    )


@login_required
def ai(request):
    assessment = evaluate()
    user_text = (
        (request.POST.get("message") or "")[:500] if request.method == "POST" else ""
    )
    return render(
        request,
        "labs/ai.html",
        {
            "title": "AI / Evals · ЛЗ 12",
            "assessment": assessment,
            "user_text": user_text,
            "predicted": classify(user_text) if user_text else None,
        },
    )


@login_required
def pm(request):
    reports = PMReport.objects.filter(owner=request.user).order_by("-created_at")[:12]
    snapshot, preview = build_summary(request.user)
    return render(
        request,
        "labs/pm.html",
        {
            "title": "PM-ассистент · ЛЗ 13",
            "reports": reports,
            "snapshot": snapshot,
            "preview": preview,
        },
    )


@login_required
@require_POST
def pm_generate(request):
    snapshot, report = build_summary(request.user)
    PMReport.objects.create(
        owner=request.user,
        sprint_ids=",".join(str(s["id"]) for s in snapshot["sprints"]),
        snapshot=snapshot,
        report=report,
    )
    messages.success(
        request, "Снимок данных и отчёт сохранены. Проверьте факты вручную."
    )
    return redirect("lab13_pm")


@login_required
def pm_review(request, pk):
    report = get_object_or_404(PMReport, pk=pk, owner=request.user)
    form = ReportReviewForm(request.POST or None, instance=report)
    if request.method == "POST" and form.is_valid():
        form.save()
        return redirect("lab13_pm")
    return render(
        request,
        "labs/form.html",
        {"title": "Проверка PM-отчёта", "form": form, "back": "lab13_pm"},
    )
