from decimal import Decimal
from django.contrib.auth.models import AbstractUser
from django.core.validators import MinValueValidator
from django.db import models
from django.utils import timezone


class User(AbstractUser):
    class Role(models.TextChoices):
        CUSTOMER = "customer", "Customer"
        FARMER = "farmer", "Farmer"
        ADMIN = "admin", "Administrator"

    role = models.CharField(max_length=20, choices=Role.choices, default=Role.CUSTOMER)
    phone = models.CharField(max_length=30, blank=True)

    @property
    def is_farmer(self):
        return self.role == self.Role.FARMER

    @property
    def is_platform_admin(self):
        return self.is_superuser or self.role == self.Role.ADMIN


class FarmerProfile(models.Model):
    class Verification(models.TextChoices):
        PENDING = "pending", "Pending"
        VERIFIED = "verified", "Verified"
        REJECTED = "rejected", "Rejected"

    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name="farmer_profile")
    farm_name = models.CharField(max_length=140)
    description = models.TextField(blank=True)
    location = models.CharField(max_length=180)
    service_area = models.CharField(max_length=220, blank=True)
    pickup_details = models.TextField(blank=True)
    verification_status = models.CharField(max_length=20, choices=Verification.choices, default=Verification.PENDING)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.farm_name


class Category(models.Model):
    name = models.CharField(max_length=80, unique=True)
    slug = models.SlugField(unique=True)
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ["name"]
        verbose_name_plural = "categories"

    def __str__(self):
        return self.name


class Produce(models.Model):
    class Unit(models.TextChoices):
        KG = "kg", "Kilogram"
        BUNDLE = "bundle", "Bundle"
        PIECE = "piece", "Piece"
        PACK = "pack", "Pack"
        DOZEN = "dozen", "Dozen"

    seller = models.ForeignKey(User, on_delete=models.CASCADE, related_name="produce_listings")
    category = models.ForeignKey(Category, on_delete=models.PROTECT, related_name="produce")
    name = models.CharField(max_length=150)
    slug = models.SlugField(max_length=170)
    description = models.TextField()
    unit = models.CharField(max_length=15, choices=Unit.choices, default=Unit.KG)
    price = models.DecimalField(max_digits=10, decimal_places=2, validators=[MinValueValidator(Decimal("0.01"))])
    quantity_available = models.DecimalField(max_digits=10, decimal_places=2, validators=[MinValueValidator(Decimal("0"))])
    harvest_date = models.DateField()
    image = models.ImageField(upload_to="produce/", blank=True, null=True)
    is_available = models.BooleanField(default=True)
    is_approved = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
        constraints = [models.UniqueConstraint(fields=["seller", "slug"], name="unique_seller_produce_slug")]

    def __str__(self):
        return self.name

    @property
    def available_now(self):
        return self.is_available and self.is_approved and self.quantity_available > 0


class Address(models.Model):
    customer = models.ForeignKey(User, on_delete=models.CASCADE, related_name="addresses")
    label = models.CharField(max_length=60, default="Home")
    recipient = models.CharField(max_length=120)
    phone = models.CharField(max_length=30)
    address_line = models.CharField(max_length=240)
    city = models.CharField(max_length=100)
    notes = models.TextField(blank=True)

    def __str__(self):
        return f"{self.label}: {self.address_line}, {self.city}"


class DeliveryOption(models.Model):
    class Method(models.TextChoices):
        DELIVERY = "delivery", "Delivery"
        PICKUP = "pickup", "Farm pickup"

    seller = models.ForeignKey(User, on_delete=models.CASCADE, related_name="delivery_options")
    method = models.CharField(max_length=15, choices=Method.choices)
    fee = models.DecimalField(max_digits=9, decimal_places=2, default=Decimal("0.00"))
    coverage = models.CharField(max_length=220, blank=True)
    is_active = models.BooleanField(default=True)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["seller", "method"], name="unique_seller_delivery_method")]

    def __str__(self):
        return f"{self.get_method_display()} - {self.seller.username}"


class CartItem(models.Model):
    customer = models.ForeignKey(User, on_delete=models.CASCADE, related_name="cart_items")
    produce = models.ForeignKey(Produce, on_delete=models.CASCADE, related_name="cart_items")
    quantity = models.DecimalField(max_digits=10, decimal_places=2, validators=[MinValueValidator(Decimal("0.01"))])
    added_at = models.DateTimeField(auto_now=True)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["customer", "produce"], name="unique_customer_cart_produce")]

    @property
    def line_total(self):
        return self.quantity * self.produce.price


class Order(models.Model):
    class Status(models.TextChoices):
        PENDING = "pending", "Pending confirmation"
        ACCEPTED = "accepted", "Accepted"
        PREPARING = "preparing", "Preparing"
        READY = "ready", "Ready for pickup"
        OUT = "out_for_delivery", "Out for delivery"
        COMPLETED = "completed", "Completed"
        CANCELLED = "cancelled", "Cancelled"

    class Method(models.TextChoices):
        DELIVERY = "delivery", "Delivery"
        PICKUP = "pickup", "Farm pickup"

    customer = models.ForeignKey(User, on_delete=models.PROTECT, related_name="orders")
    seller = models.ForeignKey(User, on_delete=models.PROTECT, related_name="seller_orders")
    status = models.CharField(max_length=25, choices=Status.choices, default=Status.PENDING)
    fulfillment_method = models.CharField(max_length=15, choices=Method.choices)
    recipient = models.CharField(max_length=120, blank=True)
    phone = models.CharField(max_length=30, blank=True)
    delivery_address = models.CharField(max_length=300, blank=True)
    delivery_notes = models.TextField(blank=True)
    delivery_fee = models.DecimalField(max_digits=9, decimal_places=2, default=Decimal("0.00"))
    subtotal = models.DecimalField(max_digits=11, decimal_places=2, default=Decimal("0.00"))
    total = models.DecimalField(max_digits=11, decimal_places=2, default=Decimal("0.00"))
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"Order #{self.pk} - {self.customer.username}"


class OrderItem(models.Model):
    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name="items")
    produce = models.ForeignKey(Produce, on_delete=models.SET_NULL, null=True, blank=True)
    product_name = models.CharField(max_length=150)
    unit = models.CharField(max_length=15)
    quantity = models.DecimalField(max_digits=10, decimal_places=2)
    unit_price = models.DecimalField(max_digits=10, decimal_places=2)
    line_total = models.DecimalField(max_digits=11, decimal_places=2)

    def __str__(self):
        return self.product_name


class Review(models.Model):
    customer = models.ForeignKey(User, on_delete=models.CASCADE, related_name="reviews")
    produce = models.ForeignKey(Produce, on_delete=models.CASCADE, related_name="reviews")
    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name="reviews")
    rating = models.PositiveSmallIntegerField()
    comment = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["customer", "produce", "order"], name="unique_order_product_review")]
