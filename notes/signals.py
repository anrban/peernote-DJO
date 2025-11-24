from django.db.models.signals import post_save, post_delete
from django.dispatch import receiver
from .models import Note, Attachment, Comment, Collaborator
from .mongo import log_event

@receiver(post_save, sender=Note)
def note_saved(sender, instance, created, **kwargs):
    log_event('note.created' if created else 'note.updated',
              user_id=instance.owner_id,
              note_id=instance.pk,
              payload={'title': instance.title, 'is_public': instance.is_public, 'is_archived': instance.is_archived})

@receiver(post_delete, sender=Note)
def note_deleted(sender, instance, **kwargs):
    log_event('note.deleted',
              user_id=instance.owner_id,
              note_id=instance.pk)

@receiver(post_save, sender=Attachment)
def attachment_saved(sender, instance, created, **kwargs):
    if created:
        log_event('attachment.uploaded',
                  user_id=instance.uploaded_by_id,
                  note_id=instance.note_id,
                  payload={'name': instance.original_name, 'size': int(instance.size), 'content_type': instance.content_type})

@receiver(post_delete, sender=Attachment)
def attachment_deleted(sender, instance, **kwargs):
    log_event('attachment.deleted',
              user_id=instance.uploaded_by_id,
              note_id=instance.note_id,
              payload={'name': instance.original_name})

@receiver(post_save, sender=Comment)
def comment_saved(sender, instance, created, **kwargs):
    if created:
        log_event('comment.created',
                  user_id=instance.author_id,
                  note_id=instance.note_id,
                  payload={'length': len(instance.content)})

@receiver(post_save, sender=Collaborator)
def collaborator_saved(sender, instance, created, **kwargs):
    log_event('collaborator.added' if created else 'collaborator.updated',
              note_id=instance.note_id,
              payload={'user': instance.user_id, 'role': instance.role})

@receiver(post_delete, sender=Collaborator)
def collaborator_removed(sender, instance, **kwargs):
    log_event('collaborator.removed',
              note_id=instance.note_id,
              payload={'user': instance.user_id})