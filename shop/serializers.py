# serializers.py
from rest_framework import serializers
from django.contrib.auth import get_user_model
from .models import (
    Address, Category, Product, ProductCategory, ProductImage,
    Cart, CartItem, Order, OrderItem, Payment, Shipment,
    PromoCode, OrderPromo, Review, Wishlist, WishlistItem
)

User = get_user_model()


# ---------------------------
# User
# ---------------------------
class UserSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ['id', 'username', 'email', 'phone']


# ---------------------------
# Address
# ---------------------------
class AddressSerializer(serializers.ModelSerializer):
    class Meta:
        model = Address
        fields = [
            'id', 'user', 'full_name', 'phone', 'country', 'city',
            'street', 'postal_code', 'type', 'is_default', 'created_at'
        ]


# ---------------------------
# Category
# ---------------------------
class CategorySerializer(serializers.ModelSerializer):
    children = serializers.StringRelatedField(many=True)

    class Meta:
        model = Category
        fields = ['id', 'name', 'slug', 'parent', 'children']


# ---------------------------
# Product
# ---------------------------
class ProductImageSerializer(serializers.ModelSerializer):
    class Meta:
        model = ProductImage
        fields = ['id', 'image', 'alt', 'position']


class ProductSerializer(serializers.ModelSerializer):
    categories = CategorySerializer(many=True, read_only=True)
    images = ProductImageSerializer(many=True, read_only=True)

    class Meta:
        model = Product
        fields = [
            'id', 'name', 'slug', 'description', 'created_at',
            'categories', 'images'
        ]


# ---------------------------
# Cart
# ---------------------------
class CartItemSerializer(serializers.ModelSerializer):
    class Meta:
        model = CartItem
        fields = ['id', 'quantity']


class CartSerializer(serializers.ModelSerializer):
    items = CartItemSerializer(many=True, read_only=True)

    class Meta:
        model = Cart
        fields = ['id', 'user', 'session_key', 'created_at', 'updated_at', 'items']


# ---------------------------
# Order
# ---------------------------
class OrderItemSerializer(serializers.ModelSerializer):
    class Meta:
        model = OrderItem
        fields = ['id', 'product_name', 'unit_price', 'quantity', 'line_total']


class OrderSerializer(serializers.ModelSerializer):
    items = OrderItemSerializer(many=True, read_only=True)
    billing_address = AddressSerializer(read_only=True)
    shipping_address = AddressSerializer(read_only=True)
    user = UserSerializer(read_only=True)

    class Meta:
        model = Order
        fields = [
            'id', 'user', 'billing_address', 'shipping_address', 'status',
            'subtotal', 'total', 'created_at', 'items'
        ]


# ---------------------------
# Payment
# ---------------------------
class PaymentSerializer(serializers.ModelSerializer):
    class Meta:
        model = Payment
        fields = ['id', 'order', 'provider', 'amount', 'status', 'transaction_id', 'created_at']


# ---------------------------
# Shipment
# ---------------------------
class ShipmentSerializer(serializers.ModelSerializer):
    class Meta:
        model = Shipment
        fields = ['id', 'order', 'carrier', 'tracking_number', 'status', 'shipped_at', 'delivered_at']


# ---------------------------
# PromoCode / OrderPromo
# ---------------------------
class PromoCodeSerializer(serializers.ModelSerializer):
    class Meta:
        model = PromoCode
        fields = ['id', 'code', 'discount_type', 'value', 'starts_at', 'ends_at', 'active']


class OrderPromoSerializer(serializers.ModelSerializer):
    promo = PromoCodeSerializer(read_only=True)

    class Meta:
        model = OrderPromo
        fields = ['id', 'order', 'promo', 'discount_value']


# ---------------------------
# Review
# ---------------------------
class ReviewSerializer(serializers.ModelSerializer):
    user = UserSerializer(read_only=True)

    class Meta:
        model = Review
        fields = ['id', 'user', 'product', 'rating', 'title', 'body', 'is_approved', 'created_at']


# ---------------------------
# Wishlist / WishlistItem
# ---------------------------
class WishlistItemSerializer(serializers.ModelSerializer):
    class Meta:
        model = WishlistItem
        fields = ['id', ]


class WishlistSerializer(serializers.ModelSerializer):
    items = WishlistItemSerializer(many=True, read_only=True)

    class Meta:
        model = Wishlist
        fields = ['id', 'user', 'items']
