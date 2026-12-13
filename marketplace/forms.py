from django import forms
from django.contrib.auth.forms import UserCreationForm
from django.utils.text import slugify
from .models import User, FarmerProfile, Category, Produce, Address, Review


class RegisterForm(UserCreationForm):
    email = forms.EmailField()
    role = forms.ChoiceField(choices=[(User.Role.CUSTOMER, "Customer"), (User.Role.FARMER, "Farmer / Seller")])
    phone = forms.CharField(required=False)

    class Meta:
        model = User
        fields = ("username", "email", "phone", "role", "password1", "password2")


class FarmerProfileForm(forms.ModelForm):
    class Meta:
        model = FarmerProfile
        fields = ("farm_name", "description", "location", "service_area", "pickup_details")


class ProduceForm(forms.ModelForm):
    class Meta:
        model = Produce
        fields = ("category", "name", "description", "unit", "price", "quantity_available", "harvest_date", "image", "is_available")
        widgets = {"harvest_date": forms.DateInput(attrs={"type": "date"})}

    DEFAULT_CATEGORIES = (
        ("Vegetables", "vegetables"),
        ("Fruits", "fruits"),
        ("Herbs", "herbs"),
        ("Root Crops", "root-crops"),
        ("Grains & Cereals", "grains-cereals"),
        ("Legumes", "legumes"),
        ("Dairy & Eggs", "dairy-eggs"),
        ("Other Farm Products", "other-farm-products"),
    )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Make the category selector usable on a fresh install and on an
        # already-deployed database that has not had categories added yet.
        for name, slug in self.DEFAULT_CATEGORIES:
            Category.objects.get_or_create(slug=slug, defaults={"name": name, "is_active": True})
        self.fields["category"].queryset = Category.objects.filter(is_active=True)
        self.fields["category"].empty_label = "Choose a category"

    def save(self, commit=True):
        obj = super().save(commit=False)
        base = slugify(obj.name) or "produce"
        obj.slug = base
        if commit:
            suffix = 2
            while Produce.objects.filter(seller=obj.seller, slug=obj.slug).exclude(pk=obj.pk).exists():
                obj.slug = f"{base}-{suffix}"
                suffix += 1
            obj.save()
            self.save_m2m()
        return obj


class AddressForm(forms.ModelForm):
    class Meta:
        model = Address
        fields = ("label", "recipient", "phone", "address_line", "city", "notes")


class ReviewForm(forms.ModelForm):
    class Meta:
        model = Review
        fields = ("rating", "comment")
        widgets = {"rating": forms.Select(choices=[(i, f"{i} star{'s' if i != 1 else ''}") for i in range(1, 6)])}
