import csv
from datetime import timedelta
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import login, logout
from django.contrib.auth.views import LoginView, PasswordChangeView
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.core.paginator import Paginator
from django.contrib import messages
from django.http import HttpResponse
from django.urls import reverse_lazy, reverse
from django.utils import timezone
from django.utils.decorators import method_decorator
from django.views.decorators.cache import never_cache
from django.db.models import Count, Q, Sum

from .models import (
    CustomUser, Task, Notification, TaskComment,
    TaskAttachment, ActivityLog
)
from .forms import (
    UserCreateForm, UserEditForm, UserProfileForm, UserSignUpForm,
    TaskForm, TaskCompletionForm
)
from .decorators import superadmin_required, admin_required
from .services import log_activity, create_notification, record_task_history


# ==============================================================================
# AUTHENTICATION & PROFILE VIEWS
# ==============================================================================

@method_decorator(never_cache, name='dispatch')
class CustomLoginView(LoginView):
    template_name = 'registration/login.html'
    redirect_authenticated_user = True

    def get_success_url(self):
        user = self.request.user
        log_activity(user, "User Logged In", f"Logged in from {self.request.META.get('REMOTE_ADDR')}", self.request)
        if user.role == 'superadmin' or user.is_superuser:
            return reverse('superadmin_dashboard')
        elif user.role == 'admin':
            return reverse('admin_dashboard')
        return reverse('user_dashboard')


def custom_logout(request):
    if request.user.is_authenticated:
        log_activity(request.user, "User Logged Out", "", request)
    logout(request)
    messages.success(request, "You have been logged out successfully.")
    return redirect('login')


def csrf_failure_view(request, reason=""):
    """Render a clear, user-friendly 403 CSRF page with a quick reload link."""
    return render(request, '403_csrf.html', {'reason': reason}, status=403)


@never_cache
def signup_view(request):
    """Public self-registration view creating standard 'user' accounts."""
    if request.user.is_authenticated:
        return redirect('home')

    if request.method == 'POST':
        form = UserSignUpForm(request.POST)
        if form.is_valid():
            user = form.save()
            log_activity(user, "User Signed Up", f"Self-registered user {user.username}", request)
            create_notification(
                recipient=user,
                title="Welcome to TaskFlow Pro!",
                message="Your account has been created. You can view your assigned tasks on your dashboard.",
                notification_type='system',
            )
            login(request, user, backend='myapp.backends.EmailOrUsernameModelBackend')
            messages.success(request, f"Welcome, {user.username}! Your account has been created.")
            return redirect('user_dashboard')
    else:
        form = UserSignUpForm()

    return render(request, 'registration/signup.html', {'form': form})


@login_required
def home(request):
    """Smart router to appropriate dashboard based on user role."""
    user = request.user
    if user.role == 'superadmin' or user.is_superuser:
        return redirect('superadmin_dashboard')
    elif user.role == 'admin':
        return redirect('admin_dashboard')
    return redirect('user_dashboard')


@login_required
def profile_view(request):
    """User profile page with edit options."""
    user = request.user
    if request.method == 'POST':
        old_username = user.username
        form = UserProfileForm(request.POST, request.FILES, instance=user)
        if form.is_valid():
            updated_user = form.save()
            details = f"Username changed from {old_username} to {updated_user.username}" if updated_user.username != old_username else ""
            log_activity(updated_user, "Updated Profile Details", details, request)
            messages.success(request, "Your profile has been updated successfully.")
            return redirect('profile')
        user.refresh_from_db()
    else:
        form = UserProfileForm(instance=user)

    assigned_team_count = user.assigned_users.count() if user.role == 'admin' else 0
    assigned_tasks_count = Task.objects.filter(assigned_to=user).count()

    context = {
        'form': form,
        'assigned_team_count': assigned_team_count,
        'assigned_tasks_count': assigned_tasks_count,
    }
    return render(request, 'profile.html', context)


class CustomPasswordChangeView(PasswordChangeView):
    template_name = 'registration/password_change.html'
    success_url = reverse_lazy('profile')

    def form_valid(self, form):
        messages.success(self.request, "Your password has been changed successfully.")
        log_activity(self.request.user, "Changed Password", "", self.request)
        return super().form_valid(form)


# ==============================================================================
# SUPERADMIN VIEWS
# ==============================================================================

@login_required
@superadmin_required
def superadmin_dashboard(request):
    """Comprehensive SuperAdmin dashboard with real DB metrics."""
    today = timezone.now().date()

    # User metrics
    total_users = CustomUser.objects.count()
    total_admins = CustomUser.objects.filter(role='admin').count()
    total_regular_users = CustomUser.objects.filter(role='user').count()
    active_users = CustomUser.objects.filter(is_active=True).count()
    inactive_users = total_users - active_users

    # Task metrics
    total_tasks = Task.objects.count()
    pending_tasks = Task.objects.filter(status='pending').count()
    in_progress_tasks = Task.objects.filter(status='in_progress').count()
    completed_tasks_count = Task.objects.filter(status='completed').count()
    overdue_tasks = Task.objects.filter(due_date__lt=today).exclude(status='completed').count()
    under_review_tasks = Task.objects.filter(review_status='under_review').count()

    completion_rate = round((completed_tasks_count / total_tasks * 100), 1) if total_tasks > 0 else 0

    # Recent lists
    recent_tasks = Task.objects.select_related('assigned_to', 'created_by').order_by('-created_at')[:8]
    recent_users = CustomUser.objects.select_related('assigned_admin').order_by('-date_joined')[:6]
    recent_activities = ActivityLog.objects.select_related('user').order_by('-timestamp')[:8]

    context = {
        'total_users': total_users,
        'total_admins': total_admins,
        'total_regular_users': total_regular_users,
        'active_users': active_users,
        'inactive_users': inactive_users,
        'total_tasks': total_tasks,
        'pending_tasks': pending_tasks,
        'in_progress_tasks': in_progress_tasks,
        'completed_tasks_count': completed_tasks_count,
        'overdue_tasks': overdue_tasks,
        'under_review_tasks': under_review_tasks,
        'completion_rate': completion_rate,
        'recent_tasks': recent_tasks,
        'recent_users': recent_users,
        'recent_activities': recent_activities,
    }
    return render(request, 'superadmin_dashboard.html', context)


@login_required
@superadmin_required
def users_list(request):
    """List, search, filter and paginate all users in the system."""
    queryset = CustomUser.objects.select_related('assigned_admin').order_by('-date_joined')

    # Search & filters
    search_query = request.GET.get('q', '').strip()
    role_filter = request.GET.get('role', '').strip()
    status_filter = request.GET.get('status', '').strip()
    admin_filter = request.GET.get('admin', '').strip()

    if search_query:
        queryset = queryset.filter(
            Q(username__icontains=search_query)
            | Q(email__icontains=search_query)
            | Q(first_name__icontains=search_query)
            | Q(last_name__icontains=search_query)
        )

    if role_filter:
        queryset = queryset.filter(role=role_filter)

    if status_filter == 'active':
        queryset = queryset.filter(is_active=True)
    elif status_filter == 'inactive':
        queryset = queryset.filter(is_active=False)

    if admin_filter:
        queryset = queryset.filter(assigned_admin_id=admin_filter)

    paginator = Paginator(queryset, 10)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)

    admins = CustomUser.objects.filter(role='admin', is_active=True)

    context = {
        'page_obj': page_obj,
        'search_query': search_query,
        'role_filter': role_filter,
        'status_filter': status_filter,
        'admin_filter': admin_filter,
        'admins': admins,
        'total_count': queryset.count(),
    }
    return render(request, 'users_list.html', context)


@login_required
@superadmin_required
def create_user(request):
    """Create a new user or admin with secure password hashing."""
    if request.method == "POST":
        form = UserCreateForm(request.POST)
        if form.is_valid():
            user = form.save()
            log_activity(request.user, "Created User", f"Created {user.role}: {user.username}", request)
            messages.success(request, f"User '{user.username}' ({user.get_role_display()}) was created successfully.")
            return redirect('users_list')
    else:
        form = UserCreateForm()

    return render(request, 'create_user.html', {'form': form})


@login_required
@superadmin_required
def edit_user(request, id):
    """Edit user details without corrupting existing password."""
    user = get_object_or_404(CustomUser, id=id)

    if request.method == "POST":
        form = UserEditForm(request.POST, instance=user)
        if form.is_valid():
            form.save()
            log_activity(request.user, "Edited User", f"Edited {user.username}", request)
            messages.success(request, f"User '{user.username}' was updated successfully.")
            return redirect('users_list')
    else:
        form = UserEditForm(instance=user)

    return render(request, 'edit_user.html', {'form': form, 'target_user': user})


@login_required
@superadmin_required
def toggle_user_status(request, user_id):
    """Activate or deactivate a user account."""
    if request.method != "POST":
        return HttpResponse("Method Not Allowed", status=405)

    user = get_object_or_404(CustomUser, id=user_id)
    if user == request.user:
        messages.error(request, "You cannot deactivate your own account.")
        return redirect('users_list')

    user.is_active = not user.is_active
    user.save()
    status_str = "activated" if user.is_active else "deactivated"
    log_activity(request.user, f"User {status_str.title()}", f"{user.username} was {status_str}", request)
    messages.success(request, f"User '{user.username}' has been {status_str}.")
    return redirect('users_list')


@login_required
@superadmin_required
def delete_user(request, user_id):
    """Secure user deletion with confirmation and POST verification."""
    user = get_object_or_404(CustomUser, id=user_id)

    if user == request.user:
        messages.error(request, "You cannot delete your own account.")
        return redirect('users_list')

    if request.method == "POST":
        username = user.username
        user.delete()
        log_activity(request.user, "Deleted User", f"Deleted user {username}", request)
        messages.success(request, f"User '{username}' was deleted successfully.")
        return redirect('users_list')

    return render(request, "confirm_delete.html", {
        "title": f"Delete User: {user.username}",
        "message": f"Are you sure you want to delete user '{user.username}' ({user.email})? This action cannot be undone.",
        "cancel_url": reverse('users_list')
    })


# ==============================================================================
# ADMIN VIEWS
# ==============================================================================

@login_required
@admin_required
def admin_dashboard(request):
    """Admin dashboard scoped to team members and their tasks."""
    user = request.user
    today = timezone.now().date()

    if user.role == 'superadmin' or user.is_superuser:
        team_members = CustomUser.objects.filter(role__in=['user', 'admin']).exclude(id=user.id)
        team_tasks = Task.objects.all().select_related('assigned_to', 'created_by')
    else:
        team_members = user.assigned_users.all()
        team_tasks = Task.objects.filter(
            Q(assigned_to__in=team_members) | Q(created_by=user)
        ).select_related('assigned_to', 'created_by').distinct()

    # Statistics
    total_members = team_members.count()
    total_assigned_tasks = team_tasks.count()
    pending_tasks = team_tasks.filter(status='pending').count()
    in_progress_tasks = team_tasks.filter(status='in_progress').count()
    completed_tasks_count = team_tasks.filter(status='completed').count()
    overdue_tasks = team_tasks.filter(due_date__lt=today).exclude(status='completed').count()
    awaiting_review = team_tasks.filter(review_status='under_review').count()

    completion_rate = round((completed_tasks_count / total_assigned_tasks * 100), 1) if total_assigned_tasks > 0 else 0

    # Team member workload summary
    members_with_workload = []
    for member in team_members[:10]:
        t_count = Task.objects.filter(assigned_to=member).count()
        c_count = Task.objects.filter(assigned_to=member, status='completed').count()
        members_with_workload.append({
            'user': member,
            'total_tasks': t_count,
            'completed_tasks': c_count,
            'pending_tasks': t_count - c_count,
        })

    recent_team_tasks = team_tasks.order_by('-created_at')[:8]

    context = {
        'total_members': total_members,
        'total_assigned_tasks': total_assigned_tasks,
        'pending_tasks': pending_tasks,
        'in_progress_tasks': in_progress_tasks,
        'completed_tasks_count': completed_tasks_count,
        'overdue_tasks': overdue_tasks,
        'awaiting_review': awaiting_review,
        'completion_rate': completion_rate,
        'members_with_workload': members_with_workload,
        'recent_team_tasks': recent_team_tasks,
    }
    return render(request, 'admin_dashboard.html', context)


@login_required
@admin_required
def team_members_list(request):
    """View team members assigned to current admin."""
    user = request.user
    if user.role == 'superadmin' or user.is_superuser:
        members = CustomUser.objects.filter(role='user').select_related('assigned_admin')
    else:
        members = user.assigned_users.all()

    return render(request, 'team_members.html', {'members': members})


# ==============================================================================
# TASK MANAGEMENT VIEWS
# ==============================================================================

@login_required
@admin_required
def assign_task(request):
    """Create and assign a task with validation and team scoping."""
    if request.method == 'POST':
        form = TaskForm(request.POST, current_user=request.user)
        if form.is_valid():
            task = form.save(commit=False)
            task.created_by = request.user
            task.priority = request.POST.get('priority', 'medium')
            task.start_date = request.POST.get('start_date') or timezone.now().date()
            task.save()

            record_task_history(task, request.user, "Task Created", f"Assigned to {task.assigned_to.username}")
            create_notification(
                recipient=task.assigned_to,
                sender=request.user,
                task=task,
                notification_type='task_assigned',
                title="New Task Assigned",
                message=f"You have been assigned to task: '{task.title}'"
            )
            log_activity(request.user, "Created Task", f"Task: {task.title}", request)
            messages.success(request, f"Task '{task.title}' was successfully assigned to {task.assigned_to.username}.")
            return redirect('all_tasks')
    else:
        form = TaskForm(current_user=request.user)

    return render(request, 'assign_task.html', {'form': form})


@login_required
def all_tasks(request):
    """Browse all tasks accessible to the current user with search & filters."""
    user = request.user
    today = timezone.now().date()

    if user.role == 'superadmin' or user.is_superuser:
        queryset = Task.objects.all().select_related('assigned_to', 'created_by')
    elif user.role == 'admin':
        team_members = user.assigned_users.all()
        queryset = Task.objects.filter(
            Q(assigned_to__in=team_members) | Q(created_by=user)
        ).select_related('assigned_to', 'created_by').distinct()
    else:
        queryset = Task.objects.filter(assigned_to=user).select_related('assigned_to', 'created_by')

    # Search & filters
    search_query = request.GET.get('q', '').strip()
    status_filter = request.GET.get('status', '').strip()
    priority_filter = request.GET.get('priority', '').strip()
    review_filter = request.GET.get('review_status', '').strip()

    if search_query:
        queryset = queryset.filter(
            Q(title__icontains=search_query)
            | Q(description__icontains=search_query)
            | Q(assigned_to__username__icontains=search_query)
        )

    if status_filter:
        queryset = queryset.filter(status=status_filter)

    if priority_filter:
        queryset = queryset.filter(priority=priority_filter)

    if review_filter:
        queryset = queryset.filter(review_status=review_filter)

    paginator = Paginator(queryset.order_by('-created_at'), 10)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)

    context = {
        'page_obj': page_obj,
        'search_query': search_query,
        'status_filter': status_filter,
        'priority_filter': priority_filter,
        'review_filter': review_filter,
        'today': today,
        'total_count': queryset.count(),
    }
    return render(request, 'all_tasks.html', context)


@login_required
def task_detail(request, task_id):
    """View full details of a task, comments, attachments, and audit history."""
    task = get_object_or_404(Task.objects.select_related('assigned_to', 'created_by'), id=task_id)
    user = request.user

    # Permission check
    is_superadmin = (user.role == 'superadmin' or user.is_superuser)
    is_assigned = (task.assigned_to == user)
    is_team_admin = (user.role == 'admin' and (task.assigned_to.assigned_admin == user or task.created_by == user))

    if not (is_superadmin or is_assigned or is_team_admin):
        raise PermissionDenied("You do not have permission to view this task.")

    comments = task.comments.select_related('author').order_by('created_at')
    attachments = task.attachments.select_related('uploaded_by').order_by('-uploaded_at')
    history = task.history.select_related('performed_by').order_by('-timestamp')

    context = {
        'task': task,
        'comments': comments,
        'attachments': attachments,
        'history': history,
        'can_review': (is_superadmin or is_team_admin),
        'can_edit': (is_superadmin or is_team_admin),
        'can_delete': (is_superadmin or is_team_admin),
    }
    return render(request, 'task_detail.html', context)


@login_required
@admin_required
def edit_task(request, task_id):
    """Edit task details, due date, priority, or reassign."""
    task = get_object_or_404(Task, id=task_id)
    user = request.user

    # Permission check
    if not (user.role == 'superadmin' or user.is_superuser):
        if task.assigned_to.assigned_admin != user and task.created_by != user:
            raise PermissionDenied("You can only edit tasks belonging to your team.")

    if request.method == 'POST':
        old_assigned = task.assigned_to
        form = TaskForm(request.POST, instance=task, current_user=user)
        if form.is_valid():
            task = form.save(commit=False)
            task.priority = request.POST.get('priority', task.priority)
            task.progress = int(request.POST.get('progress', task.progress or 0))
            task.save()

            record_task_history(task, user, "Task Updated", f"Task details updated by {user.username}")

            if old_assigned != task.assigned_to:
                create_notification(
                    recipient=task.assigned_to,
                    sender=user,
                    task=task,
                    notification_type='task_assigned',
                    title="Task Reassigned",
                    message=f"Task '{task.title}' has been reassigned to you."
                )
                record_task_history(task, user, "Task Reassigned", f"Reassigned from {old_assigned.username} to {task.assigned_to.username}")

            messages.success(request, f"Task '{task.title}' updated successfully.")
            return redirect('task_detail', task_id=task.id)
    else:
        form = TaskForm(instance=task, current_user=user)

    return render(request, 'edit_task.html', {'form': form, 'task': task})


@login_required
def complete_task(request, task_id):
    """Allow assigned user to submit completion report and worked hours."""
    task = get_object_or_404(Task, id=task_id)

    if task.assigned_to != request.user and not (request.user.role == 'superadmin' or request.user.is_superuser):
        raise PermissionDenied("You can only complete your own assigned tasks.")

    if request.method == 'POST':
        form = TaskCompletionForm(request.POST, instance=task)
        if form.is_valid():
            task = form.save(commit=False)
            task.status = 'completed'
            task.progress = 100
            task.completed_at = timezone.now()
            task.review_status = 'under_review'
            task.save()

            record_task_history(task, request.user, "Task Completed", f"Submitted completion report. Worked: {task.worked_hours}h")

            # Notify Admin/SuperAdmin
            admin_recipient = task.assigned_to.assigned_admin or task.created_by
            if not admin_recipient:
                admin_recipient = CustomUser.objects.filter(role='superadmin').first()

            if admin_recipient:
                create_notification(
                    recipient=admin_recipient,
                    sender=request.user,
                    task=task,
                    notification_type='review_submitted',
                    title="Task Submitted for Review",
                    message=f"{request.user.username} completed '{task.title}' and submitted it for review."
                )

            log_activity(request.user, "Completed Task", f"Task #{task.id}: {task.title}", request)
            messages.success(request, f"Task '{task.title}' marked as completed and submitted for review!")
            return redirect('user_dashboard')
    else:
        form = TaskCompletionForm(instance=task)

    return render(request, 'complete_task.html', {'form': form, 'task': task})


@login_required
def update_task_progress(request, task_id):
    """Update task progress percentage and optional status notes."""
    task = get_object_or_404(Task, id=task_id)

    if task.assigned_to != request.user and not (request.user.role in ['admin', 'superadmin'] or request.user.is_superuser):
        raise PermissionDenied("You cannot update progress on this task.")

    if request.method == 'POST':
        try:
            progress = int(request.POST.get('progress', 0))
            progress = max(0, min(100, progress))
            task.progress = progress

            if progress == 0:
                task.status = 'pending'
            elif 1 <= progress < 100:
                task.status = 'in_progress'

            task.save()
            record_task_history(task, request.user, "Progress Updated", f"Progress updated to {progress}%")
            messages.success(request, f"Progress updated to {progress}%.")
        except ValueError:
            messages.error(request, "Invalid progress value.")

    return redirect('task_detail', task_id=task.id)


@login_required
@admin_required
def review_task(request, task_id):
    """Admin/SuperAdmin approves or rejects task completion with feedback."""
    task = get_object_or_404(Task, id=task_id)
    user = request.user

    if not (user.role == 'superadmin' or user.is_superuser):
        if task.assigned_to.assigned_admin != user and task.created_by != user:
            raise PermissionDenied("You can only review tasks for your team.")

    if request.method == 'POST':
        action = request.POST.get('action')
        feedback = request.POST.get('review_feedback', '').strip()

        if action == 'approve':
            task.review_status = 'approved'
            task.status = 'completed'
            task.review_feedback = feedback
            task.save()

            record_task_history(task, user, "Task Approved", f"Approved by {user.username}. Feedback: {feedback or 'None'}")
            create_notification(
                recipient=task.assigned_to,
                sender=user,
                task=task,
                notification_type='task_approved',
                title="Task Approved!",
                message=f"Your completion for task '{task.title}' was approved by {user.username}."
            )
            messages.success(request, f"Task '{task.title}' has been approved.")

        elif action == 'reject':
            if not feedback:
                messages.error(request, "Feedback is required when requesting changes/rejecting.")
                return redirect('task_detail', task_id=task.id)

            task.review_status = 'rejected'
            task.status = 'in_progress'
            task.review_feedback = feedback
            task.save()

            record_task_history(task, user, "Changes Requested", f"Rejected by {user.username}. Feedback: {feedback}")
            create_notification(
                recipient=task.assigned_to,
                sender=user,
                task=task,
                notification_type='task_rejected',
                title="Task Changes Requested",
                message=f"Reviewer {user.username} requested changes on '{task.title}': {feedback}"
            )
            messages.warning(request, f"Changes requested for task '{task.title}'.")

    return redirect('task_detail', task_id=task.id)


@login_required
def delete_task(request, task_id):
    """Secure task deletion requiring POST request."""
    task = get_object_or_404(Task, id=task_id)
    user = request.user

    # Permission check
    is_superadmin = (user.role == 'superadmin' or user.is_superuser)
    is_team_admin = (user.role == 'admin' and (task.assigned_to.assigned_admin == user or task.created_by == user))

    if not (is_superadmin or is_team_admin):
        raise PermissionDenied("You do not have permission to delete this task.")

    if request.method == "POST":
        title = task.title
        task.delete()
        log_activity(user, "Deleted Task", f"Deleted task '{title}'", request)
        messages.success(request, f"Task '{title}' was deleted successfully.")
        return redirect('all_tasks')

    return render(request, "confirm_delete.html", {
        "title": f"Delete Task: {task.title}",
        "message": f"Are you sure you want to delete task '{task.title}'? This action cannot be undone.",
        "cancel_url": reverse('task_detail', kwargs={'task_id': task.id})
    })


# ==============================================================================
# USER DASHBOARD & TASKS VIEWS
# ==============================================================================

@login_required
def user_dashboard(request):
    """Clean, modern user dashboard with actionable metrics."""
    user = request.user
    today = timezone.now().date()
    three_days_later = today + timedelta(days=3)

    user_tasks_qs = Task.objects.filter(assigned_to=user).select_related('created_by')

    total_tasks = user_tasks_qs.count()
    pending_tasks = user_tasks_qs.filter(status='pending').count()
    in_progress_tasks = user_tasks_qs.filter(status='in_progress').count()
    completed_tasks_count = user_tasks_qs.filter(status='completed').count()
    overdue_tasks = user_tasks_qs.filter(due_date__lt=today).exclude(status='completed').count()
    due_soon_tasks = user_tasks_qs.filter(due_date__gte=today, due_date__lte=three_days_later).exclude(status='completed').count()

    recent_tasks = user_tasks_qs.order_by('-created_at')[:8]
    urgent_tasks = user_tasks_qs.filter(priority__in=['high', 'urgent']).exclude(status='completed')[:5]

    context = {
        'total_tasks': total_tasks,
        'pending_tasks': pending_tasks,
        'in_progress_tasks': in_progress_tasks,
        'completed_tasks_count': completed_tasks_count,
        'overdue_tasks': overdue_tasks,
        'due_soon_tasks': due_soon_tasks,
        'recent_tasks': recent_tasks,
        'urgent_tasks': urgent_tasks,
        'today': today,
    }
    return render(request, 'user_dashboard.html', context)


@login_required
def user_tasks(request):
    """User's active tasks (pending or in progress)."""
    tasks = Task.objects.filter(assigned_to=request.user).exclude(status='completed').order_by('due_date')
    return render(request, 'user_tasks.html', {'tasks': tasks, 'view_title': 'My Active Tasks'})


@login_required
def completed_tasks(request):
    """User's completed tasks."""
    tasks = Task.objects.filter(assigned_to=request.user, status='completed').order_by('-completed_at')
    return render(request, 'completed_tasks.html', {'tasks': tasks, 'view_title': 'Completed Tasks'})


@login_required
def my_tasks(request):
    """All tasks for the logged in user."""
    tasks = Task.objects.filter(assigned_to=request.user).order_by('-created_at')
    return render(request, 'user_tasks.html', {'tasks': tasks, 'view_title': 'All My Tasks'})


# ==============================================================================
# COMMENTS & ATTACHMENTS
# ==============================================================================

@login_required
def add_task_comment(request, task_id):
    """Add a comment to a task."""
    if request.method != 'POST':
        return HttpResponse("Method Not Allowed", status=405)

    task = get_object_or_404(Task, id=task_id)
    comment_text = request.POST.get('comment', '').strip()

    if comment_text:
        TaskComment.objects.create(
            task=task,
            author=request.user,
            comment=comment_text
        )
        record_task_history(task, request.user, "Added Comment", f"{request.user.username} commented")

        # Notify other party
        recipient = task.assigned_to if request.user != task.assigned_to else (task.created_by or task.assigned_to.assigned_admin)
        if recipient and recipient != request.user:
            create_notification(
                recipient=recipient,
                sender=request.user,
                task=task,
                notification_type='comment_added',
                title="New Task Comment",
                message=f"{request.user.username} commented on '{task.title}': {comment_text[:60]}..."
            )
        messages.success(request, "Comment posted.")
    else:
        messages.error(request, "Comment cannot be empty.")

    return redirect('task_detail', task_id=task.id)


@login_required
def upload_task_attachment(request, task_id):
    """Upload a file attachment for a task with safety checks."""
    if request.method != 'POST':
        return HttpResponse("Method Not Allowed", status=405)

    task = get_object_or_404(Task, id=task_id)
    uploaded_file = request.FILES.get('attachment')

    if uploaded_file:
        if uploaded_file.size > 10 * 1024 * 1024:
            messages.error(request, "File size exceeds 10MB limit.")
            return redirect('task_detail', task_id=task.id)

        TaskAttachment.objects.create(
            task=task,
            uploaded_by=request.user,
            file=uploaded_file,
            filename=uploaded_file.name,
            file_size=uploaded_file.size
        )
        record_task_history(task, request.user, "Uploaded Attachment", f"Uploaded {uploaded_file.name}")
        messages.success(request, f"Attachment '{uploaded_file.name}' uploaded successfully.")
    else:
        messages.error(request, "Please select a file to upload.")

    return redirect('task_detail', task_id=task.id)


# ==============================================================================
# NOTIFICATIONS VIEWS
# ==============================================================================

@login_required
def notifications_list(request):
    """View and manage in-app notifications."""
    filter_mode = request.GET.get('filter', '').strip().lower()
    notifications = Notification.objects.filter(recipient=request.user).order_by('-created_at')
    if filter_mode == 'unread':
        notifications = notifications.filter(is_read=False)

    paginator = Paginator(notifications, 15)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)

    context = {
        'page_obj': page_obj,
        'filter_mode': filter_mode,
    }
    return render(request, 'notifications.html', context)


@login_required
def mark_notification_read(request, notification_id):
    """Mark a single notification as read."""
    notification = get_object_or_404(Notification, id=notification_id, recipient=request.user)
    notification.is_read = True
    notification.save()

    stay_on_page = request.GET.get('stay') == '1'
    if not stay_on_page and notification.task:
        return redirect('task_detail', task_id=notification.task.id)
    return redirect('notifications_list')


@login_required
def mark_all_notifications_read(request):
    """Mark all user notifications as read."""
    if request.method == 'POST':
        Notification.objects.filter(recipient=request.user, is_read=False).update(is_read=True)
        messages.success(request, "All notifications marked as read.")
    return redirect('notifications_list')


# ==============================================================================
# REPORTS, CALENDAR, ANALYTICS & EXPORT
# ==============================================================================

@login_required
def view_task_reports(request):
    """Comprehensive task completion reports respecting user roles."""
    user = request.user

    if user.role == 'superadmin' or user.is_superuser:
        tasks = Task.objects.filter(status='completed').select_related('assigned_to', 'created_by')
    elif user.role == 'admin':
        team_members = user.assigned_users.all()
        tasks = Task.objects.filter(status='completed', assigned_to__in=team_members).select_related('assigned_to', 'created_by')
    else:
        tasks = Task.objects.filter(status='completed', assigned_to=user).select_related('assigned_to', 'created_by')

    total_worked_hours = tasks.aggregate(total_hours=Sum('worked_hours'))['total_hours'] or 0

    return render(request, 'task_reports.html', {
        'tasks': tasks,
        'total_worked_hours': round(total_worked_hours, 1)
    })


@login_required
def calendar_view(request):
    """Interactive calendar of deadlines and tasks."""
    user = request.user
    if user.role == 'superadmin' or user.is_superuser:
        tasks = Task.objects.filter(due_date__isnull=False).select_related('assigned_to')
    elif user.role == 'admin':
        team_members = user.assigned_users.all()
        tasks = Task.objects.filter(
            due_date__isnull=False, assigned_to__in=team_members
        ).select_related('assigned_to')
    else:
        tasks = Task.objects.filter(
            due_date__isnull=False, assigned_to=user
        ).select_related('assigned_to')

    events = []
    for t in tasks:
        events.append({
            'title': t.title,
            'start': t.due_date.isoformat(),
            'allDay': True,
            'url': reverse('task_detail', kwargs={'task_id': t.id}),
            'status': t.status,
            'priority': t.priority,
            'assignee': t.assigned_to.username if t.assigned_to else '',
        })

    return render(request, 'calendar.html', {
        'events': events,
        'has_events': len(events) > 0,
    })


@login_required
def analytics_view(request):
    """Visual analytics on task distribution, priorities, and velocity."""
    user = request.user

    if user.role == 'superadmin' or user.is_superuser:
        base_tasks = Task.objects.all()
        performer_qs = CustomUser.objects.all()
    elif user.role == 'admin':
        team_members = user.assigned_users.all()
        base_tasks = Task.objects.filter(assigned_to__in=team_members)
        performer_qs = team_members
    else:
        base_tasks = Task.objects.filter(assigned_to=user)
        performer_qs = CustomUser.objects.filter(id=user.id)

    # Status counts
    status_counts = {
        'pending': base_tasks.filter(status='pending').count(),
        'in_progress': base_tasks.filter(status='in_progress').count(),
        'completed': base_tasks.filter(status='completed').count(),
    }

    # Priority counts
    priority_counts = {
        'low': base_tasks.filter(priority='low').count(),
        'medium': base_tasks.filter(priority='medium').count(),
        'high': base_tasks.filter(priority='high').count(),
        'urgent': base_tasks.filter(priority='urgent').count(),
    }

    # Top performers scoped to the user's visibility
    top_performers = (
        performer_qs.annotate(
            completed_count=Count('tasks', filter=Q(tasks__status='completed'))
        )
        .filter(completed_count__gt=0)
        .order_by('-completed_count')[:5]
    )

    total_tasks = base_tasks.count()
    completed_tasks_count = status_counts['completed']
    completion_rate = round((completed_tasks_count / total_tasks) * 100, 1) if total_tasks > 0 else 0
    today = timezone.localdate()
    overdue_tasks_count = base_tasks.filter(due_date__lt=today).exclude(status='completed').count()
    total_hours = round(base_tasks.aggregate(Sum('worked_hours'))['worked_hours__sum'] or 0, 1)

    context = {
        'status_counts': status_counts,
        'priority_counts': priority_counts,
        'top_performers': top_performers,
        'total_tasks': total_tasks,
        'completed_tasks_count': completed_tasks_count,
        'completion_rate': completion_rate,
        'overdue_tasks_count': overdue_tasks_count,
        'total_hours': total_hours,
    }
    return render(request, 'analytics.html', context)


@login_required
def export_tasks_csv(request):
    """Export tasks to CSV file based on permissions."""
    user = request.user

    if user.role == 'superadmin' or user.is_superuser:
        tasks = Task.objects.all().select_related('assigned_to', 'created_by')
    elif user.role == 'admin':
        team_members = user.assigned_users.all()
        tasks = Task.objects.filter(assigned_to__in=team_members).select_related('assigned_to', 'created_by')
    else:
        tasks = Task.objects.filter(assigned_to=user).select_related('assigned_to', 'created_by')

    response = HttpResponse(content_type='text/csv')
    response['Content-Disposition'] = 'attachment; filename="task_export.csv"'

    writer = csv.writer(response)
    writer.writerow([
        'Task ID', 'Title', 'Assigned To', 'Created By', 'Status',
        'Priority', 'Progress (%)', 'Due Date', 'Worked Hours',
        'Review Status', 'Created At'
    ])

    for t in tasks:
        writer.writerow([
            t.id,
            t.title,
            t.assigned_to.username if t.assigned_to else '',
            t.created_by.username if t.created_by else '',
            t.status,
            t.priority,
            t.progress,
            t.due_date or '',
            t.worked_hours,
            t.review_status,
            t.created_at.strftime('%Y-%m-%d %H:%M') if t.created_at else ''
        ])

    log_activity(user, "Exported Tasks CSV", f"Exported {tasks.count()} tasks", request)
    return response
