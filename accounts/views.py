from django.contrib import auth, messages
from django.contrib.auth import update_session_auth_hash
from django.shortcuts import redirect, render
from django.utils.http import url_has_allowed_host_and_scheme

from cart.views import merge_guest_cart_to_user
from orders.models import Order

from .forms import RegistrationForm
from .models import Account


def register(request):
    if request.user.is_authenticated:
        return redirect('profile')

    if request.method == 'POST':
        form = RegistrationForm(request.POST)
        if form.is_valid():
            first_name = form.cleaned_data['first_name']
            last_name = form.cleaned_data['last_name']
            phone = form.cleaned_data['phone']
            email = form.cleaned_data['email']
            password = form.cleaned_data['password']
            username = email.split('@')[0]

            # Ensure unique username when email local parts collide
            base_username = username
            suffix = 1
            while Account.objects.filter(username=username).exists():
                username = f'{base_username}{suffix}'
                suffix += 1

            user = Account.objects.create_user(
                first_name=first_name,
                last_name=last_name,
                email=email,
                username=username,
                password=password,
            )
            user.phone = phone
            user.save()
            messages.success(request, 'Registration successful! You can now log in.')
            return redirect('login')
        else:
            for field, errors in form.errors.items():
                for error in errors:
                    messages.error(request, f'{error}')
    else:
        form = RegistrationForm()

    context = {
        'form': form,
    }
    return render(request, 'accounts/register.html', context)


def login(request):
    if request.user.is_authenticated:
        return redirect('profile')

    next_url = request.GET.get('next') or request.POST.get('next') or ''

    if request.method == 'POST':
        email = request.POST.get('email', '').strip()
        password = request.POST.get('password', '')
        remember_me = request.POST.get('remember_me')

        user = auth.authenticate(request, email=email, password=password)
        if user is not None:
            # Capture guest cart key & promo code before auth.login cycles the session
            guest_cart_id = request.session.session_key
            promo_code = request.session.get('promo_code')

            merge_guest_cart_to_user(guest_cart_id, user)
            auth.login(request, user)

            if promo_code:
                request.session['promo_code'] = promo_code
            if not remember_me:
                request.session.set_expiry(0)

            messages.success(request, f'Welcome back, {user.first_name or user.username}!')
            if next_url and url_has_allowed_host_and_scheme(next_url, allowed_hosts={request.get_host()}):
                return redirect(next_url)
            return redirect('profile')
        else:
            messages.error(request, 'Invalid email or password.')

    return render(request, 'accounts/login.html', {'next': next_url})


def logout(request):
    auth.logout(request)
    messages.success(request, 'You have been signed out.')
    return redirect('login')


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
