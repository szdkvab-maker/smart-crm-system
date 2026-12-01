"""Reproducible PM summary based on actual owner-scoped Agile records."""

from django.utils import timezone
from agile.models import Project, WorkItem, Sprint


def build_summary(user):
    projects = Project.objects.filter(owner=user)
    items = WorkItem.objects.filter(project__in=projects)
    sprints = Sprint.objects.filter(project__in=projects).order_by("-start_date")[:2]
    current = list(sprints)
    if current:
        items = items.filter(sprint__in=current)
    snapshot = {
        "projects": projects.count(),
        "sprints": [{"id": s.pk, "name": s.name} for s in current],
        "total": items.count(),
        "done": items.filter(status=WorkItem.DONE).count(),
        "doing": items.filter(status=WorkItem.DOING).count(),
        "review": items.filter(status=WorkItem.REVIEW).count(),
        "ready": items.filter(status=WorkItem.READY).count(),
        "backlog": items.filter(status=WorkItem.BACKLOG).count(),
        "blocked_age_7_days": [],
    }
    for item in items.exclude(status=WorkItem.DONE).select_related("project"):
        days = (timezone.now() - item.created_at).days
        if days >= 7:
            snapshot["blocked_age_7_days"].append(
                {"id": item.pk, "title": item.title, "age_days": days}
            )
    report = (
        "Отчёт SmartCRM (данные из собственной базы)\n"
        + "Спринты: "
        + (", ".join(s["name"] for s in snapshot["sprints"]) or "не созданы")
        + "\n"
        + f"Всего задач: {snapshot['total']}; завершено: {snapshot['done']}; в работе: {snapshot['doing']}; на проверке: {snapshot['review']}; готовы к работе: {snapshot['ready']}; бэклог: {snapshot['backlog']}.\n"
        + f"Незавершённых задач старше 7 дней: {len(snapshot['blocked_age_7_days'])}.\n"
        + "Рекомендация (шаблон): проверьте просроченные задачи и WIP-лимиты; решение принимает руководитель.\nПроверка человеком обязательна; это не LLM, а автоматический отчёт."
    )
    return snapshot, report
