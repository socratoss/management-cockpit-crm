from django.db import models
from django.core.validators import RegexValidator
from django.utils import timezone
from django.db.models import Q, F

import uuid

import hashlib

import json


class EntityType(models.Model):
    type_code = models.CharField(
        max_length=50,
        unique=True,
        validators=[
            RegexValidator(
                regex=r"^[A-Z][A-Z0-9_]*$",
                message="Type code must start with uppercase letter and contain only uppercase letters, numbers, and underscores",
            )
        ],
        help_text="Unique code for the entity type (e.g., PERSON, INSTITUTION)",
    )
    name = models.CharField(max_length=100, help_text="Display name for the entity type")
    description = models.TextField(blank=True, null=True, help_text="Detailed description of the entity type")
    is_active = models.BooleanField(default=True, help_text="Whether this entity type is active and can be used")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "entity_type"
        ordering = ["type_code"]
        verbose_name = "Entity Type"
        verbose_name_plural = "Entity Types"

    def __str__(self):
        return f"{self.type_code} - {self.name}"

    def __repr__(self):
        return f"EntityType(type_code='{self.type_code}', name='{self.name}')"


class Entity(models.Model):
    id = models.BigAutoField(primary_key=True)
    entity_uid = models.UUIDField(default=uuid.uuid4, editable=False, help_text="Stable unique identifier")
    entity_type = models.ForeignKey(EntityType, on_delete=models.PROTECT, help_text="Type of this entity")
    display_name = models.CharField(max_length=255, help_text="Display name for this entity")
    legal_name = models.CharField(max_length=255, blank=True, null=True, help_text="Legal name (if different)")
    short_name = models.CharField(max_length=100, blank=True, null=True, help_text="Short name or abbreviation")
    description = models.TextField(blank=True, null=True, help_text="Description of the entity")
    is_active = models.BooleanField(default=True, help_text="Whether this entity is active")
    valid_from = models.DateTimeField(default=timezone.now, help_text="Start of validity period")
    valid_to = models.DateTimeField(null=True, blank=True, help_text="End of validity period (null = current)")
    is_current = models.BooleanField(default=True, help_text="Whether this is the current version")
    change_ts = models.DateTimeField(default=timezone.now, help_text="Timestamp when this version was created")
    hashdiff = models.CharField(max_length=64, help_text="MD5 hash of business values for change detection")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "entity"
        ordering = ["entity_uid", "-valid_from"]
        verbose_name = "Entity"
        verbose_name_plural = "Entities"
        indexes = [
            models.Index(fields=["entity_uid"], condition=Q(is_current=True), name="entity_current_uid_idx"),
            models.Index(fields=["entity_type", "is_current"], name="entity_type_current_idx"),
            models.Index(fields=["display_name"], name="entity_display_name_idx"),
            models.Index(fields=["entity_uid", "valid_from", "valid_to"], name="entity_validity_period_idx"),
        ]
        constraints = [
            models.UniqueConstraint(fields=["entity_uid"], condition=Q(is_current=True), name="entity_unique_current_per_uid"),
            models.CheckConstraint(check=Q(valid_to__isnull=True) | Q(valid_from__lte=F("valid_to")), name="entity_valid_date_order"),
        ]

    def save(self, *args, **kwargs):
        self.hashdiff = self.compute_hashdiff()
        super().save(*args, **kwargs)

    def compute_hashdiff(self):
        values = [
            str(self.entity_type_id) if self.entity_type_id else "",
            self.display_name or "",
            self.legal_name or "",
            self.short_name or "",
            self.description or "",
            str(self.is_active),
        ]
        return hashlib.md5("|".join(values).encode("utf-8")).hexdigest()

    def close_current_version(self, close_ts=None):
        close_ts = close_ts or timezone.now()
        self.valid_to = close_ts
        self.is_current = False
        self.save(update_fields=["valid_to", "is_current", "updated_at"])

    @classmethod
    def get_current_version(cls, entity_uid):
        return cls.objects.filter(entity_uid=entity_uid, is_current=True).first()

    @classmethod
    def get_as_of_version(cls, entity_uid, as_of_date):
        return (
            cls.objects.filter(entity_uid=entity_uid, valid_from__lte=as_of_date, valid_to__gt=as_of_date).first()
            or cls.objects.filter(entity_uid=entity_uid, valid_from__lte=as_of_date, valid_to__isnull=True).first()
        )

    @classmethod
    def get_all_versions(cls, entity_uid):
        return cls.objects.filter(entity_uid=entity_uid).order_by("-valid_from")

    def __str__(self):
        return f"{self.display_name} [{self.entity_type.type_code}]{' (CURRENT)' if self.is_current else ''}"

    def __repr__(self):
        return f"Entity(entity_uid='{self.entity_uid}', display_name='{self.display_name}', is_current={self.is_current})"


UPPER_CODE_VALIDATOR = RegexValidator(
    regex=r"^[A-Z][A-Z0-9_]*$",
    message="Code must start with uppercase letter and contain only uppercase letters, numbers, and underscores",
)


class EntityDetail(models.Model):

    id = models.BigAutoField(primary_key=True)
    entity_uid = models.UUIDField(help_text="Stable unique identifier of the entity this detail belongs to")
    detail_code = models.CharField(max_length=50, validators=[UPPER_CODE_VALIDATOR], help_text="Detail code (e.g., EMAIL, PHONE)")
    value = models.JSONField(null=True, blank=True, help_text="Typed detail value stored as JSON")

    valid_from = models.DateTimeField(default=timezone.now, help_text="Start of validity period")
    valid_to = models.DateTimeField(null=True, blank=True, help_text="End of validity period (null = current)")
    is_current = models.BooleanField(default=True, help_text="Whether this is the current version")
    change_ts = models.DateTimeField(default=timezone.now, help_text="Timestamp when this version was created")
    hashdiff = models.CharField(max_length=64, help_text="MD5 hash of normalized business values")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "entity_detail"
        ordering = ["entity_uid", "detail_code", "-valid_from"]
        verbose_name = "Entity Detail"
        verbose_name_plural = "Entity Details"
        indexes = [
            models.Index(fields=["entity_uid", "detail_code", "is_current"], name="entity_detail_lookup_idx"),
            models.Index(fields=["entity_uid", "valid_from", "valid_to"], name="entity_detail_validity_idx"),
            models.Index(fields=["detail_code", "is_current"], name="entity_detail_code_current_idx"),
        ]
        constraints = [
            models.UniqueConstraint(fields=["entity_uid", "detail_code"], condition=Q(is_current=True), name="entity_detail_unique_current_per_code"),
            models.CheckConstraint(check=Q(valid_to__isnull=True) | Q(valid_from__lte=F("valid_to")), name="entity_detail_valid_date_order"),
        ]

    def save(self, *args, **kwargs):
        self.hashdiff = self.compute_hashdiff()
        super().save(*args, **kwargs)

    def _normalize_value(self):
        if self.value is None:
            return ""
        if isinstance(self.value, str):
            return self.value.strip()
        return json.dumps(self.value, sort_keys=True, separators=(",", ":"))

    def compute_hashdiff(self):
        return hashlib.md5(f"{self.detail_code}|{self._normalize_value()}".encode("utf-8")).hexdigest()

    def close_current_version(self, close_ts=None):
        close_ts = close_ts or timezone.now()
        self.valid_to = close_ts
        self.is_current = False
        self.save(update_fields=["valid_to", "is_current", "updated_at"])

    @classmethod
    def get_current(cls, entity_uid, detail_code):
        return cls.objects.filter(entity_uid=entity_uid, detail_code=detail_code, is_current=True).first()

    @classmethod
    def get_as_of(cls, entity_uid, detail_code, as_of):
        qs = cls.objects.filter(entity_uid=entity_uid, detail_code=detail_code, valid_from__lte=as_of).order_by("-valid_from")
        return qs.filter(valid_to__gt=as_of).first() or qs.filter(valid_to__isnull=True).first()

    def __str__(self):
        return f"{self.detail_code} for {self.entity_uid}{' (CURRENT)' if self.is_current else ''}"

    def __repr__(self):
        return f"EntityDetail(entity_uid='{self.entity_uid}', detail_code='{self.detail_code}', is_current={self.is_current})"
