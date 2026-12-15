from rest_framework import permissions


class IsAuthorOrReadOnly(permissions.BasePermission):
    """Allow safe reads for anyone; restrict mutations to the resource author."""

    def has_object_permission(self, request, view, obj):
        if request.method in permissions.SAFE_METHODS:
            return True
        return request.user.is_authenticated and obj.author_id == request.user.id
