from django.urls import path
from . import supplies

urlpatterns = [
    path("", supplies.market, name="supply_market"),
    path("supplier/", supplies.market, {"supplier": True}, name="supplier_desk"),
    path("<int:pk>/select/<int:offer_id>/", supplies.select_offer, name="supply_select"),
    path("<int:pk>/cancel/<int:offer_id>/", supplies.release, name="supply_cancel"),
    path("<int:pk>/decline/<int:offer_id>/", supplies.release, {"supplier": True}, name="supply_decline"),
    path("<int:pk>/confirm/", supplies.confirm, name="supply_confirm"),
]
