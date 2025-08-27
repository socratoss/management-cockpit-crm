from django.contrib import admin
from django.utils.html import format_html
from .models import EntityType, Entity, EntityDetail


@admin.register(EntityType)
class EntityTypeAdmin(admin.ModelAdmin):

    list_display = [
        "type_code",
        "name",
        "is_active",
        "created_at",
        "updated_at",
    ]

    list_filter = [
        "is_active",
        "created_at",
        "updated_at",
    ]

    search_fields = [
        "type_code",
        "name",
        "description",
    ]

    readonly_fields = [
        "created_at",
        "updated_at",
    ]

    fieldsets = (
        ("Basic Information", {"fields": ("type_code", "name", "description")}),
        ("Status", {"fields": ("is_active",)}),
        ("Audit Information", {"fields": ("created_at", "updated_at"), "classes": ("collapse",)}),
    )

    ordering = ["type_code"]
    save_on_top = True


@admin.register(Entity)
class EntityAdmin(admin.ModelAdmin):

    list_display = [
        "display_name",
        "entity_type",
        "is_current_badge",
        "is_active_badge",
        "valid_from",
        "valid_to",
        "entity_uid_short",
    ]

    list_filter = [
        "entity_type",
        "is_current",
        "is_active",
        "valid_from",
        "change_ts",
    ]

    search_fields = [
        "display_name",
        "legal_name",
        "short_name",
        "entity_uid",
        "description",
    ]

    readonly_fields = [
        "entity_uid",
        "hashdiff",
        "change_ts",
        "created_at",
        "updated_at",
    ]

    fieldsets = (
        (
            "Entity Information",
            {"fields": ("entity_uid", "entity_type", "display_name", "legal_name", "short_name", "description")},
        ),
        ("Status", {"fields": ("is_active",)}),
        ("SCD2 Versioning", {"fields": ("valid_from", "valid_to", "is_current", "change_ts", "hashdiff"), "classes": ("collapse",)}),
        ("Audit Information", {"fields": ("created_at", "updated_at"), "classes": ("collapse",)}),
    )

    def get_queryset(self, request):
        qs = super().get_queryset(request)
        if not request.GET.get("is_current__exact"):
            return qs.filter(is_current=True)
        return qs

    def is_current_badge(self, obj):
        return format_html(
            '<span style="color: {};">{}</span>',
            "green" if obj.is_current else "gray",
            "✓ Current" if obj.is_current else "Historical",
        )

    is_current_badge.short_description = "Version Status"

    def is_active_badge(self, obj):
        return format_html(
            '<span style="color: {};">{}</span>',
            "green" if obj.is_active else "red",
            "✓ Active" if obj.is_active else "✗ Inactive",
        )

    is_active_badge.short_description = "Active Status"

    def entity_uid_short(self, obj):
        return str(obj.entity_uid)[:8] + "..."

    entity_uid_short.short_description = "Entity UID"

    ordering = ["display_name", "-valid_from"]
    save_on_top = True

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False


@admin.register(EntityDetail)
class EntityDetailAdmin(admin.ModelAdmin):

    list_display = [
        "entity_uid_short",
        "detail_code",
        "value_preview",
        "is_current_badge",
        "valid_from",
        "valid_to",
        "change_ts",
    ]

    list_filter = ["detail_code", "is_current", "valid_from", "change_ts"]
    search_fields = ["entity_uid", "detail_code", "value"]
    readonly_fields = ["hashdiff", "change_ts", "created_at", "updated_at"]

    fieldsets = (
        ("Linkage", {"fields": ("entity_uid", "detail_code")}),
        ("Value", {"fields": ("value",)}),
        ("SCD2", {"fields": ("valid_from", "valid_to", "is_current", "change_ts", "hashdiff"), "classes": ("collapse",)}),
        ("Audit", {"fields": ("created_at", "updated_at"), "classes": ("collapse",)}),
    )

    ordering = ["entity_uid", "detail_code", "-valid_from"]
    save_on_top = True

    def is_current_badge(self, obj):
        return format_html(
            '<span style="color: {};">{}</span>',
            "green" if obj.is_current else "gray",
            "✓ Current" if obj.is_current else "Historical",
        )

    is_current_badge.short_description = "Version Status"

    def entity_uid_short(self, obj):
        return str(obj.entity_uid)[:8] + "..."

    entity_uid_short.short_description = "Entity UID"

    def value_preview(self, obj):
        s = str(obj.value)
        return s if len(s) < 48 else s[:45] + "..."

    value_preview.short_description = "Value"

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False
