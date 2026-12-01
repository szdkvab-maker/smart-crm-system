from django.contrib import admin
from django.contrib.auth import views as auth_views
from django.urls import include, path

urlpatterns = [
    path("i18n/", include("django.conf.urls.i18n")),
    path("supplies/", include("collaboration.supply_urls")),
    path("admin/", admin.site.urls),
    path("accounts/login/", auth_views.LoginView.as_view(), name="login"),
    path("accounts/logout/", auth_views.LogoutView.as_view(), name="logout"),
    path("collaboration/", include("collaboration.urls")),
    path("agile/", include("agile.urls")),
    path("delivery/", include("delivery.urls")),
    path("finance/", include("finance.urls")),
    path("labs/", include("labs.urls")),
    path("", include("crm.urls")),
]
