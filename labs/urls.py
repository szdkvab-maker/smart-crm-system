from smartcrm.features import model_required
from django.urls import path
from . import views, ai_views
urlpatterns=[
 path('workspace/',model_required(ai_views.workspace),name='ai_workspace'),
 path('customer/',model_required(ai_views.customer),name='ai_customer'),
 path('sales/',model_required(ai_views.sales),name='ai_sales'),
 path('copilot/',model_required(ai_views.copilot),name='ai_copilot'),
 path('pm/ai-generate/',model_required(ai_views.pm_generate_ai),name='lab13_ai_generate'),
 path('history/clear/',model_required(ai_views.delete_ai_history),name='ai_history_clear'),
 path('quality/',views.qa,name='lab11_qa'),
 path('quality/uat/add/',views.case_edit,name='lab11_case_add'),
 path('quality/uat/<int:pk>/',views.case_edit,name='lab11_case_edit'),
 path('quality/incident/add/',views.incident_edit,name='lab11_incident_add'),
 path('quality/incident/<int:pk>/',views.incident_edit,name='lab11_incident_edit'),
 path('ai/',views.ai,name='lab12_ai'),
 path('pm/',views.pm,name='lab13_pm'),
 path('pm/generate/',views.pm_generate,name='lab13_generate'),
 path('pm/review/<int:pk>/',views.pm_review,name='lab13_review'),
]
