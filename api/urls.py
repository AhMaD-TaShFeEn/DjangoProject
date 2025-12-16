# from django.urls import path
# from .auth_views import login_view, logout_view
# from . import views
# from drf_spectacular.views import SpectacularAPIView, SpectacularSwaggerView

# urlpatterns = [

#     path("login/", login_view, name="login"),
#     path("logout/", logout_view, name="logout"),

#     # Main page
#     path("", views.home, name="home"),
    
#     # Endpoint 1: orders search (complex)
#     path("orders/", views.orders_search, name="orders-search"),

#     # Order detail
#     path("orders/<str:order_id>/", views.order_detail, name="order-detail"),

#     # OrderLine create
#     path("order-lines/", views.create_order_line, name="orderline-create"),

#     # OrderLine update/delete
#     path("order-lines/<int:line_id>/", views.patch_order_line, name="orderline-patch"),
#     path("order-lines/<int:line_id>/delete/", views.delete_order_line, name="orderline-delete"),


#     path("analytics/revenue-by-category/", views.revenue_by_category, name="revenue-by-category"),
#     path("analytics/cancellation-rate-by-state/", views.cancellation_rate_by_state, name="cancel-rate-by-state"),

#     # API documentation
#     path("schema/", SpectacularAPIView.as_view(), name="schema"),
#     path("docs/", SpectacularSwaggerView.as_view(url_name="schema"), name="swagger-ui"),
#     # UI actions (forms)
#     path("ui/orders-search/", views.ui_orders_search, name="ui-orders-search"),
#     path("ui/order-detail/", views.ui_order_detail, name="ui-order-detail"),
#     path("ui/revenue-by-category/", views.ui_revenue_by_category, name="ui-revenue-by-category"),
#     path("ui/cancellation-rate/", views.ui_cancellation_rate, name="ui-cancellation-rate"),
#     path("ui/create-order-line/", views.ui_create_order_line, name="ui-create-order-line"),
#     path("ui/patch-order-line/", views.ui_patch_order_line, name="ui-patch-order-line"),
#     path("ui/delete-order-line/", views.ui_delete_order_line, name="ui-delete-order-line"),

# ]


from django.urls import path
from .auth_views import login_view, logout_view
from . import views

urlpatterns = [
    path("login/", login_view, name="login"),
    path("logout/", logout_view, name="logout"),

    # Main UI dashboard
    path("", views.home, name="home"),

    # UI actions (Django Forms -> redirect / call API views)
    path("ui/orders-search/", views.ui_orders_search, name="ui-orders-search"),
    path("ui/order-detail/", views.ui_order_detail, name="ui-order-detail"),
    path("ui/revenue-by-category/", views.ui_revenue_by_category, name="ui-revenue-by-category"),
    path("ui/cancellation-rate/", views.ui_cancellation_rate, name="ui-cancellation-rate"),
    path("ui/create-order-line/", views.ui_create_order_line, name="ui-create-order-line"),
    path("ui/patch-order-line/", views.ui_patch_order_line, name="ui-patch-order-line"),
    path("ui/delete-order-line/", views.ui_delete_order_line, name="ui-delete-order-line"),

]
