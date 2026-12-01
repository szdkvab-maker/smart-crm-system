from django.conf import settings
from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):
    initial = True
    dependencies = [migrations.swappable_dependency(settings.AUTH_USER_MODEL)]
    operations = [
        migrations.CreateModel(name="Company", fields=[
            ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
            ("name", models.CharField(max_length=180)),
            ("identifier", models.CharField(max_length=24, blank=True, help_text="БИН или иной идентификатор")),
            ("is_verified", models.BooleanField(default=False, help_text="Проверка компании НЕ равна проверке email")),
            ("created_at", models.DateTimeField(auto_now_add=True)),
            ("owner", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="owned_workspaces", to=settings.AUTH_USER_MODEL)),
        ]),
        migrations.CreateModel(name="CompanyMember", fields=[
            ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
            ("role", models.CharField(max_length=12, choices=[("manager", "Проект-менеджер"), ("employee", "Сотрудник")], default="employee")),
            ("can_approve_changes", models.BooleanField(default=False)),
            ("is_active", models.BooleanField(default=True)),
            ("company", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="members", to="collaboration.company")),
            ("user", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="company_memberships", to=settings.AUTH_USER_MODEL)),
        ]),
        migrations.CreateModel(name="SharedDeal", fields=[
            ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
            ("title", models.CharField(max_length=180)),
            ("description", models.TextField(blank=True)),
            ("amount", models.DecimalField(max_digits=12, decimal_places=2, default=0)),
            ("deadline", models.DateField(null=True, blank=True)),
            ("a_approved", models.BooleanField(default=False)),
            ("b_approved", models.BooleanField(default=False)),
            ("status", models.CharField(max_length=12, choices=[("proposed", "Предложена"), ("active", "Согласована"), ("closed", "Закрыта")], default="proposed")),
            ("version", models.PositiveIntegerField(default=1)),
            ("created_at", models.DateTimeField(auto_now_add=True)),
            ("side_a_user", models.ForeignKey(null=True, blank=True, on_delete=django.db.models.deletion.PROTECT, related_name="shared_deals_as_a", to=settings.AUTH_USER_MODEL)),
            ("side_a_company", models.ForeignKey(null=True, blank=True, on_delete=django.db.models.deletion.PROTECT, related_name="shared_deals_as_a", to="collaboration.company")),
            ("side_b_user", models.ForeignKey(null=True, blank=True, on_delete=django.db.models.deletion.PROTECT, related_name="shared_deals_as_b", to=settings.AUTH_USER_MODEL)),
            ("side_b_company", models.ForeignKey(null=True, blank=True, on_delete=django.db.models.deletion.PROTECT, related_name="shared_deals_as_b", to="collaboration.company")),
            ("created_by", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="shared_deals_created", to=settings.AUTH_USER_MODEL)),
        ]),
        migrations.CreateModel(name="SharedProject", fields=[
            ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
            ("created_at", models.DateTimeField(auto_now_add=True)),
            ("deal", models.OneToOneField(on_delete=django.db.models.deletion.CASCADE, related_name="project", to="collaboration.shareddeal")),
            ("manager", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="managed_shared_projects", to=settings.AUTH_USER_MODEL)),
            ("deputy", models.ForeignKey(on_delete=django.db.models.deletion.SET_NULL, null=True, blank=True, related_name="deputy_shared_projects", to=settings.AUTH_USER_MODEL)),
        ]),
        migrations.CreateModel(name="TaskProposal", fields=[
            ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
            ("title", models.CharField(max_length=180)),
            ("description", models.TextField(blank=True)),
            ("status", models.CharField(max_length=12, choices=[("pending", "На рассмотрении"), ("approved", "Принята"), ("rejected", "Отклонена")], default="pending")),
            ("created_at", models.DateTimeField(auto_now_add=True)),
            ("project", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="task_proposals", to="collaboration.sharedproject")),
            ("author", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="collab_task_requests", to=settings.AUTH_USER_MODEL)),
            ("assignee", models.ForeignKey(on_delete=django.db.models.deletion.SET_NULL, null=True, blank=True, related_name="assigned_collab_tasks", to=settings.AUTH_USER_MODEL)),
            ("reviewed_by", models.ForeignKey(on_delete=django.db.models.deletion.SET_NULL, null=True, blank=True, related_name="reviewed_collab_tasks", to=settings.AUTH_USER_MODEL)),
        ]),
        migrations.CreateModel(name="ChangeRequest", fields=[
            ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
            ("explanation", models.TextField()),
            ("proposed_amount", models.DecimalField(max_digits=12, decimal_places=2, null=True, blank=True)),
            ("proposed_deadline", models.DateField(null=True, blank=True)),
            ("a_approved", models.BooleanField(default=False)),
            ("b_approved", models.BooleanField(default=False)),
            ("status", models.CharField(max_length=12, choices=[("pending", "На согласовании"), ("approved", "Утверждено"), ("rejected", "Отклонено")], default="pending")),
            ("created_at", models.DateTimeField(auto_now_add=True)),
            ("resolved_at", models.DateTimeField(null=True, blank=True)),
            ("deal", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="change_requests", to="collaboration.shareddeal")),
            ("author", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="authored_deal_changes", to=settings.AUTH_USER_MODEL)),
        ]),
        migrations.CreateModel(name="DealHistory", fields=[
            ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
            ("event", models.CharField(max_length=80)),
            ("details", models.TextField(blank=True)),
            ("created_at", models.DateTimeField(auto_now_add=True)),
            ("deal", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="history", to="collaboration.shareddeal")),
            ("actor", models.ForeignKey(null=True, on_delete=django.db.models.deletion.SET_NULL, to=settings.AUTH_USER_MODEL)),
        ], options={"ordering": ["-created_at"]}),
        migrations.AddConstraint(model_name="companymember", constraint=models.UniqueConstraint(fields=("company", "user"), name="unique_company_member")),
    ]
