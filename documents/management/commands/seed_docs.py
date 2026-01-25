import os
from django.core.management.base import BaseCommand
from django.core.files import File
from django.conf import settings
from core.models import User
from documents.models import Document, DocumentRegistry, DocumentTemplate

class Command(BaseCommand):
    help = 'Seeds the database with test documents and files'

    def handle(self, *args, **options):
        # Ensure we have a registrator
        registrator = User.objects.filter(role=User.Role.REGISTRATOR).first()
        if not registrator:
            self.stdout.write(self.style.ERROR('Registrator not found. Run seed_users first.'))
            return

        # Seed Registries
        registries = [
            'Протоколӣ',
            'Воридотӣ',
            'Содиротӣ',
            'Дохилӣ'
        ]
        for r_name in registries:
            reg, created = DocumentRegistry.objects.get_or_create(name=r_name)
            if created:
                self.stdout.write(self.style.SUCCESS(f'Феҳрист сохта шуд: {r_name}'))

        test_files_dir = os.path.join(settings.BASE_DIR, 'test_files')

        # Seed Templates
        if os.path.exists(os.path.join(test_files_dir, 'equipment_report.docx')):
            with open(os.path.join(test_files_dir, 'equipment_report.docx'), 'rb') as f:
                template, created = DocumentTemplate.objects.get_or_create(name='БЛАНК.docx')
                if created:
                    template.file.save('БЛАНК.docx', File(f), save=True)
                    self.stdout.write(self.style.SUCCESS('Шаблони БЛАНК.docx илова шуд.'))
        files = [
            {
                'title': 'Лоиҳаи қарор оид ба воридот',
                'filename': 'sample_document.pdf',
                'status': Document.Status.SINGLE_WINDOW,
                'priority': Document.Priority.HIGH,
                'sender': 'ЧДММ "ТехноТаҷ"'
            },
            {
                'title': 'Ҳисоботи техникӣ №45',
                'filename': 'equipment_report.docx',
                'status': Document.Status.PENDING_ENGINEER,
                'priority': Document.Priority.NORMAL,
                'sender': 'Озмунгоҳи алоқа'
            },
            {
                'title': 'Дархост барои сертификатсия',
                'filename': 'sample_document.pdf',
                'status': Document.Status.PENDING_MANAGER,
                'priority': Document.Priority.HIGH,
                'sender': 'ҶДММ "Вавилон-М"'
            }
        ]

        for f_data in files:
            file_path = os.path.join(test_files_dir, f_data['filename'])
            if not os.path.exists(file_path):
                self.stdout.write(self.style.WARNING(f'File {f_data["filename"]} not found in test_files/. Skipping.'))
                continue

            with open(file_path, 'rb') as f:
                django_file = File(f)
                doc = Document.objects.create(
                    title=f_data['title'],
                    status=f_data['status'],
                    priority=f_data['priority'],
                    sender=f_data['sender'],
                    creator=registrator
                )
                doc.file.save(f_data['filename'], django_file, save=True)
                self.stdout.write(self.style.SUCCESS(f'Ҳуҷҷат сохта шуд: {doc.title}'))

        self.stdout.write(self.style.SUCCESS('Ҳамаи ҳуҷҷатҳои тестӣ бо файлҳо илова шуданд.'))
