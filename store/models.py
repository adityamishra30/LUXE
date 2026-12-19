from django.db import models
from django.db.models import Avg
from django.urls import reverse

from accounts.models import Account
from category.models import Category

# Create your models here.
class Product(models.Model):
    product_name = models.CharField(max_length=200, unique=True)
    slug = models.SlugField(max_length=200, unique=True)
    description = models.TextField(blank=True)
    price = models.IntegerField()
    image = models.ImageField(upload_to='photos/products', blank=True)
    stock = models.IntegerField()
    is_available = models.BooleanField(default=True)
    category = models.ForeignKey(Category, on_delete=models.CASCADE)
    modified_date = models.DateTimeField(auto_now=True)
    created_date = models.DateTimeField(auto_now_add=True)

    def get_url(self):
        return reverse('products_details', args=[self.category.slug, self.slug])

    def average_review(self):
        avg = self.reviews.filter(status=True).aggregate(average=Avg('rating'))['average']
        return round(float(avg), 1) if avg is not None else 0.0

    def review_count(self):
        return self.reviews.filter(status=True).count()

    def __str__(self):
        return self.product_name


class WishlistItem(models.Model):
    user = models.ForeignKey(Account, on_delete=models.CASCADE, related_name='wishlist_items')
    product = models.ForeignKey(Product, on_delete=models.CASCADE, related_name='wishlisted_by')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ('user', 'product')
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.user.email} -> {self.product.product_name}"


class ReviewRating(models.Model):
    product = models.ForeignKey(Product, on_delete=models.CASCADE, related_name='reviews')
    user = models.ForeignKey(Account, on_delete=models.CASCADE, related_name='reviews')
    subject = models.CharField(max_length=100, blank=True)
    review = models.TextField(max_length=1000, blank=True)
    rating = models.PositiveSmallIntegerField()
    ip = models.CharField(max_length=45, blank=True)
    status = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        unique_together = ('user', 'product')
        ordering = ['-updated_at']

    def __str__(self):
        return f"{self.product.product_name} ({self.rating}/5) by {self.user.email}"