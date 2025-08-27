from django.db import transaction
from django.utils import timezone

import uuid

from typing import Optional, Dict, Any

from core.models import Entity, EntityType, EntityDetail


class SCD2EntityService:
    """Service class for SCD2 operations on Entity model."""

    @staticmethod
    def create_entity(entity_data: Dict[str, Any], change_ts: Optional[timezone.datetime] = None) -> Entity:
        if change_ts is None:
            change_ts = timezone.now()

        entity_type_code = entity_data.get("entity_type")
        if isinstance(entity_type_code, str):
            try:
                entity_type = EntityType.objects.get(type_code=entity_type_code, is_active=True)
            except EntityType.DoesNotExist:
                raise ValueError(f"Invalid entity type: {entity_type_code}")
        else:
            entity_type = entity_data.get("entity_type")
            if not isinstance(entity_type, EntityType):
                raise ValueError("entity_type must be EntityType instance or type_code string")

        entity = Entity(
            entity_uid=entity_data.get("entity_uid", uuid.uuid4()),
            entity_type=entity_type,
            display_name=entity_data.get("display_name", ""),
            legal_name=entity_data.get("legal_name"),
            short_name=entity_data.get("short_name"),
            description=entity_data.get("description"),
            is_active=entity_data.get("is_active", True),
            valid_from=change_ts,
            valid_to=None,
            is_current=True,
            change_ts=change_ts,
        )
        entity.save()
        return entity

    @staticmethod
    @transaction.atomic
    def update_entity(
        entity_uid: uuid.UUID,
        entity_data: Dict[str, Any],
        change_ts: Optional[timezone.datetime] = None,
    ) -> Optional[Entity]:
        if change_ts is None:
            change_ts = timezone.now()

        try:
            current_entity = Entity.objects.get(entity_uid=entity_uid, is_current=True)
        except Entity.DoesNotExist:
            raise Entity.DoesNotExist(f"No current version found for entity_uid: {entity_uid}")

        entity_type = entity_data.get("entity_type", current_entity.entity_type)
        if isinstance(entity_type, str):
            try:
                entity_type = EntityType.objects.get(type_code=entity_type, is_active=True)
            except EntityType.DoesNotExist:
                raise ValueError(f"Invalid entity type: {entity_type}")

        temp_entity = Entity(
            entity_type=entity_type,
            display_name=entity_data.get("display_name", current_entity.display_name),
            legal_name=entity_data.get("legal_name", current_entity.legal_name),
            short_name=entity_data.get("short_name", current_entity.short_name),
            description=entity_data.get("description", current_entity.description),
            is_active=entity_data.get("is_active", current_entity.is_active),
        )
        new_hashdiff = temp_entity.compute_hashdiff()

        if current_entity.hashdiff == new_hashdiff:
            return None

        current_entity.close_current_version(change_ts)

        new_entity = Entity(
            entity_uid=entity_uid,
            entity_type=entity_type,
            display_name=temp_entity.display_name,
            legal_name=temp_entity.legal_name,
            short_name=temp_entity.short_name,
            description=temp_entity.description,
            is_active=temp_entity.is_active,
            valid_from=change_ts,
            valid_to=None,
            is_current=True,
            change_ts=change_ts,
        )
        new_entity.save()
        return new_entity

    @staticmethod
    def get_entity_history(entity_uid: uuid.UUID) -> list[Entity]:
        return list(Entity.objects.filter(entity_uid=entity_uid).order_by("-valid_from"))

    @staticmethod
    def get_entity_as_of(entity_uid: uuid.UUID, as_of_date: timezone.datetime) -> Optional[Entity]:
        return Entity.get_as_of_version(entity_uid, as_of_date)

    @staticmethod
    def get_current_entity(entity_uid: uuid.UUID) -> Optional[Entity]:
        return Entity.get_current_version(entity_uid)

    @staticmethod
    def soft_delete_entity(entity_uid: uuid.UUID, change_ts: Optional[timezone.datetime] = None) -> Optional[Entity]:
        return SCD2EntityService.update_entity(
            entity_uid=entity_uid,
            entity_data={"is_active": False},
            change_ts=change_ts,
        )

    @staticmethod
    def reactivate_entity(entity_uid: uuid.UUID, change_ts: Optional[timezone.datetime] = None) -> Optional[Entity]:
        return SCD2EntityService.update_entity(
            entity_uid=entity_uid,
            entity_data={"is_active": True},
            change_ts=change_ts,
        )


class SCD2EntityDetailService:
    """Service class for SCD2 operations on EntityDetail model."""

    @staticmethod
    def _assert_entity_exists(entity_uid: uuid.UUID):
        if not Entity.objects.filter(entity_uid=entity_uid).exists():
            raise ValueError(f"Entity with entity_uid {entity_uid} does not exist")

    @staticmethod
    def _normalize_detail_code(detail_code: str) -> str:
        if not detail_code:
            raise ValueError("detail_code is required")
        return detail_code.strip().upper()

    @staticmethod
    @transaction.atomic
    def upsert_detail(
        entity_uid: uuid.UUID,
        detail_code: str,
        value: Any,
        change_ts: Optional[timezone.datetime] = None,
    ) -> Optional[EntityDetail]:
        if change_ts is None:
            change_ts = timezone.now()

        SCD2EntityDetailService._assert_entity_exists(entity_uid)
        code = SCD2EntityDetailService._normalize_detail_code(detail_code)

        current = EntityDetail.get_current(entity_uid, code)

        temp = EntityDetail(entity_uid=entity_uid, detail_code=code, value=value)
        new_hash = temp.compute_hashdiff()

        if current and current.hashdiff == new_hash:
            return None

        if current:
            current.close_current_version(change_ts)

        new_row = EntityDetail(
            entity_uid=entity_uid,
            detail_code=code,
            value=value,
            valid_from=change_ts,
            valid_to=None,
            is_current=True,
            change_ts=change_ts,
        )
        new_row.save()
        return new_row

    @staticmethod
    @transaction.atomic
    def upsert_many(
        entity_uid: uuid.UUID,
        details: Dict[str, Any],
        change_ts: Optional[timezone.datetime] = None,
    ) -> Dict[str, Optional[EntityDetail]]:
        results: Dict[str, Optional[EntityDetail]] = {}
        for code, value in details.items():
            results[code] = SCD2EntityDetailService.upsert_detail(
                entity_uid=entity_uid,
                detail_code=code,
                value=value,
                change_ts=change_ts,
            )
        return results

    @staticmethod
    def get_current_snapshot(entity_uid: uuid.UUID) -> Dict[str, Any]:
        rows = EntityDetail.objects.filter(entity_uid=entity_uid, is_current=True)
        return {r.detail_code: r.value for r in rows}

    @staticmethod
    def get_history(entity_uid: uuid.UUID, detail_code: str) -> list[EntityDetail]:
        return list(
            EntityDetail.objects.filter(entity_uid=entity_uid, detail_code=detail_code).order_by("-valid_from")
        )
