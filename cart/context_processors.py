from .models import Cart, CartItem
from .views import _cart_id


def counter(request):
    cart_count = 0
    if request and 'admin' in getattr(request, 'path', ''):
        return {}
    try:
        cart_id = _cart_id(request)
        if not cart_id:
            return dict(cart_count=0)
        cart = Cart.objects.filter(cart_id=cart_id)
        cart_items = CartItem.objects.all().filter(cart=cart[:1], is_active=True)
        for cart_item in cart_items:
            cart_count += cart_item.quantity
    except Exception:
        cart_count = 0
    return dict(cart_count=cart_count)
