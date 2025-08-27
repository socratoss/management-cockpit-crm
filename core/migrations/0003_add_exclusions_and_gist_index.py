from django.db import migrations


class Migration(migrations.Migration):
    atomic = False  # Требуется для CONCURRENTLY операций

    dependencies = [
        ('core', '0002_initial'),
    ]

    operations = [
        # Создание GIST индекса для exclusion constraint
        migrations.RunSQL(
            sql="""
                CREATE INDEX CONCURRENTLY IF NOT EXISTS entity_validity_range_gist_idx
                    ON entity USING gist (
                    entity_uid,
                    tstzrange(valid_from, COALESCE (valid_to, 'infinity'::timestamptz))
                    );
                """,
            reverse_sql="DROP INDEX IF EXISTS entity_validity_range_gist_idx;"
        ),

        # Создание exclusion constraint
        migrations.RunSQL(
            sql="""
                ALTER TABLE entity
                    ADD CONSTRAINT entity_no_overlapping_validity EXCLUDE USING gist (
                entity_uid WITH =, 
                tstzrange(valid_from, COALESCE(valid_to, 'infinity'::timestamptz)) WITH &&
            );
                """,
            reverse_sql="ALTER TABLE entity DROP CONSTRAINT IF EXISTS entity_no_overlapping_validity;"
        ),
    ]