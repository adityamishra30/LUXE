from django.urls import path
from . import views

urlpatterns = [
    path('', views.store, name='store'),
    path('category/<slug:category_slug>/', views.store, name='products_by_category'),
    path('category/<slug:category_slug>/product/<slug:product_slug>/', views.product_details, name='products_details'),
    path('wishlist/toggle/<int:product_id>/', views.toggle_wishlist, name='toggle_wishlist'),
    path('review/<int:product_id>/', views.submit_review, name='submit_review'),
    path('search/', views.search, name='search'),
]
