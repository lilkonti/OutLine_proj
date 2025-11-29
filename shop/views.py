import random
import json
from decimal import Decimal
from django.http import JsonResponse
from django.contrib.auth import get_user_model, authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.shortcuts import render, get_object_or_404, redirect
from django.contrib import messages

from rest_framework import viewsets, permissions

from .models import Product, Cart, CartItem, Order, OrderItem, Address, Wishlist, WishlistItem
from .serializers import (
    ProductSerializer, CartSerializer, CartItemSerializer,
    OrderSerializer, OrderItemSerializer, AddressSerializer
)

User = get_user_model()


# ---------------------------
# Products API
# ---------------------------
class ProductViewSet(viewsets.ModelViewSet):
    queryset = Product.objects.all()
    serializer_class = ProductSerializer
    permission_classes = [permissions.AllowAny]


# ---------------------------
# Cart API
# ---------------------------
class CartViewSet(viewsets.ModelViewSet):
    serializer_class = CartSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        return Cart.objects.filter(user=self.request.user)


class CartItemViewSet(viewsets.ModelViewSet):
    serializer_class = CartItemSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        return CartItem.objects.filter(cart__user=self.request.user)


# ---------------------------
# Orders API
# ---------------------------
class OrderViewSet(viewsets.ModelViewSet):
    serializer_class = OrderSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        return Order.objects.filter(user=self.request.user)


class OrderItemViewSet(viewsets.ModelViewSet):
    serializer_class = OrderItemSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        return OrderItem.objects.filter(order__user=self.request.user)


# ---------------------------
# Address API
# ---------------------------
class AddressViewSet(viewsets.ModelViewSet):
    serializer_class = AddressSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        return Address.objects.filter(user=self.request.user)


# ---------------------------
# Pages
# ---------------------------
def home(request):
    all_products = list(Product.objects.all())
    must_have_products = random.sample(all_products, min(len(all_products), 4))
    new_products = random.sample(all_products, min(len(all_products), 4))

    # Додаємо прапорець "у wishlist"
    wishlist_items = []
    if request.user.is_authenticated:
        wishlist_items = WishlistItem.objects.filter(wishlist__user=request.user).values_list('product_id', flat=True)
    for product in must_have_products + new_products:
        product.in_wishlist = product.id in wishlist_items
        if product.discount:
            product.discount_price = product.price * (1 - product.discount / 100)
        else:
            product.discount_price = product.price

    context = {
        'must_have_products': must_have_products,
        'new_products': new_products
    }
    return render(request, 'home.html', context)


def product_list_with_filters(request, gender=None, template='product_list.html', extra_filters=None):
    products = Product.objects.all()

    if extra_filters:
        products = products.filter(**extra_filters)

    # Фільтри
    gender_filter = request.GET.get("gender") or gender
    discount = request.GET.get("discount")
    price_min = request.GET.get("price_min")
    price_max = request.GET.get("price_max")
    product_type = request.GET.get("type")
    size = request.GET.getlist("size")
    color = request.GET.get("color")
    season = request.GET.get("season")

    if gender_filter:
        products = products.filter(gender=gender_filter)
    if discount and discount.lower() == "true":
        products = products.filter(discount__gt=0)
    if price_min:
        products = products.filter(price__gte=float(price_min))
    if price_max:
        products = products.filter(price__lte=float(price_max))
    if product_type:
        products = products.filter(product_type=product_type)
    if color:
        products = products.filter(color=color)
    if season:
        products = products.filter(season=season)
    if size:
        products = products.filter(size__in=size)

    wishlist_items = []
    if request.user.is_authenticated:
        wishlist_items = WishlistItem.objects.filter(wishlist__user=request.user).values_list('product_id', flat=True)

    for product in products:
        product.in_wishlist = product.id in wishlist_items
        if product.discount:
            product.discount_price = product.price * (1 - product.discount / 100)
        else:
            product.discount_price = product.price

    return render(request, template, {"products": products})


def for_men(request):
    return product_list_with_filters(request, gender="male", template='for_men.html')


def for_women(request):
    return product_list_with_filters(request, gender="female", template='for_women.html')


def for_kids(request):
    return product_list_with_filters(request, gender="kids", template='for_kids.html')


def glasses(request):
    return product_list_with_filters(request, gender="glasses", template='glasses.html')


def favorites(request):
    if not request.user.is_authenticated:
        # Якщо користувач не залогінений, то показуємо порожню сторінку
        products = []
    else:
        # Беремо товари, що у wishlist користувача
        wishlist_items = WishlistItem.objects.filter(wishlist__user=request.user).select_related('product')
        products = [item.product for item in wishlist_items]

        # Розраховуємо ціну зі знижкою
        for product in products:
            product.discount_price = product.price * (1 - Decimal(product.discount or 0)/100)
            product.in_wishlist = True  # Всі ці товари вже у wishlist

    return render(request, 'favorites.html', {'products': products})


def discount(request):
    return product_list_with_filters(
        request,
        template='discount.html',
        extra_filters={'discount__gt': 0}
    )


def product_detail(request, pk):
    product = get_object_or_404(Product, pk=pk)

    # Розміри
    if product.size and product.size.lower() == "all":
        sizes = ["S", "M", "L", "XL", "XXL"]
    elif product.size:
        sizes = product.size.split()
    else:
        sizes = []

    # Перевірка wishlist
    product.in_wishlist = False
    if request.user.is_authenticated:
        product.in_wishlist = WishlistItem.objects.filter(wishlist__user=request.user, product=product).exists()

    if product.discount:
        product.discount_price = product.price * (1 - product.discount / 100)
    else:
        product.discount_price = product.price

    return render(request, "product_detail.html", {"product": product, "sizes": sizes})


def filter_products(request):
    return product_list_with_filters(request)


# ---------------------------
# Authentication
# ---------------------------
def register_view(request):
    if request.method == "POST":
        try:
            data = json.loads(request.body)
        except json.JSONDecodeError:
            return JsonResponse({"success": False, "error": "Некоректний JSON"})

        email = data.get("email")
        password = data.get("password")
        confirm = data.get("confirm_password")

        if not email or not password:
            return JsonResponse({"success": False, "error": "Заповніть усі поля"})
        if password != confirm:
            return JsonResponse({"success": False, "error": "Паролі не співпадають"})
        if User.objects.filter(email=email).exists():
            return JsonResponse({"success": False, "error": "Користувач з таким email вже існує"})

        user = User.objects.create_user(username=email, email=email, password=password)
        login(request, user)
        return JsonResponse({"success": True})

    return JsonResponse({"success": False, "error": "Невірний метод"})


def login_view(request):
    if request.method == "POST":
        try:
            data = json.loads(request.body)
        except json.JSONDecodeError:
            return JsonResponse({"success": False, "error": "Некоректний JSON"})

        email = data.get("email")
        password = data.get("password")
        user = authenticate(request, username=email, password=password)
        if user is not None:
            login(request, user)
            return JsonResponse({"success": True})
        return JsonResponse({"success": False, "error": "Невірний email або пароль"})

    return JsonResponse({"success": False, "error": "Невірний метод"})


def logout_view(request):
    logout(request)
    return redirect("/")


# ---------------------------
# Cart
# ---------------------------
@login_required
def add_to_cart(request, product_id):
    product = get_object_or_404(Product, id=product_id)
    quantity = int(request.POST.get('quantity', 1))
    size = request.POST.get('size')

    cart, _ = Cart.objects.get_or_create(user=request.user, ordered=False)
    item, created = CartItem.objects.get_or_create(
        cart=cart,
        product=product,
        size=size,
        defaults={'quantity': quantity}
    )
    if not created:
        item.quantity += quantity
        item.save()

    return redirect(request.META.get('HTTP_REFERER', '/'))


def get_user_cart(request):
    if request.user.is_authenticated:
        cart, _ = Cart.objects.get_or_create(user=request.user)
    else:
        session_key = request.session.session_key
        if not session_key:
            request.session.create()
            session_key = request.session.session_key
        cart, _ = Cart.objects.get_or_create(session_key=session_key)
    return cart


def cart_modal_partial(request):
    cart = get_user_cart(request)
    cart_items = CartItem.objects.filter(cart=cart).select_related('product')
    cart_total = sum(item.product.price * item.quantity for item in cart_items)
    return render(request, 'cart_modal.html', {'cart_items': cart_items, 'cart_total': cart_total})


def remove_from_cart(request, item_id):
    if request.method == 'POST':
        try:
            item = CartItem.objects.get(id=item_id)
            cart = item.cart
            item.delete()
            cart_items = CartItem.objects.filter(cart=cart)
            cart_total = sum(i.product.price * i.quantity for i in cart_items)
            return JsonResponse({'cart_total': cart_total})
        except CartItem.DoesNotExist:
            return JsonResponse({'error': 'Item not found'}, status=404)


# ---------------------------
# Orders
# ---------------------------
@login_required
def order(request):
    user = request.user
    cart = Cart.objects.filter(user=user).first()

    if not cart or not cart.items.exists():
        messages.error(request, "Ваш кошик порожній.")
        return redirect("/")

    if request.method == "POST":
        payment_method = request.POST.get("payment_method")
        delivery_method = request.POST.get("delivery_method")
        order_obj = Order.objects.create(
            user=user,
            first_name=request.POST.get("first_name", user.first_name),
            last_name=request.POST.get("last_name", user.last_name),
            phone=request.POST.get("phone", getattr(user, "phone", "")),
            shipping_address_text=request.POST.get("delivery_address"),
            billing_address_text=request.POST.get("billing_address"),
            payment_method=payment_method,
            delivery_method=delivery_method,
            status="draft"
        )
        subtotal = Decimal(0)
        for item in cart.items.all():
            line_total = item.product.price * item.quantity
            OrderItem.objects.create(
                order=order_obj,
                product=item.product,
                product_name=item.product.name,
                unit_price=item.product.price,
                quantity=item.quantity,
                line_total=line_total,
            )
            subtotal += line_total

        order_obj.subtotal = subtotal
        order_obj.total = subtotal
        order_obj.save()

        cart.items.all().delete()
        messages.success(request, "Ваше замовлення успішно створено!")
        return redirect("order_success", order_id=order_obj.id)

    addresses = Address.objects.filter(user=user)
    cart_total = sum(item.product.price * item.quantity for item in cart.items.all()) if cart else 0

    return render(request, "order.html", {
        "cart": cart,
        "cart_total": cart_total,
        "addresses": addresses,
        "payment_methods": Order.PAYMENT_METHODS,
        "delivery_methods": Order.DELIVERY_METHODS,
    })


@login_required
def order_success(request, order_id):
    order_obj = get_object_or_404(Order, id=order_id)
    return render(request, "order_success.html", {"order": order_obj})


# ---------------------------
# Wishlist
# ---------------------------
@login_required
def toggle_wishlist(request):
    data = json.loads(request.body)
    product_id = data.get("product_id")
    product = Product.objects.get(id=product_id)

    wishlist, _ = Wishlist.objects.get_or_create(user=request.user)
    wishlist_item = WishlistItem.objects.filter(wishlist=wishlist, product=product).first()

    if wishlist_item:
        wishlist_item.delete()
        in_wishlist = False
    else:
        WishlistItem.objects.create(wishlist=wishlist, product=product)
        in_wishlist = True

    return JsonResponse({"in_wishlist": in_wishlist})

# ---------------------------
# Menu
# ---------------------------
def contactus_view(request):
    return render(request,'contact_us.html')
def my_info_view(request):
    return render(request,'my_info.html')
def buy_certificate_view(request):
    return render(request,'buy_certificate.html')
def my_certificate_view(request):
    return render(request,'my_certificate.html')
def my_wallet_view(request):
    return render(request,'my_wallet.html')
def track_order_view(request):
    return render(request,'track_order.html')