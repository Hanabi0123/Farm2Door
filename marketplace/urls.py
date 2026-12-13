from django.urls import path
from django.contrib.auth import views as auth_views
from . import views

urlpatterns = [
    path('login/', auth_views.LoginView.as_view(template_name='registration/login.html'), name='login'),
    path("", views.home, name="home"),
    path("produce/", views.catalog, name="catalog"),
    path("produce/<int:pk>/", views.product_detail, name="product_detail"),
    path("farms/<str:username>/", views.farmer_profile, name="farmer_profile"),
    path("register/", views.register, name="register"),
    path("profile/", views.profile, name="profile"),
    path("logout/", views.logout_view, name="logout"),
    path("addresses/add/", views.address_add, name="address_add"),
    path("cart/", views.cart, name="cart"),
    path("cart/add/<int:pk>/", views.cart_add, name="cart_add"),
    path("cart/update/<int:pk>/", views.cart_update, name="cart_update"),
    path("cart/remove/<int:pk>/", views.cart_remove, name="cart_remove"),
    path("checkout/", views.checkout, name="checkout"),
    path("orders/", views.my_orders, name="my_orders"),
    path("orders/<int:pk>/", views.order_detail, name="order_detail"),
    path("farmer/", views.farmer_dashboard, name="farmer_dashboard"),
    path("farmer/profile/edit/", views.farmer_profile_edit, name="farmer_profile_edit"),
    path("farmer/produce/add/", views.produce_create, name="produce_create"),
    path("farmer/produce/<int:pk>/edit/", views.produce_edit, name="produce_edit"),
    path("farmer/produce/<int:pk>/delete/", views.produce_delete, name="produce_delete"),
    path("farmer/orders/<int:pk>/update/", views.farmer_order_update, name="farmer_order_update"),
    path("control-room/", views.admin_dashboard, name="admin_dashboard"),
    path("control-room/farmers/<int:pk>/verify/", views.verify_farmer, name="verify_farmer"),
    path("control-room/categories/add/", views.category_add, name="category_add"),
    path("produce/<int:pk>/review/", views.review_add, name="review_add"),
    path("about/", views.about, name="about"),
]
