import datetime
import uuid

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import ObjectDoesNotExist
from django.db import transaction
from django.shortcuts import get_object_or_404, redirect, render

from cart.models import Cart, CartItem
from cart.views import _cart_id
from store.models import Product

from .forms import OrderForm
from .models import Order, OrderProduct, Payment

FLAT_SHIPPING = 15.00
TAX_RATE = 0.09


def _get_cart_summary(request):
    cart_items = []
    total = 0
    quantity = 0
    tax = 0
    shipping = 0
    grand_total = 0
    try:
        cart = Cart.objects.get(cart_id=_cart_id(request))
        cart_items = list(CartItem.objects.filter(cart=cart, is_active=True).select_related('product', 'product__category'))
        for item in cart_items:
            total += item.product.price * item.quantity
            quantity += item.quantity
        if total > 0:
            shipping = FLAT_SHIPPING
            tax = round(total * TAX_RATE, 2)
            grand_total = round(total + shipping + tax, 2)
    except ObjectDoesNotExist:
        pass
    return cart_items, total, quantity, tax, shipping, grand_total


@login_required(login_url='login')
def checkout(request):
    cart_items, total, quantity, tax, shipping, grand_total = _get_cart_summary(request)
    if not cart_items:
        messages.info(request, 'Your cart is empty. Add items before checking out.')
        return redirect('store')

    initial = {
        'first_name': request.user.first_name,
        'last_name': request.user.last_name,
        'email': request.user.email,
        'phone': request.user.phone,
    }
    form = OrderForm(initial=initial)

    context = {
        'form': form,
        'cart_items': cart_items,
        'total': total,
        'quantity': quantity,
        'tax': tax,
        'shipping': shipping,
        'grand_total': grand_total,
    }
    return render(request, 'orders/checkout.html', context)


@login_required(login_url='login')
def place_order(request):
    if request.method != 'POST':
        return redirect('checkout')

    cart_items, total, quantity, tax, shipping, grand_total = _get_cart_summary(request)
    if not cart_items:
        messages.info(request, 'Your cart is empty.')
        return redirect('store')

    form = OrderForm(request.POST)
    if not form.is_valid():
        messages.error(request, 'Please fill in all required shipping details.')
        context = {
            'form': form,
            'cart_items': cart_items,
            'total': total,
            'quantity': quantity,
            'tax': tax,
            'shipping': shipping,
            'grand_total': grand_total,
        }
        return render(request, 'orders/checkout.html', context)

    order = form.save(commit=False)
    order.user = request.user
    order.order_total = grand_total
    order.tax = tax
    order.shipping = shipping
    order.ip = request.META.get('REMOTE_ADDR', '')
    current_date = datetime.date.today().strftime('%Y%m%d')
    order.order_number = f"LX-{current_date}-{uuid.uuid4().hex[:6].upper()}"
    order.save()

    return redirect('payment', order_number=order.order_number)


@login_required(login_url='login')
def payment(request, order_number):
    order = get_object_or_404(Order, user=request.user, order_number=order_number)
    if order.is_ordered:
        return redirect('order_complete', order_number=order.order_number)

    cart_items, total, quantity, tax, shipping, grand_total = _get_cart_summary(request)
    if not cart_items:
        messages.info(request, 'Your cart is empty.')
        return redirect('store')

    if request.method == 'POST':
        payment_method = request.POST.get('payment_method', 'Card')
        if payment_method not in ('Card', 'UPI', 'Cash on Delivery'):
            payment_method = 'Card'

        with transaction.atomic():
            # Verify stock availability before confirming
            for item in cart_items:
                product = Product.objects.select_for_update().get(pk=item.product_id)
                if product.stock < item.quantity:
                    messages.error(
                        request,
                        f'Sorry, only {product.stock} left in stock for {product.product_name}.',
                    )
                    return redirect('cart')

            # Record payment
            pay_status = 'Pending (COD)' if payment_method == 'Cash on Delivery' else 'Completed'
            payment_obj = Payment.objects.create(
                user=request.user,
                payment_id=f"PAY-{uuid.uuid4().hex[:10].upper()}",
                payment_method=payment_method,
                amount_paid=f"{grand_total:.2f}",
                status=pay_status,
            )

            # Confirm order
            order.payment = payment_obj
            order.order_total = grand_total
            order.tax = tax
            order.shipping = shipping
            order.is_ordered = True
            order.status = 'Accepted'
            order.save()

            # Create order products and deduct stock
            for item in cart_items:
                OrderProduct.objects.create(
                    order=order,
                    payment=payment_obj,
                    user=request.user,
                    product=item.product,
                    quantity=item.quantity,
                    product_price=item.product.price,
                    ordered=True,
                )
                product = Product.objects.get(pk=item.product_id)
                product.stock = max(0, product.stock - item.quantity)
                product.save(update_fields=['stock'])

            # Clear cart items for this session
            cart = Cart.objects.get(cart_id=_cart_id(request))
            CartItem.objects.filter(cart=cart).delete()

        messages.success(request, f'Order {order.order_number} placed successfully!')
        return redirect('order_complete', order_number=order.order_number)

    context = {
        'order': order,
        'cart_items': cart_items,
        'total': total,
        'quantity': quantity,
        'tax': tax,
        'shipping': shipping,
        'grand_total': grand_total,
    }
    return render(request, 'orders/payment.html', context)


@login_required(login_url='login')
def order_complete(request, order_number):
    order = get_object_or_404(Order, user=request.user, order_number=order_number, is_ordered=True)
    order_products = order.items.select_related('product', 'product__category').all()
    subtotal = order.subtotal()

    context = {
        'order': order,
        'order_products': order_products,
        'subtotal': subtotal,
    }
    return render(request, 'orders/order_complete.html', context)


@login_required(login_url='login')
def order_detail(request, order_number):
    order = get_object_or_404(Order, user=request.user, order_number=order_number, is_ordered=True)
    order_products = order.items.select_related('product', 'product__category').all()
    subtotal = order.subtotal()

    context = {
        'order': order,
        'order_products': order_products,
        'subtotal': subtotal,
    }
    return render(request, 'orders/order_detail.html', context)
