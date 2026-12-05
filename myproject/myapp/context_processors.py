from .models import Notification


def global_task_context(request):
    """
    Expose user role shortcuts and unread notifications count across all templates.
    """
    if not request.user.is_authenticated:
        return {
            'unread_notifications_count': 0,
            'is_superadmin': False,
            'is_admin': False,
            'is_regular_user': False,
        }

    unread_count = Notification.objects.filter(recipient=request.user, is_read=False).count()
    role = request.user.role
    is_superadmin = (role == 'superadmin') or request.user.is_superuser
    is_admin = (role == 'admin')
    is_regular_user = (role == 'user')

    return {
        'unread_notifications_count': unread_count,
        'is_superadmin': is_superadmin,
        'is_admin': is_admin,
        'is_regular_user': is_regular_user,
        'current_user_role': 'SuperAdmin' if is_superadmin else ('Admin' if is_admin else 'User')
    }
