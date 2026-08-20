from django.contrib import admin

from .models import Store, StoreBranding, StoreSettings


class StoreBrandingInline(admin.StackedInline):
    model = StoreBranding
    can_delete = False


class StoreSettingsInline(admin.StackedInline):
    model = StoreSettings
    can_delete = False


@admin.register(Store)
class StoreAdmin(admin.ModelAdmin):
    list_display = ("name", "currency", "country", "is_active", "created_at")
    inlines = [StoreBrandingInline, StoreSettingsInline]
