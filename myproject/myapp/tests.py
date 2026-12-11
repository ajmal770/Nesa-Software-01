from django.test import TestCase, Client
from django.urls import reverse
from django.contrib.auth import get_user_model
from rest_framework import status
from rest_framework.test import APIClient
from .models import Task, Notification

User = get_user_model()


class AuthenticationAndSecurityTests(TestCase):
    def setUp(self):
        self.client = Client()
        self.superadmin = User.objects.create_superuser(
            username='test_superadmin',
            email='super@example.com',
            password='SuperPassword123!',
            role='superadmin'
        )
        self.admin = User.objects.create_user(
            username='test_admin',
            email='admin@example.com',
            password='AdminPassword123!',
            role='admin'
        )
        self.regular_user = User.objects.create_user(
            username='test_user',
            email='user@example.com',
            password='UserPassword123!',
            role='user',
            assigned_admin=self.admin
        )

    def test_password_hashing(self):
        """Verify that passwords are never stored in plaintext."""
        self.assertTrue(self.superadmin.password.startswith('pbkdf2_'))
        self.assertTrue(self.admin.password.startswith('pbkdf2_'))
        self.assertTrue(self.regular_user.password.startswith('pbkdf2_'))
        self.assertNotEqual(self.superadmin.password, 'SuperPassword123!')

    def test_login_success_and_role_redirect(self):
        """Verify login renders split-screen UI and redirects appropriately for all roles."""
        login_page = self.client.get(reverse('login'))
        self.assertEqual(login_page.status_code, 200)
        self.assertTemplateUsed(login_page, 'registration/login.html')
        self.assertContains(login_page, 'Grow your business')
        self.assertContains(login_page, 'Sign in to TaskFlow Pro')
        self.assertContains(login_page, 'css/theme.css')
        self.assertContains(login_page, 'css/auth.css')

        # SuperAdmin redirect
        resp_super = self.client.post(reverse('login'), {
            'username': 'super@example.com',
            'password': 'SuperPassword123!',
        }, follow=True)
        self.assertEqual(resp_super.status_code, 200)
        self.assertTemplateUsed(resp_super, 'superadmin_dashboard.html')

        # Admin redirect
        self.client.logout()
        resp_admin = self.client.post(reverse('login'), {
            'username': 'admin@example.com',
            'password': 'AdminPassword123!',
        }, follow=True)
        self.assertEqual(resp_admin.status_code, 200)
        self.assertTemplateUsed(resp_admin, 'admin_dashboard.html')

        # Regular User redirect
        self.client.logout()
        resp_user = self.client.post(reverse('login'), {
            'username': 'user@example.com',
            'password': 'UserPassword123!',
        }, follow=True)
        self.assertEqual(resp_user.status_code, 200)
        self.assertTemplateUsed(resp_user, 'user_dashboard.html')

    def test_login_failure(self):
        """Verify invalid login fails."""
        login_fail = self.client.login(username='test_superadmin', password='WrongPassword')
        self.assertFalse(login_fail)

    def test_login_with_email(self):
        """Verify users can log in using their email address (case-insensitive)."""
        self.assertTrue(self.client.login(username='SUPER@example.com', password='SuperPassword123!'))
        response = self.client.get(reverse('home'), follow=True)
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'superadmin_dashboard.html')

    def test_csrf_login_success_and_stale_token_handled(self):
        """Verify CSRF-enforced login succeeds with fresh token and handles stale token with 403."""
        csrf_client = Client(enforce_csrf_checks=True)
        get_resp = csrf_client.get(reverse('login'))
        self.assertEqual(get_resp.status_code, 200)
        body = get_resp.content.decode()
        token = body.split('name="csrfmiddlewaretoken" value="')[1].split('"')[0]

        bad_resp = csrf_client.post(reverse('login'), {
            'username': 'super@example.com',
            'password': 'SuperPassword123!',
            'csrfmiddlewaretoken': 'stale-or-invalid-token',
        })
        self.assertEqual(bad_resp.status_code, 403)
        self.assertTemplateUsed(bad_resp, '403_csrf.html')

        ok_resp = csrf_client.post(reverse('login'), {
            'username': 'super@example.com',
            'password': 'SuperPassword123!',
            'csrfmiddlewaretoken': token,
        }, follow=True)
        self.assertEqual(ok_resp.status_code, 200)
        self.assertTemplateUsed(ok_resp, 'superadmin_dashboard.html')

    def test_logout(self):
        """Verify logout clears session."""
        self.client.login(username='test_user', password='UserPassword123!')
        response = self.client.get(reverse('logout'), follow=True)
        self.assertFalse(response.context['user'].is_authenticated)

    def test_role_based_access_controls(self):
        """Regular user must not be able to access SuperAdmin or Admin panels."""
        self.client.login(username='test_user', password='UserPassword123!')

        # User accessing SuperAdmin dashboard should be forbidden (403)
        response = self.client.get(reverse('superadmin_dashboard'))
        self.assertEqual(response.status_code, 403)

        # User accessing Admin dashboard should be forbidden (403)
        response = self.client.get(reverse('admin_dashboard'))
        self.assertEqual(response.status_code, 403)

    def test_admin_cannot_access_superadmin(self):
        """Admin role must not access SuperAdmin dashboard."""
        self.client.login(username='test_admin', password='AdminPassword123!')
        response = self.client.get(reverse('superadmin_dashboard'))
        self.assertEqual(response.status_code, 403)


class UserManagementTests(TestCase):
    def setUp(self):
        self.client = Client()
        self.superadmin = User.objects.create_superuser(
            username='admin_boss',
            email='boss@example.com',
            password='BossPassword123!',
            role='superadmin'
        )
        self.client.login(username='admin_boss', password='BossPassword123!')

    def test_create_user_hashes_password(self):
        """Creating user via form securely hashes password."""
        response = self.client.post(reverse('create_user'), {
            'username': 'new_employee',
            'email': 'new@example.com',
            'role': 'user',
            'password': 'StrongPassword123!',
            'password_confirm': 'StrongPassword123!',
        }, follow=True)
        self.assertEqual(response.status_code, 200)

        created = User.objects.get(username='new_employee')
        self.assertTrue(created.check_password('StrongPassword123!'))
        self.assertTrue(created.password.startswith('pbkdf2_'))

    def test_edit_user_preserves_password(self):
        """Editing user details without new password preserves existing hash."""
        user = User.objects.create_user(
            username='preserve_me',
            email='pre@example.com',
            password='OriginalSecret123!',
            role='user'
        )
        orig_hash = user.password

        response = self.client.post(reverse('edit_user', kwargs={'id': user.id}), {
            'username': 'preserve_me',
            'email': 'updated_pre@example.com',
            'role': 'user',
            'is_active': True,
            'new_password': '',
        }, follow=True)
        self.assertEqual(response.status_code, 200)

        user.refresh_from_db()
        self.assertEqual(user.email, 'updated_pre@example.com')
        self.assertEqual(user.password, orig_hash)
        self.assertTrue(user.check_password('OriginalSecret123!'))

    def test_secure_deletion_requires_post(self):
        """GET request to delete_user must not delete the user; POST must delete."""
        victim = User.objects.create_user(username='victim', password='Pass123!')

        # GET renders confirmation
        get_resp = self.client.get(reverse('delete_user', kwargs={'user_id': victim.id}))
        self.assertEqual(get_resp.status_code, 200)
        self.assertTrue(User.objects.filter(id=victim.id).exists())

        # POST performs deletion
        post_resp = self.client.post(reverse('delete_user', kwargs={'user_id': victim.id}), follow=True)
        self.assertEqual(post_resp.status_code, 200)
        self.assertFalse(User.objects.filter(id=victim.id).exists())


class TaskWorkflowTests(TestCase):
    def setUp(self):
        self.client = Client()
        self.admin = User.objects.create_user(
            username='team_leader',
            password='AdminPass123!',
            role='admin'
        )
        self.member = User.objects.create_user(
            username='team_coder',
            password='CoderPass123!',
            role='user',
            assigned_admin=self.admin
        )

    def test_assign_and_complete_task_lifecycle(self):
        """Complete lifecycle: Assign -> Progress -> Complete -> Review/Approve."""
        # 1. Admin assigns task
        self.client.login(username='team_leader', password='AdminPass123!')
        assign_resp = self.client.post(reverse('assign_task'), {
            'title': 'Build Login Page',
            'description': 'Implement responsive login interface.',
            'assigned_to': self.member.id,
            'priority': 'high',
            'status': 'pending',
            'due_date': '2026-12-31',
        }, follow=True)
        self.assertEqual(assign_resp.status_code, 200)

        task = Task.objects.get(title='Build Login Page')
        self.assertEqual(task.assigned_to, self.member)
        self.assertEqual(task.priority, 'high')

        # 2. Member logs in and updates progress
        self.client.login(username='team_coder', password='CoderPass123!')
        self.client.post(reverse('update_task_progress', kwargs={'task_id': task.id}), {
            'progress': 50
        }, follow=True)
        task.refresh_from_db()
        self.assertEqual(task.progress, 50)
        self.assertEqual(task.status, 'in_progress')

        # 3. Member submits completion
        comp_resp = self.client.post(reverse('complete_task', kwargs={'task_id': task.id}), {
            'completion_report': 'Login page fully coded with responsive Bootstrap cards.',
            'worked_hours': 3.5,
        }, follow=True)
        self.assertEqual(comp_resp.status_code, 200)
        task.refresh_from_db()
        self.assertEqual(task.status, 'completed')
        self.assertEqual(task.progress, 100)
        self.assertEqual(task.review_status, 'under_review')
        self.assertEqual(task.worked_hours, 3.5)

        # 4. Admin reviews and approves task
        self.client.login(username='team_leader', password='AdminPass123!')
        review_resp = self.client.post(reverse('review_task', kwargs={'task_id': task.id}), {
            'action': 'approve',
            'review_feedback': 'Excellent work and clean code!'
        }, follow=True)
        self.assertEqual(review_resp.status_code, 200)
        task.refresh_from_db()
        self.assertEqual(task.review_status, 'approved')
        self.assertEqual(task.review_feedback, 'Excellent work and clean code!')

    def test_unauthorized_user_cannot_complete_other_task(self):
        """User cannot complete a task assigned to someone else."""
        User.objects.create_user(username='stranger', password='StrangerPass123!', role='user')
        task = Task.objects.create(title='Secret Task', assigned_to=self.member, status='pending')

        self.client.login(username='stranger', password='StrangerPass123!')
        response = self.client.post(reverse('complete_task', kwargs={'task_id': task.id}), {
            'completion_report': 'Hacked completion',
            'worked_hours': 1.0,
        })
        self.assertEqual(response.status_code, 403)


class RestApiTests(TestCase):
    def setUp(self):
        self.api_client = APIClient()
        self.user = User.objects.create_user(
            username='api_dev',
            password='ApiPassword123!',
            role='user'
        )
        self.task = Task.objects.create(
            title='API Task',
            description='Test REST APIs',
            assigned_to=self.user,
            status='pending'
        )

    def test_jwt_token_obtain_and_auth(self):
        """Verify obtaining JWT token and using Bearer token to fetch tasks."""
        token_resp = self.api_client.post(reverse('token_obtain_pair'), {
            'username': 'api_dev',
            'password': 'ApiPassword123!'
        })
        self.assertEqual(token_resp.status_code, status.HTTP_200_OK)
        access_token = token_resp.data['access']

        self.api_client.credentials(HTTP_AUTHORIZATION=f'Bearer {access_token}')
        tasks_resp = self.api_client.get(reverse('api_user_tasks'))
        self.assertEqual(tasks_resp.status_code, status.HTTP_200_OK)
        self.assertEqual(len(tasks_resp.data['results'] if 'results' in tasks_resp.data else tasks_resp.data), 1)

    def test_api_task_completion_validation(self):
        """Validation fails if status is completed but completion_report or worked_hours missing."""
        token_resp = self.api_client.post(reverse('token_obtain_pair'), {
            'username': 'api_dev',
            'password': 'ApiPassword123!'
        })
        self.api_client.credentials(HTTP_AUTHORIZATION=f"Bearer {token_resp.data['access']}")

        # Invalid: completed without report
        bad_resp = self.api_client.put(reverse('api_update_task', kwargs={'id': self.task.id}), {
            'status': 'completed',
            'completion_report': '',
            'worked_hours': 0
        })
        self.assertEqual(bad_resp.status_code, status.HTTP_400_BAD_REQUEST)


class SignUpTests(TestCase):
    def setUp(self):
        self.client = Client()

    def test_signup_page_renders(self):
        """GET /signup/ renders signup form."""
        response = self.client.get(reverse('signup'))
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'registration/signup.html')

    def test_signup_creates_regular_user_with_hashed_password(self):
        """POST /signup/ creates standard user (ignoring any injected role), hashes password, and logs in."""
        response = self.client.post(reverse('signup'), {
            'username': 'new_signup_user',
            'email': 'signup@example.com',
            'first_name': 'Jane',
            'last_name': 'Doe',
            'department': 'Engineering',
            'role': 'superadmin',  # Attempted privilege escalation must be ignored
            'password': 'SecureSignupPass123!',
            'password_confirm': 'SecureSignupPass123!',
        }, follow=True)
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'user_dashboard.html')

        user = User.objects.get(username='new_signup_user')
        self.assertEqual(user.role, 'user')
        self.assertFalse(user.is_superuser)
        self.assertFalse(user.is_staff)
        self.assertTrue(user.check_password('SecureSignupPass123!'))
        self.assertTrue(user.password.startswith('pbkdf2_'))

    def test_signup_rejects_mismatched_passwords_and_duplicate_email(self):
        """POST /signup/ enforces password match and unique email."""
        User.objects.create_user(username='existing_u', email='dup@example.com', password='ValidPassword123!')

        resp_mismatch = self.client.post(reverse('signup'), {
            'username': 'bad_pw_user',
            'email': 'fresh@example.com',
            'password': 'ValidPassword123!',
            'password_confirm': 'DifferentPass123!',
        })
        self.assertEqual(resp_mismatch.status_code, 200)
        self.assertFalse(User.objects.filter(username='bad_pw_user').exists())

        resp_dup = self.client.post(reverse('signup'), {
            'username': 'dup_email_user',
            'email': 'DUP@example.com',
            'password': 'ValidPassword123!',
            'password_confirm': 'ValidPassword123!',
        })
        self.assertEqual(resp_dup.status_code, 200)
        self.assertFalse(User.objects.filter(username='dup_email_user').exists())


class CalendarAndAnalyticsTests(TestCase):
    def setUp(self):
        self.client = Client()
        self.superadmin = User.objects.create_superuser(
            username='cal_super',
            email='calsuper@example.com',
            password='SuperPassword123!',
            role='superadmin'
        )
        self.admin = User.objects.create_user(
            username='cal_admin',
            email='caladmin@example.com',
            password='AdminPassword123!',
            role='admin'
        )
        self.team_user = User.objects.create_user(
            username='cal_member',
            email='calmember@example.com',
            password='UserPassword123!',
            role='user',
            assigned_admin=self.admin
        )
        self.other_user = User.objects.create_user(
            username='cal_outsider',
            email='caloutsider@example.com',
            password='UserPassword123!',
            role='user'
        )
        Task.objects.create(
            title='Team Completed Task',
            assigned_to=self.team_user,
            status='completed',
            priority='high',
            worked_hours=2.3,
            due_date='2026-12-15'
        )
        Task.objects.create(
            title='Outsider Completed Task',
            assigned_to=self.other_user,
            status='completed',
            priority='urgent',
            worked_hours=5.0,
            due_date='2026-12-20'
        )

    def test_calendar_renders_json_script_and_scopes_events(self):
        self.client.login(username='cal_admin', password='AdminPassword123!')
        resp = self.client.get(reverse('calendar_view'))
        self.assertEqual(resp.status_code, 200)
        self.assertTemplateUsed(resp, 'calendar.html')
        self.assertContains(resp, 'id="calendar-events-data"')
        self.assertContains(resp, 'Team Completed Task')
        self.assertNotContains(resp, 'Outsider Completed Task')

    def test_analytics_renders_json_script_and_scopes_top_performers(self):
        self.client.login(username='cal_admin', password='AdminPassword123!')
        resp = self.client.get(reverse('analytics_view'))
        self.assertEqual(resp.status_code, 200)
        self.assertTemplateUsed(resp, 'analytics.html')
        self.assertContains(resp, 'id="status-counts-data"')
        self.assertContains(resp, 'id="priority-counts-data"')
        self.assertContains(resp, 'cal_member')
        self.assertNotContains(resp, 'cal_outsider')
        self.assertEqual(resp.context['total_tasks'], 1)
        self.assertEqual(resp.context['total_hours'], 2.3)


class NavigationAndNotificationTests(TestCase):
    def setUp(self):
        self.client = Client()
        self.superadmin = User.objects.create_superuser(
            username='nav_super',
            email='navsuper@example.com',
            password='SuperPassword123!',
            role='superadmin'
        )
        self.task = Task.objects.create(
            title='Nav Check Task',
            assigned_to=self.superadmin,
            status='pending'
        )
        self.notif = Notification.objects.create(
            recipient=self.superadmin,
            task=self.task,
            title='Task Assigned',
            message='You have a new task.',
            notification_type='task_assigned'
        )

    def test_navbar_bell_and_superadmin_navigation_links(self):
        self.client.login(username='nav_super', password='SuperPassword123!')
        resp = self.client.get(reverse('superadmin_dashboard'))
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, 'navbar-icon-btn')
        self.assertContains(resp, 'navbar-notif-badge')
        self.assertContains(resp, reverse('users_list'))
        self.assertContains(resp, reverse('create_user'))
        self.assertContains(resp, reverse('all_tasks'))
        self.assertContains(resp, reverse('task_reports'))

        # Create User page must not double-highlight Manage Users
        create_resp = self.client.get(reverse('create_user'))
        self.assertEqual(create_resp.status_code, 200)
        html = create_resp.content.decode()
        self.assertIn(f'href="{reverse("users_list")}" class="nav-link "', html)
        self.assertIn(f'href="{reverse("create_user")}" class="nav-link active"', html)

    def test_notifications_center_and_mark_read_behavior(self):
        self.client.login(username='nav_super', password='SuperPassword123!')
        list_resp = self.client.get(reverse('notifications_list'))
        self.assertEqual(list_resp.status_code, 200)
        self.assertTemplateUsed(list_resp, 'notifications.html')
        self.assertContains(list_resp, 'notif-icon-box')
        self.assertContains(list_resp, 'notif-item--unread')

        unread_resp = self.client.get(reverse('notifications_list') + '?filter=unread')
        self.assertEqual(unread_resp.status_code, 200)
        self.assertContains(unread_resp, 'Task Assigned')

        # ?stay=1 keeps user on Notifications Center
        stay_resp = self.client.get(reverse('mark_notification_read', kwargs={'notification_id': self.notif.id}) + '?stay=1')
        self.assertRedirects(stay_resp, reverse('notifications_list'))
        self.notif.refresh_from_db()
        self.assertTrue(self.notif.is_read)


class ProfileOneTimeUsernameTests(TestCase):
    def setUp(self):
        self.client = Client()
        self.user = User.objects.create_user(
            username='initial_user',
            email='initial@example.com',
            first_name='Initial',
            last_name='User',
            password='UserPassword123!',
            role='user',
        )
        self.other_user = User.objects.create_user(
            username='taken_name',
            email='taken@example.com',
            password='UserPassword123!',
            role='user',
        )
        self.client.login(username='initial_user', password='UserPassword123!')

    def test_updating_other_profile_fields_preserves_one_time_username_edit(self):
        resp = self.client.post(reverse('profile'), {
            'username': 'initial_user',
            'first_name': 'Updated',
            'last_name': 'Name',
            'email': 'initial@example.com',
        }, follow=True)
        self.assertEqual(resp.status_code, 200)
        self.user.refresh_from_db()
        self.assertEqual(self.user.first_name, 'Updated')
        self.assertEqual(self.user.username, 'initial_user')
        self.assertFalse(self.user.username_changed)

    def test_username_can_be_changed_once_then_locked(self):
        # First visit shows editable username hint
        get_resp = self.client.get(reverse('profile'))
        self.assertEqual(get_resp.status_code, 200)
        self.assertContains(get_resp, 'You can change your username only once.')
        self.assertNotContains(get_resp, 'Cannot be changed')

        # Duplicate username fails without marking username_changed
        dup_resp = self.client.post(reverse('profile'), {
            'username': 'taken_name',
            'first_name': 'Initial',
            'last_name': 'User',
            'email': 'initial@example.com',
        })
        self.assertEqual(dup_resp.status_code, 200)
        self.user.refresh_from_db()
        self.assertEqual(self.user.username, 'initial_user')
        self.assertFalse(self.user.username_changed)

        # Valid first-time username change succeeds and locks further changes
        ok_resp = self.client.post(reverse('profile'), {
            'username': 'renamed_user',
            'first_name': 'Initial',
            'last_name': 'User',
            'email': 'initial@example.com',
        }, follow=True)
        self.assertEqual(ok_resp.status_code, 200)
        self.user.refresh_from_db()
        self.assertEqual(self.user.username, 'renamed_user')
        self.assertTrue(self.user.username_changed)
        self.assertContains(ok_resp, 'Cannot be changed')
        self.assertContains(ok_resp, 'Your one-time username change has been used.')

        # Second attempt to change username is ignored; other fields still update
        second_resp = self.client.post(reverse('profile'), {
            'username': 'second_rename',
            'first_name': 'Final',
            'last_name': 'User',
            'email': 'initial@example.com',
        }, follow=True)
        self.assertEqual(second_resp.status_code, 200)
        self.user.refresh_from_db()
        self.assertEqual(self.user.username, 'renamed_user')
        self.assertEqual(self.user.first_name, 'Final')
        self.assertTrue(self.user.username_changed)
