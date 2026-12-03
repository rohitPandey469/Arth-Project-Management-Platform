from datetime import timedelta

from django.contrib.auth import get_user_model
from django.test import TestCase
from rest_framework.test import APIClient
from rest_framework_simplejwt.tokens import AccessToken

from projects.models import Project, ProjectMember, Task

User = get_user_model()


class PlatformApiTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.owner = self.create_user("owner@example.com", "Owner")
        self.member = self.create_user("member@example.com", "Member")
        self.outsider = self.create_user("outsider@example.com", "Outsider")
        self.project = Project.objects.create(name="Launch", description="Release", owner=self.owner)
        ProjectMember.objects.create(project=self.project, user=self.owner)
        self.owner_headers = self.auth_headers("owner@example.com")
        self.member_headers = self.auth_headers("member@example.com")
        self.outsider_headers = self.auth_headers("outsider@example.com")

    def create_user(self, email, name):
        return User.objects.create_user(username=email, email=email, first_name=name, password="valid-pass-123")

    def auth_headers(self, email):
        response = self.client.post("/api/auth/login", {"email": email, "password": "valid-pass-123"}, format="json")
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.data["success"])
        return {"HTTP_AUTHORIZATION": f"Bearer {response.data['data']['access']}"}

    def test_registration_login_and_authentication(self):
        registration = {"name": "New User", "email": "new@example.com", "password": "Stronger-pass-2026"}
        created = self.client.post("/api/auth/register", registration, format="json")
        self.assertEqual(created.status_code, 201)
        self.assertTrue(created.data["success"])
        self.assertEqual(created.data["message"], "Account created.")
        self.assertNotIn("password", created.data["data"])
        duplicate = self.client.post("/api/auth/register", registration, format="json")
        self.assertEqual(duplicate.status_code, 409)
        self.assertFalse(duplicate.data["success"])
        self.assertIn("message", duplicate.data)
        self.assertEqual(
            self.client.post(
                "/api/auth/login",
                {"email": "new@example.com", "password": "incorrect-password"},
                format="json",
            ).status_code,
            401,
        )
        self.assertEqual(
            self.client.post("/api/auth/register", {"name": "Bad", "email": "not-an-email", "password": "valid-pass-123"}, format="json").status_code,
            400,
        )
        self.assertEqual(
            self.client.post("/api/auth/register", {"name": "Bad", "email": "weak@example.com", "password": "password"}, format="json").status_code,
            400,
        )
        self.assertEqual(self.client.get("/api/projects").status_code, 401)
        self.assertEqual(self.client.get("/api/projects", HTTP_AUTHORIZATION="Bearer invalid").status_code, 401)
        expired = AccessToken.for_user(self.owner)
        expired.set_exp(lifetime=timedelta(seconds=-1))
        self.assertEqual(
            self.client.get("/api/projects", HTTP_AUTHORIZATION=f"Bearer {expired}").status_code,
            401,
        )

    def test_logout_blacklists_refresh_token(self):
        login = self.client.post(
            "/api/auth/login",
            {"email": self.owner.email, "password": "valid-pass-123"},
            format="json",
        )
        refresh = login.data["data"]["refresh"]
        logout = self.client.post(
            "/api/auth/logout",
            {"refresh": refresh},
            format="json",
            **self.owner_headers,
        )
        self.assertEqual(logout.status_code, 204)
        self.assertEqual(
            self.client.post("/api/auth/token/refresh", {"refresh": refresh}, format="json").status_code,
            401,
        )

    def test_project_owner_crud_and_member_management(self):
        created = self.client.post(
            "/api/projects",
            {"name": "New project", "description": "A project"},
            format="json",
            **self.owner_headers,
        )
        self.assertEqual(created.status_code, 201)
        project_id = created.data["data"]["id"]
        self.assertEqual(created.data["data"]["owner_name"], "Owner")
        self.assertEqual(created.data["data"]["member_count"], 1)
        self.assertEqual(self.client.get(f"/api/projects/{project_id}", **self.owner_headers).status_code, 200)

        added = self.client.post(
            f"/api/projects/{project_id}/members",
            {"email": self.member.email},
            format="json",
            **self.owner_headers,
        )
        self.assertEqual(added.status_code, 201)
        self.assertEqual(
            self.client.get(f"/api/projects/{project_id}", **self.member_headers).status_code,
            200,
        )
        self.assertEqual(
            self.client.post(
                f"/api/projects/{project_id}/members",
                {"email": self.outsider.email},
                format="json",
                **self.member_headers,
            ).status_code,
            403,
        )
        updated = self.client.put(
            f"/api/projects/{project_id}",
            {"name": "Renamed project", "description": "Updated"},
            format="json",
            **self.owner_headers,
        )
        self.assertEqual(updated.status_code, 200)
        self.assertEqual(updated.data["data"]["name"], "Renamed project")
        self.assertEqual(
            self.client.delete(f"/api/projects/{project_id}", **self.member_headers).status_code,
            403,
        )
        self.assertEqual(
            self.client.delete(f"/api/projects/{project_id}", **self.owner_headers).status_code,
            204,
        )

    def test_task_creator_and_assignee_can_update_but_nonmember_cannot_create(self):
        ProjectMember.objects.create(project=self.project, user=self.member)
        denied = self.client.post(
            f"/api/projects/{self.project.id}/tasks",
            {"title": "No access", "description": "Denied"},
            format="json",
            **self.outsider_headers,
        )
        self.assertEqual(denied.status_code, 403)
        created = self.client.post(
            f"/api/projects/{self.project.id}/tasks",
            {
                "title": "Shared work",
                "description": "Creator and assignee can edit",
                "assignee_id": self.owner.id,
                "priority": Task.Priority.HIGH,
            },
            format="json",
            **self.member_headers,
        )
        self.assertEqual(created.status_code, 201)
        task_id = created.data["data"]["id"]
        full_put = self.client.put(
            f"/api/tasks/{task_id}",
            {
                "title": "Replacement title",
                "description": "Replacement description",
                "assignee_id": self.owner.id,
                "priority": Task.Priority.MEDIUM,
                "status": Task.Status.TODO,
                "due_date": None,
            },
            format="json",
            **self.member_headers,
        )
        self.assertEqual(full_put.status_code, 200)
        incomplete_put = self.client.put(
            f"/api/tasks/{task_id}",
            {"description": "Replacement request without the required title"},
            format="json",
            **self.member_headers,
        )
        self.assertEqual(incomplete_put.status_code, 400)
        self.assertEqual(
            self.client.patch(
                f"/api/tasks/{task_id}",
                {"title": "Changed by creator"},
                format="json",
                **self.member_headers,
            ).status_code,
            200,
        )
        self.assertEqual(
            self.client.patch(
                f"/api/tasks/{task_id}",
                {"title": "Changed by assignee"},
                format="json",
                **self.owner_headers,
            ).status_code,
            200,
        )

    def test_task_completion_checks_assignee_and_required_description(self):
        ProjectMember.objects.create(project=self.project, user=self.member)
        without_assignee = Task.objects.create(
            project=self.project,
            title="No assignee",
            description="Description is present",
            created_by=self.member,
        )
        without_description = Task.objects.create(
            project=self.project,
            title="No description",
            description="",
            created_by=self.member,
            assignee=self.member,
        )
        for task in (without_assignee, without_description):
            response = self.client.patch(
                f"/api/tasks/{task.id}",
                {"status": Task.Status.COMPLETED},
                format="json",
                **self.member_headers,
            )
            self.assertEqual(response.status_code, 400)
            self.assertFalse(response.data["success"])
            task.refresh_from_db()
            self.assertEqual(task.status, Task.Status.TODO)

    def test_project_visibility_and_owner_policy(self):
        self.assertEqual(self.client.get(f"/api/projects/{self.project.id}", **self.member_headers).status_code, 403)
        self.client.post(
            f"/api/projects/{self.project.id}/members",
            {"email": self.member.email},
            format="json",
            **self.owner_headers,
        )
        self.assertEqual(self.client.get(f"/api/projects/{self.project.id}", **self.member_headers).status_code, 200)
        self.assertEqual(
            self.client.put(
                f"/api/projects/{self.project.id}",
                {"name": "Denied", "description": "x"},
                format="json",
                **self.member_headers,
            ).status_code,
            403,
        )
        duplicate = self.client.post(
            f"/api/projects/{self.project.id}/members",
            {"email": self.member.email},
            format="json",
            **self.owner_headers,
        )
        self.assertEqual(duplicate.status_code, 409)

    def test_task_authorization_completion_delete_search_and_pagination(self):
        ProjectMember.objects.create(project=self.project, user=self.member)
        task = Task.objects.create(
            project=self.project,
            title="Ship feature",
            description="Complete release work",
            created_by=self.member,
            assignee=self.member,
            priority=Task.Priority.HIGH,
        )
        self.assertEqual(
            self.client.patch(
                f"/api/tasks/{task.id}", {"status": Task.Status.COMPLETED}, format="json", **self.outsider_headers
            ).status_code,
            403,
        )
        result = self.client.get(
            "/api/tasks?search=feature&priority=High&status=Todo&page=1&limit=1",
            **self.member_headers,
        )
        self.assertEqual(result.status_code, 200)
        self.assertTrue(result.data["success"])
        self.assertEqual(result.data["data"]["total"], 1)
        self.assertEqual(result.data["data"]["items"][0]["id"], task.id)
        self.assertEqual(
            self.client.patch(
                f"/api/tasks/{task.id}", {"status": Task.Status.COMPLETED}, format="json", **self.member_headers
            ).status_code,
            200,
        )
        self.assertEqual(self.client.delete(f"/api/tasks/{task.id}", **self.owner_headers).status_code, 403)
        self.assertEqual(
            self.client.patch(
                f"/api/tasks/{task.id}", {"title": "Updated by owner"}, format="json", **self.owner_headers
            ).status_code,
            403,
        )

    def test_owner_can_delete_only_todo_tasks_and_member_removal_unassigns(self):
        ProjectMember.objects.create(project=self.project, user=self.member)
        todo = Task.objects.create(
            project=self.project,
            title="Todo item",
            description="Ready to start",
            created_by=self.member,
            assignee=self.member,
        )
        in_progress = Task.objects.create(
            project=self.project,
            title="Started item",
            description="Already in progress",
            created_by=self.member,
            assignee=self.member,
            status=Task.Status.IN_PROGRESS,
        )
        self.assertEqual(self.client.delete(f"/api/tasks/{in_progress.id}", **self.owner_headers).status_code, 403)
        self.assertEqual(self.client.delete(f"/api/tasks/{todo.id}", **self.member_headers).status_code, 403)
        self.assertEqual(self.client.delete(f"/api/tasks/{todo.id}", **self.owner_headers).status_code, 204)
        self.assertEqual(
            self.client.delete(
                f"/api/projects/{self.project.id}/members/{self.member.id}", **self.owner_headers
            ).status_code,
            204,
        )
        in_progress.refresh_from_db()
        self.assertIsNone(in_progress.assignee_id)

    def test_dashboard_only_counts_accessible_project_work_and_mine_filter(self):
        ProjectMember.objects.create(project=self.project, user=self.member)
        Task.objects.create(
            project=self.project,
            title="Member work",
            description="Assigned to member",
            created_by=self.owner,
            assignee=self.member,
        )
        other_project = Project.objects.create(name="Private", description="", owner=self.outsider)
        ProjectMember.objects.create(project=other_project, user=self.outsider)
        Task.objects.create(
            project=other_project,
            title="Private work",
            description="Not visible to member",
            created_by=self.outsider,
        )
        stats = self.client.get("/api/dashboard/stats", **self.member_headers)
        self.assertEqual(stats.data["data"]["total_projects"], 1)
        self.assertEqual(stats.data["data"]["total_tasks"], 1)
        mine = self.client.get("/api/tasks?mine=true", **self.member_headers)
        self.assertEqual(mine.data["data"]["total"], 1)

    def test_task_completion_requires_assignee_and_description(self):
        ProjectMember.objects.create(project=self.project, user=self.member)
        task = Task.objects.create(
            project=self.project, title="Incomplete", description="", created_by=self.member, assignee=None
        )
        response = self.client.patch(
            f"/api/tasks/{task.id}", {"status": Task.Status.COMPLETED}, format="json", **self.member_headers
        )
        self.assertEqual(response.status_code, 400)
        task.refresh_from_db()
        self.assertEqual(task.status, Task.Status.TODO)
