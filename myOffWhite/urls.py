from django.contrib import admin
from django.urls import path
from django.conf import settings
from django.conf.urls.static import static
from shop import views

urlpatterns = [
    # --- Admin ---
    path('admin/', admin.site.urls),

    # --- Головна сторінка ---
    path('', views.home, name='home'),

    # --- Категорії ---
    path('for-men/', views.for_men, name='for_men'),
    path('for-women/', views.for_women, name='for_women'),
    path('for-kids/', views.for_kids, name='for_kids'),
    path('glasses/', views.glasses, name='glasses'),
    path('discount/', views.discount, name='discount'),

    # --- Продукти ---
    path('product/<int:pk>/', views.product_detail, name='product_detail'),
    path('filter-products/', views.filter_products, name='filter_products'),

    # --- Обране ---
    path('favorites/', views.favorites, name='favorites'),
    path('toggle-wishlist/', views.toggle_wishlist, name='toggle_wishlist'),

    # --- Кошик ---
    path('add/<int:product_id>/', views.add_to_cart, name='add_to_cart'),
    path('cart/modal/', views.cart_modal_partial, name='cart_modal'),
    path('cart/remove/<int:item_id>/', views.remove_from_cart, name='remove_from_cart'),

    # --- Замовлення ---
    path('order/', views.order, name='order'),
    path('order/success/<int:order_id>/', views.order_success, name='order_success'),

    # --- Авторизація ---
    path('login/', views.login_view, name='login'),
    path('register/', views.register_view, name='register'),
    path('logout/', views.logout_view, name='logout'),

    # --- Меню ---
    path('contact_us/', views.contactus_view, name='contact_us'),
    path('my_info/', views.my_info_view, name='my_info'),
    path('buy_certificate/', views.buy_certificate_view, name='buy_certificate'),
    path('my_certificate/', views.my_certificate_view, name='promocodes'),
    path('my_wallet/', views.my_wallet_view, name='my_wallet'),
    path('track_order/', views.track_order_view, name='track_order')
]

# --- Для медіа та статичних файлів ---
if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
    urlpatterns += static(settings.STATIC_URL, document_root=settings.STATIC_ROOT)


