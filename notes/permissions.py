from django.core.exceptions import PermissionDenied

def require_can_view(note, user):
    if not note.can_view(user):
        raise PermissionDenied("You do not have permission to view this note")

def require_can_edit(note, user):
    if not note.can_edit(user):
        raise PermissionDenied("You do not have permission to edit this note")