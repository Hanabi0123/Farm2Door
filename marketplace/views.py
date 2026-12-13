from decimal import Decimal
from functools import wraps
from django.contrib import messages
from django.contrib.auth import login, logout
from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.db.models import Q, F, Sum
from django.http import HttpResponseForbidden
from django.shortcuts import render, redirect, get_object_or_404
from django.utils.text import slugify
from django.views.decorators.http import require_POST
from .decorators import role_required
from .forms import RegisterForm, FarmerProfileForm, ProduceForm, AddressForm, ReviewForm
from .models import User, FarmerProfile, Category, Produce, CartItem, Order, OrderItem, Address, DeliveryOption, Review


def home(request):
    featured = Produce.objects.filter(is_available=True, is_approved=True, quantity_available__gt=0).select_related("seller", "category")[:8]
    categories = Category.objects.filter(is_active=True)
    return render(request, "marketplace/home.html", {"featured": featured, "categories": categories})


def catalog(request):
    items = Produce.objects.filter(is_available=True, is_approved=True, quantity_available__gt=0).select_related("seller", "category")
    q = request.GET.get("q", "").strip()
    category = request.GET.get("category", "")
    sort = request.GET.get("sort", "newest")
    if q:
        items = items.filter(Q(name__icontains=q) | Q(description__icontains=q) | Q(seller__farmer_profile__farm_name__icontains=q))
    if category:
        items = items.filter(category__slug=category)
    if sort == "price_low":
        items = items.order_by("price")
    elif sort == "price_high":
        items = items.order_by("-price")
    else:
        items = items.order_by("-created_at")
    return render(request, "marketplace/catalog.html", {"items": items, "categories": Category.objects.filter(is_active=True), "q": q, "selected_category": category, "sort": sort})


def product_detail(request, pk):
    product = get_object_or_404(Produce.objects.select_related("seller", "category"), pk=pk, is_approved=True)
    reviews = product.reviews.select_related("customer").order_by("-created_at")
    return render(request, "marketplace/product_detail.html", {"product": product, "reviews": reviews})


def farmer_profile(request, username):
    farmer = get_object_or_404(User, username=username, role=User.Role.FARMER)
    profile = get_object_or_404(FarmerProfile, user=farmer)
    products = Produce.objects.filter(seller=farmer, is_approved=True, is_available=True)
    return render(request, "marketplace/farmer_profile.html", {"farmer": farmer, "profile": profile, "products": products})


def register(request):
    if request.user.is_authenticated:
        return redirect("home")
    form = RegisterForm(request.POST or None)
    profile_form = FarmerProfileForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        user = form.save(commit=False)
        user.email = form.cleaned_data["email"]
        user.phone = form.cleaned_data["phone"]
        user.role = form.cleaned_data["role"]
        user.save()
        if user.role == User.Role.FARMER:
            if profile_form.is_valid():
                profile = profile_form.save(commit=False)
                profile.user = user
                profile.save()
            else:
                user.delete()
                messages.error(request, "Please complete the farm profile information.")
                return render(request, "marketplace/register.html", {"form": form, "profile_form": profile_form})
        login(request, user)
        messages.success(request, "Welcome to Farm2Door! Your account is ready.")
        return redirect("farmer_dashboard" if user.role == User.Role.FARMER else "home")
    return render(request, "marketplace/register.html", {"form": form, "profile_form": profile_form})


def logout_view(request):
    if request.method == "POST":
        logout(request)
        messages.success(request, "You have been signed out.")
    return redirect("home")


@login_required
def profile(request):
    if request.user.role == User.Role.FARMER:
        return redirect("farmer_dashboard")
    orders = request.user.orders.all()[:8]
    addresses = request.user.addresses.all()
    return render(request, "marketplace/profile.html", {"orders": orders, "addresses": addresses})


@login_required
def address_add(request):
    form = AddressForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        address = form.save(commit=False)
        address.customer = request.user
        address.save()
        messages.success(request, "Address saved.")
        return redirect("profile")
    return render(request, "marketplace/form_page.html", {"form": form, "heading": "Add delivery address"})


@login_required
def cart(request):
    items = request.user.cart_items.select_related("produce", "produce__seller")
    subtotal = sum((item.line_total for item in items), Decimal("0.00"))
    return render(request, "marketplace/cart.html", {"items": items, "subtotal": subtotal})


@login_required
@require_POST
def cart_add(request, pk):
    if request.user.role != User.Role.CUSTOMER:
        messages.error(request, "Only customer accounts can add items to a cart.")
        return redirect("product_detail", pk=pk)
    product = get_object_or_404(Produce, pk=pk, is_approved=True, is_available=True)
    try:
        quantity = Decimal(request.POST.get("quantity", "1"))
        if quantity <= 0:
            raise ValueError()
    except Exception:
        messages.error(request, "Enter a valid quantity.")
        return redirect("product_detail", pk=pk)
    item, created = CartItem.objects.get_or_create(customer=request.user, produce=product, defaults={"quantity": quantity})
    if not created:
        item.quantity += quantity
        item.save(update_fields=["quantity", "added_at"])
    messages.success(request, f"{product.name} added to your cart.")
    return redirect("cart")


@login_required
@require_POST
def cart_update(request, pk):
    item = get_object_or_404(CartItem, pk=pk, customer=request.user)
    try:
        quantity = Decimal(request.POST.get("quantity", "0"))
        if quantity <= 0:
            item.delete()
        else:
            item.quantity = quantity
            item.save(update_fields=["quantity", "added_at"])
    except Exception:
        messages.error(request, "Please enter a valid quantity.")
    return redirect("cart")


@login_required
@require_POST
def cart_remove(request, pk):
    get_object_or_404(CartItem, pk=pk, customer=request.user).delete()
    messages.success(request, "Item removed from cart.")
    return redirect("cart")


@login_required
def checkout(request):
    cart_items = list(request.user.cart_items.select_related("produce", "produce__seller"))
    if not cart_items:
        messages.info(request, "Your cart is empty.")
        return redirect("catalog")
    seller_ids = {item.produce.seller_id for item in cart_items}
    if len(seller_ids) > 1:
        messages.error(request, "For this first version, please check out one farm at a time. Remove items from other farms to continue.")
        return redirect("cart")
    seller = cart_items[0].produce.seller
    addresses = request.user.addresses.all()
    if request.method == "POST":
        method = request.POST.get("method", "pickup")
        if method not in (Order.Method.DELIVERY, Order.Method.PICKUP):
            method = Order.Method.PICKUP
        address = None
        if method == Order.Method.DELIVERY:
            address = get_object_or_404(Address, pk=request.POST.get("address"), customer=request.user)
        option = DeliveryOption.objects.filter(seller=seller, method=method, is_active=True).first()
        if method == Order.Method.DELIVERY and not option:
            messages.error(request, "This farm has not configured delivery. Please choose pickup.")
            return redirect("checkout")
        fee = option.fee if option else Decimal("0.00")
        with transaction.atomic():
            locked_products = {}
            for item in cart_items:
                product = Produce.objects.select_for_update().get(pk=item.produce_id)
                locked_products[product.pk] = product
                if not product.available_now or product.quantity_available < item.quantity:
                    messages.error(request, f"Not enough stock for {product.name}. Please update your cart.")
                    return redirect("cart")
            subtotal = Decimal("0.00")
            order = Order.objects.create(
                customer=request.user, seller=seller, fulfillment_method=method,
                recipient=address.recipient if address else "",
                phone=address.phone if address else "",
                delivery_address=f"{address.address_line}, {address.city}" if address else "",
                delivery_notes=address.notes if address else "",
                delivery_fee=fee,
            )
            for item in cart_items:
                product = locked_products[item.produce_id]
                line = product.price * item.quantity
                subtotal += line
                OrderItem.objects.create(order=order, produce=product, product_name=product.name, unit=product.unit,
                                         quantity=item.quantity, unit_price=product.price, line_total=line)
                product.quantity_available -= item.quantity
                if product.quantity_available <= 0:
                    product.is_available = False
                product.save(update_fields=["quantity_available", "is_available"])
            order.subtotal = subtotal
            order.total = subtotal + fee
            order.save(update_fields=["subtotal", "total"])
            request.user.cart_items.all().delete()
        messages.success(request, f"Order #{order.pk} placed successfully.")
        return redirect("order_detail", pk=order.pk)
    return render(request, "marketplace/checkout.html", {"items": cart_items, "addresses": addresses, "seller": seller})


@login_required
def order_detail(request, pk):
    order = get_object_or_404(Order.objects.prefetch_related("items"), pk=pk)
    if request.user != order.customer and request.user != order.seller and not request.user.is_platform_admin:
        return HttpResponseForbidden("You cannot view this order.")
    return render(request, "marketplace/order_detail.html", {"order": order})


@login_required
def my_orders(request):
    orders = request.user.orders.all() if request.user.role == User.Role.CUSTOMER else request.user.seller_orders.all()
    return render(request, "marketplace/orders.html", {"orders": orders})


@login_required
@role_required(User.Role.FARMER)
def farmer_dashboard(request):
    products = request.user.produce_listings.all()
    orders = request.user.seller_orders.prefetch_related("items")[:10]
    total_sales = request.user.seller_orders.exclude(status=Order.Status.CANCELLED).aggregate(total=Sum("total"))["total"] or Decimal("0.00")
    profile, _ = FarmerProfile.objects.get_or_create(user=request.user, defaults={"farm_name": f"{request.user.username}'s Farm", "location": "Update your location"})
    return render(request, "marketplace/farmer_dashboard.html", {"products": products, "orders": orders, "profile": profile, "total_sales": total_sales})


@login_required
@role_required(User.Role.FARMER)
def farmer_profile_edit(request):
    profile, _ = FarmerProfile.objects.get_or_create(user=request.user, defaults={"farm_name": f"{request.user.username}'s Farm", "location": "Update your location"})
    form = FarmerProfileForm(request.POST or None, instance=profile)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Farm profile updated.")
        return redirect("farmer_dashboard")
    return render(request, "marketplace/form_page.html", {"form": form, "heading": "Edit farm profile"})


@login_required
@role_required(User.Role.FARMER)
def produce_create(request):
    profile = FarmerProfile.objects.filter(user=request.user).first()
    if not profile or profile.verification_status != FarmerProfile.Verification.VERIFIED:
        messages.error(request, "Your farm must be verified by an administrator before publishing produce.")
        return redirect("farmer_dashboard")
    form = ProduceForm(request.POST or None, request.FILES or None)
    if request.method == "POST" and form.is_valid():
        product = form.save(commit=False)
        product.seller = request.user
        product.save()
        messages.success(request, "Produce listing created.")
        return redirect("farmer_dashboard")
    return render(request, "marketplace/form_page.html", {"form": form, "heading": "Add produce"})


@login_required
@role_required(User.Role.FARMER)
def produce_edit(request, pk):
    product = get_object_or_404(Produce, pk=pk, seller=request.user)
    form = ProduceForm(request.POST or None, request.FILES or None, instance=product)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Produce listing updated.")
        return redirect("farmer_dashboard")
    return render(request, "marketplace/form_page.html", {"form": form, "heading": "Edit produce"})


@login_required
@role_required(User.Role.FARMER)
@require_POST
def produce_delete(request, pk):
    get_object_or_404(Produce, pk=pk, seller=request.user).delete()
    messages.success(request, "Produce listing deleted.")
    return redirect("farmer_dashboard")


@login_required
@role_required(User.Role.FARMER)
@require_POST
def farmer_order_update(request, pk):
    order = get_object_or_404(Order, pk=pk, seller=request.user)
    allowed = {choice[0] for choice in Order.Status.choices}
    status = request.POST.get("status")
    if status in allowed and status not in (Order.Status.CANCELLED,):
        order.status = status
        order.save(update_fields=["status", "updated_at"])
        messages.success(request, f"Order #{order.pk} updated.")
    return redirect("farmer_dashboard")


@login_required
@role_required(User.Role.ADMIN)
def admin_dashboard(request):
    pending = FarmerProfile.objects.filter(verification_status=FarmerProfile.Verification.PENDING).select_related("user")
    return render(request, "marketplace/admin_dashboard.html", {
        "pending": pending, "users_count": User.objects.count(), "products_count": Produce.objects.count(),
        "orders_count": Order.objects.count(), "categories": Category.objects.all(),
    })


@login_required
@role_required(User.Role.ADMIN)
@require_POST
def verify_farmer(request, pk):
    profile = get_object_or_404(FarmerProfile, pk=pk)
    status = request.POST.get("status")
    if status in (FarmerProfile.Verification.VERIFIED, FarmerProfile.Verification.REJECTED):
        profile.verification_status = status
        profile.save(update_fields=["verification_status"])
        messages.success(request, f"{profile.farm_name} verification updated.")
    return redirect("admin_dashboard")


@login_required
@role_required(User.Role.ADMIN)
@require_POST
def category_add(request):
    name = request.POST.get("name", "").strip()
    if name:
        base = slugify(name)
        slug = base
        index = 2
        while Category.objects.filter(slug=slug).exists():
            slug = f"{base}-{index}"
            index += 1
        Category.objects.get_or_create(name=name, defaults={"slug": slug})
        messages.success(request, "Category saved.")
    return redirect("admin_dashboard")


@login_required
def review_add(request, pk):
    product = get_object_or_404(Produce, pk=pk)
    eligible = Order.objects.filter(customer=request.user, status=Order.Status.COMPLETED, items__produce=product).exists()
    if not eligible:
        messages.error(request, "You can review a product after a completed purchase.")
        return redirect("product_detail", pk=pk)
    form = ReviewForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        review, created = Review.objects.get_or_create(customer=request.user, produce=product,
            order=Order.objects.filter(customer=request.user, status=Order.Status.COMPLETED, items__produce=product).first(),
            defaults={"rating": form.cleaned_data["rating"], "comment": form.cleaned_data["comment"]})
        messages.success(request, "Thank you for your review." if created else "You have already reviewed this purchase.")
        return redirect("product_detail", pk=pk)
    return render(request, "marketplace/form_page.html", {"form": form, "heading": "Review this produce"})


def about(request):
    return render(request, "marketplace/about.html")
