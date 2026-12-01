from django.conf import settings
from django.db import models
from django.utils import timezone

class UATCase(models.Model):
    owner = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    title = models.CharField(max_length=200)
    steps = models.TextField()
    expected = models.TextField()
    actual = models.TextField(blank=True)
    status = models.CharField(max_length=12, choices=[('planned','Не начат'),('pass','Пройден'),('fail','Ошибка'),('blocked','Блокирован')],default='planned')
    tested_at = models.DateTimeField(null=True,blank=True)
    def __str__(self): return self.title

class Incident(models.Model):
    owner = models.ForeignKey(settings.AUTH_USER_MODEL,on_delete=models.CASCADE)
    title = models.CharField(max_length=200)
    occurred_at = models.DateTimeField(default=timezone.now)
    impact = models.TextField(blank=True)
    timeline = models.TextField(blank=True)
    contributing_factors = models.TextField(blank=True)
    what_worked = models.TextField(blank=True)
    actions = models.TextField(blank=True,help_text='Три действия, с ответственными и сроками')
    resolved = models.BooleanField(default=False)
    def __str__(self): return self.title

class PMReport(models.Model):
    owner = models.ForeignKey(settings.AUTH_USER_MODEL,on_delete=models.CASCADE)
    created_at = models.DateTimeField(auto_now_add=True)
    sprint_ids = models.CharField(max_length=120,blank=True)
    snapshot = models.JSONField(default=dict)
    report = models.TextField()
    checked = models.BooleanField(default=False)
    corrections = models.TextField(blank=True)
    review_minutes = models.PositiveIntegerField(default=0)
    def __str__(self):return 'Отчёт PM от '+str(self.created_at)


class AIInteraction(models.Model):
    """Owner scoped AI history; input is optional and user-consented."""
    owner = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='ai_interactions')
    mode = models.CharField(max_length=24, choices=[('customer','Customer'),('copilot','Copilot'),('sales','Sales'),('pm','PM')])
    input_text = models.TextField(blank=True)
    output_text = models.TextField()
    details = models.JSONField(default=dict)
    engine = models.CharField(max_length=40, default='baseline')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']
