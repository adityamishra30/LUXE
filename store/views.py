from django.contrib.auth import password_validation
from django.http import HttpResponse
from django.shortcuts import render, get_object_or_404
from store.models import Product
from category.models import Category
from django.core.paginator import Paginator
from django.db.models import Q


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
    context = {
        'single_product': single_product,
    }
    return render(request, 'store/product_detail.html', context)


def search(request):
    keyword = request.GET.get('keyword', '').strip()
    products = Product.objects.none()
    product_count = 0
    if keyword:
        products = Product.objects.order_by('-created_date').filter(
            Q(description__icontains=keyword) | Q(product_name__icontains=keyword),
            is_available=True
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