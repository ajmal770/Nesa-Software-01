from rest_framework import serializers
from .models import CustomUser, Task


class UserSerializer(serializers.ModelSerializer):
    assigned_admin_username = serializers.CharField(source='assigned_admin.username', read_only=True)

    class Meta:
        model = CustomUser
        fields = [
            'id', 'username', 'email', 'first_name', 'last_name',
            'role', 'assigned_admin', 'assigned_admin_username',
            'is_active', 'date_joined'
        ]
        read_only_fields = ['id', 'date_joined']


class TaskSerializer(serializers.ModelSerializer):
    assigned_to_username = serializers.CharField(source='assigned_to.username', read_only=True)
    created_by_username = serializers.CharField(source='created_by.username', read_only=True)

    class Meta:
        model = Task
        fields = [
            'id', 'title', 'description', 'status', 'priority', 'progress',
            'start_date', 'due_date', 'completed_at', 'completion_report',
            'worked_hours', 'assigned_to', 'assigned_to_username',
            'created_by', 'created_by_username',
            'review_status', 'review_feedback',
            'created_at', 'updated_at'
        ]
        read_only_fields = ['id', 'created_at', 'updated_at']


class TaskCompletionSerializer(serializers.ModelSerializer):
    class Meta:
        model = Task
        fields = ['status', 'completion_report', 'worked_hours']

    def validate(self, attrs):
        status = attrs.get('status')
        if status == 'completed':
            if not attrs.get('completion_report'):
                raise serializers.ValidationError({
                    "completion_report": "Completion report is required when completing a task."
                })
            worked_hours = attrs.get('worked_hours')
            if worked_hours is None or worked_hours <= 0:
                raise serializers.ValidationError({
                    "worked_hours": "Worked hours must be greater than zero when completing a task."
                })
        return attrs
