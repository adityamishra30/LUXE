from django.urls import path
from . import views

urlpatterns = [
    path('checkout/', views.checkout, name='checkout'),
    path('place_order/', views.place_order, name='place_order'),
    path('payment/<str:order_number>/', views.payment, name='payment'),
    path('order_complete/<str:order_number>/', views.order_complete, name='order_complete'),
    path('order/<str:order_number>/', views.order_detail, name='order_detail'),
]
