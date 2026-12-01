from django.conf import settings
from django.db import migrations, models
import django.db.models.deletion

class Migration(migrations.Migration):
    dependencies = [('labs','0001_initial'), migrations.swappable_dependency(settings.AUTH_USER_MODEL)]
    operations = [migrations.CreateModel(name='AIInteraction',fields=[
        ('id',models.BigAutoField(primary_key=True,serialize=False)),
        ('mode',models.CharField(max_length=24,choices=[('customer','Customer'),('copilot','Copilot'),('sales','Sales'),('pm','PM')])),
        ('input_text',models.TextField(blank=True)),('output_text',models.TextField()),
        ('details',models.JSONField(default=dict)),('engine',models.CharField(default='baseline',max_length=40)),
        ('created_at',models.DateTimeField(auto_now_add=True)),
        ('owner',models.ForeignKey(on_delete=django.db.models.deletion.CASCADE,related_name='ai_interactions',to=settings.AUTH_USER_MODEL)),
    ])]
