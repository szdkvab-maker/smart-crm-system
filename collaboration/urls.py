from django.urls import path
from . import views

urlpatterns = [
    path("", views.home, name="collab_home"),
    path("companies/<int:pk>/members/new/", views.add_member, name="collab_member_add"),
    path("projects/<int:pk>/manager/", views.assign_manager, name="collab_manager_assign"),
    path("companies/new/", views.create_company, name="collab_company_create"),
    path("deals/new/", views.create_deal, name="collab_deal_create"),
    path("deals/<int:pk>/", views.detail, name="collab_deal"),
    path("deals/<int:pk>/approve/", views.approve_deal, name="collab_deal_approve"),
    path("deals/<int:pk>/changes/new/", views.propose_change, name="collab_change_create"),
    path("changes/<int:pk>/approve/", views.approve_change, name="collab_change_approve"),
    path("deals/<int:pk>/project/new/", views.create_project, name="collab_project_create"),
    path("projects/<int:pk>/tasks/new/", views.propose_task, name="collab_task_create"),
    path("changes/<int:pk>/reject/", views.approve_change, {"reject": True}, name="collab_change_reject"),
    path("tasks/<int:pk>/work/<str:action>/", views.advance_task, name="collab_task_advance"),
    path("tasks/<int:pk>/materials/", views.task_materials, name="collab_materials"),
    path("materials/<int:pk>/download/", views.download_material, name="collab_material_download"),
    path("tasks/<int:pk>/<str:verdict>/", views.review_task, name="collab_task_review"),
]
