from rest_framework.exceptions import PermissionDenied, ValidationError

from projects.models import Project, Task


def authorize(user, action, resource):
    """Central policy decision point used by every protected project/task operation."""
    if isinstance(resource, Project):
        member = resource.memberships.filter(user_id=user.id).exists()
        if action in {"project.view", "task.create"}:
            return member
        if action in {"project.update", "project.delete", "project.manage_members"}:
            return resource.owner_id == user.id

    if isinstance(resource, Task):
        member = resource.project.memberships.filter(user_id=user.id).exists()
        if action == "task.view":
            return member
        if action == "task.update":
            return member and user.id in {resource.created_by_id, resource.assignee_id}
        if action == "task.delete":
            return resource.project.owner_id == user.id and resource.status == Task.Status.TODO
        if action == "task.complete":
            if not resource.assignee_id or not resource.title.strip() or not resource.description.strip():
                raise ValidationError(
                    {"detail": "A task needs an assignee, title, and description before completion."}
                )
            return member and user.id in {resource.created_by_id, resource.assignee_id}
    return False


def require_authorized(user, action, resource):
    if not authorize(user, action, resource):
        raise PermissionDenied("You are not allowed to perform this action.")
