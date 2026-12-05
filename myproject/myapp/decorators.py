from functools import wraps
from django.core.exceptions import PermissionDenied
from django.shortcuts import redirect
from django.contrib import messages


def superadmin_required(view_func):
    """
    Decorator requiring the user to have SuperAdmin role or be a Django superuser.
    """
    @wraps(view_func)
    def _wrapped_view(request, *args, **kwargs):
        if not request.user.is_authenticated:
            return redirect('login')
        if not (request.user.role == 'superadmin' or request.user.is_superuser):
            messages.error(request, "Access denied: SuperAdmin role required.")
            raise PermissionDenied("You do not have permission to access the SuperAdmin panel.")
        return view_func(request, *args, **kwargs)
    return _wrapped_view


def admin_required(view_func):
    """
    Decorator requiring the user to have Admin or SuperAdmin role.
    """
    @wraps(view_func)
    def _wrapped_view(request, *args, **kwargs):
        if not request.user.is_authenticated:
            return redirect('login')
        if not (request.user.role in ['admin', 'superadmin'] or request.user.is_superuser):
            messages.error(request, "Access denied: Admin role required.")
            raise PermissionDenied("You do not have permission to access the Admin panel.")
        return view_func(request, *args, **kwargs)
    return _wrapped_view


def role_required(allowed_roles):
    """
    Decorator requiring user to have one of the specified roles.
    """
    def decorator(view_func):
        @wraps(view_func)
        def _wrapped_view(request, *args, **kwargs):
            if not request.user.is_authenticated:
                return redirect('login')
            if request.user.is_superuser or request.user.role in allowed_roles:
                return view_func(request, *args, **kwargs)
            messages.error(request, "You do not have permission to access this resource.")
            raise PermissionDenied("Access denied.")
        return _wrapped_view
    return decorator
