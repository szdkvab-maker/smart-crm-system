from django.contrib import admin
from .models import UATCase, Incident, PMReport, AIInteraction

admin.site.register(UATCase)
admin.site.register(Incident)
admin.site.register(PMReport)
admin.site.register(AIInteraction)
