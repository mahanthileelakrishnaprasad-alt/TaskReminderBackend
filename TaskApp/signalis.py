from django.db.models.signals import post_save,post_delete
from django.dispatch import receiver
from TaskApp.CacheKey import TaskKey
from .models import TaskTable
from django.core.cache import cache


@receiver([post_save, post_delete], sender=TaskTable)
def update_task_cache(sender, instance, **kwargs):
    cache.delete(TaskKey(instance.user.id))