from django.core.management.base import BaseCommand
from store.models import Product

class Command(BaseCommand):
    help = "Seed demo products for the Mini E-Commerce Store"

    def handle(self, *args, **options):
        demo_products = [
            {
                'name': 'Classic T-Shirt',
                'description': '100% cotton, breathable everyday tee.',
                'price_in_inr': 499.00,
                'stock': 50,
            },
            {
                'name': 'Wireless Earbuds',
                'description': 'Bluetooth 5.0 earbuds with noise isolation.',
                'price_in_inr': 1999.00,
                'stock': 30,
            },
            {
                'name': 'Stainless Steel Bottle',
                'description': 'Keeps drinks cold for 24h, hot for 12h.',
                'price_in_inr': 899.00,
                'stock': 40,
            },
            {
                'name': 'Desk Lamp',
                'description': 'LED lamp with adjustable brightness and angle.',
                'price_in_inr': 1299.00,
                'stock': 25,
            },
        ]

        created_count = 0
        for data in demo_products:
            obj, created = Product.objects.get_or_create(
                name=data['name'],
                defaults={
                    'description': data['description'],
                    'price_in_inr': data['price_in_inr'],
                    'stock': data['stock'],
                    'is_active': True,
                }
            )
            if created:
                created_count += 1
        self.stdout.write(self.style.SUCCESS(f"Seed completed. {created_count} new products added."))
