import datetime
import uuid

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.shortcuts import get_object_or_404, redirect, render

from cart.models import CartItem
from cart.views import get_cart_summary
from store.models import Product

from .forms import OrderForm
from .models import Order, OrderProduct, Payment


@login_required(login_url='login')
def checkout(request):
    summary = get_cart_summary(request)
    if not summary['cart_items']:
        messages.info(request, 'Your cart is empty. Add items before checking out.')
        return redirect('store')

    default_address = request.user.addresses.filter(is_default=True).first()
    initial = {
        'first_name': request.user.first_name,
        'last_name': request.user.last_name,
        'email': request.user.email,
        'phone': (default_address.phone if default_address and default_address.phone else request.user.phone),
    }
    if default_address:
        initial.update({
            'address_line_1': default_address.address_line_1,
            'address_line_2': default_address.address_line_2,
            'city': default_address.city,
            'state': default_address.state,
            'country': default_address.country,
            'postal_code': default_address.postal_code,
        })
    form = OrderForm(initial=initial)

    context = {
        'form': form,
        **summary,
    }
    return render(request, 'orders/checkout.html', context)


@login_required(login_url='login')
def place_order(request):
    if request.method != 'POST':
        return redirect('checkout')

    summary = get_cart_summary(request)
    if not summary['cart_items']:
        messages.info(request, 'Your cart is empty.')
        return redirect('store')

    form = OrderForm(request.POST)
    if not form.is_valid():
        messages.error(request, 'Please fill in all required shipping details.')
        context = {
            'form': form,
            **summary,
        }
        return render(request, 'orders/checkout.html', context)

    order = form.save(commit=False)
    order.user = request.user
    order.order_total = summary['grand_total']
    order.tax = summary['tax']
    order.shipping = summary['shipping']
    order.discount = summary['discount']
    order.promo_code = summary['promo_code']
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

    summary = get_cart_summary(request)
    cart_items = summary['cart_items']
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
                amount_paid=f"{summary['grand_total']:.2f}",
                status=pay_status,
            )

            # Confirm order
            order.payment = payment_obj
            order.order_total = summary['grand_total']
            order.tax = summary['tax']
            order.shipping = summary['shipping']
            order.discount = summary['discount']
            order.promo_code = summary['promo_code']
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

            # Clear user's cart items and promo code
            CartItem.objects.filter(user=request.user).delete()
            request.session.pop('promo_code', None)

        messages.success(request, f'Order {order.order_number} placed successfully!')
        return redirect('order_complete', order_number=order.order_number)

    context = {
        'order': order,
        **summary,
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
