from django.shortcuts import render, get_object_or_404, redirect
from django.http import JsonResponse, HttpResponseBadRequest
from django.views.decorators.http import require_POST
from django.contrib.auth import login
from django.db import transaction
from django.conf import settings
from .models import Product, Cart, CartItem, Order, OrderItem
from .forms import SignUpForm
import requests
import time
import os


def _ensure_session(request):
    if not request.session.session_key:
        request.session.create()
    return request.session.session_key


def _get_cart(request):
    session_key = _ensure_session(request)
    cart = None
    if request.user.is_authenticated:
        cart = Cart.objects.filter(user=request.user).first()
        if not cart:
            cart = Cart.objects.create(user=request.user, session_key=session_key)
            return cart
        # migrate old session cart items into user cart if exists
        session_cart = Cart.objects.filter(session_key=session_key, user__isnull=True).first()
        if session_cart and session_cart.id != cart.id:
            for item in session_cart.items.all():
                existing = cart.items.filter(product=item.product).first()
                if existing:
                    existing.quantity += item.quantity
                    existing.save()
                else:
                    CartItem.objects.create(cart=cart, product=item.product, quantity=item.quantity)
            session_cart.delete()
        return cart
    # anonymous user cart by session
    cart = Cart.objects.filter(session_key=session_key, user__isnull=True).first()
    if not cart:
        cart = Cart.objects.create(session_key=session_key)
    return cart


# Pages

def home(request):
    products = Product.objects.filter(is_active=True)
    return render(request, 'store/home.html', {'products': products})


def product_detail(request, slug):
    product = get_object_or_404(Product, slug=slug, is_active=True)
    return render(request, 'store/product_detail.html', {'product': product})


def cart_view(request):
    cart = _get_cart(request)
    return render(request, 'store/cart.html', {'cart': cart})


@transaction.atomic
def checkout(request):
    cart = _get_cart(request)
    if request.method == 'POST':
        # mock payment success
        order = Order.objects.create(
            user=request.user if request.user.is_authenticated else None,
            total_amount_in_inr=cart.total_in_inr,
            currency=request.session.get('selected_currency', 'INR'),
            status='PAID',
            shipping_address=request.POST.get('shipping_address', '')
        )
        for item in cart.items.select_related('product'):
            OrderItem.objects.create(
                order=order,
                product_name=item.product.name,
                unit_price_in_inr=item.product.price_in_inr,
                quantity=item.quantity,
            )
            # decrement stock but don't go negative
            if item.product.stock >= item.quantity:
                item.product.stock -= item.quantity
                item.product.save()
        cart.items.all().delete()
        return render(request, 'store/checkout.html', {'order': order, 'paid': True})
    return render(request, 'store/checkout.html', {'cart': cart})


# Auth

def signup(request):
    if request.method == 'POST':
        form = SignUpForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            return redirect('home')
    else:
        form = SignUpForm()
    return render(request, 'store/signup.html', {'form': form})


# Currency helpers

def _fetch_rates_from_api():
    base_url = os.environ.get('EXCHANGE_RATE_API_URL')
    api_key = os.environ.get('EXCHANGE_RATE_API_KEY')
    if base_url:
        url = base_url
        if api_key and '{API_KEY}' in url:
            url = url.replace('{API_KEY}', api_key)
    else:
        url = 'https://open.er-api.com/v6/latest/INR'
    r = requests.get(url, timeout=10)
    r.raise_for_status()
    data = r.json()
    # normalize to ER API structure
    rates = data.get('rates') or data.get('conversion_rates') or {}
    return rates


def _get_cached_rates(request):
    now = int(time.time())
    cached = request.session.get('currency_rates_cache')
    if cached and (now - cached.get('ts', 0) < 3600):  # 1 hour cache
        return cached.get('rates', {})
    try:
        rates = _fetch_rates_from_api()
        request.session['currency_rates_cache'] = {'rates': rates, 'ts': now}
        return rates
    except Exception:
        return cached.get('rates', {}) if cached else {}


# API endpoints

@require_POST
def api_cart_add(request):
    try:
        product_id = int(request.POST.get('product_id'))
        quantity = int(request.POST.get('quantity', 1))
        quantity = max(1, quantity)
    except Exception:
        return HttpResponseBadRequest('Invalid input')

    product = get_object_or_404(Product, id=product_id, is_active=True)
    cart = _get_cart(request)
    item, created = CartItem.objects.get_or_create(cart=cart, product=product)
    item.quantity = item.quantity + quantity if not created else quantity
    item.save()
    return JsonResponse({'ok': True, 'cart_count': cart.total_items})


@require_POST
def api_cart_update(request):
    try:
        product_id = int(request.POST.get('product_id'))
        quantity = int(request.POST.get('quantity', 1))
    except Exception:
        return HttpResponseBadRequest('Invalid input')

    cart = _get_cart(request)
    item = cart.items.filter(product_id=product_id).first()
    if not item:
        return HttpResponseBadRequest('Item not in cart')
    if quantity <= 0:
        item.delete()
    else:
        item.quantity = quantity
        item.save()
    return JsonResponse({'ok': True, 'cart_count': cart.total_items})


@require_POST
def api_cart_remove(request):
    try:
        product_id = int(request.POST.get('product_id'))
    except Exception:
        return HttpResponseBadRequest('Invalid input')

    cart = _get_cart(request)
    item = cart.items.filter(product_id=product_id).first()
    if item:
        item.delete()
    return JsonResponse({'ok': True, 'cart_count': cart.total_items})


def api_currency_rates(request):
    symbols = request.GET.get('symbols', 'INR,USD,EUR,GBP').split(',')
    rates = _get_cached_rates(request)
    # Always include INR as base 1.0
    resp = {'INR': 1.0}
    for s in symbols:
        s = s.strip().upper()
        if not s or s == 'INR':
            continue
        if rates and s in rates:
            resp[s] = rates[s]
    return JsonResponse({'ok': True, 'base': 'INR', 'rates': resp})


@require_POST
def api_currency_select(request):
    currency = (request.POST.get('currency') or 'INR').upper()
    if currency not in ['INR', 'USD', 'EUR', 'GBP']:
        return HttpResponseBadRequest('Unsupported currency')
    request.session['selected_currency'] = currency
    return JsonResponse({'ok': True, 'currency': currency})
