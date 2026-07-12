from django.urls import path
from rest_framework.routers import DefaultRouter

from app.setting.views import (
    CategoryViewSet,
    ProductListCreateAPIView,
    ProductDetailAPIView,
    TaskDetailAPIView,
    TaskListAPIView,
)

router = DefaultRouter()
router.register(r"categories", CategoryViewSet, basename="category")

urlpatterns = [
    path("products/", ProductListCreateAPIView.as_view(), name="product-list-create"),
    path("products/<int:pk>/", ProductDetailAPIView.as_view(), name="product-detail"),
    path("tasks/", TaskListAPIView.as_view(), name="task-list"),
    path("tasks/<int:pk>/", TaskDetailAPIView.as_view(), name="task-detail"),
] + router.urls
