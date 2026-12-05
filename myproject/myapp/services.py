from .models import Notification, TaskHistory, ActivityLog


def get_client_ip(request):
    """Extract client IP address from request."""
    if not request:
        return None
    x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
    if x_forwarded_for:
        ip = x_forwarded_for.split(',')[0].strip()
    else:
        ip = request.META.get('REMOTE_ADDR')
    return ip


def log_activity(user, action, details="", request=None):
    """Record an activity log entry."""
    ip_address = get_client_ip(request) if request else None
    return ActivityLog.objects.create(
        user=user if getattr(user, 'is_authenticated', False) else None,
        action=action,
        details=details,
        ip_address=ip_address
    )


def create_notification(recipient, title, message, task=None, sender=None, notification_type='system'):
    """Create an in-app notification for a user."""
    if not recipient:
        return None
    return Notification.objects.create(
        recipient=recipient,
        sender=sender if getattr(sender, 'is_authenticated', False) else None,
        task=task,
        title=title,
        message=message,
        notification_type=notification_type
    )


def record_task_history(task, performed_by, action, details=""):
    """Record an audit trail event on a task."""
    return TaskHistory.objects.create(
        task=task,
        performed_by=performed_by if getattr(performed_by, 'is_authenticated', False) else None,
        action=action,
        details=details
    )
