from django.contrib import admin
from .models import Note, Collaborator, Comment, Tag, NoteVersion, Attachment, Category

@admin.register(Tag)
class TagAdmin(admin.ModelAdmin):
    search_fields = ['name']

@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ['name', 'slug']
    search_fields = ['name', 'slug']
    readonly_fields = ['slug']

class CollaboratorInline(admin.TabularInline):
    model = Collaborator
    extra = 0

class CommentInline(admin.TabularInline):
    model = Comment
    extra = 0

class AttachmentInline(admin.TabularInline):
    model = Attachment
    extra = 0
    readonly_fields = ('original_name', 'content_type', 'size', 'uploaded_at')

@admin.register(Note)
class NoteAdmin(admin.ModelAdmin):
    list_display = ['title', 'owner', 'is_public', 'is_archived', 'updated_at']
    list_filter = ['is_public', 'is_archived', 'categories']
    search_fields = ['title', 'content']
    filter_horizontal = ('tags', 'categories')
    inlines = [CollaboratorInline, CommentInline, AttachmentInline]

@admin.register(NoteVersion)
class NoteVersionAdmin(admin.ModelAdmin):
    list_display = ['note', 'created_by', 'created_at']
    search_fields = ['note__title', 'content']

@admin.register(Attachment)
class AttachmentAdmin(admin.ModelAdmin):
    list_display = ['original_name', 'note', 'uploaded_by', 'size', 'uploaded_at']
    search_fields = ['original_name', 'note__title']
    list_filter = ['uploaded_at', 'content_type']