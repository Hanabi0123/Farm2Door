from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from .models import User, FarmerProfile, Category, Produce, Address, DeliveryOption, CartItem, Order, OrderItem, Review

@admin.register(User)
class CustomUserAdmin(UserAdmin):
    fieldsets = UserAdmin.fieldsets + (("Farm2Door", {"fields": ("role", "phone")}),)
    add_fieldsets = UserAdmin.add_fieldsets + (("Farm2Door", {"fields": ("role", "phone", "email")}),)

admin.site.register(FarmerProfile)
admin.site.register(Category)
admin.site.register(Produce)
admin.site.register(Address)
admin.site.register(DeliveryOption)
admin.site.register(CartItem)
admin.site.register(Order)
admin.site.register(OrderItem)
admin.site.register(Review)
