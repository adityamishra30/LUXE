from django.test import TestCase
from django.urls import reverse

from accounts.models import Account, Address
from category.models import Category

from .models import Product, ReviewRating, WishlistItem


class StoreFeaturesTests(TestCase):
    def setUp(self):
        self.user = Account.objects.create_user(
            first_name='Clara',
            last_name='Lee',
            username='clara',
            email='clara@example.com',
            password='password123',
        )
        self.category = Category.objects.create(category_name='Accessories', slug='accessories')
        self.product = Product.objects.create(
            product_name='Silk Scarf',
            slug='silk-scarf',
            price=80,
            stock=5,
            category=self.category,
        )

    def test_wishlist_toggle_and_profile_display(self):
        self.client.force_login(self.user)
        url = reverse('toggle_wishlist', args=[self.product.id])

        # Add to wishlist
        self.client.post(url)
        self.assertTrue(WishlistItem.objects.filter(user=self.user, product=self.product).exists())

        # Shows in profile
        resp = self.client.get(reverse('profile'))
        self.assertContains(resp, 'Silk Scarf')

        # Remove from wishlist
        self.client.post(url)
        self.assertFalse(WishlistItem.objects.filter(user=self.user, product=self.product).exists())

    def test_submit_and_update_review(self):
        self.client.force_login(self.user)
        url = reverse('submit_review', args=[self.product.id])

        # Create review
        self.client.post(url, {'rating': 4, 'subject': 'Lovely', 'review': 'Very soft fabric.'})
        self.assertEqual(self.product.review_count(), 1)
        self.assertEqual(self.product.average_review(), 4.0)

        # Update existing review
        self.client.post(url, {'rating': 5, 'subject': 'Even better', 'review': 'Obsessed with it.'})
        self.assertEqual(self.product.review_count(), 1)
        self.assertEqual(self.product.average_review(), 5.0)
        self.assertEqual(ReviewRating.objects.get(user=self.user, product=self.product).subject, 'Even better')

        # Displayed on product detail
        resp = self.client.get(self.product.get_url())
        self.assertContains(resp, 'Even better')

    def test_saved_addresses_crud_and_checkout_prefill(self):
        self.client.force_login(self.user)

        # Add first address (auto-default)
        self.client.post(reverse('profile'), {
            'action_type': 'add_address',
            'label': 'Home',
            'address_line_1': '10 Oak St',
            'city': 'Austin',
            'state': 'TX',
            'country': 'USA',
            'postal_code': '78701',
        })
        addr1 = Address.objects.get(user=self.user, label='Home')
        self.assertTrue(addr1.is_default)

        # Add product & check checkout pre-fills address
        self.client.get(reverse('add_cart', args=[self.product.id]))
        checkout_resp = self.client.get(reverse('checkout'))
        self.assertContains(checkout_resp, '10 Oak St')

        # Add second address as default
        self.client.post(reverse('profile'), {
            'action_type': 'add_address',
            'label': 'Office',
            'address_line_1': '200 Pine Ave',
            'city': 'Austin',
            'state': 'TX',
            'country': 'USA',
            'is_default': 'on',
        })
        addr1.refresh_from_db()
        addr2 = Address.objects.get(user=self.user, label='Office')
        self.assertFalse(addr1.is_default)
        self.assertTrue(addr2.is_default)

        # Delete default promotes remaining address
        self.client.post(reverse('delete_address', args=[addr2.id]))
        addr1.refresh_from_db()
        self.assertTrue(addr1.is_default)
