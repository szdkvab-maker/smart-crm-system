from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models
from django.db.models import Q


class Company(models.Model):
    name = models.CharField(max_length=180)
    owner = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="owned_workspaces")
    identifier = models.CharField(max_length=24, blank=True, help_text="БИН или иной идентификатор")
    is_verified = models.BooleanField(default=False, help_text="Проверка компании НЕ равна проверке email")
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.name


class CompanyMember(models.Model):
    class Role(models.TextChoices):
        MANAGER = "manager", "Проект-менеджер"
        EMPLOYEE = "employee", "Сотрудник"
    company = models.ForeignKey(Company, on_delete=models.CASCADE, related_name="members")
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="company_memberships")
    role = models.CharField(max_length=12, choices=Role.choices, default=Role.EMPLOYEE)
    can_approve_changes = models.BooleanField(default=False)
    is_active = models.BooleanField(default=True)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["company", "user"], name="unique_company_member")]

    def __str__(self):
        return f"{self.user} · {self.company}"


class SharedDeal(models.Model):
    class Status(models.TextChoices):
        PROPOSED = "proposed", "Предложена"
        ACTIVE = "active", "Согласована"
        CLOSED = "closed", "Закрыта"
    title = models.CharField(max_length=180)
    description = models.TextField(blank=True)
    amount = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    deadline = models.DateField(null=True, blank=True)
    # Each side is exactly one user OR one company.
    side_a_user = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.PROTECT, related_name="shared_deals_as_a")
    side_a_company = models.ForeignKey(Company, null=True, blank=True, on_delete=models.PROTECT, related_name="shared_deals_as_a")
    side_b_user = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.PROTECT, related_name="shared_deals_as_b")
    side_b_company = models.ForeignKey(Company, null=True, blank=True, on_delete=models.PROTECT, related_name="shared_deals_as_b")
    a_approved = models.BooleanField(default=False)
    b_approved = models.BooleanField(default=False)
    status = models.CharField(max_length=12, choices=Status.choices, default=Status.PROPOSED)
    version = models.PositiveIntegerField(default=1)
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="shared_deals_created")
    created_at = models.DateTimeField(auto_now_add=True)

    def clean(self):
        for side in ("a", "b"):
            if bool(getattr(self, f"side_{side}_user_id")) == bool(getattr(self, f"side_{side}_company_id")):
                raise ValidationError("Каждая сторона должна быть человеком ИЛИ компанией.")
        if self.side_a_user_id and self.side_a_user_id == self.side_b_user_id:
            raise ValidationError("Нельзя создать сделку с самим собой.")
        if self.side_a_company_id and self.side_a_company_id == self.side_b_company_id:
            raise ValidationError("Нужны две разные стороны.")

    def __str__(self):
        return self.title


class SharedProject(models.Model):
    deal = models.OneToOneField(SharedDeal, on_delete=models.CASCADE, related_name="project")
    manager = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="managed_shared_projects")
    deputy = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name="deputy_shared_projects")
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Проект: {self.deal.title}"


class TaskProposal(models.Model):
    class Status(models.TextChoices):
        PENDING = "pending", "На рассмотрении"
        APPROVED = "approved", "Принята"
        IN_PROGRESS = "in_progress", "В работе"
        DONE = "done", "Выполнена"
        REJECTED = "rejected", "Отклонена"
    project = models.ForeignKey(SharedProject, on_delete=models.CASCADE, related_name="task_proposals")
    author = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="collab_task_requests")
    title = models.CharField(max_length=180)
    description = models.TextField(blank=True)
    status = models.CharField(max_length=12, choices=Status.choices, default=Status.PENDING)
    assignee = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name="assigned_collab_tasks")
    reviewed_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name="reviewed_collab_tasks")
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.title


class ChangeRequest(models.Model):
    class Status(models.TextChoices):
        PENDING = "pending", "На согласовании"
        APPROVED = "approved", "Утверждено"
        REJECTED = "rejected", "Отклонено"
    deal = models.ForeignKey(SharedDeal, on_delete=models.CASCADE, related_name="change_requests")
    author = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="authored_deal_changes")
    explanation = models.TextField()
    proposed_amount = models.DecimalField(max_digits=12, decimal_places=2, null=True, blank=True)
    proposed_deadline = models.DateField(null=True, blank=True)
    a_approved = models.BooleanField(default=False)
    b_approved = models.BooleanField(default=False)
    status = models.CharField(max_length=12, choices=Status.choices, default=Status.PENDING)
    created_at = models.DateTimeField(auto_now_add=True)
    resolved_at = models.DateTimeField(null=True, blank=True)

    def __str__(self):
        return f"Изменение к {self.deal.title}"


class DealHistory(models.Model):
    deal = models.ForeignKey(SharedDeal, on_delete=models.CASCADE, related_name="history")
    actor = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, on_delete=models.SET_NULL)
    event = models.CharField(max_length=80)
    details = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]


class TaskMaterial(models.Model):
    task = models.ForeignKey(TaskProposal, on_delete=models.CASCADE, related_name="materials")
    author = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)
    name = models.CharField(max_length=500)
    content = models.BinaryField()
    created_at = models.DateTimeField(auto_now_add=True)


class SupplyProduct(models.Model):
    package_key = models.CharField(max_length=80, db_index=True, editable=False, default="")

    def save(self, *args, **kwargs):
        from .packaging import package_key
        self.package_key = package_key(self.package)
        if kwargs.get("update_fields") and "package" in kwargs["update_fields"]:
            kwargs["update_fields"] = set(kwargs["update_fields"]) | {"package_key"}
        super().save(*args, **kwargs)

    name = models.CharField(max_length=120)
    package = models.CharField(max_length=60)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["name", "package"], name="unique_supply_product_pack")]

    def __str__(self):
        return f"{self.name} · {self.package}"


class SupplyOffer(models.Model):
    supplier = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)
    product = models.ForeignKey(SupplyProduct, on_delete=models.PROTECT)
    quantity = models.PositiveIntegerField()
    unit_price = models.DecimalField(max_digits=10, decimal_places=2)
    city = models.CharField(max_length=100)
    available = models.DateField()


class SupplyNeed(models.Model):
    buyer = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)
    product = models.ForeignKey(SupplyProduct, on_delete=models.PROTECT)
    quantity = models.PositiveIntegerField()
    city = models.CharField(max_length=100)
    deadline = models.DateField()
    selected = models.ForeignKey(SupplyOffer, null=True, blank=True, on_delete=models.PROTECT)
    deal = models.OneToOneField(SharedDeal, null=True, blank=True, on_delete=models.PROTECT)
