from django.test import TestCase, Client
from django.urls import reverse
from unittest.mock import patch, MagicMock
from .models import Product, Cart, Order

class StoreTests(TestCase):
    def setUp(self):
        self.client = Client()
        self.p1 = Product.objects.create(name='Test Product', price_in_inr=100.00, stock=10, is_active=True)

    def test_product_slug_created(self):
        self.assertTrue(self.p1.slug)

    def test_cart_add_update_remove(self):
        # add
        res = self.client.post(reverse('api_cart_add'), {'product_id': self.p1.id, 'quantity': 2})
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.json().get('ok'), True)
        cart = Cart.objects.first()
        self.assertIsNotNone(cart)
        self.assertEqual(cart.total_items, 2)
        # update
        res = self.client.post(reverse('api_cart_update'), {'product_id': self.p1.id, 'quantity': 3})
        self.assertEqual(res.status_code, 200)
        cart.refresh_from_db()
        self.assertEqual(cart.total_items, 3)
        # remove
        res = self.client.post(reverse('api_cart_remove'), {'product_id': self.p1.id})
        self.assertEqual(res.status_code, 200)
        cart.refresh_from_db()
        self.assertEqual(cart.total_items, 0)

    @patch('store.views.requests.get')
    def test_currency_rates_endpoint(self, mock_get):
        mock_resp = MagicMock()
        mock_resp.json.return_value = {
            'conversion_rates': {'INR': 1.0, 'USD': 0.012, 'EUR': 0.011, 'GBP': 0.010}
        }
        mock_resp.raise_for_status.return_value = None
        mock_get.return_value = mock_resp
        res = self.client.get(reverse('api_currency_rates'))
        self.assertEqual(res.status_code, 200)
        data = res.json()
        self.assertTrue(data.get('ok'))
        self.assertIn('USD', data['rates'])

    def test_checkout_creates_order_and_clears_cart(self):
        # add to cart
        self.client.post(reverse('api_cart_add'), {'product_id': self.p1.id, 'quantity': 2})
        # checkout
        res = self.client.post(reverse('checkout'), {'shipping_address': '123 Test St'})
        self.assertEqual(res.status_code, 200)
        self.assertEqual(Order.objects.count(), 1)
        order = Order.objects.first()
        self.assertEqual(order.status, 'PAID')
        # cart cleared
        cart = Cart.objects.first()
        self.assertEqual(cart.total_items, 0)
