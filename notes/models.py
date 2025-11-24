from django.db import models
from django.contrib.auth.models import User
from django.utils.text import slugify
import uuid
import os

class Tag(models.Model):
    name = models.CharField(max_length=50, unique=True)

    class Meta:
        ordering = ['name']

    def __str__(self):
        return self.name

class Category(models.Model):
    name = models.CharField(max_length=100, unique=True)
    slug = models.SlugField(max_length=120, unique=True, db_index=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['name']

    def __str__(self):
        return self.name

    def get_absolute_url(self):
        from django.urls import reverse
        return reverse('notes:category_notes', args=[self.slug])

    def save(self, *args, **kwargs):
        if not self.slug:
            base = slugify(self.name)[:100] or 'category'
            slug = base
            i = 2
            while Category.objects.filter(slug=slug).exclude(pk=self.pk).exists():
                slug = f'{base}-{i}'
                i += 1
            self.slug = slug
        super().save(*args, **kwargs)

class Note(models.Model):
    owner = models.ForeignKey(User, on_delete=models.CASCADE, related_name='owned_notes')
    title = models.CharField(max_length=200)
    content = models.TextField(blank=True)
    tags = models.ManyToManyField(Tag, blank=True, related_name='notes')
    categories = models.ManyToManyField(Category, blank=True, related_name='notes')  # NEW
    is_archived = models.BooleanField(default=False)
    is_public = models.BooleanField(default=False)
    public_token = models.UUIDField(default=uuid.uuid4, unique=True, editable=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-updated_at']

    def __str__(self):
        return f'{self.title}'

    def can_view(self, user):
        if not user.is_authenticated:
            return self.is_public
        return (
            user == self.owner
            or self.collaborators.filter(user=user).exists()
            or self.is_public
        )

    def can_edit(self, user):
        if not user.is_authenticated:
            return False
        if user == self.owner:
            return True
        return self.collaborators.filter(user=user, role=Collaborator.Role.EDITOR).exists()

class Collaborator(models.Model):
    class Role(models.TextChoices):
        VIEWER = 'viewer', 'Viewer'
        EDITOR = 'editor', 'Editor'

    note = models.ForeignKey(Note, on_delete=models.CASCADE, related_name='collaborators')
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='collaborations')
    role = models.CharField(max_length=10, choices=Role.choices, default=Role.VIEWER)
    added_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ('note', 'user')
        ordering = ['-added_at']

    def __str__(self):
        return f'{self.user} → {self.note} ({self.role})'

class NoteVersion(models.Model):
    note = models.ForeignKey(Note, on_delete=models.CASCADE, related_name='versions')
    title = models.CharField(max_length=200)
    content = models.TextField(blank=True)
    created_by = models.ForeignKey(User, null=True, blank=True, on_delete=models.SET_NULL, related_name='note_versions')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']

class Comment(models.Model):
    note = models.ForeignKey(Note, on_delete=models.CASCADE, related_name='comments')
    author = models.ForeignKey(User, on_delete=models.CASCADE, related_name='note_comments')
    content = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['created_at']

    def __str__(self):
        return f'Comment by {self.author} on {self.note}'

def attachment_upload_to(instance, filename: str) -> str:
    base = os.path.basename(filename)
    return f'attachments/{instance.note_id}/{uuid.uuid4()}_{base}'

class Attachment(models.Model):
    note = models.ForeignKey(Note, on_delete=models.CASCADE, related_name='attachments')
    file = models.FileField(upload_to=attachment_upload_to)
    uploaded_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='uploaded_attachments')
    original_name = models.CharField(max_length=255)
    content_type = models.CharField(max_length=100, blank=True)
    size = models.BigIntegerField(default=0)
    uploaded_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-uploaded_at']

    def __str__(self):
        return self.original_name

    @property
    def is_image(self):
        return (self.content_type or '').startswith('image/')

    @property
    def is_pdf(self):
        return (self.content_type or '') == 'application/pdf' or self.original_name.lower().endswith('.pdf')