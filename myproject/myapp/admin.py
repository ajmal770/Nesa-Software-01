from typing import Any
from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from .models import CustomUser, Task, Notification, TaskComment, TaskAttachment, TaskHistory, ActivityLog


@admin.register(CustomUser)
class CustomUserAdmin(UserAdmin):
    fieldsets: Any = UserAdmin.fieldsets + (  # type: ignore[override]
        ('Custom Profile Fields', {
            'fields': ('role', 'assigned_admin', 'phone_number', 'department', 'avatar', 'username_changed')
        }),
    )
    add_fieldsets: Any = UserAdmin.add_fieldsets + (  # type: ignore[override]
        ('Custom Profile Fields', {
            'fields': ('role', 'assigned_admin', 'phone_number', 'department')
        }),
    )
    list_display: Any = ('username', 'email', 'role', 'assigned_admin', 'is_active', 'is_staff')  # type: ignore[override]
    list_filter: Any = ('role', 'is_active', 'is_staff')  # type: ignore[override]
    search_fields: Any = ('username', 'email', 'first_name', 'last_name')  # type: ignore[override]


@admin.register(Task)
class TaskAdmin(admin.ModelAdmin):
    list_display: Any = ('id', 'title', 'assigned_to', 'status', 'priority', 'progress', 'due_date', 'created_at')  # type: ignore[override]
    list_filter: Any = ('status', 'priority', 'review_status', 'created_at')  # type: ignore[override]
    search_fields: Any = ('title', 'description', 'assigned_to__username')  # type: ignore[override]
    ordering = ('-created_at',)


@admin.register(Notification)
class NotificationAdmin(admin.ModelAdmin):
    list_display: Any = ('id', 'recipient', 'title', 'notification_type', 'is_read', 'created_at')  # type: ignore[override]
    list_filter: Any = ('is_read', 'notification_type', 'created_at')  # type: ignore[override]
    search_fields: Any = ('title', 'message', 'recipient__username')  # type: ignore[override]


@admin.register(TaskComment)
class TaskCommentAdmin(admin.ModelAdmin):
    list_display: Any = ('id', 'task', 'author', 'created_at')  # type: ignore[override]
    search_fields: Any = ('comment', 'author__username', 'task__title')  # type: ignore[override]


@admin.register(TaskAttachment)
class TaskAttachmentAdmin(admin.ModelAdmin):
    list_display: Any = ('id', 'task', 'filename', 'uploaded_by', 'uploaded_at')  # type: ignore[override]
    search_fields: Any = ('filename', 'task__title')  # type: ignore[override]


@admin.register(TaskHistory)
class TaskHistoryAdmin(admin.ModelAdmin):
    list_display: Any = ('id', 'task', 'performed_by', 'action', 'timestamp')  # type: ignore[override]
    list_filter: Any = ('action', 'timestamp')  # type: ignore[override]
    search_fields: Any = ('action', 'details', 'task__title')  # type: ignore[override]


@admin.register(ActivityLog)
class ActivityLogAdmin(admin.ModelAdmin):
    list_display: Any = ('id', 'user', 'action', 'ip_address', 'timestamp')  # type: ignore[override]
    list_filter: Any = ('timestamp',)  # type: ignore[override]
    search_fields: Any = ('action', 'details', 'user__username', 'ip_address')  # type: ignore[override]
