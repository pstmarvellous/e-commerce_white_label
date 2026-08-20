from django.contrib import admin

from .models import Address, CustomerProfile, User


@admin.register(User)
class UserAdmin(admin.ModelAdmin):
    list_display = (
        "email",
        "first_name",
        "last_name",
        "is_staff",
        "is_active",
        "is_verified",
        "created_at",
    )
    search_fields = ("email", "first_name", "last_name", "phone_number")
    list_filter = ("is_staff", "is_active", "is_verified")
    ordering = ("-created_at",)


@admin.register(CustomerProfile)
class CustomerProfileAdmin(admin.ModelAdmin):
    list_display = ("user", "default_currency", "created_at")
    search_fields = ("user__email",)


@admin.register(Address)
class AddressAdmin(admin.ModelAdmin):
    list_display = ("user", "full_name", "city", "country", "address_type", "is_default")
    search_fields = ("user__email", "full_name", "city", "country")
    list_filter = ("address_type", "is_default")
