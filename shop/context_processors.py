from .models import CartItem
from .views import get_user_cart

def cart_context(request):
    cart = get_user_cart(request)
    cart_items = CartItem.objects.filter(cart=cart).select_related('product')
    cart_total = sum(item.product.price * item.quantity for item in cart_items)
    return {
        'cart_items': cart_items,
        'cart_total': cart_total
    }