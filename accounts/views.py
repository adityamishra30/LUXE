from django.shortcuts import render, redirect
from django.contrib import messages
from .forms import RegistrationForm
from .models import Account

def register(request):
    if request.method == 'POST':
        form = RegistrationForm(request.POST)
        if form.is_valid():
            first_name = form.cleaned_data['first_name']
            last_name = form.cleaned_data['last_name']
            phone = form.cleaned_data['phone']
            email = form.cleaned_data['email']
            password = form.cleaned_data['password']
            username = email.split("@")[0]
            
            user = Account.objects.create_user(
                first_name=first_name,
                last_name=last_name,
                email=email,
                username=username,
                password=password
            )
            user.phone = phone
            user.save()
            messages.success(request, 'Registration successful! You can now log in.')
            return redirect('login')
        else:
            for field, errors in form.errors.items():
                for error in errors:
                    messages.error(request, f"{error}")
    else:
        form = RegistrationForm()

    context = {
        'form': form,
    }
    return render(request, 'accounts/register.html', context)

def login(request):
    return render(request, 'accounts/login.html')

def logout(request):
    return render(request, 'accounts/logout.html')

from django.contrib.auth.decorators import login_required
from django.contrib.auth import update_session_auth_hash
from orders.models import Order

def profile(request):
    if not request.user.is_authenticated:
        messages.info(request, 'Please log in to access your profile.')
        return redirect('login')

    if request.method == 'POST':
        action_type = request.POST.get('action_type')

        if action_type == 'update_profile':
            first_name = request.POST.get('first_name', '').strip()
            last_name = request.POST.get('last_name', '').strip()
            phone = request.POST.get('phone', '').strip()
            username = request.POST.get('username', '').strip()

            user = request.user
            user.first_name = first_name
            user.last_name = last_name
            user.phone = phone

            if username and username != user.username:
                if Account.objects.filter(username=username).exclude(pk=user.pk).exists():
                    messages.error(request, 'Username is already taken by another account.')
                else:
                    user.username = username
                    messages.success(request, 'Profile and username updated successfully!')
                    user.save()
            else:
                user.save()
                messages.success(request, 'Profile details updated successfully!')

            return redirect('profile')

        elif action_type == 'change_password':
            current_password = request.POST.get('current_password', '')
            new_password = request.POST.get('new_password', '')
            confirm_password = request.POST.get('confirm_password', '')

            user = request.user
            if not user.check_password(current_password):
                messages.error(request, 'Current password entered is incorrect.')
            elif new_password != confirm_password:
                messages.error(request, 'New passwords do not match.')
            elif len(new_password) < 6:
                messages.error(request, 'New password must be at least 6 characters long.')
            else:
                user.set_password(new_password)
                user.save()
                update_session_auth_hash(request, user)
                messages.success(request, 'Password changed successfully!')
            return redirect('profile')

    orders = Order.objects.filter(user=request.user, is_ordered=True).prefetch_related('items__product').order_by('-created_at')
    orders_count = orders.count()
    in_transit_count = orders.filter(status__in=['Accepted', 'Shipped']).count()
    context = {
        'orders': orders,
        'orders_count': orders_count,
        'in_transit_count': in_transit_count,
    }
    return render(request, 'accounts/profile.html', context)