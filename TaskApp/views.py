from django.core.cache import cache
from rest_framework import viewsets
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.pagination import PageNumberPagination

from .CacheKey import TaskKey
from .models import TaskTable
from .serilizeres import TaskTableSerializer



class TaskTableViewSet(viewsets.ModelViewSet):
    permission_classes = [IsAuthenticated]
    serializer_class = TaskTableSerializer

    def get_queryset(self):
        return TaskTable.objects.filter(user=self.request.user)

    def list(self, request, *args, **kwargs):
        cache_key = TaskKey(request.user.id)
        cached_data = cache.get(cache_key)

        if cached_data is not None:
            print(f"Cache hit for user {request.user.id}")
            return Response(cached_data)
        print(f"Cache miss for user {request.user.id}. Fetching from database.")

        queryset = self.filter_queryset(self.get_queryset())
        serializer = self.get_serializer(queryset, many=True)
        cache.set(cache_key, serializer.data, timeout=300)
        return Response(serializer.data)
    def perform_create(self, serializer):
        return serializer.save(user=self.request.user)
    def perform_update(self, serializer):
        return serializer.save(user=self.request.user)