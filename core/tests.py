from django.utils import timezone
from django.test import TestCase
from django.core.exceptions import ValidationError
from django.db import IntegrityError

from core.models import EntityType, Entity, EntityDetail
from core.services import SCD2EntityDetailService


class EntityTypeModelTests(TestCase):
    """Tests for the EntityType model."""

    def test_create_entity_type_success(self):
        """Checks successful creation of an EntityType."""
        entity_type = EntityType.objects.create(
            type_code="PERSON",
            name="Person",
            description="Individual person entity"
        )
        self.assertEqual(entity_type.type_code, "PERSON")
        self.assertEqual(entity_type.name, "Person")
        self.assertEqual(entity_type.description, "Individual person entity")
        self.assertTrue(entity_type.is_active)
        self.assertIsNotNone(entity_type.created_at)
        self.assertIsNotNone(entity_type.updated_at)

    def test_entity_type_str_representation(self):
        """Checks string representation of EntityType."""
        entity_type = EntityType.objects.create(
            type_code="INSTITUTION",
            name="Institution"
        )
        self.assertEqual(str(entity_type), "INSTITUTION - Institution")

    def test_entity_type_repr_representation(self):
        """Checks repr representation of EntityType."""
        entity_type = EntityType.objects.create(
            type_code="COMPANY",
            name="Company"
        )
        self.assertEqual(repr(entity_type), "EntityType(type_code='COMPANY', name='Company')")

    def test_type_code_uniqueness(self):
        """Checks that type_code must be unique."""
        EntityType.objects.create(type_code="PERSON", name="Person")
        with self.assertRaises(IntegrityError):
            EntityType.objects.create(type_code="PERSON", name="Another Person")

    def test_type_code_validation_uppercase_start(self):
        """Checks that type_code must start with uppercase letter."""
        entity_type = EntityType(type_code="lowercase", name="Test")
        with self.assertRaises(ValidationError) as cm:
            entity_type.full_clean()
        self.assertIn("type_code", cm.exception.message_dict)

    def test_type_code_validation_valid_formats(self):
        """Checks various valid type_code formats."""
        valid_codes = [
            "PERSON", "INSTITUTION", "FUND_MANAGER",
            "BROKER_DEALER", "A", "A1", "A_B_C", "TEST123"
        ]
        for code in valid_codes:
            EntityType(type_code=code, name=f"Test {code}").full_clean()

    def test_type_code_validation_invalid_formats(self):
        """Checks various invalid type_code formats."""
        invalid_codes = ["lowercase", "123START", "with-dash",
                         "with space", "with.dot", "", "a_mixed_Case"]
        for code in invalid_codes:
            with self.subTest(code=code):
                with self.assertRaises(ValidationError):
                    EntityType(type_code=code, name=f"Test {code}").full_clean()

    def test_optional_description(self):
        """Checks that description is optional."""
        entity_type = EntityType.objects.create(type_code="MINIMAL", name="Minimal Entity Type")
        self.assertIsNone(entity_type.description)
        entity_type_none = EntityType.objects.create(
            type_code="NONE_DESC", name="None Description", description=None
        )
        self.assertIsNone(entity_type_none.description)

    def test_is_active_default(self):
        """Checks that is_active defaults to True."""
        entity_type = EntityType.objects.create(type_code="DEFAULT_ACTIVE", name="Default Active")
        self.assertTrue(entity_type.is_active)

    def test_is_active_can_be_false(self):
        """Checks that is_active can be set to False."""
        entity_type = EntityType.objects.create(type_code="INACTIVE", name="Inactive Entity Type", is_active=False)
        self.assertFalse(entity_type.is_active)

    def test_ordering(self):
        """Checks that EntityTypes are ordered by type_code."""
        EntityType.objects.create(type_code="Z_LAST", name="Last")
        EntityType.objects.create(type_code="A_FIRST", name="First")
        EntityType.objects.create(type_code="M_MIDDLE", name="Middle")
        type_codes = [et.type_code for et in EntityType.objects.all()]
        self.assertEqual(type_codes, ["A_FIRST", "M_MIDDLE", "Z_LAST"])

    def test_max_lengths(self):
        """Checks field max lengths."""
        with self.assertRaises(ValidationError):
            EntityType(type_code="A" * 51, name="Test").full_clean()
        with self.assertRaises(ValidationError):
            EntityType(type_code="TEST", name="A" * 101).full_clean()


class EntityModelTests(TestCase):
    """Tests for the Entity model with SCD2 versioning."""

    def setUp(self):
        self.entity_type = EntityType.objects.create(
            type_code="PERSON",
            name="Person",
            description="Individual person"
        )

    def test_create_entity_success(self):
        """Checks successful creation of an Entity."""
        entity = Entity.objects.create(
            entity_type=self.entity_type,
            display_name="John Doe",
            legal_name="John Smith Doe",
            short_name="John",
            description="Test person"
        )
        self.assertEqual(entity.display_name, "John Doe")
        self.assertEqual(entity.legal_name, "John Smith Doe")
        self.assertEqual(entity.short_name, "John")
        self.assertEqual(entity.entity_type, self.entity_type)
        self.assertTrue(entity.is_active)
        self.assertTrue(entity.is_current)
        self.assertIsNotNone(entity.entity_uid)
        self.assertIsNotNone(entity.hashdiff)
        self.assertIsNone(entity.valid_to)

    def test_entity_str_representation(self):
        """Checks string representation of Entity."""
        entity = Entity.objects.create(entity_type=self.entity_type, display_name="Test Entity")
        self.assertEqual(str(entity), "Test Entity [PERSON] (CURRENT)")

    def test_exclusion_constraint_prevents_overlaps(self):
        """Checks that exclusion constraint prevents overlapping validity periods."""
        entity = Entity.objects.create(
            entity_type=self.entity_type,
            display_name="Test Entity",
            valid_from=timezone.now()
        )
        with self.assertRaises(IntegrityError):
            Entity.objects.create(
                entity_uid=entity.entity_uid,
                entity_type=self.entity_type,
                display_name="Overlapping Entity",
                valid_from=entity.valid_from,
                is_current=False
            )


class EntityDetailModelTests(TestCase):
    """Tests for the EntityDetail model with SCD2 versioning."""

    def setUp(self):
        self.entity_type = EntityType.objects.create(type_code="PERSON", name="Person")
        self.entity = Entity.objects.create(
            entity_type=self.entity_type,
            display_name="John Doe",
            valid_from=timezone.now()
        )
        self.uid = self.entity.entity_uid

    def test_create_detail_success(self):
        """Checks successful creation of an EntityDetail."""
        row = EntityDetail.objects.create(
            entity_uid=self.uid,
            detail_code="EMAIL",
            value="john@example.com",
            valid_from=timezone.now(),
            is_current=True
        )
        self.assertTrue(row.is_current)
        self.assertIsNone(row.valid_to)
        self.assertIsNotNone(row.hashdiff)

    def test_unique_current_per_code(self):
        """Checks that only one current detail per code exists."""
        EntityDetail.objects.create(entity_uid=self.uid, detail_code="EMAIL", value="a@x.com")
        with self.assertRaises(IntegrityError):
            EntityDetail.objects.create(entity_uid=self.uid, detail_code="EMAIL", value="b@x.com")

    def test_exclusion_constraint_blocks_overlap(self):
        """Checks that overlapping validity periods are blocked."""
        t0 = timezone.now()
        EntityDetail.objects.create(
            entity_uid=self.uid,
            detail_code="EMAIL",
            value="a@x.com",
            valid_from=t0,
            is_current=True
        )
        with self.assertRaises(IntegrityError):
            EntityDetail.objects.create(
                entity_uid=self.uid,
                detail_code="EMAIL",
                value="b@x.com",
                valid_from=t0,
                is_current=True
            )

    def test_idempotent_upsert(self):
        """Checks that upsert is idempotent."""
        change_ts = timezone.now()
        created = SCD2EntityDetailService.upsert_detail(
            entity_uid=self.uid, detail_code="EMAIL", value="john@example.com", change_ts=change_ts
        )
        self.assertIsNotNone(created)
        again = SCD2EntityDetailService.upsert_detail(
            entity_uid=self.uid, detail_code="EMAIL", value="john@example.com", change_ts=change_ts
        )
        self.assertIsNone(again)

    def test_version_rollover(self):
        """Checks that new version closes the old one."""
        t1 = timezone.now()
        SCD2EntityDetailService.upsert_detail(self.uid, "EMAIL", "a@x.com", t1)
        t2 = t1 + timezone.timedelta(minutes=5)
        updated = SCD2EntityDetailService.upsert_detail(self.uid, "EMAIL", "b@x.com", t2)
        self.assertIsNotNone(updated)

        old = EntityDetail.objects.filter(entity_uid=self.uid, detail_code="EMAIL", valid_to__isnull=False).first()
        cur = EntityDetail.get_current(self.uid, "EMAIL")

        self.assertIsNotNone(old)
        self.assertIsNotNone(cur)
        self.assertTrue(cur.is_current)
        self.assertFalse(old.is_current)
        self.assertEqual(old.valid_to, t2)
        self.assertEqual(cur.valid_from, t2)
