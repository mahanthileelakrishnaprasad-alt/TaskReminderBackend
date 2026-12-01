from rest_framework import serializers
from .models import TaskTable

class TaskTableSerializer(serializers.ModelSerializer):
    class Meta:
        model = TaskTable
        fields = '__all__'
        read_only_fields = ['user']  # Make the user field read-only
        
