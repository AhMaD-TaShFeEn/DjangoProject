from django.urls import path
from .auth_views import login_view, logout_view
from . import views

urlpatterns = [
    path("login/", login_view, name="login"),
    path("logout/", logout_view, name="logout"),

    path("", views.home, name="home"),

    path("ui/orders-search/", views.ui_orders_search, name="ui-orders-search"),
    path("ui/order-detail/", views.ui_order_detail, name="ui-order-detail"),
    path("ui/revenue-by-category/", views.ui_revenue_by_category, name="ui-revenue-by-category"),
    path("ui/cancellation-rate/", views.ui_cancellation_rate, name="ui-cancellation-rate"),
    path("ui/create-order-line/", views.ui_create_order_line, name="ui-create-order-line"),
    path("ui/patch-order-line/", views.ui_patch_order_line, name="ui-patch-order-line"),
    path("ui/delete-order-line/", views.ui_delete_order_line, name="ui-delete-order-line"),

]
