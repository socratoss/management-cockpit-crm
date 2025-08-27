from django.core.management.base import BaseCommand
from django.db import transaction
from core.models import EntityType


class Command(BaseCommand):
    help = 'Load standard entity types into the database'

    def add_arguments(self, parser):
        parser.add_argument(
            '--force',
            action='store_true',
            help='Force update existing entity types',
        )

    def handle(self, *args, **options):
        force_update = options['force']

        standard_entity_types = [
            {
                'type_code': 'PERSON',
                'name': 'Person',
                'description': 'Individual person entity (natural person)',
            },
            {
                'type_code': 'INSTITUTION',
                'name': 'Institution',
                'description': 'Institutional entity (legal entity, corporation, organization)',
            },
            {
                'type_code': 'FUND',
                'name': 'Investment Fund',
                'description': 'Investment fund or collective investment scheme',
            },
            {
                'type_code': 'BROKER_DEALER',
                'name': 'Broker-Dealer',
                'description': 'Brokerage firm or dealer in securities',
            },
            {
                'type_code': 'CUSTODIAN',
                'name': 'Custodian',
                'description': 'Custody provider for securities and assets',
            },
            {
                'type_code': 'BANK',
                'name': 'Bank',
                'description': 'Banking institution',
            },
            {
                'type_code': 'EXCHANGE',
                'name': 'Exchange',
                'description': 'Trading exchange or marketplace',
            },
            {
                'type_code': 'REGULATOR',
                'name': 'Regulatory Body',
                'description': 'Financial regulatory authority or government body',
            },
        ]

        created_count = 0
        updated_count = 0
        skipped_count = 0

        with transaction.atomic():
            for entity_type_data in standard_entity_types:
                type_code = entity_type_data['type_code']

                try:
                    entity_type, created = EntityType.objects.get_or_create(
                        type_code=type_code,
                        defaults=entity_type_data
                    )

                    if created:
                        created_count += 1
                        self.stdout.write(
                            self.style.SUCCESS(f'Created entity type: {type_code}')
                        )
                    elif force_update:
                        # Update existing entity type
                        for key, value in entity_type_data.items():
                            if key != 'type_code':  # Don't update the key field
                                setattr(entity_type, key, value)
                        entity_type.save()
                        updated_count += 1
                        self.stdout.write(
                            self.style.WARNING(f'Updated entity type: {type_code}')
                        )
                    else:
                        skipped_count += 1
                        self.stdout.write(
                            self.style.NOTICE(f'Skipped existing entity type: {type_code}')
                        )

                except Exception as e:
                    self.stdout.write(
                        self.style.ERROR(f'Error processing {type_code}: {str(e)}')
                    )
                    raise

        # Summary
        self.stdout.write(
            self.style.SUCCESS(
                f'\nSummary:\n'
                f'Created: {created_count}\n'
                f'Updated: {updated_count}\n'
                f'Skipped: {skipped_count}\n'
                f'Total processed: {len(standard_entity_types)}'
            )
        )