from django.core.management.base import BaseCommand
from core.models import User

class Command(BaseCommand):
    help = 'Создает тестовые аккаунты для каждой роли'

    def handle(self, *args, **options):
        users = [
            {
                'username': 'admin',
                'first_name': 'Администратор',
                'last_name': 'Системы',
                'role': User.Role.ADMIN,
                'email': 'admin@docuflow.tj',
                'is_superuser': True,
                'can_upload': True,
                'can_view_all': True,
                'can_delete': True,
                'can_view_registry': True,
                'can_view_audit': True
            },
            {
                'username': 'director',
                'first_name': 'Алиев',
                'last_name': 'А.',
                'role': User.Role.DIRECTOR,
                'email': 'director@docuflow.tj'
            },
            {
                'username': 'deputy',
                'first_name': 'Солеҳов',
                'last_name': 'М.',
                'role': User.Role.DEPUTY,
                'email': 'deputy@docuflow.tj'
            },
            {
                'username': 'manager',
                'first_name': 'Ҳасанов',
                'last_name': 'Б.',
                'role': User.Role.MANAGER,
                'email': 'manager@docuflow.tj'
            },
            {
                'username': 'engineer',
                'first_name': 'Каримов',
                'last_name': 'Ҷ.',
                'role': User.Role.ENGINEER,
                'email': 'engineer@docuflow.tj'
            },
            {
                'username': 'registrator',
                'first_name': 'Назарова',
                'last_name': 'Ф.',
                'role': User.Role.REGISTRATOR,
                'email': 'registrator@docuflow.tj'
            },
        ]

        password = 'docuflow2026'

        for u_data in users:
            user, created = User.objects.get_or_create(
                username=u_data['username'],
                defaults={
                    'first_name': u_data['first_name'],
                    'last_name': u_data['last_name'],
                    'role': u_data['role'],
                    'email': u_data['email'],
                    'is_staff': True,
                    'is_superuser': u_data.get('is_superuser', False),
                    'can_upload': u_data.get('can_upload', False),
                    'can_view_all': u_data.get('can_view_all', False),
                    'can_delete': u_data.get('can_delete', False),
                    'can_view_registry': u_data.get('can_view_registry', False),
                    'can_view_audit': u_data.get('can_view_audit', False),
                }
            )
            if created:
                user.set_password(password)
                user.save()
                self.stdout.write(self.style.SUCCESS(f'Корбар "{u_data["username"]}" сохта шуд.'))
            else:
                user.role = u_data['role']
                user.save()
                self.stdout.write(self.style.WARNING(f'Корбар "{u_data["username"]}" аллакай мавҷуд аст.'))

        self.stdout.write(self.style.SUCCESS('Ҳамаи аккаунтҳо омодаанд. Парол: docuflow2026'))
