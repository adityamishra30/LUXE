from django.shortcuts import render, get_object_or_404
from store.models import Product
from category.models import Category
from django.core.paginator import Paginator


def store(request, category_slug=None):
    categories = None
    products = None

    if category_slug != None:
        categories = get_object_or_404(Category, slug=category_slug)
        products = Product.objects.filter(category=categories, is_available=True).order_by('-created_date')
    else:
        products = Product.objects.filter(is_available=True).order_by('-created_date')

    paginator = Paginator(products, 6)
    page = request.GET.get('page')
    paged_products = paginator.get_page(page)
    product_count = products.count()

    latest_product = Product.objects.filter(is_available=True).order_by('-created_date').first()

    context = {
        'products': paged_products,
        'product_count': product_count,
        'selected_category': categories,
        'latest_product_id': latest_product.id if latest_product else None,
    }
    return render(request, 'store/store.html', context)


def product_details(request, category_slug, product_slug):
    single_product = get_object_or_404(Product, category__slug=category_slug, slug=product_slug)
    context = {
        'single_product': single_product,
    }
    return render(request, 'store/product_detail.html', context)