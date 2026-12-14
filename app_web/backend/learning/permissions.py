from rest_framework.permissions import BasePermission


class IsNotRestricted(BasePermission):
    """Allow access only to authenticated, active, non-restricted users (NFR16)."""

    message = 'Tu cuenta se encuentra restringida temporalmente.'

    def has_permission(self, request, view):
        user = request.user
        return bool(user and user.is_authenticated and user.is_active and not user.is_restricted)


class IsLearner(IsNotRestricted):
    """Allow access only to authenticated learners who are not restricted."""

    message = 'Esta acción está disponible únicamente para estudiantes.'

    def has_permission(self, request, view):
        return super().has_permission(request, view) and request.user.is_learner


class IsAdministrator(IsNotRestricted):
    """Allow access only to authenticated administrators (BR-02)."""

    message = 'Esta acción está reservada para administradores.'

    def has_permission(self, request, view):
        return super().has_permission(request, view) and request.user.is_administrator


class CanManageCurriculum(IsAdministrator):
    """Allow access to administrators permitted to manage curriculum content."""

    def has_permission(self, request, view):
        return super().has_permission(request, view) and request.user.administrator.can_manage_curriculum


class CanModerateUsers(IsAdministrator):
    """Allow access to administrators permitted to moderate user accounts."""

    def has_permission(self, request, view):
        return super().has_permission(request, view) and request.user.administrator.can_moderate_users


class CanManageSpeechService(IsAdministrator):
    """Allow administrators to inspect and configure the speech service."""

    def has_permission(self, request, view):
        return super().has_permission(request, view)
