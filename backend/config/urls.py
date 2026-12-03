from django.contrib import admin
from django.http import JsonResponse
from django.urls import path
from drf_spectacular.views import SpectacularAPIView, SpectacularSwaggerView, SpectacularRedocView

from projects.views import (
    DashboardStatsView,
    ApiTokenRefreshView,
    LoginView,
    LogoutView,
    MeView,
    ProjectDetailView,
    ProjectListCreateView,
    ProjectMemberView,
    ProjectMemberDetailView,
    ProjectTaskListCreateView,
    RegisterView,
    TaskDetailView,
    TaskListView,
)

urlpatterns = [
    path("admin/", admin.site.urls),
    path(
        "api/health",
        lambda _request: JsonResponse(
            {
                "success": True,
                "message": "Service is healthy.",
                "data": {"status": "ok"},
            }
        ),
    ),
    path("api/schema", SpectacularAPIView.as_view(), name="schema"),
    path("api/docs", SpectacularSwaggerView.as_view(url_name="schema"), name="swagger-ui"),
    path("api/redoc", SpectacularRedocView.as_view(url_name="schema"), name="redoc"),
    path("api/auth/register", RegisterView.as_view()),
    path("api/auth/login", LoginView.as_view()),
    path("api/auth/logout", LogoutView.as_view()),
    path("api/auth/me", MeView.as_view()),
    path("api/auth/token/refresh", ApiTokenRefreshView.as_view()),
    path("api/projects", ProjectListCreateView.as_view()),
    path("api/projects/<int:project_id>", ProjectDetailView.as_view()),
    path("api/projects/<int:project_id>/members", ProjectMemberView.as_view()),
    path("api/projects/<int:project_id>/members/<int:user_id>", ProjectMemberDetailView.as_view()),
    path("api/projects/<int:project_id>/tasks", ProjectTaskListCreateView.as_view()),
    path("api/tasks", TaskListView.as_view()),
    path("api/tasks/<int:task_id>", TaskDetailView.as_view()),
    path("api/dashboard/stats", DashboardStatsView.as_view()),
]
