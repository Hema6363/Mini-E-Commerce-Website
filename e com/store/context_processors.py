from .models import Cart


def _get_session_key(request):
    if not request.session.session_key:
        request.session.create()
    return request.session.session_key


def cart(request):
    try:
        session_key = _get_session_key(request)
        cart = Cart.objects.filter(user=request.user).first() if request.user.is_authenticated else None
        if not cart:
            cart = Cart.objects.filter(session_key=session_key).first()
        count = cart.total_items if cart else 0
    except Exception:
        count = 0

    selected_currency = request.session.get('selected_currency', 'INR')
    return {
        'cart_item_count': count,
        'selected_currency': selected_currency,
    }
