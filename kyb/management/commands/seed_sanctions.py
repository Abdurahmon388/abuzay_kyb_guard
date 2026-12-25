from django.core.management.base import BaseCommand
from kyb.models import SanctionEntity


class Command(BaseCommand):
    help = "Test uchun soxta sanksiya ro'yxatini bazaga qo'shadi"

    def handle(self, *args, **options):
        entities = [
            {
                'name': 'Shadow Trade LLC',
                'entity_type': SanctionEntity.EntityType.COMPANY,
                'reason': 'Suspected shell company for money laundering',
            },
            {
                'name': 'Iron Gate Holdings',
                'entity_type': SanctionEntity.EntityType.COMPANY,
                'reason': 'OFAC mock sanctions list',
            },
            {
                'name': 'Viktor Volkov',
                'entity_type': SanctionEntity.EntityType.INDIVIDUAL,
                'reason': 'Sanctions evasion investigation',
            },
            {
                'name': 'Johnathan Doe',
                'entity_type': SanctionEntity.EntityType.INDIVIDUAL,
                'reason': 'PEP / High-risk individual mock record',
            },
        ]

        created_count = 0
        for item in entities:
            _, created = SanctionEntity.objects.get_or_create(
                name=item['name'],
                entity_type=item['entity_type'],
                defaults={'reason': item['reason']},
            )
            if created:
                created_count += 1

        self.stdout.write(
            self.style.SUCCESS(f"{created_count} ta yangi sanksiya yozuvi qo'shildi.")
        )