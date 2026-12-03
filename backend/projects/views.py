from django.contrib.auth import get_user_model
from django.db import transaction
from django.db.models import Count, Q
from django.shortcuts import get_object_or_404
from rest_framework import status
from rest_framework.exceptions import NotFound, ValidationError
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework_simplejwt.exceptions import TokenError
from rest_framework_simplejwt.serializers import TokenRefreshSerializer
from rest_framework_simplejwt.tokens import RefreshToken
from rest_framework_simplejwt.views import TokenRefreshView
from drf_spectacular.utils import OpenApiParameter, extend_schema, inline_serializer
from rest_framework import serializers

from projects.exceptions import Conflict
from projects.models import Project, ProjectMember, Task
from projects.policies import require_authorized
from projects.serializers import (
    LoginSerializer,
    LoginResponseSerializer,
    TokenRefreshResponseSerializer,
    MemberAddSerializer,
    MemberReadSerializer,
    DashboardStatsSerializer,
    LogoutSerializer,
    ProjectSerializer,
    RegisterSerializer,
    TaskSerializer,
    TaskPageSerializer,
    TaskUpdateSerializer,
    UserSerializer,
)
from projects.responses import success_response

User = get_user_model()


def response_schema(name, data_serializer):
    return inline_serializer(
        name=name,
        fields={
            "success": serializers.BooleanField(),
            "message": serializers.CharField(),
            "data": data_serializer,
        },
    )


class RegisterView(APIView):
    serializer_class = RegisterSerializer
    permission_classes = [AllowAny]

    @extend_schema(
        request=RegisterSerializer,
        responses={201: response_schema("RegisterResponse", UserSerializer())},
    )
    def post(self, request):
        serializer = RegisterSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.save()
        return success_response(
            UserSerializer(user).data,
            "Account created.",
            status.HTTP_201_CREATED,
        )


class LoginView(APIView):
    serializer_class = LoginSerializer
    permission_classes = [AllowAny]

    @extend_schema(
        request=LoginSerializer,
        responses={200: response_schema("LoginEnvelope", LoginResponseSerializer())},
    )
    def post(self, request):
        serializer = LoginSerializer(data=request.data, context={"request": request})
        serializer.is_valid(raise_exception=True)
        return success_response(serializer.validated_data, "Signed in.")


class ApiTokenRefreshView(TokenRefreshView):
    @extend_schema(
        request=TokenRefreshSerializer,
        responses={
            200: response_schema(
                "TokenRefreshEnvelope", TokenRefreshResponseSerializer()
            )
        },
    )
    def post(self, request, *args, **kwargs):
        response = super().post(request, *args, **kwargs)
        if response.status_code < 400:
            response.data = {
                "success": True,
                "message": "Token refreshed.",
                "data": response.data,
            }
        return response


class LogoutView(APIView):
    serializer_class = LogoutSerializer

    @extend_schema(request=LogoutSerializer, responses={204: None})
    def post(self, request):
        refresh_token = request.data.get("refresh")
        if not refresh_token:
            raise ValidationError({"refresh": "A refresh token is required."})
        try:
            RefreshToken(refresh_token).blacklist()
        except TokenError as exc:
            raise ValidationError({"refresh": "Refresh token is invalid or expired."}) from exc
        return Response(status=status.HTTP_204_NO_CONTENT)


class MeView(APIView):
    serializer_class = UserSerializer

    def get(self, request):
        return success_response(UserSerializer(request.user).data)


class ProjectListCreateView(APIView):
    serializer_class = ProjectSerializer

    @extend_schema(
        operation_id="projects_list",
        responses={200: response_schema("ProjectListEnvelope", ProjectSerializer(many=True))}
    )
    def get(self, request):
        projects = (
            Project.objects.filter(memberships__user=request.user)
            .select_related("owner")
            .annotate(member_count=Count("memberships", distinct=True), task_count=Count("tasks", distinct=True))
            .order_by("-updated_at")
        )
        return success_response(ProjectSerializer(projects, many=True).data)

    @extend_schema(
        request=ProjectSerializer,
        responses={201: response_schema("ProjectCreateEnvelope", ProjectSerializer())},
    )
    def post(self, request):
        serializer = ProjectSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        with transaction.atomic():
            project = serializer.save(owner=request.user)
            ProjectMember.objects.create(project=project, user=request.user)
        return success_response(
            ProjectSerializer(project).data,
            "Project created.",
            status.HTTP_201_CREATED,
        )


class ProjectDetailView(APIView):
    serializer_class = ProjectSerializer

    def get_project(self, project_id):
        return get_object_or_404(
            Project.objects.select_related("owner").annotate(
                member_count=Count("memberships", distinct=True),
                task_count=Count("tasks", distinct=True),
            ),
            pk=project_id,
        )

    @extend_schema(
        operation_id="project_retrieve",
        responses={200: response_schema("ProjectDetailEnvelope", ProjectSerializer())},
    )
    def get(self, request, project_id):
        project = self.get_project(project_id)
        require_authorized(request.user, "project.view", project)
        return success_response(ProjectSerializer(project).data)

    @extend_schema(
        operation_id="project_update",
        request=ProjectSerializer,
        responses={200: response_schema("ProjectUpdateEnvelope", ProjectSerializer())},
    )
    def put(self, request, project_id):
        project = self.get_project(project_id)
        require_authorized(request.user, "project.update", project)
        serializer = ProjectSerializer(project, data=request.data)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return success_response(serializer.data, "Project updated.")

    @extend_schema(operation_id="project_delete", responses={204: None})
    def delete(self, request, project_id):
        project = self.get_project(project_id)
        require_authorized(request.user, "project.delete", project)
        project.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)


class ProjectMemberView(APIView):
    serializer_class = MemberAddSerializer

    def get_project(self, project_id):
        return get_object_or_404(Project, pk=project_id)

    @extend_schema(
        responses={200: response_schema("MemberListEnvelope", MemberReadSerializer(many=True))}
    )
    def get(self, request, project_id):
        project = self.get_project(project_id)
        require_authorized(request.user, "project.view", project)
        memberships = ProjectMember.objects.filter(project=project).select_related("user").order_by("joined_at")
        return success_response([
            {
                "id": membership.user_id,
                "name": membership.user.first_name or membership.user.username,
                "email": membership.user.email,
                "joined_at": membership.joined_at,
            }
            for membership in memberships
        ])

    @extend_schema(
        request=MemberAddSerializer,
        responses={201: response_schema("MemberAddEnvelope", MemberReadSerializer())},
    )
    def post(self, request, project_id):
        project = self.get_project(project_id)
        require_authorized(request.user, "project.manage_members", project)
        serializer = MemberAddSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        target = User.objects.filter(email__iexact=serializer.validated_data["email"]).first()
        if target is None:
            raise NotFound("User not found.")
        if ProjectMember.objects.filter(project=project, user=target).exists():
            raise Conflict("User is already a project member.")
        membership = ProjectMember.objects.create(project=project, user=target)
        return success_response(
            {
                "id": target.id,
                "name": target.first_name or target.username,
                "email": target.email,
                "joined_at": membership.joined_at,
            },
            "Member added.",
            status.HTTP_201_CREATED,
        )

class ProjectMemberDetailView(APIView):
    serializer_class = MemberReadSerializer

    def delete(self, request, project_id, user_id):
        project = get_object_or_404(Project, pk=project_id)
        require_authorized(request.user, "project.manage_members", project)
        if user_id == project.owner_id:
            raise ValidationError({"detail": "The project owner cannot be removed."})
        membership = ProjectMember.objects.filter(project=project, user_id=user_id).first()
        if membership is None:
            raise NotFound("Project membership not found.")
        with transaction.atomic():
            Task.objects.filter(project=project, assignee_id=user_id).update(assignee=None)
            membership.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)


class ProjectTaskListCreateView(APIView):
    serializer_class = TaskSerializer

    def get_project(self, project_id):
        return get_object_or_404(Project, pk=project_id)

    @extend_schema(
        responses={200: response_schema("ProjectTaskListEnvelope", TaskSerializer(many=True))}
    )
    def get(self, request, project_id):
        project = self.get_project(project_id)
        require_authorized(request.user, "project.view", project)
        tasks = project.tasks.select_related("created_by", "assignee").all()
        return success_response(TaskSerializer(tasks, many=True).data)

    @extend_schema(
        request=TaskSerializer,
        responses={201: response_schema("TaskCreateEnvelope", TaskSerializer())},
    )
    def post(self, request, project_id):
        project = self.get_project(project_id)
        require_authorized(request.user, "task.create", project)
        serializer = TaskSerializer(data=request.data, context={"project": project})
        serializer.is_valid(raise_exception=True)
        task = serializer.save(project=project, created_by=request.user)
        return success_response(
            TaskSerializer(task).data,
            "Task created.",
            status.HTTP_201_CREATED,
        )


class TaskListView(APIView):
    serializer_class = TaskPageSerializer

    @extend_schema(
        operation_id="tasks_list",
        parameters=[
            OpenApiParameter("search", str, OpenApiParameter.QUERY),
            OpenApiParameter("status", str, OpenApiParameter.QUERY, enum=Task.Status.values),
            OpenApiParameter("priority", str, OpenApiParameter.QUERY, enum=Task.Priority.values),
            OpenApiParameter("project_id", int, OpenApiParameter.QUERY),
            OpenApiParameter("mine", bool, OpenApiParameter.QUERY),
            OpenApiParameter("page", int, OpenApiParameter.QUERY),
            OpenApiParameter("limit", int, OpenApiParameter.QUERY),
        ],
        responses={200: response_schema("TaskPageEnvelope", TaskPageSerializer())},
    )
    def get(self, request):
        tasks = Task.objects.filter(project__memberships__user=request.user).select_related("project")
        if request.query_params.get("mine", "").lower() == "true":
            tasks = tasks.filter(Q(created_by=request.user) | Q(assignee=request.user))
        search = request.query_params.get("search", "").strip()
        status_filter = request.query_params.get("status")
        priority = request.query_params.get("priority")
        project_id = request.query_params.get("project_id")
        if search:
            tasks = tasks.filter(Q(title__icontains=search) | Q(description__icontains=search))
        if status_filter:
            if status_filter not in Task.Status.values:
                raise ValidationError({"status": "Choose Todo, In Progress, or Completed."})
            tasks = tasks.filter(status=status_filter)
        if priority:
            if priority not in Task.Priority.values:
                raise ValidationError({"priority": "Choose Low, Medium, or High."})
            tasks = tasks.filter(priority=priority)
        if project_id:
            try:
                tasks = tasks.filter(project_id=int(project_id))
            except ValueError as exc:
                raise ValidationError({"project_id": "Project ID must be an integer."}) from exc

        try:
            page = int(request.query_params.get("page", "1"))
            limit = int(request.query_params.get("limit", "10"))
        except ValueError as exc:
            raise ValidationError({"page": "Page and limit must be positive integers."}) from exc
        if page < 1 or limit < 1 or limit > 100:
            raise ValidationError({"page": "Page must be positive and limit must be between 1 and 100."})

        total = tasks.count()
        start = (page - 1) * limit
        items = tasks.order_by("-updated_at")[start : start + limit]
        return success_response(
            {
                "items": TaskSerializer(items, many=True).data,
                "page": page,
                "limit": limit,
                "total": total,
                "total_pages": (total + limit - 1) // limit,
            }
        )


class TaskDetailView(APIView):
    serializer_class = TaskUpdateSerializer

    def get_task(self, task_id):
        return get_object_or_404(Task.objects.select_related("project"), pk=task_id)

    @extend_schema(
        operation_id="task_retrieve",
        responses={200: response_schema("TaskRetrieveEnvelope", TaskSerializer())},
    )
    def get(self, request, task_id):
        task = self.get_task(task_id)
        require_authorized(request.user, "task.view", task)
        return success_response(TaskSerializer(task).data)

    @extend_schema(
        request=TaskUpdateSerializer,
        responses={200: response_schema("TaskPutEnvelope", TaskSerializer())},
    )
    def put(self, request, task_id):
        return self.update(request, task_id, partial=False)

    @extend_schema(
        request=TaskUpdateSerializer,
        responses={200: response_schema("TaskPatchEnvelope", TaskSerializer())},
    )
    def patch(self, request, task_id):
        return self.update(request, task_id, partial=True)

    def update(self, request, task_id, partial):
        task = self.get_task(task_id)
        require_authorized(request.user, "task.update", task)
        if not partial:
            required_fields = {"title", "description", "assignee_id", "priority", "status", "due_date"}
            missing_fields = required_fields.difference(request.data.keys())
            if missing_fields:
                raise ValidationError(
                    {field: "This field is required for a full update." for field in sorted(missing_fields)}
                )
        serializer = TaskUpdateSerializer(task, data=request.data, partial=partial, context={"project": task.project})
        serializer.is_valid(raise_exception=True)
        changes_status_to_completed = (
            serializer.validated_data.get("status") == Task.Status.COMPLETED
            and task.status != Task.Status.COMPLETED
        )
        for field, value in serializer.validated_data.items():
            setattr(task, field, value)
        if changes_status_to_completed:
            require_authorized(request.user, "task.complete", task)
        task.save()
        return success_response(TaskSerializer(task).data, "Task updated.")

    def delete(self, request, task_id):
        task = self.get_task(task_id)
        require_authorized(request.user, "task.delete", task)
        task.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)


class DashboardStatsView(APIView):
    serializer_class = DashboardStatsSerializer

    @extend_schema(
        responses={200: response_schema("DashboardEnvelope", DashboardStatsSerializer())}
    )
    def get(self, request):
        projects = Project.objects.filter(memberships__user=request.user)
        tasks = Task.objects.filter(project__in=projects)
        total_projects = projects.count()
        total_tasks = tasks.count()
        completed_tasks = tasks.filter(status=Task.Status.COMPLETED).count()
        active_projects = projects.filter(
            tasks__status__in=(Task.Status.TODO, Task.Status.IN_PROGRESS)
        ).distinct().count()
        return success_response(
            {
                "total_projects": total_projects,
                "active_projects": active_projects,
                "total_tasks": total_tasks,
                "completed_tasks": completed_tasks,
                "pending_tasks": total_tasks - completed_tasks,
            }
        )
