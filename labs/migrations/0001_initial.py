from django.conf import settings
from django.db import migrations, models
import django.db.models.deletion
import django.utils.timezone

class Migration(migrations.Migration):
    initial=True
    dependencies=[migrations.swappable_dependency(settings.AUTH_USER_MODEL)]
    operations=[
        migrations.CreateModel(name='UATCase',fields=[('id',models.BigAutoField(primary_key=True,serialize=False)),('title',models.CharField(max_length=200)),('steps',models.TextField()),('expected',models.TextField()),('actual',models.TextField(blank=True)),('status',models.CharField(max_length=12,choices=[('planned','Не начат'),('pass','Пройден'),('fail','Ошибка'),('blocked','Блокирован')],default='planned')),('tested_at',models.DateTimeField(blank=True,null=True)),('owner',models.ForeignKey(on_delete=django.db.models.deletion.CASCADE,to=settings.AUTH_USER_MODEL))]),
        migrations.CreateModel(name='Incident',fields=[('id',models.BigAutoField(primary_key=True,serialize=False)),('title',models.CharField(max_length=200)),('occurred_at',models.DateTimeField(default=django.utils.timezone.now)),('impact',models.TextField(blank=True)),('timeline',models.TextField(blank=True)),('contributing_factors',models.TextField(blank=True)),('what_worked',models.TextField(blank=True)),('actions',models.TextField(blank=True,help_text='Три действия, с ответственными и сроками')),('resolved',models.BooleanField(default=False)),('owner',models.ForeignKey(on_delete=django.db.models.deletion.CASCADE,to=settings.AUTH_USER_MODEL))]),
        migrations.CreateModel(name='PMReport',fields=[('id',models.BigAutoField(primary_key=True,serialize=False)),('created_at',models.DateTimeField(auto_now_add=True)),('sprint_ids',models.CharField(blank=True,max_length=120)),('snapshot',models.JSONField(default=dict)),('report',models.TextField()),('checked',models.BooleanField(default=False)),('corrections',models.TextField(blank=True)),('review_minutes',models.PositiveIntegerField(default=0)),('owner',models.ForeignKey(on_delete=django.db.models.deletion.CASCADE,to=settings.AUTH_USER_MODEL))]),
    ]
