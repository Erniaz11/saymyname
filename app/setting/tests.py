from datetime import date, timedelta

from django.core.files.uploadedfile import SimpleUploadedFile
from django.core.cache import cache
from django.test import TestCase, override_settings
from django.urls import reverse
from rest_framework.test import APITestCase

from app.setting.models import Category, Task
from app.setting.cache_utils import CATEGORY_LIST_CACHE_KEY


@override_settings(
    CACHES={
        "default": {
            "BACKEND": "django.core.cache.backends.locmem.LocMemCache",
            "LOCATION": "test-cache",
        }
    }
)
class CategoryCacheTests(TestCase):
    def test_category_list_cache_is_cleared_on_create(self):
        cache.delete(CATEGORY_LIST_CACHE_KEY)
        cache.set(CATEGORY_LIST_CACHE_KEY, {"cached": True}, 60)

        Category.objects.create(
            name="Новая категория",
            image=SimpleUploadedFile("category.jpg", b"fake-image", content_type="image/jpeg"),
        )

        self.assertIsNone(cache.get(CATEGORY_LIST_CACHE_KEY))


@override_settings(
    CACHES={
        "default": {
            "BACKEND": "django.core.cache.backends.locmem.LocMemCache",
            "LOCATION": "task-cache",
        }
    }
)
class TaskApiTests(APITestCase):
    def test_list_tasks_returns_limited_fields_and_sorted_order(self):
        Task.objects.create(
            title="Изучить DRF",
            description="Нужно изучить DRF на практике",
            priority=5,
            deadline=date.today() + timedelta(days=2),
        )
        Task.objects.create(
            title="Сделать проект",
            description="Нужно завершить todo api",
            priority=4,
            deadline=date.today() + timedelta(days=1),
        )

        response = self.client.get(reverse("task-list"))

        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.data), 2)
        self.assertNotIn("description", response.data[0])
        self.assertIn("title", response.data[0])
        self.assertEqual(response.data[0]["title"], "Сделать проект")

    def test_create_task_with_past_deadline_returns_400(self):
        response = self.client.post(
            reverse("task-list"),
            {
                "title": "Сделать задачу",
                "description": "Описания должно быть достаточно",
                "priority": 3,
                "deadline": (date.today() - timedelta(days=1)).isoformat(),
            },
            format="json",
        )

        self.assertEqual(response.status_code, 400)
