from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect, render
from django.utils.http import url_has_allowed_host_and_scheme

from category.models import Category
from orders.models import OrderProduct

from .models import Product, ReviewRating, WishlistItem


def store(request, category_slug=None):
    categories = None
    products = None

    if category_slug is not None:
        categories = get_object_or_404(Category, slug=category_slug)
        products = Product.objects.filter(category=categories, is_available=True)
    else:
        products = Product.objects.filter(is_available=True)

    # Price range filtering
    min_price = request.GET.get('min_price')
    max_price = request.GET.get('max_price')
    if min_price and min_price.isdigit():
        products = products.filter(price__gte=int(min_price))
    if max_price and max_price.isdigit():
        products = products.filter(price__lte=int(max_price))

    # Sorting
    selected_sort = request.GET.get('sort', 'newest')
    if selected_sort == 'price_asc':
        products = products.order_by('price')
    elif selected_sort == 'price_desc':
        products = products.order_by('-price')
    elif selected_sort == 'name_asc':
        products = products.order_by('product_name')
    else:
        products = products.order_by('-created_date')

    product_count = products.count()
    paginator = Paginator(products, 6)
    page = request.GET.get('page')
    paged_products = paginator.get_page(page)

    latest_product = Product.objects.filter(is_available=True).order_by('-created_date').first()

    context = {
        'products': paged_products,
        'product_count': product_count,
        'selected_category': categories,
        'latest_product_id': latest_product.id if latest_product else None,
        'selected_sort': selected_sort,
        'min_price': min_price or '',
        'max_price': max_price or '',
    }
    return render(request, 'store/store.html', context)


def product_details(request, category_slug, product_slug):
    single_product = get_object_or_404(Product, category__slug=category_slug, slug=product_slug)
    reviews = single_product.reviews.filter(status=True).select_related('user')
    avg_rating = single_product.average_review()
    review_count = single_product.review_count()

    in_wishlist = False
    user_review = None
    has_purchased = False
    if request.user.is_authenticated:
        in_wishlist = WishlistItem.objects.filter(user=request.user, product=single_product).exists()
        user_review = ReviewRating.objects.filter(user=request.user, product=single_product).first()
        has_purchased = OrderProduct.objects.filter(
            user=request.user,
            product=single_product,
            ordered=True,
        ).exists()

    context = {
        'single_product': single_product,
        'reviews': reviews,
        'avg_rating': avg_rating,
        'review_count': review_count,
        'in_wishlist': in_wishlist,
        'user_review': user_review,
        'has_purchased': has_purchased,
    }
    return render(request, 'store/product_detail.html', context)


@login_required(login_url='login')
def toggle_wishlist(request, product_id):
    product = get_object_or_404(Product, id=product_id)
    item, created = WishlistItem.objects.get_or_create(user=request.user, product=product)
    if created:
        messages.success(request, f'{product.product_name} saved to your wishlist.')
    else:
        item.delete()
        messages.info(request, f'{product.product_name} removed from your wishlist.')

    next_url = request.POST.get('next') or request.GET.get('next') or request.META.get('HTTP_REFERER') or ''
    if next_url and url_has_allowed_host_and_scheme(next_url, allowed_hosts={request.get_host()}):
        return redirect(next_url)
    return redirect(product.get_url())


@login_required(login_url='login')
def submit_review(request, product_id):
    product = get_object_or_404(Product, id=product_id)
    if request.method == 'POST':
        try:
            rating = int(request.POST.get('rating', 0))
        except (TypeError, ValueError):
            rating = 0
        subject = request.POST.get('subject', '').strip()[:100]
        review_text = request.POST.get('review', '').strip()[:1000]

        if rating < 1 or rating > 5:
            messages.error(request, 'Please select a star rating between 1 and 5.')
            return redirect(product.get_url())

        _, created = ReviewRating.objects.update_or_create(
            user=request.user,
            product=product,
            defaults={
                'rating': rating,
                'subject': subject,
                'review': review_text,
                'ip': request.META.get('REMOTE_ADDR', ''),
                'status': True,
            },
        )
        if created:
            messages.success(request, 'Thank you! Your review has been submitted.')
        else:
            messages.success(request, 'Your review has been updated.')

    return redirect(product.get_url())


def search(request):
    keyword = request.GET.get('keyword', '').strip()
    products = Product.objects.none()
    product_count = 0
    if keyword:
        products = Product.objects.order_by('-created_date').filter(
            Q(description__icontains=keyword) | Q(product_name__icontains=keyword),
            is_available=True,
        )
        product_count = products.count()

    paginator = Paginator(products, 6)
    page = request.GET.get('page')
    paged_products = paginator.get_page(page)

    context = {
        'products': paged_products,
        'product_count': product_count,
        'keyword': keyword,
    }
    return render(request, 'store/store.html', context)
