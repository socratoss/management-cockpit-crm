# core/migrations/0001_enable_extensions.py

from django.db import migrations

class Migration(migrations.Migration):
    atomic = False

    dependencies = []

    operations = [
        migrations.RunSQL(
            sql="""
                CREATE EXTENSION IF NOT EXISTS btree_gist;
                CREATE EXTENSION IF NOT EXISTS "uuid-ossp";
            """,
            reverse_sql="""
                DROP EXTENSION IF EXISTS btree_gist;
                DROP EXTENSION IF EXISTS "uuid-ossp";
            """
        ),
    ]