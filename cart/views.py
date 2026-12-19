from django.contrib import messages
from django.core.exceptions import ObjectDoesNotExist
from django.shortcuts import get_object_or_404, redirect, render

from store.models import Product

from .models import Cart, CartItem

FLAT_SHIPPING = 15.00
TAX_RATE = 0.09
PROMO_CODES = {
    'LUXE10': 0.10,
    'SAVE10': 0.10,
    'LUXE20': 0.20,
    'VIP20': 0.20,
}


def _cart_id(request):
    session = getattr(request, 'session', None)
    if session is None:
        return ''
    cart = getattr(session, 'session_key', None)
    if not cart:
        if hasattr(session, 'create'):
            session.create()
            cart = getattr(session, 'session_key', '')
        else:
            cart = ''
    return cart


def get_cart_items(request):
    if getattr(request, 'user', None) and request.user.is_authenticated:
        return list(
            CartItem.objects.filter(user=request.user, is_active=True)
            .select_related('product', 'product__category')
        )
    try:
        cart_id = _cart_id(request)
        if not cart_id:
            return []
        cart = Cart.objects.get(cart_id=cart_id)
        return list(
            CartItem.objects.filter(cart=cart, is_active=True)
            .select_related('product', 'product__category')
        )
    except ObjectDoesNotExist:
        return []


def get_cart_summary(request):
    cart_items = get_cart_items(request)
    total = 0
    quantity = 0
    tax = 0.0
    shipping = 0.0
    discount = 0.0
    grand_total = 0.0

    for cart_item in cart_items:
        total += cart_item.product.price * cart_item.quantity
        quantity += cart_item.quantity

    session = getattr(request, 'session', None)
    promo_code = session.get('promo_code', '') if session is not None else ''
    rate = PROMO_CODES.get(promo_code, 0.0)
    if not rate and promo_code and session is not None:
        session.pop('promo_code', None)
        promo_code = ''

    if total > 0:
        shipping = FLAT_SHIPPING
        discount = round(total * rate, 2) if rate else 0.0
        taxable_amount = max(0.0, total - discount)
        tax = round(taxable_amount * TAX_RATE, 2)
        grand_total = round(max(0.0, taxable_amount + shipping + tax), 2)
    elif promo_code and session is not None:
        session.pop('promo_code', None)
        promo_code = ''

    return {
        'cart_items': cart_items,
        'total': total,
        'quantity': quantity,
        'tax': tax,
        'shipping': shipping,
        'promo_code': promo_code,
        'discount': discount,
        'grand_total': grand_total,
    }


def merge_guest_cart_to_user(guest_cart_id, user):
    """Merge session cart items into the authenticated user's persistent cart."""
    if not guest_cart_id:
        return
    try:
        guest_cart = Cart.objects.get(cart_id=guest_cart_id)
    except Cart.DoesNotExist:
        return

    guest_items = CartItem.objects.filter(cart=guest_cart, is_active=True).select_related('product')
    for guest_item in guest_items:
        product = guest_item.product
        if product.stock <= 0:
            guest_item.delete()
            continue

        existing = CartItem.objects.filter(user=user, product=product).first()
        if existing:
            new_qty = min(existing.quantity + guest_item.quantity, product.stock)
            existing.quantity = new_qty
            existing.is_active = True
            existing.save(update_fields=['quantity', 'is_active'])
            guest_item.delete()
        else:
            guest_item.user = user
            guest_item.cart = None
            guest_item.quantity = min(guest_item.quantity, product.stock)
            guest_item.save(update_fields=['user', 'cart', 'quantity'])


def add_cart(request, product_id):
    product = get_object_or_404(Product, id=product_id)

    if product.stock <= 0:
        messages.error(request, f'Sorry, {product.product_name} is currently out of stock.')
        return redirect('cart')

    if request.user.is_authenticated:
        cart_item, created = CartItem.objects.get_or_create(
            product=product,
            user=request.user,
            defaults={'quantity': 1, 'is_active': True},
        )
        if not created:
            if cart_item.quantity >= product.stock:
                messages.warning(
                    request,
                    f'Only {product.stock} unit{"s" if product.stock != 1 else ""} of {product.product_name} available in stock.',
                )
            else:
                cart_item.quantity += 1
                cart_item.is_active = True
                cart_item.save(update_fields=['quantity', 'is_active'])
    else:
        cart, _ = Cart.objects.get_or_create(cart_id=_cart_id(request))
        cart_item, created = CartItem.objects.get_or_create(
            product=product,
            cart=cart,
            defaults={'quantity': 1, 'is_active': True},
        )
        if not created:
            if cart_item.quantity >= product.stock:
                messages.warning(
                    request,
                    f'Only {product.stock} unit{"s" if product.stock != 1 else ""} of {product.product_name} available in stock.',
                )
            else:
                cart_item.quantity += 1
                cart_item.is_active = True
                cart_item.save(update_fields=['quantity', 'is_active'])

    return redirect('cart')


def remove_cart(request, product_id):
    product = get_object_or_404(Product, id=product_id)
    try:
        if request.user.is_authenticated:
            cart_item = CartItem.objects.get(product=product, user=request.user)
        else:
            cart = Cart.objects.get(cart_id=_cart_id(request))
            cart_item = CartItem.objects.get(product=product, cart=cart)

        if cart_item.quantity > 1:
            cart_item.quantity -= 1
            cart_item.save(update_fields=['quantity'])
        else:
            cart_item.delete()
    except (Cart.DoesNotExist, CartItem.DoesNotExist):
        pass
    return redirect('cart')


def remove_cart_item(request, product_id):
    product = get_object_or_404(Product, id=product_id)
    try:
        if request.user.is_authenticated:
            cart_item = CartItem.objects.get(product=product, user=request.user)
        else:
            cart = Cart.objects.get(cart_id=_cart_id(request))
            cart_item = CartItem.objects.get(product=product, cart=cart)
        cart_item.delete()
    except (Cart.DoesNotExist, CartItem.DoesNotExist):
        pass
    return redirect('cart')


def apply_promo(request):
    if request.method == 'POST':
        code = request.POST.get('promo_code', '').strip().upper()
        if not code:
            messages.error(request, 'Please enter a promo code.')
        elif code not in PROMO_CODES:
            messages.error(request, f'"{code}" is not a valid promo code.')
        else:
            request.session['promo_code'] = code
            pct = int(PROMO_CODES[code] * 100)
            messages.success(request, f'Promo code {code} applied ({pct}% off)!')
    return redirect('cart')


def remove_promo(request):
    if request.session.pop('promo_code', None):
        messages.info(request, 'Promo code removed.')
    return redirect('cart')


def cart(request):
    context = get_cart_summary(request)
    return render(request, 'store/cart.html', context)
