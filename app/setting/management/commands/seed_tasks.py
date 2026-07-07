from datetime import date, timedelta

from django.core.management.base import BaseCommand

from app.setting.models import Task


class Command(BaseCommand):
    help = 'Create sample tasks for the Todo API'

    def handle(self, *args, **options):
        sample_tasks = [
            {
                'title': 'Изучить DRF',
                'description': 'Нужно изучить Django REST Framework на практике',
                'priority': 5,
                'deadline': date.today() + timedelta(days=3),
            },
            {
                'title': 'Сделать проект',
                'description': 'Реализовать API для управления задачами',
                'priority': 4,
                'deadline': date.today() + timedelta(days=7),
            },
        ]

        for payload in sample_tasks:
            Task.objects.get_or_create(
                title=payload['title'],
                defaults={
                    'description': payload['description'],
                    'priority': payload['priority'],
                    'deadline': payload['deadline'],
                }
            )

        self.stdout.write(self.style.SUCCESS('Sample tasks created successfully'))
