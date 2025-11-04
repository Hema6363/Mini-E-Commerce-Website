# Mini E-Commerce Store (Django)

A beginner-friendly full-stack mini e-commerce app using Django, SQLite, HTML/CSS/JS (Bootstrap), and AJAX.

## Features
- Product listing and detail pages with images and INR base pricing
- Cart (add, remove, update quantity) via AJAX
- Checkout with mock payment confirmation
- User auth (signup, login, logout)
- Admin to manage products and orders
- Currency switching (INR -> USD/EUR/GBP) via API with live rates

## Quickstart
1. Create and activate a virtualenv.
2. Install dependencies:
```
pip install -r requirements.txt
```
3. Make and apply migrations:
```
python manage.py makemigrations
python manage.py migrate
```
4. Create a superuser (for admin):
```
python manage.py createsuperuser
```
5. Run the dev server:
```
python manage.py runserver
```
6. Visit:
- Site: http://127.0.0.1:8000/
- Admin: http://127.0.0.1:8000/admin/

## Currency API
By default, the app fetches INR-based rates from https://open.er-api.com/v6/latest/INR (no API key).
Optionally, set `EXCHANGE_RATE_API_URL` and `EXCHANGE_RATE_API_KEY` environment variables for other providers.

## Tests
```
python manage.py test
```
