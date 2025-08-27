# core/migrations/0005_entitydetail_exclusion.py
from django.db import migrations

class Migration(migrations.Migration):
    atomic = False  # для безопасности при DDL, и на будущее если захочешь CONCURRENTLY

    dependencies = [
        ('core', '0004_entitydetail'),  # подставь фактическое имя миграции из шага 2
    ]

    operations = [
        migrations.RunSQL(
            sql=r"""
                -- GiST exclusion constraint:
                -- запрещает пересечения по (entity_uid, detail_code, validity_range)
                ALTER TABLE entity_detail
                ADD CONSTRAINT entity_detail_no_overlapping_validity
                EXCLUDE USING gist (
                    entity_uid WITH =,
                    detail_code WITH =,
                    tstzrange(valid_from, COALESCE(valid_to, 'infinity'::timestamptz)) WITH &&
                );
            """,
            reverse_sql=r"""
                ALTER TABLE entity_detail
                DROP CONSTRAINT IF EXISTS entity_detail_no_overlapping_validity;
            """,
        ),
    ]
