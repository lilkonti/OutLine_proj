from django.db import models
from django.contrib.auth.models import AbstractUser
from django.utils.text import slugify
from decimal import Decimal

# --- КОРИСТУВАЧІ ---
class User(AbstractUser):
    phone = models.CharField(max_length=20, blank=True, null=True)


class Address(models.Model):
    SHIPPING = "shipping"
    BILLING = "billing"
    ADDRESS_TYPES = [
        (SHIPPING, "Shipping"),
        (BILLING, "Billing"),
    ]

    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="addresses")
    full_name = models.CharField(max_length=150)
    phone = models.CharField(max_length=20)
    country = models.CharField(max_length=50)
    city = models.CharField(max_length=50)
    street = models.CharField(max_length=100)
    postal_code = models.CharField(max_length=20)
    type = models.CharField(max_length=10, choices=ADDRESS_TYPES, default=SHIPPING)
    is_default = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)


# --- КАТАЛОГ ---
class Category(models.Model):
    name = models.CharField(max_length=100)
    slug = models.SlugField(unique=True)
    parent = models.ForeignKey(
        "self", on_delete=models.CASCADE, blank=True, null=True, related_name="children"
    )

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.name)
        super().save(*args, **kwargs)

    def __str__(self):
        return self.name


class Product(models.Model):
    GENDER_CHOICES = [
        ("male", "Чоловіче"),
        ("female", "Жіноче"),
        ("kids", "Дитяче"),
        ("glasses", "Окуляри"),
    ]

    SEASON_CHOICES = [
        ("summer", "Літо"),
        ("winter", "Зима"),
        ("spring", "Весна"),
        ("autumn", "Осінь"),
        ("all", "Усі сезони"),
    ]

    TYPE_CHOICES = [
        ("jeans", "Джинси"),
        ("tshirts", "Футболки"),
        ("jackets", "Куртки"),
        ("sneakers", "Кросівки"),
        ("anoraks", "Анораки"),
        ("hoodie", "Худі"),
        ("sweater", "Світер"),
        ("top", "Топ"),
        ("glasses", "Окуляри"),
    ]

    name = models.CharField(max_length=150)
    slug = models.SlugField(unique=True)
    description = models.TextField(blank=True)
    discount = models.DecimalField(max_digits=5, decimal_places=2, default=0)
    price = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    created_at = models.DateTimeField(auto_now_add=True)

    # Категорії
    categories = models.ManyToManyField("Category", through="ProductCategory")

    # Атрибути
    color = models.CharField(max_length=50, blank=True, null=True)
    size = models.CharField(max_length=20, blank=True, null=True)
    gender = models.CharField(max_length=10, choices=GENDER_CHOICES, default="male")
    season = models.CharField(max_length=10, choices=SEASON_CHOICES, default="all")
    product_type = models.CharField(max_length=20, choices=TYPE_CHOICES, default="tshirts")

    # Додаткові характеристики
    purpose = models.CharField(max_length=100, blank=True, null=True)   # Призначення
    material = models.CharField(max_length=100, blank=True, null=True)  # Матеріал
    fit = models.CharField(max_length=50, blank=True, null=True)        # Крій
    neckline = models.CharField(max_length=50, blank=True, null=True)   # Горловина
    sleeve = models.CharField(max_length=50, blank=True, null=True)     # Рукав
    length = models.CharField(max_length=50, blank=True, null=True)     # Довжина виробу
    fastening = models.CharField(max_length=50, blank=True, null=True)  # Застібка
    brand = models.CharField(max_length=100, blank=True, null=True)     # Бренд
    collection = models.CharField(max_length=100, blank=True, null=True) # Колекція

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.name)
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.name} - {self.price}$"

    def is_in_wishlist(self, user):
        if not user.is_authenticated:
            return False
        # перевіряємо, чи є цей продукт у вибраному користувача
        return WishlistItem.objects.filter(wishlist__user=user, product=self).exists()



class ProductCategory(models.Model):
    product = models.ForeignKey(Product, on_delete=models.CASCADE)
    category = models.ForeignKey(Category, on_delete=models.CASCADE)

    def __str__(self):
        return f"{self.product.name} → {self.category.name}"


class ProductImage(models.Model):
    product = models.ForeignKey(Product, on_delete=models.CASCADE, related_name="images")
    image = models.ImageField(upload_to="products/")
    alt = models.CharField(max_length=150, blank=True)
    position = models.PositiveIntegerField(default=0)

    def __str__(self):
        return f"{self.product.name} - {self.alt or 'Image'}"


# --- КОШИК / ЗАМОВЛЕННЯ ---
class Cart(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, blank=True, null=True)
    ordered = models.BooleanField(default=False)
    session_key = models.CharField(max_length=50, blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    @property
    def get_total(self):
        return sum(item.total_price() for item in self.items.all())


class CartItem(models.Model):
    cart = models.ForeignKey(Cart, on_delete=models.CASCADE, related_name="items")
    product = models.ForeignKey(Product, on_delete=models.CASCADE)
    size = models.CharField(max_length=10, blank=True, null=True)  # 🧩 нове поле
    quantity = models.PositiveIntegerField(default=1)

    def total_price(self):
        return self.product.price * self.quantity

    def __str__(self):
        return f"{self.product.name} ({self.size}) x {self.quantity}"


class Order(models.Model):
    STATUS_CHOICES = [
        ("draft", "Draft"),
        ("paid", "Paid"),
        ("shipped", "Shipped"),
        ("done", "Done"),
        ("canceled", "Canceled"),
    ]

    PAYMENT_METHODS = [
        ("card", "Банківська карта"),
        ("cash", "Готівка при отриманні"),
        ("transfer", "Переказ"),
    ]

    DELIVERY_METHODS = [
        ("nova_poshta", "Нова Пошта"),
        ("ukr_poshta", "Укрпошта"),
        ("pickup", "Самовивіз"),
        ("courier", "Кур'єрська доставка"),
    ]

    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="orders")

    # Зберігаємо дані одержувача напряму
    first_name = models.CharField(max_length=50)
    last_name = models.CharField(max_length=50)
    phone = models.CharField(max_length=20)
    shipping_address_text = models.TextField(blank=True, null=True)
    billing_address_text = models.TextField(blank=True, null=True)

    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default="draft")
    payment_method = models.CharField(
        max_length=30, choices=PAYMENT_METHODS, default="card"
    )
    delivery_method = models.CharField(
        max_length=30, choices=DELIVERY_METHODS, default="nova_poshta"
    )
    subtotal = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    total = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    created_at = models.DateTimeField(auto_now_add=True)

    def get_total(self):
        total = Decimal(0)
        for item in self.items.all():
            total += item.line_total
        return total

    def __str__(self):
        return f"Order #{self.id} ({self.get_status_display()})"


class OrderItem(models.Model):
    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name="items")
    product = models.ForeignKey("Product", on_delete=models.SET_NULL, null=True)
    product_name = models.CharField(max_length=150)
    unit_price = models.DecimalField(max_digits=10, decimal_places=2)
    quantity = models.PositiveIntegerField(default=1)
    line_total = models.DecimalField(max_digits=10, decimal_places=2)

    def __str__(self):
        return f"{self.product_name} × {self.quantity}"


class Payment(models.Model):
    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name="payments")
    provider = models.CharField(max_length=50)
    amount = models.DecimalField(max_digits=10, decimal_places=2)
    status = models.CharField(max_length=20)
    transaction_id = models.CharField(max_length=100, blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)


class Shipment(models.Model):
    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name="shipments")
    carrier = models.CharField(max_length=50)
    tracking_number = models.CharField(max_length=100, blank=True, null=True)
    status = models.CharField(max_length=20, default="preparing")
    shipped_at = models.DateTimeField(blank=True, null=True)
    delivered_at = models.DateTimeField(blank=True, null=True)


# --- МАРКЕТИНГ ---
class PromoCode(models.Model):
    code = models.CharField(max_length=50, unique=True)
    discount_type = models.CharField(max_length=10, choices=[("percent", "Percent"), ("fixed", "Fixed")])
    value = models.DecimalField(max_digits=10, decimal_places=2)
    starts_at = models.DateTimeField(blank=True, null=True)
    ends_at = models.DateTimeField(blank=True, null=True)
    active = models.BooleanField(default=True)


class OrderPromo(models.Model):
    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name="promos")
    promo = models.ForeignKey(PromoCode, on_delete=models.CASCADE)
    discount_value = models.DecimalField(max_digits=10, decimal_places=2)


class Review(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    product = models.ForeignKey(Product, on_delete=models.CASCADE, related_name="reviews")
    rating = models.PositiveSmallIntegerField()
    title = models.CharField(max_length=150)
    body = models.TextField()
    is_approved = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)


class Wishlist(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="wishlist")


class WishlistItem(models.Model):
    wishlist = models.ForeignKey(Wishlist, on_delete=models.CASCADE, related_name="items")
    product = models.ForeignKey(Product, on_delete=models.CASCADE)
