from django.test import TestCase
from django.urls import reverse

from accounts.models import Account
from cart.models import CartItem
from category.models import Category
from store.models import Product


class AuthAndCartMergeTests(TestCase):
    def setUp(self):
        self.user = Account.objects.create_user(
            first_name='Bob',
            last_name='Jones',
            username='bob',
            email='bob@example.com',
            password='password123',
        )
        self.category = Category.objects.create(category_name='Bags', slug='bags')
        self.product = Product.objects.create(
            product_name='Velvet Tote',
            slug='velvet-tote',
            price=200,
            stock=3,
            category=self.category,
        )

    def test_login_invalid_credentials_fails(self):
        resp = self.client.post(reverse('login'), {
            'email': 'bob@example.com',
            'password': 'wrongpassword',
        })
        self.assertEqual(resp.status_code, 200)
        self.assertFalse(resp.wsgi_request.user.is_authenticated)

    def test_login_merges_guest_cart_and_logout(self):
        # Add 2 items as guest
        self.client.get(reverse('add_cart', args=[self.product.id]))
        self.client.get(reverse('add_cart', args=[self.product.id]))

        # Login with next=/orders/checkout/
        resp = self.client.post(reverse('login'), {
            'email': 'bob@example.com',
            'password': 'password123',
            'next': reverse('checkout'),
        })
        self.assertEqual(resp.status_code, 302)
        self.assertEqual(resp.url, reverse('checkout'))

        # Guest items are now owned by user
        items = CartItem.objects.filter(user=self.user, product=self.product)
        self.assertEqual(items.count(), 1)
        self.assertEqual(items.first().quantity, 2)

        # Logout clears authentication
        logout_resp = self.client.get(reverse('logout'))
        self.assertEqual(logout_resp.status_code, 302)
        self.assertEqual(logout_resp.url, reverse('login'))

    def test_add_cart_respects_stock_limit(self):
        self.client.force_login(self.user)
        for _ in range(5):  # stock is only 3
            self.client.get(reverse('add_cart', args=[self.product.id]))
        item = CartItem.objects.get(user=self.user, product=self.product)
        self.assertEqual(item.quantity, 3)

    def test_promo_apply_and_remove(self):
        self.client.force_login(self.user)
        self.client.get(reverse('add_cart', args=[self.product.id]))

        # Invalid promo rejected
        self.client.post(reverse('apply_promo'), {'promo_code': 'FAKE99'})
        self.assertNotIn('promo_code', self.client.session)

        # Valid promo stored in session
        self.client.post(reverse('apply_promo'), {'promo_code': 'vip20'})
        self.assertEqual(self.client.session.get('promo_code'), 'VIP20')

        # Remove promo clears session
        self.client.get(reverse('remove_promo'))
        self.assertNotIn('promo_code', self.client.session)
