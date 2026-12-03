from django.contrib.auth import get_user_model, password_validation
from django.contrib.auth import authenticate
from django.core.exceptions import ValidationError as DjangoValidationError
from rest_framework import serializers
from rest_framework.exceptions import AuthenticationFailed
from rest_framework_simplejwt.serializers import TokenObtainPairSerializer
from drf_spectacular.utils import extend_schema_field

from projects.exceptions import Conflict
from projects.models import Project, Task

User = get_user_model()


class UserSerializer(serializers.ModelSerializer):
    name = serializers.SerializerMethodField()

    class Meta:
        model = User
        fields = ("id", "name", "email")

    @extend_schema_field(serializers.CharField())
    def get_name(self, user):
        return user.first_name or user.username


class RegisterSerializer(serializers.Serializer):
    name = serializers.CharField(max_length=150)
    email = serializers.EmailField()
    password = serializers.CharField(write_only=True, min_length=8, max_length=128)

    def validate_email(self, value):
        value = value.strip().lower()
        if User.objects.filter(email__iexact=value).exists():
            raise Conflict("An account with this email already exists.")
        return value

    def validate_password(self, value):
        try:
            password_validation.validate_password(value)
        except DjangoValidationError as exc:
            raise serializers.ValidationError(exc.messages) from exc
        return value

    def create(self, validated_data):
        name = validated_data["name"].strip()
        if not name:
            raise serializers.ValidationError({"name": "Name cannot be blank."})
        return User.objects.create_user(
            username=validated_data["email"],
            email=validated_data["email"],
            first_name=name,
            password=validated_data["password"],
        )


class LoginSerializer(TokenObtainPairSerializer):
    username_field = "email"

    def validate(self, attrs):
        email = attrs.get("email", "").lower()
        password = attrs.get("password")
        user = authenticate(request=self.context.get("request"), username=email, password=password)
        if user is None:
            raise AuthenticationFailed("Incorrect email or password.")
        refresh = self.get_token(user)
        return {
            "access": str(refresh.access_token),
            "refresh": str(refresh),
            "user": UserSerializer(user).data,
        }


class LoginResponseSerializer(serializers.Serializer):
    access = serializers.CharField()
    refresh = serializers.CharField()
    user = UserSerializer()


class TokenRefreshResponseSerializer(serializers.Serializer):
    access = serializers.CharField()
    refresh = serializers.CharField(required=False)


class ProjectSerializer(serializers.ModelSerializer):
    owner_id = serializers.IntegerField(read_only=True)
    owner_name = serializers.SerializerMethodField()
    member_count = serializers.IntegerField(source="memberships.count", read_only=True)
    task_count = serializers.IntegerField(source="tasks.count", read_only=True)

    class Meta:
        model = Project
        fields = (
            "id", "name", "description", "owner_id", "owner_name",
            "created_at", "member_count", "task_count",
        )
        read_only_fields = ("id", "owner_id", "owner_name", "created_at")

    def validate_name(self, value):
        if not value.strip():
            raise serializers.ValidationError("Project name cannot be blank.")
        return value.strip()

    @extend_schema_field(serializers.CharField())
    def get_owner_name(self, project) -> str:
        return project.owner.first_name or project.owner.username


class MemberAddSerializer(serializers.Serializer):
    email = serializers.EmailField()


class MemberReadSerializer(serializers.Serializer):
    id = serializers.IntegerField()
    name = serializers.CharField()
    email = serializers.EmailField()
    joined_at = serializers.DateTimeField()


class TaskSerializer(serializers.ModelSerializer):
    created_by_id = serializers.IntegerField(read_only=True)
    assignee_id = serializers.IntegerField(required=False, allow_null=True)

    class Meta:
        model = Task
        fields = (
            "id", "project_id", "title", "description", "created_by_id", "assignee_id",
            "priority", "status", "due_date", "created_at", "updated_at",
        )
        read_only_fields = ("id", "project_id", "created_by_id", "created_at", "updated_at", "status")

    def validate_title(self, value):
        if not value.strip():
            raise serializers.ValidationError("Task title cannot be blank.")
        return value.strip()

    def validate_assignee_id(self, value):
        if value is not None:
            project = self.context.get("project") or getattr(self.instance, "project", None)
            if project and not project.memberships.filter(user_id=value).exists():
                raise serializers.ValidationError("Assignee must be a member of this project.")
        return value


class TaskUpdateSerializer(TaskSerializer):
    status = serializers.ChoiceField(choices=Task.Status.choices, required=False)

    class Meta(TaskSerializer.Meta):
        read_only_fields = ("id", "project_id", "created_by_id", "created_at", "updated_at")


class TaskPageSerializer(serializers.Serializer):
    items = TaskSerializer(many=True)
    page = serializers.IntegerField()
    limit = serializers.IntegerField()
    total = serializers.IntegerField()
    total_pages = serializers.IntegerField()


class DashboardStatsSerializer(serializers.Serializer):
    total_projects = serializers.IntegerField()
    active_projects = serializers.IntegerField()
    total_tasks = serializers.IntegerField()
    completed_tasks = serializers.IntegerField()
    pending_tasks = serializers.IntegerField()


class LogoutSerializer(serializers.Serializer):
    refresh = serializers.CharField()
