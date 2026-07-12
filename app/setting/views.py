from django.core.cache import cache
from django.shortcuts import get_object_or_404
from django.utils.decorators import method_decorator
from django.views.decorators.cache import cache_page
from redis.exceptions import ConnectionError as RedisConnectionError
from redis.exceptions import ResponseError as RedisResponseError
from rest_framework import status
from rest_framework.generics import ListCreateAPIView, RetrieveUpdateDestroyAPIView
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework.viewsets import GenericViewSet
from rest_framework import mixins

from django_filters.rest_framework import DjangoFilterBackend
from rest_framework.filters import OrderingFilter, SearchFilter
from app.filters import ProductFilter

from app.setting.cache_utils import CATEGORY_LIST_CACHE_KEY, TASK_LIST_CACHE_KEY
from app.setting.models import Category, Product, Task
from app.setting.serializers import CategorySerializers, ProductSerializer, TaskSerializer


def safe_cache_get(key):
    try:
        return cache.get(key)
    except (RedisConnectionError, RedisResponseError):
        return None


def safe_cache_set(key, value, timeout):
    try:
        cache.set(key, value, timeout)
    except (RedisConnectionError, RedisResponseError):
        pass


def safe_cache_delete(key):
    try:
        cache.delete(key)
    except (RedisConnectionError, RedisResponseError):
        pass


class ProductListCreateAPIView(ListCreateAPIView):
    queryset = Product.objects.prefetch_related("product_image").select_related("category")
    serializer_class = ProductSerializer


class ProductDetailAPIView(RetrieveUpdateDestroyAPIView):
    queryset = Product.objects.prefetch_related("product_image").select_related("category")
    serializer_class = ProductSerializer
    lookup_field = "pk"


class TaskListAPIView(APIView):
    def get(self, request, *args, **kwargs):
        cached_data = cache.get(TASK_LIST_CACHE_KEY)
        if cached_data is not None:
            return Response(cached_data, status=status.HTTP_200_OK)

        queryset = Task.objects.only("id", "title", "priority", "is_completed", "created_at").order_by("-created_at")
        serializer = TaskSerializer(queryset, many=True, context={"list_view": True})
        data = serializer.data
        cache.set(TASK_LIST_CACHE_KEY, data, 60)
        return Response(data, status=status.HTTP_200_OK)

    def post(self, request, *args, **kwargs):
        serializer = TaskSerializer(data=request.data)
        if serializer.is_valid():
            task = serializer.save()
            cache.delete(TASK_LIST_CACHE_KEY)
            return Response(TaskSerializer(task).data, status=status.HTTP_201_CREATED)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


class TaskDetailAPIView(APIView):
    def get(self, request, pk, *args, **kwargs):
        task = get_object_or_404(Task, pk=pk)
        serializer = TaskSerializer(task)
        return Response(serializer.data, status=status.HTTP_200_OK)

    def put(self, request, pk, *args, **kwargs):
        task = get_object_or_404(Task, pk=pk)
        serializer = TaskSerializer(task, data=request.data)
        if serializer.is_valid():
            serializer.save()
            cache.delete(TASK_LIST_CACHE_KEY)
            return Response(serializer.data, status=status.HTTP_200_OK)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

    def patch(self, request, pk, *args, **kwargs):
        task = get_object_or_404(Task, pk=pk)
        serializer = TaskSerializer(task, data=request.data, partial=True)
        if serializer.is_valid():
            serializer.save()
            cache.delete(TASK_LIST_CACHE_KEY)
            return Response(serializer.data, status=status.HTTP_200_OK)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

    def delete(self, request, pk, *args, **kwargs):
        task = get_object_or_404(Task, pk=pk)
        task.delete()
        cache.delete(TASK_LIST_CACHE_KEY)
        return Response(status=status.HTTP_204_NO_CONTENT)


class CategoryViewSet(
    mixins.ListModelMixin,
    mixins.CreateModelMixin,
    mixins.RetrieveModelMixin,
    mixins.UpdateModelMixin,
    mixins.DestroyModelMixin,
    GenericViewSet,
):
    queryset = Category.objects.all()
    serializer_class = CategorySerializers

    def list(self, request, *args, **kwargs):
        cached_data = safe_cache_get(CATEGORY_LIST_CACHE_KEY)
        if cached_data is not None:
            return Response(cached_data)

        queryset = self.filter_queryset(self.get_queryset())
        serializer = self.get_serializer(queryset, many=True)
        data = serializer.data
        safe_cache_set(CATEGORY_LIST_CACHE_KEY, data, 60 * 5)
        return Response(data)

    def perform_create(self, serializer):
        serializer.save()
        safe_cache_delete(CATEGORY_LIST_CACHE_KEY)

    def perform_update(self, serializer):
        serializer.save()
        safe_cache_delete(CATEGORY_LIST_CACHE_KEY)

    def perform_destroy(self, instance):
        instance.delete()
        safe_cache_delete(CATEGORY_LIST_CACHE_KEY)


@method_decorator(cache_page(60 * 5), name='dispatch')
class ProductViewSet(
    mixins.ListModelMixin,
    mixins.CreateModelMixin,
    mixins.RetrieveModelMixin,
    mixins.UpdateModelMixin,
    mixins.DestroyModelMixin,
    GenericViewSet,
):
    queryset = Product.objects.prefetch_related("product_image").select_related("category")
    serializer_class = ProductSerializer
    filter_backends = [DjangoFilterBackend, OrderingFilter, SearchFilter]
    filterset_class = ProductFilter

    def perform_create(self, serializer):
        serializer.save()
        safe_cache_delete(CATEGORY_LIST_CACHE_KEY)

    def perform_update(self, serializer):
        serializer.save()
        safe_cache_delete(CATEGORY_LIST_CACHE_KEY)

    def perform_destroy(self, instance):
        instance.delete()
        safe_cache_delete(CATEGORY_LIST_CACHE_KEY)
