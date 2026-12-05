from rest_framework import generics, permissions
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.exceptions import PermissionDenied
from rest_framework_simplejwt.views import TokenObtainPairView
from .models import Task
from .serializers import TaskSerializer, TaskCompletionSerializer, UserSerializer


class MyTokenObtainPairView(TokenObtainPairView):
    """
    Custom JWT Token Obtain Pair View.
    """
    pass


class CurrentUserProfileAPIView(APIView):
    """
    API endpoint: Retrieve current authenticated user profile.
    """
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        serializer = UserSerializer(request.user)
        return Response(serializer.data)


class UserTasksAPIView(generics.ListAPIView):
    """
    API endpoint: List tasks assigned to the authenticated user.
    """
    serializer_class = TaskSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        user = self.request.user
        if user.role == 'superadmin':
            return Task.objects.all().order_by('-created_at')
        elif user.role == 'admin':
            team_members = user.assigned_users.all()
            return Task.objects.filter(assigned_to__in=team_members).order_by('-created_at')
        return Task.objects.filter(assigned_to=user).order_by('-created_at')


class UpdateTaskAPIView(generics.UpdateAPIView):
    """
    API endpoint: Update task completion and worked hours.
    Only the assigned user can complete their task.
    """
    serializer_class = TaskCompletionSerializer
    permission_classes = [permissions.IsAuthenticated]
    queryset = Task.objects.all()
    lookup_field = 'id'

    def perform_update(self, serializer):
        task = self.get_object()
        if task.assigned_to != self.request.user and self.request.user.role not in ['admin', 'superadmin']:
            raise PermissionDenied("You do not have permission to update this task.")
        serializer.save()


class TaskReportAPIView(generics.RetrieveAPIView):
    """
    API endpoint: Retrieve completed task report (SuperAdmin or Admin for their team).
    """
    serializer_class = TaskSerializer
    permission_classes = [permissions.IsAuthenticated]
    queryset = Task.objects.all()
    lookup_field = 'id'

    def get_object(self):
        task = super().get_object()
        user = self.request.user

        if user.role == 'superadmin' or user.is_superuser:
            return task
        elif user.role == 'admin':
            if task.assigned_to.assigned_admin == user:
                return task
            raise PermissionDenied("This task does not belong to your team.")
        elif user == task.assigned_to:
            return task
        raise PermissionDenied("You do not have permission to view this report.")


class AllTasksAPIView(APIView):
    """
    API endpoint: List all tasks (SuperAdmin only).
    """
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        if request.user.role != 'superadmin' and not request.user.is_superuser:
            raise PermissionDenied("Only SuperAdmins can view all system tasks.")
        tasks = Task.objects.all().order_by('-created_at')
        serializer = TaskSerializer(tasks, many=True)
        return Response(serializer.data)
