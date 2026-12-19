from django.test import TestCase
from django.urls import reverse

from accounts.models import Account
from cart.models import CartItem
from category.models import Category
from store.models import Product

from .models import Order, OrderProduct, Payment


class OrderFlowTests(TestCase):
    def setUp(self):
        self.user = Account.objects.create_user(
            first_name='Alice',
            last_name='Smith',
            username='alice',
            email='alice@example.com',
            password='securepassword123',
        )
        self.user.phone = '1234567890'
        self.user.save()

        self.category = Category.objects.create(
            category_name='Watches',
            slug='watches',
        )
        self.product = Product.objects.create(
            product_name='LUXE Emerald Watch',
            slug='luxe-emerald-watch',
            price=100,
            stock=10,
            category=self.category,
        )

    def _add_product_to_cart(self):
        self.client.get(reverse('add_cart', args=[self.product.id]))

    def test_checkout_redirects_anonymous_user(self):
        response = self.client.get(reverse('checkout'))
        self.assertEqual(response.status_code, 302)
        self.assertIn(reverse('login'), response.url)

    def test_checkout_redirects_when_cart_empty(self):
        self.client.force_login(self.user)
        response = self.client.get(reverse('checkout'))
        self.assertEqual(response.status_code, 302)
        self.assertEqual(response.url, reverse('store'))

    def test_full_checkout_payment_with_promo_and_profile_history(self):
        self.client.force_login(self.user)
        self._add_product_to_cart()

        # Apply server-side promo code (10% off $100 = $10 discount)
        promo_resp = self.client.post(reverse('apply_promo'), {'promo_code': 'LUXE10'})
        self.assertEqual(promo_resp.status_code, 302)

        # Checkout page renders with cart summary & promo
        resp = self.client.get(reverse('checkout'))
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, 'LUXE Emerald Watch')
        self.assertContains(resp, 'LUXE10')

        # Place order: taxable = 90, tax = 8.10, shipping = 15.00, total = 113.10
        resp = self.client.post(reverse('place_order'), {
            'first_name': 'Alice',
            'last_name': 'Smith',
            'email': 'alice@example.com',
            'phone': '1234567890',
            'address_line_1': '123 Main St',
            'address_line_2': 'Apt 4B',
            'city': 'New York',
            'state': 'NY',
            'country': 'USA',
            'postal_code': '10001',
            'order_note': 'Leave at door',
        })
        self.assertEqual(resp.status_code, 302)
        order = Order.objects.get(user=self.user)
        self.assertFalse(order.is_ordered)
        self.assertEqual(order.promo_code, 'LUXE10')
        self.assertEqual(order.discount, 10.0)
        self.assertEqual(order.order_total, 113.1)

        # Payment page renders
        pay_url = reverse('payment', args=[order.order_number])
        resp = self.client.get(pay_url)
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, order.order_number)

        # Submit payment
        resp = self.client.post(pay_url, {'payment_method': 'Card'})
        self.assertEqual(resp.status_code, 302)
        self.assertEqual(resp.url, reverse('order_complete', args=[order.order_number]))

        order.refresh_from_db()
        self.product.refresh_from_db()

        self.assertTrue(order.is_ordered)
        self.assertEqual(order.status, 'Accepted')
        self.assertEqual(Payment.objects.filter(user=self.user).count(), 1)
        self.assertEqual(OrderProduct.objects.filter(order=order).count(), 1)
        self.assertEqual(self.product.stock, 9)
        self.assertEqual(CartItem.objects.filter(user=self.user).count(), 0)
        self.assertNotIn('promo_code', self.client.session)

        # Order complete and order detail pages render
        complete_resp = self.client.get(reverse('order_complete', args=[order.order_number]))
        self.assertEqual(complete_resp.status_code, 200)
        self.assertContains(complete_resp, order.order_number)

        detail_resp = self.client.get(reverse('order_detail', args=[order.order_number]))
        self.assertEqual(detail_resp.status_code, 200)
        self.assertContains(detail_resp, 'LUXE Emerald Watch')

        # Profile page shows real order history
        profile_resp = self.client.get(reverse('profile'))
        self.assertEqual(profile_resp.status_code, 200)
        self.assertContains(profile_resp, order.order_number)
