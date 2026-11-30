from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.contrib.auth import get_user_model
from django.core.exceptions import PermissionDenied
from django.db import transaction
from django.db.models import Q
from pathlib import PurePosixPath
from django.utils.http import content_disposition_header
from django.http import Http404, HttpResponse
from .models import TaskMaterial
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST
from .forms import CompanyForm, DealForm, TaskProposalForm, ChangeRequestForm, MemberAddForm, ProjectManagerForm
from .models import Company, CompanyMember, SharedDeal, SharedProject, TaskProposal, ChangeRequest, DealHistory
from .permissions import can_represent, can_view_deal, deal_side


def _deals_for_user(user):
    companies = Company.objects.filter(Q(owner=user) | Q(members__user=user, members__is_active=True, members__role=CompanyMember.Role.MANAGER)).values_list("pk", flat=True)
    return SharedDeal.objects.filter(Q(side_a_user=user) | Q(side_b_user=user) | Q(side_a_company_id__in=companies) | Q(side_b_company_id__in=companies)).distinct()


def visible_deals(user):
    managed = SharedDeal.objects.filter(supplyneed__buyer__portal_profile__client__owner=user)
    return (_deals_for_user(user) | managed.distinct()).distinct()


def assigned_tasks(user):
    return _material_tasks(user).filter(assignee=user, status__in=["approved", "in_progress", "done"]).order_by("-pk")


def _get_deal(user, pk):
    deal = get_object_or_404(SharedDeal.objects.select_related("side_a_user", "side_b_user", "side_a_company", "side_b_company"), pk=pk)
    if not can_view_deal(user, deal):
        raise Http404
    return deal


@login_required
def home(request):
    return render(request, "collaboration/home.html", {"title": "Совместная работа", "companies": Company.objects.filter(Q(owner=request.user) | Q(members__user=request.user, members__is_active=True)).distinct(), "tasks": _material_tasks(request.user), "my_tasks": assigned_tasks(request.user), "deals": visible_deals(request.user)})


@login_required
def create_company(request):
    form = CompanyForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        company = form.save(commit=False)
        company.owner = request.user
        company.is_verified = False
        company.save()
        messages.success(request, "Компания создана. До проверки она обозначена как неподтверждённая.")
        return redirect("collab_home")
    return render(request, "collaboration/form.html", {"form": form, "title": "Новая компания"})


@login_required
def create_deal(request):
    form = DealForm(request.POST or None, actor=request.user)
    if request.method == "POST" and form.is_valid():
        deal = form.save(commit=False)
        deal.created_by = request.user
        deal.full_clean()
        if not can_represent(request.user, person=deal.side_a_user, company=deal.side_a_company):
            raise PermissionDenied("Нельзя создавать сделки от имени чужой стороны")
        if deal.side_a_company and deal.side_b_company and deal.side_a_company_id == deal.side_b_company_id:
            raise PermissionDenied
        deal.a_approved = True
        deal.b_approved = False
        deal.save()
        DealHistory.objects.create(deal=deal, actor=request.user, event="created", details="Создано предложение; ожидается согласие второй стороны")
        return redirect("collab_deal", pk=deal.pk)
    return render(request, "collaboration/form.html", {"form": form, "title": "Предложение о сделке", "help_text": "Сторона А — вы или ваша компания; сторона Б — приглашённый партнёр. Для каждой стороны заполните только одно поле: пользователь или компания."})


@login_required
def detail(request, pk):
    deal = get_object_or_404(visible_deals(request.user), pk=pk)
    return render(request, "collaboration/deal.html", {"title": deal.title, "deal": deal, "side": deal_side(request.user, deal), "can_approve": bool(deal_side(request.user, deal, approval=True)), "can_see": True, "changes": deal.change_requests.select_related("author").order_by("-created_at"), "project": SharedProject.objects.filter(deal=deal).first(), "history": deal.history.all()[:30]})


@login_required
@require_POST
@transaction.atomic
def approve_deal(request, pk):
    deal = get_object_or_404(SharedDeal.objects.select_for_update().select_related("side_a_user", "side_b_user", "side_a_company", "side_b_company"), pk=pk)
    side = deal_side(request.user, deal, approval=True)
    if not side:
        raise Http404
    if deal.status != SharedDeal.Status.PROPOSED:
        return redirect("collab_deal", pk=pk)
    setattr(deal, f"{side}_approved", True)
    if deal.a_approved and deal.b_approved:
        deal.status = SharedDeal.Status.ACTIVE
    deal.save(update_fields=[f"{side}_approved", "status"])
    DealHistory.objects.create(deal=deal, actor=request.user, event="deal_approval", details=f"Одобрено стороной {side.upper()}")
    return redirect("collab_deal", pk=pk)


@login_required
def propose_change(request, pk):
    deal = _get_deal(request.user, pk)
    if deal.status != SharedDeal.Status.ACTIVE or not deal_side(request.user, deal):
        raise PermissionDenied
    form = ChangeRequestForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        change = form.save(commit=False)
        change.deal = deal
        change.author = request.user
        if change.proposed_amount is None and change.proposed_deadline is None:
            form.add_error(None, "Укажите новую сумму или дату.")
        else:
            change.save()
            DealHistory.objects.create(deal=deal, actor=request.user, event="change_requested", details=change.explanation)
            return redirect("collab_deal", pk=pk)
    return render(request, "collaboration/form.html", {"form": form, "title": "Предложить изменение условий"})


@login_required
@require_POST
@transaction.atomic
def approve_change(request, pk, reject=False):
    change = get_object_or_404(ChangeRequest.objects.select_for_update(), pk=pk)
    deal = SharedDeal.objects.select_for_update().get(pk=change.deal_id)
    side = deal_side(request.user, deal, approval=True)
    if not side or change.status != ChangeRequest.Status.PENDING:
        raise Http404
    if reject:
        change.status = ChangeRequest.Status.REJECTED
        change.resolved_at = timezone.now()
        change.save(update_fields=["status", "resolved_at"])
        DealHistory.objects.create(deal=deal, actor=request.user, event="change_rejected",
                                   details=f"Сторона {side.upper()} отклонила изменение №{change.pk}")
        return redirect("collab_deal", pk=deal.pk)
    setattr(change, f"{side}_approved", True)
    if change.a_approved and change.b_approved:
        if change.proposed_amount is not None:
            deal.amount = change.proposed_amount
        if change.proposed_deadline is not None:
            deal.deadline = change.proposed_deadline
        deal.version += 1
        deal.save(update_fields=["amount", "deadline", "version"])
        change.status = ChangeRequest.Status.APPROVED
        change.resolved_at = timezone.now()
    change.save()
    DealHistory.objects.create(deal=deal, actor=request.user, event="change_approval", details=f"Сторона {side.upper()}, запрос {change.pk}; статус {change.status}; версия {deal.version}")
    return redirect("collab_deal", pk=deal.pk)


@login_required
def create_project(request, pk):
    deal = _get_deal(request.user, pk)
    if deal.status != SharedDeal.Status.ACTIVE or not deal_side(request.user, deal, approval=True):
        raise PermissionDenied
    if SharedProject.objects.filter(deal=deal).exists():
        return redirect("collab_deal", pk=pk)
    if request.method == "POST":
        # A project is optional. PM initially becomes the authorized creator.
        SharedProject.objects.create(deal=deal, manager=request.user)
        DealHistory.objects.create(deal=deal, actor=request.user, event="project_created")
        return redirect("collab_deal", pk=pk)
    return render(request, "collaboration/confirm.html", {"title": "Создать проект", "description": "Проект необязателен. На первом этапе создатель станет ответственным PM; владелец позже сможет назначить другого."})


@login_required
def propose_task(request, pk):
    project = get_object_or_404(SharedProject.objects.select_related("deal__side_a_user", "deal__side_b_user", "deal__side_a_company", "deal__side_b_company"), pk=pk)
    if not can_view_deal(request.user, project.deal):
        raise Http404
    form = TaskProposalForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        task = form.save(commit=False)
        task.project = project
        task.author = request.user
        task.save()
        return redirect("collab_deal", pk=project.deal_id)
    return render(request, "collaboration/form.html", {"form": form, "title": "Запрос на задачу"})


@login_required
@require_POST
@transaction.atomic
def review_task(request, pk, verdict):
    task = get_object_or_404(TaskProposal.objects.select_for_update().select_related("project", "project__deal"), pk=pk)
    if request.user.pk not in (task.project.manager_id, task.project.deputy_id):
        raise Http404
    legacy = task.status == TaskProposal.Status.APPROVED and task.assignee_id is None and verdict == "approve"
    if task.status != TaskProposal.Status.PENDING and not legacy:
        return redirect("collab_deal", pk=task.project.deal_id)
    if verdict not in ("approve", "reject"):
        raise Http404
    task.status = TaskProposal.Status.APPROVED if verdict == "approve" else TaskProposal.Status.REJECTED
    if verdict == "approve":
        candidates = _assignees(task.project)
        selected = candidates.filter(username=request.POST.get("assignee", "")).first()
        if selected is None:
            messages.error(request, "Выберите действующего участника проекта.")
            return redirect("collab_materials", pk=pk)
        task.assignee = selected
    if not legacy:
        task.reviewed_by = request.user
    task.save(update_fields=["status", "reviewed_by", "assignee"])
    return redirect("collab_deal", pk=task.project.deal_id)


@login_required
def add_member(request, pk):
    company = get_object_or_404(Company, pk=pk, owner=request.user)
    form = MemberAddForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        user = get_user_model().objects.filter(username=form.cleaned_data["username"], is_active=True).first()
        if user is None or user.pk == company.owner_id:
            form.add_error("username", "Пользователь не найден, неактивен или уже является владельцем.")
        else:
            member, created = CompanyMember.objects.update_or_create(company=company, user=user, defaults={
                "role": form.cleaned_data["role"],
                "can_approve_changes": bool(form.cleaned_data["can_approve_changes"] and form.cleaned_data["role"] == CompanyMember.Role.MANAGER),
                "is_active": True,
            })
            messages.success(request, "Участник добавлен. В этой версии добавление доступно только владельцу компании.")
            return redirect("collab_home")
    return render(request, "collaboration/form.html", {"form": form, "title": f"Сотрудник · {company.name}", "help_text": "Добавляйте только сотрудников, которые согласились вступить в компанию. Система приглашений по email появится в следующем этапе."})


@login_required
def assign_manager(request, pk):
    project = get_object_or_404(SharedProject.objects.select_related("deal__side_a_company", "deal__side_b_company"), pk=pk)
    deal = project.deal
    owner_companies = [c for c in (deal.side_a_company, deal.side_b_company) if c and c.owner_id == request.user.pk]
    if not owner_companies:
        raise Http404
    form = ProjectManagerForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        names = [form.cleaned_data["manager_username"], form.cleaned_data["deputy_username"]]
        resolved = []
        for name in names:
            if not name:
                resolved.append(None)
                continue
            user = get_user_model().objects.filter(username=name, is_active=True).first()
            if not user or not any(
                c.owner_id == user.pk or CompanyMember.objects.filter(company=c, user=user, is_active=True, role=CompanyMember.Role.MANAGER).exists()
                for c in owner_companies
            ):
                form.add_error(None, "Менеджер и заместитель должны быть владельцем или активным PM вашей компании.")
                break
            resolved.append(user)
        else:
            project.manager, project.deputy = resolved
            project.save(update_fields=["manager", "deputy"])
            DealHistory.objects.create(deal=deal, actor=request.user, event="pm_assigned", details=f"PM: {project.manager.username}; заместитель: {project.deputy.username if project.deputy else '-'}")
            return redirect("collab_deal", pk=deal.pk)
    return render(request, "collaboration/form.html", {"form": form, "title": "Назначить PM и заместителя"})


def _assignees(project):
    deal = project.deal
    company_ids = [deal.side_a_company_id, deal.side_b_company_id]
    members = CompanyMember.objects.filter(company_id__in=company_ids, is_active=True).values("user_id")
    owners = Company.objects.filter(pk__in=company_ids).values("owner_id")
    return get_user_model().objects.filter(
        Q(pk__in=members) | Q(pk__in=owners) |
        Q(pk__in=[deal.side_a_user_id, deal.side_b_user_id, project.manager_id, project.deputy_id]),
        is_active=True,
    ).order_by("username")


@login_required
@require_POST
def advance_task(request, pk, action):
    steps = {"start": ("approved", "in_progress"), "finish": ("in_progress", "done")}
    if action not in steps:
        raise Http404
    task = get_object_or_404(_material_tasks(request.user), pk=pk, assignee=request.user)
    before, after = steps[action]
    TaskProposal.objects.filter(pk=task.pk, assignee=request.user, status=before).update(status=after)
    return redirect("collab_materials", pk=pk)


def _material_tasks(user):
    companies = CompanyMember.objects.filter(user=user, is_active=True).values("company_id")
    return TaskProposal.objects.filter(
        Q(project__deal__in=_deals_for_user(user))
        | Q(project__deal__side_a_company__in=companies)
        | Q(project__deal__side_b_company__in=companies)
        | Q(project__manager=user) | Q(project__deputy=user)
    )


@login_required
def task_materials(request, pk):
    task = get_object_or_404(_material_tasks(request.user), pk=pk)
    if request.method == "POST":
        files = request.FILES.getlist("files") + request.FILES.getlist("folder")
        names = request.POST.getlist("relative_name") or [file.name for file in files]
        if not files or len(files) > 50 or sum(file.size for file in files) > 20 * 1024 * 1024:
            messages.error(request, "Выберите до 50 файлов общим размером до 20 МБ.")
        elif len(names) != len(files) or any(
            len(name) > 500 or not name or PurePosixPath(name).name != file.name
            or name.startswith("/") or ".." in name.split("/") or chr(92) in name
            or any(ord(char) < 32 for char in name)
            for name, file in zip(names, files)
        ):
            messages.error(request, "Проверьте имена файлов и папок.")
        else:
            with transaction.atomic():
                for name, file in zip(names, files):
                    TaskMaterial.objects.create(task=task, author=request.user, name=name, content=file.read())
            messages.success(request, "Материалы добавлены.")
        return redirect("collab_materials", pk=pk)
    materials = task.materials.select_related("author").defer("content").order_by("name", "pk")
    return render(request, "collaboration/materials.html", {"task": task, "materials": materials,
        "assignees": _assignees(task.project) if request.user.pk in (task.project.manager_id, task.project.deputy_id) else ()})


@login_required
def download_material(request, pk):
    material = get_object_or_404(TaskMaterial, pk=pk, task__in=_material_tasks(request.user))
    response = HttpResponse(bytes(material.content), content_type="application/octet-stream")
    response["Content-Disposition"] = content_disposition_header(True, PurePosixPath(material.name).name)
    response["Cache-Control"] = "private, no-store"
    return response
