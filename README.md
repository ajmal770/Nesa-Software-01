# TaskFlow Pro — Enterprise Task Management System (Nesa-Software-01)

A robust, secure, modern, role-based Task Management SaaS application built with **Django 6.0**, **Django REST Framework**, and **SimpleJWT**.

---

## 🌟 Key Features

### 1. Role-Based Access Control (RBAC)
- **SuperAdmin**: Full control over the entire system. Can create/manage users, assign Admins to Users, monitor system-wide tasks, review activity logs, and export global reports.
- **Admin**: Supervises assigned team members, assigns and reassigns tasks, monitors team workload, reviews completed deliverables (Approve / Request Changes with feedback), and exports team reports.
- **User**: Focuses on personal assigned tasks, tracks progress with interactive sliders (0%–100%), logs worked hours, submits completion reports, and communicates via comments.

### 2. Task Lifecycle & Supervision
- **Priorities**: `Low`, `Medium`, `High`, `Urgent`.
- **Progress Tracking**: Real-time progress percentage synchronized with status:
  - `0%` -> `Pending`
  - `1% - 99%` -> `In Progress`
  - `100%` -> `Completed`
- **Supervisor Review Workflow**:
  - Assignee submits task -> Status: `Completed` & Review Status: `Under Review`.
  - Supervisor reviews report & worked hours -> Can **Approve** or **Request Changes** with mandatory feedback.
  - If changes requested -> Status resets to `In Progress` for user resubmission.
- **Task Comments & File Attachments**: Collaboration on individual tasks with file size validation.
- **Audit Trail & Task History**: Automatically logs every status update, reassignment, and review decision.

### 3. Productivity & Visual Analytics
- **Live Stat Cards**: Dynamic counters for total tasks, completion rates, overdue tasks, and workload.
- **Visual Analytics Dashboard**: Interactive doughnut and bar charts powered by **Chart.js** displaying task status distribution and priority breakdowns.
- **Task Calendar**: Interactive calendar view of upcoming deadlines powered by **FullCalendar**.
- **In-App Notifications**: Real-time alerts for new assignments, reassignments, comments, and review decisions with one-click mark-as-read.
- **CSV Data Export**: Role-scoped data export for reporting and analysis.

### 4. REST API with JWT Authentication
- Clean endpoints separated under `/api/`.
- SimpleJWT token obtain pair (`/api/token/`) and token refresh (`/api/token/refresh/`).
- Endpoints for user profile, assigned tasks, task completion, and report retrieval with permission enforcement.

---

## 👥 Default Test Accounts

The local database has been pre-configured with secure credentials for each role:

| Role | Username | Password | Access / Dashboard URL |
| :--- | :--- | :--- | :--- |
| **SuperAdmin** | `testsuper` | `SuperPass123!` | `/panel/superadmin/` |
| **Admin** | `testadmin` | `AdminPass123!` | `/panel/admin/` |
| **User** | `testuser` | `UserPass123!` | `/panel/user/` |

---

## 🚀 Getting Started

### Prerequisites
- Python 3.10+ (tested on Python 3.14)
- Git

### Installation

1. **Clone the repository**:
   ```bash
   git clone <repo_url>
   cd Nesa-Software-01
   ```

2. **Navigate to the project root**:
   ```bash
   cd myproject
   ```

3. **Install Dependencies**:
   ```bash
   pip install django djangorestframework djangorestframework-simplejwt python-dotenv pillow
   ```

4. **Environment Setup**:
   Copy `.env.example` to `.env` (already created):
   ```bash
   cp .env.example .env
   ```

5. **Run Database Migrations**:
   ```bash
   python manage.py migrate
   ```

6. **Start the Development Server**:
   ```bash
   python manage.py runserver
   ```
   Open [http://127.0.0.1:8000/](http://127.0.0.1:8000/) in your browser.

---

## 🧪 Automated Testing

A comprehensive test suite of **13 automated test cases** covers authentication, password hashing, role-based access control, task lifecycle, review approval, user isolation, and REST APIs.

To run the test suite:
```bash
python manage.py test myapp -v 2
```

All 13 tests pass cleanly (`Ran 13 tests in ... OK`).

---

## 📡 REST API Reference

| Endpoint | Method | Authentication | Description |
| :--- | :--- | :--- | :--- |
| `/api/token/` | `POST` | None | Obtain JWT Access and Refresh tokens |
| `/api/token/refresh/` | `POST` | None | Refresh an expired access token |
| `/api/profile/` | `GET` | Bearer Token | Get current user profile details |
| `/api/tasks/` | `GET` | Bearer Token | List tasks assigned to the authenticated user |
| `/api/tasks/<id>/update/` | `PUT/PATCH`| Bearer Token | Update task completion report and worked hours |
| `/api/tasks/<id>/report/` | `GET` | Bearer Token | View completed task report (Admin/SuperAdmin) |
| `/api/all-tasks/` | `GET` | Bearer Token | List all tasks (SuperAdmin only) |

### Example: Authenticating with cURL

1. **Obtain Token**:
   ```bash
   curl -X POST http://127.0.0.1:8000/api/token/ \
     -H "Content-Type: application/json" \
     -d '{"username": "testuser", "password": "UserPass123!"}'
   ```

2. **Fetch Tasks**:
   ```bash
   curl -X GET http://127.0.0.1:8000/api/tasks/ \
     -H "Authorization: Bearer <access_token>"
   ```

---

## 🛡️ Security Best Practices Implemented

- **Password Hashing**: Passwords are never saved in plaintext; Django's PBKDF2 with SHA-256 is enforced via `set_password()`.
- **Safe Editing**: Editing a user profile or admin assignment does not wipe or overwrite existing passwords.
- **CSRF Protection**: All state-modifying actions (create, edit, delete, complete, review) strictly enforce HTTP `POST` and CSRF tokens.
- **Environment Isolation**: Sensitive configuration (`SECRET_KEY`, `DEBUG`, `ALLOWED_HOSTS`) is isolated in `.env`.
- **Cross-Team Access Isolation**: Admins can only view and manage tasks for their own assigned team members.
