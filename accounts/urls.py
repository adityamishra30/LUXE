from django.urls import path
from . import views

urlpatterns = [
    path('register/', views.register, name='register'),
    path('login/', views.login, name='login'),
    path('logout/', views.logout, name='logout'),
    path('profile/', views.profile, name='profile'),
    path('address/default/<int:address_id>/', views.set_default_address, name='set_default_address'),
    path('address/delete/<int:address_id>/', views.delete_address, name='delete_address'),
]
