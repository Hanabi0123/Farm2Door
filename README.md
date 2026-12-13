# Farm2Door — Django Marketplace

A responsive marketplace connecting local farmers with customers.

## Included
- Guest storefront, searchable catalog, product details, farm profiles
- Custom user model with Customer, Farmer, and Administrator roles
- Farmer profile and verification workflow
- Farmer dashboard with produce CRUD and incoming order status updates
- Customer cart, address book, checkout, order history and order details
- Database transaction and row locking during stock reservation
- Admin dashboard for farmer verification and category management
- Django admin at `/django-admin/`
- SQLite for local development; PostgreSQL through `DATABASE_URL` for deployment
- WhiteNoise static files and Render blueprint

## Local setup (PyCharm / Windows PowerShell)

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python manage.py check
python manage.py makemigrations marketplace
python manage.py migrate
python manage.py createsuperuser
python manage.py runserver
```

Open http://127.0.0.1:8000/

## First-time setup
1. Create a superuser using `createsuperuser`.
2. Sign in at `/django-admin/`.
3. Add produce categories (Vegetables, Fruits, Herbs, etc.).
4. Register a farmer account through the storefront.
5. Verify the farmer from `/control-room/` using the superuser account or an account with role `admin`.
6. Configure the farmer's delivery options in Django admin if delivery is offered. Pickup can be selected by default.

## Notes
- Custom user model is configured before the first migration. Do not switch `AUTH_USER_MODEL` after creating migrations or production data.
- Generate migrations locally and commit the `marketplace/migrations/` files to GitHub before deployment. `build.sh` also runs `makemigrations` as a safety net for the initial setup.
- Checkout currently supports one farm per order. This avoids ambiguous split delivery and seller fulfillment in the first version.
- Payment is not integrated. Orders are recorded as unpaid/manual-confirmation orders; do not represent this as online payment.
- Product uploads are stored locally during development. Render's default filesystem is ephemeral; use persistent/object storage for durable production image uploads.
- Free Render PostgreSQL has plan-specific expiry/limits. Check current Render terms before relying on it for real customer records.
- Set up and test seller delivery options before offering delivery. Delivery coverage is stored in the model; a full postal/service-area validation workflow is a future extension.
- Automated tests: `python manage.py test`.
