from django.urls import path
from django.contrib.auth import views as auth_views
from rest_framework_simplejwt.views import TokenRefreshView
from . import views
from . import api_views

urlpatterns = [
    # -------------------------------------------------------------------------
    # Authentication & Profile
    # -------------------------------------------------------------------------
    path('login/', views.CustomLoginView.as_view(), name='login'),
    path('signup/', views.signup_view, name='signup'),
    path('register/', views.signup_view, name='register'),
    path('logout/', views.custom_logout, name='logout'),
    path('profile/', views.profile_view, name='profile'),
    path('password-change/', views.CustomPasswordChangeView.as_view(), name='password_change'),

    # Password Reset Flow
    path('password-reset/', auth_views.PasswordResetView.as_view(
        template_name='registration/password_reset_form.html',
        email_template_name='registration/password_reset_email.html',
        subject_template_name='registration/password_reset_subject.txt',
        success_url='/password-reset/done/'
    ), name='password_reset'),
    path('password-reset/done/', auth_views.PasswordResetDoneView.as_view(
        template_name='registration/password_reset_done.html'
    ), name='password_reset_done'),
    path('reset/<uidb64>/<token>/', auth_views.PasswordResetConfirmView.as_view(
        template_name='registration/password_reset_confirm.html',
        success_url='/reset/done/'
    ), name='password_reset_confirm'),
    path('reset/done/', auth_views.PasswordResetCompleteView.as_view(
        template_name='registration/password_reset_complete.html'
    ), name='password_reset_complete'),

    # -------------------------------------------------------------------------
    # Role Dashboards & Navigation
    # -------------------------------------------------------------------------
    path('home/', views.home, name='home'),
    path('panel/superadmin/', views.superadmin_dashboard, name='superadmin_dashboard'),
    path('panel/admin/', views.admin_dashboard, name='admin_dashboard'),
    path('panel/user/', views.user_dashboard, name='user_dashboard'),

    # -------------------------------------------------------------------------
    # User Management (SuperAdmin)
    # -------------------------------------------------------------------------
    path('users/', views.users_list, name='users_list'),
    path('users/create/', views.create_user, name='create_user'),
    path('panel/superadmin/create-user/', views.create_user, name='create_user_alias'),
    path('users/<int:id>/edit/', views.edit_user, name='edit_user'),
    path('panel/superadmin/edit-user/<int:id>/', views.edit_user, name='edit_user_alias'),
    path('users/<int:user_id>/toggle-status/', views.toggle_user_status, name='toggle_user_status'),
    path('users/<int:user_id>/delete/', views.delete_user, name='delete_user'),
    path('panel/superadmin/delete-user/<int:user_id>/', views.delete_user, name='delete_user_alias'),

    # -------------------------------------------------------------------------
    # Team Management (Admin)
    # -------------------------------------------------------------------------
    path('panel/admin/team/', views.team_members_list, name='team_members_list'),

    # -------------------------------------------------------------------------
    # Task Management
    # -------------------------------------------------------------------------
    path('tasks/', views.user_tasks, name='user_tasks'),
    path('tasks/all/', views.all_tasks, name='all_tasks'),
    path('tasks/assign/', views.assign_task, name='assign_task'),
    path('panel/admin/assign-task/', views.assign_task, name='assign_task_alias'),
    path('tasks/<int:task_id>/', views.task_detail, name='task_detail'),
    path('tasks/<int:task_id>/report/', views.task_detail, name='task_report'),
    path('tasks/<int:task_id>/edit/', views.edit_task, name='edit_task'),
    path('tasks/<int:task_id>/complete/', views.complete_task, name='complete_task'),
    path('tasks/<int:task_id>/update-progress/', views.update_task_progress, name='update_task_progress'),
    path('tasks/<int:task_id>/review/', views.review_task, name='review_task'),
    path('tasks/<int:task_id>/delete/', views.delete_task, name='delete_task'),
    path('panel/superadmin/delete-task/<int:task_id>/', views.delete_task, name='delete_task_alias'),
    path('tasks/completed/', views.completed_tasks, name='completed_tasks'),
    path('my-tasks/', views.my_tasks, name='my_tasks'),

    # -------------------------------------------------------------------------
    # Comments & Attachments
    # -------------------------------------------------------------------------
    path('tasks/<int:task_id>/comment/', views.add_task_comment, name='add_task_comment'),
    path('tasks/<int:task_id>/attachment/', views.upload_task_attachment, name='upload_task_attachment'),

    # -------------------------------------------------------------------------
    # Notifications
    # -------------------------------------------------------------------------
    path('notifications/', views.notifications_list, name='notifications_list'),
    path('notifications/<int:notification_id>/read/', views.mark_notification_read, name='mark_notification_read'),
    path('notifications/mark-all-read/', views.mark_all_notifications_read, name='mark_all_notifications_read'),

    # -------------------------------------------------------------------------
    # Reports, Calendar, Analytics & CSV Export
    # -------------------------------------------------------------------------
    path('reports/tasks/', views.view_task_reports, name='task_reports'),
    path('panel/superadmin/task-reports/', views.view_task_reports, name='superadmin_task_reports'),
    path('calendar/', views.calendar_view, name='calendar_view'),
    path('analytics/', views.analytics_view, name='analytics_view'),
    path('export/tasks/csv/', views.export_tasks_csv, name='export_tasks_csv'),

    # -------------------------------------------------------------------------
    # REST API Endpoints (DRF + SimpleJWT)
    # -------------------------------------------------------------------------
    path('api/token/', api_views.MyTokenObtainPairView.as_view(), name='token_obtain_pair'),
    path('api/token/refresh/', TokenRefreshView.as_view(), name='token_refresh'),
    path('api/profile/', api_views.CurrentUserProfileAPIView.as_view(), name='api_profile'),
    path('api/tasks/', api_views.UserTasksAPIView.as_view(), name='api_user_tasks'),
    path('api/tasks/<int:id>/update/', api_views.UpdateTaskAPIView.as_view(), name='api_update_task'),
    path('api/tasks/<int:id>/report/', api_views.TaskReportAPIView.as_view(), name='api_task_report'),
    path('api/all-tasks/', api_views.AllTasksAPIView.as_view(), name='api_all_tasks'),
]
