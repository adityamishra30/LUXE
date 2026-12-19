# LUXE — Django E-Commerce Store

A full-stack luxury retail e-commerce web application built with **Django 6.1**. LUXE includes a custom user account system, product catalog with category filtering and search, a session-based shopping cart, and a complete checkout & order management flow with simulated payments and order history tracking.

---

## Features

- **Storefront & Catalog**
  - Responsive homepage, product listing, category filtering, and keyword search.
  - Detailed product pages with pricing, descriptions, images, and stock availability.
- **Shopping Cart**
  - Session-based cart supporting add, increment, decrement, and remove actions.
  - Live navbar cart counter via context processor.
  - Automatic subtotal, flat-rate shipping (`$15.00`), tax (`9%`), and grand total calculation.
  - Client-side promo code preview in the cart UI.
- **Checkout & Orders**
  - Multi-step checkout: shipping address form → order review & payment → confirmation receipt.
  - Simulated payment methods: **Credit / Debit Card**, **UPI**, and **Cash on Delivery**.
  - Atomic order confirmation with stock validation, automatic `Product.stock` deduction, and cart clearing.
  - Order detail page with a visual status stepper (`Confirmed` → `Accepted` → `Shipped` → `Delivered`).
  - Django Admin integration for orders (with inline order items) and payments.
- **Accounts & Profile**
  - Custom `Account` model using email as the primary login field.
  - User registration, profile editing (name, username, phone), and password change.
  - Dynamic **Orders & History** tab in the user profile displaying real order records and counts.

---

## Tech Stack

- **Backend:** Python, Django 6.1
- **Database:** SQLite (default development database)
- **Frontend:** Django Templates, Tailwind CSS classes, Material Symbols, HTML5 / CSS3 / JavaScript
- **Testing:** Django `TestCase`

---

## Project Structure

```text
LUXE/
├── accounts/          # Custom Account model, registration, profile, password management
├── cart/              # Session-based Cart & CartItem models, views, context processor
├── category/          # Category model & navigation context processor
├── orders/            # Payment, Order, OrderProduct models, checkout & order history views
├── store/             # Product model, store listing, category filter, detail & search views
├── e_commerce/        # Project settings, root URLs, WSGI/ASGI config, static assets
├── templates/         # HTML templates organized by app (accounts, includes, orders, store)
├── media/             # Uploaded product images (ignored in git)
└── manage.py          # Django management entry point
```

---

## Getting Started

### 1. Clone the repository

```bash
git clone https://github.com/adityamishra30/LUXE.git
cd LUXE
```

### 2. Create and activate a virtual environment

**Windows (PowerShell):**
```powershell
python -m venv env
.\env\Scripts\Activate.ps1
```

**macOS / Linux:**
```bash
python3 -m venv env
source env/bin/activate
```

### 3. Install dependencies

```bash
pip install django pillow
```

### 4. Apply migrations

```bash
python manage.py migrate
```

### 5. Create a superuser (for Django Admin)

```bash
python manage.py createsuperuser
```

### 6. Run the development server

```bash
python manage.py runserver
```

Visit [http://127.0.0.1:8000/](http://127.0.0.1:8000/) in your browser, or [http://127.0.0.1:8000/admin/](http://127.0.0.1:8000/admin/) to add categories and products.

---

## Key Routes

| Route | Description |
| :--- | :--- |
| `/` | Storefront home page |
| `/store/` | All products listing |
| `/store/category/<slug>/` | Filter products by category |
| `/store/category/<category_slug>/product/<product_slug>/` | Product detail page |
| `/store/search/` | Product search |
| `/cart/` | Shopping cart |
| `/orders/checkout/` | Shipping details form (login required) |
| `/orders/payment/<order_number>/` | Review & payment step (login required) |
| `/orders/order_complete/<order_number>/` | Order confirmation receipt |
| `/orders/order/<order_number>/` | Order details & status stepper |
| `/accounts/register/` | User registration |
| `/accounts/login/` | Sign in page |
| `/accounts/profile/` | Profile dashboard & order history |

---

## Running Tests

Run the Django system check and test suite:

```bash
python manage.py check
python manage.py test orders
```

---

## Roadmap

- [ ] Wire up Django `authenticate`/`login`/`logout` logic in `accounts/views.py`
- [ ] Merge guest session cart into logged-in user's cart
- [ ] Real payment gateway integration (Stripe / Razorpay)
- [ ] Product variations (size, color) & image gallery
- [ ] Customer reviews and star ratings
- [ ] Store sorting, price-range filters, pagination, and wishlist
- [ ] Server-side coupon / promo code validation
