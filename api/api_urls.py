from django.urls import path
from . import views
from drf_spectacular.views import SpectacularAPIView, SpectacularSwaggerView

urlpatterns = [
    # API endpoints
    path("orders/", views.orders_search, name="orders-search"),
    path("orders/<str:order_id>/", views.order_detail, name="order-detail"),

    path("order-lines/", views.create_order_line, name="orderline-create"),
    path("order-lines/<int:line_id>/", views.patch_order_line, name="orderline-patch"),
    path("order-lines/<int:line_id>/delete/", views.delete_order_line, name="orderline-delete"),

    path("analytics/revenue-by-category/", views.revenue_by_category, name="revenue-by-category"),
    path("analytics/cancellation-rate-by-state/", views.cancellation_rate_by_state, name="cancel-rate-by-state"),

    # OpenAPI + Swagger
    path("schema/", SpectacularAPIView.as_view(), name="schema"),
    path("docs/", SpectacularSwaggerView.as_view(url_name="schema"), name="swagger-ui"),
]
