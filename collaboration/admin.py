from django.contrib import admin
from .models import Company, CompanyMember, SharedDeal, SharedProject, TaskProposal, ChangeRequest, DealHistory

@admin.register(Company)
class CompanyAdmin(admin.ModelAdmin):
    list_display = ("name", "owner", "is_verified")
    list_filter = ("is_verified",)
    search_fields = ("name", "identifier")

admin.site.register(CompanyMember)
admin.site.register(SharedDeal)
admin.site.register(SharedProject)
admin.site.register(TaskProposal)
admin.site.register(ChangeRequest)
admin.site.register(DealHistory)
