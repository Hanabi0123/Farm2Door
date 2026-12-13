from decimal import Decimal
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone
from datetime import date
from .models import User, Category, FarmerProfile, Produce, CartItem, Order

class MarketplaceTests(TestCase):
    def setUp(self):
        self.customer = User.objects.create_user(username="buyer", password="StrongPass123!", role=User.Role.CUSTOMER)
        self.farmer = User.objects.create_user(username="farmer", password="StrongPass123!", role=User.Role.FARMER)
        FarmerProfile.objects.create(user=self.farmer, farm_name="Green Acres", location="Laguna", verification_status="verified")
        self.category = Category.objects.create(name="Vegetables", slug="vegetables")
        self.produce = Produce.objects.create(seller=self.farmer, category=self.category, name="Pechay", slug="pechay",
            description="Fresh pechay", unit="bundle", price=Decimal("25.00"), quantity_available=Decimal("10"),
            harvest_date=date.today())

    def test_guest_can_browse_catalog(self):
        response = self.client.get(reverse("catalog"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Pechay")

    def test_farmer_cannot_edit_another_farmers_listing(self):
        other = User.objects.create_user(username="otherfarmer", password="StrongPass123!", role=User.Role.FARMER)
        self.client.login(username="otherfarmer", password="StrongPass123!")
        response = self.client.get(reverse("produce_edit", args=[self.produce.pk]))
        self.assertEqual(response.status_code, 404)

    def test_customer_can_add_item_to_cart(self):
        self.client.login(username="buyer", password="StrongPass123!")
        response = self.client.post(reverse("cart_add", args=[self.produce.pk]), {"quantity": "2"})
        self.assertRedirects(response, reverse("cart"))
        self.assertEqual(CartItem.objects.get(customer=self.customer).quantity, Decimal("2"))
