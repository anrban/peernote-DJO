from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.db.models import Q, Count
from django.http import Http404, FileResponse, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.views.decorators.http import require_POST
from mimetypes import guess_type

from .forms import (
    SignupForm,
    NoteForm,
    CommentForm,
    CollaboratorInviteForm,
    SearchForm,
    AttachmentUploadForm,
)
from .models import Note, Collaborator, Comment, NoteVersion, Attachment, Category

def signup_view(request):
    if request.user.is_authenticated:
        return redirect('notes:list')
    if request.method == 'POST':
        form = SignupForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            return redirect('notes:list')
    else:
        form = SignupForm()
    return render(request, 'registration/signup.html', {'form': form})

@login_required
def note_list(request):
    owned_notes = Note.objects.filter(owner=request.user, is_archived=False).prefetch_related('tags', 'categories')
    shared_notes = Note.objects.filter(collaborators__user=request.user, is_archived=False).exclude(owner=request.user).distinct().prefetch_related('tags', 'categories')
    return render(request, 'notes/note_list.html', {
        'owned_notes': owned_notes,
        'shared_notes': shared_notes,
    })

def _get_note_or_redirect(pk, request):
    try:
        return Note.objects.get(pk=pk)
    except Note.DoesNotExist:
        messages.error(request, "That note doesn't exist. Create a new one?")
        return None

@login_required
def note_detail(request, pk):
    note = _get_note_or_redirect(pk, request)
    if not note:
        return redirect('notes:list')
    if not note.can_view(request.user):
        raise Http404()
    comment_form = CommentForm()
    can_edit = note.can_edit(request.user)
    attachment_form = AttachmentUploadForm() if can_edit else None
    return render(request, 'notes/note_detail.html', {
        'note': note,
        'comment_form': comment_form,
        'attachment_form': attachment_form,
        'public_url': request.build_absolute_uri(reverse('notes:public', args=[note.public_token])) if note.is_public else None,
        'public_readonly': False,
        'can_edit': can_edit,
        'public_token': None,
    })

@login_required
def note_create(request):
    if request.method == 'POST':
        note_id = request.POST.get('note_id')
        if note_id:
            note = get_object_or_404(Note, pk=note_id, owner=request.user)
            form = NoteForm(request.POST, instance=note)
            if form.is_valid():
                form.save()
                if note.versions.count() == 0:
                    NoteVersion.objects.create(note=note, title=note.title, content=note.content, created_by=request.user)
                messages.success(request, 'Note created.')
                return redirect('notes:detail', pk=note.pk)
        else:
            form = NoteForm(request.POST)
            if form.is_valid():
                note = form.save(owner=request.user)
                NoteVersion.objects.create(note=note, title=note.title, content=note.content, created_by=request.user)
                messages.success(request, 'Note created.')
                return redirect('notes:detail', pk=note.pk)
    else:
        form = NoteForm()
    return render(request, 'notes/note_form.html', {'form': form, 'is_create': True})

@require_POST
@login_required
def create_draft(request):
    data = request.POST.copy()
    note_id = data.get('note_id')
    if not data.get('title'):
        data['title'] = 'Untitled'
    if 'tags_csv' not in data:
        data['tags_csv'] = ''
    if 'categories_csv' not in data:
        data['categories_csv'] = ''

    if note_id:
        note = get_object_or_404(Note, pk=note_id, owner=request.user)
        form = NoteForm(data, instance=note)
    else:
        form = NoteForm(data)

    if form.is_valid():
        if note_id:
            note = form.save()
        else:
            note = form.save(owner=request.user)
        return JsonResponse({
            'ok': True,
            'note_id': note.pk,
            'upload_url': reverse('notes:upload_attachments', args=[note.pk]),
        })
    return JsonResponse({'ok': False, 'errors': form.errors}, status=400)

@login_required
def note_update(request, pk):
    note = _get_note_or_redirect(pk, request)
    if not note:
        return redirect('notes:list')
    if not note.can_edit(request.user):
        raise Http404()
    if request.method == 'POST':
        form = NoteForm(request.POST, instance=note)
        if form.is_valid():
            original_title = note.title
            original_content = note.content
            updated_note = form.save()
            if original_title != updated_note.title or original_content != updated_note.content:
                NoteVersion.objects.create(
                    note=updated_note,
                    title=original_title,
                    content=original_content,
                    created_by=request.user
                )
            messages.success(request, 'Note updated.')
            return redirect('notes:detail', pk=note.pk)
    else:
        form = NoteForm(instance=note)
    return render(request, 'notes/note_form.html', {'form': form, 'is_create': False, 'note': note})

@login_required
def note_delete(request, pk):
    note = _get_note_or_redirect(pk, request)
    if not note:
        return redirect('notes:list')
    if not (request.user == note.owner):
        raise Http404()
    if request.method == 'POST':
        note.delete()
        messages.success(request, 'Note deleted.')
        return redirect('notes:list')
    return render(request, 'notes/note_confirm_delete.html', {'note': note})

@login_required
def note_share(request, pk):
    note = _get_note_or_redirect(pk, request)
    if not note:
        return redirect('notes:list')
    if not (request.user == note.owner):
        raise Http404()
    invite_form = CollaboratorInviteForm()
    collaborators = note.collaborators.select_related('user').all()
    public_url = request.build_absolute_uri(reverse('notes:public', args=[note.public_token]))
    return render(request, 'notes/share.html', {
        'note': note,
        'invite_form': invite_form,
        'collaborators': collaborators,
        'public_url': public_url,
    })

@login_required
def add_collaborator(request, pk):
    note = _get_note_or_404(pk) if False else _get_note_or_redirect(pk, request)  # keep same guard
    if not note:
        return redirect('notes:list')
    if not (request.user == note.owner):
        raise Http404()
    if request.method == 'POST':
        form = CollaboratorInviteForm(request.POST)
        if form.is_valid():
            user = form.get_user()
            role = form.cleaned_data['role']
            if user == note.owner:
                messages.warning(request, "Owner already has full access.")
                return redirect('notes:share', pk=pk)
            collab, created = Collaborator.objects.get_or_create(note=note, user=user, defaults={'role': role})
            if not created:
                collab.role = role
                collab.save()
                messages.info(request, f"Updated {user.username}'s role to {role}.")
            else:
                messages.success(request, f"Added {user.username} as {role}.")
    return redirect('notes:share', pk=pk)

@login_required
def remove_collaborator(request, pk, collab_id):
    note = _get_note_or_redirect(pk, request)
    if not note:
        return redirect('notes:list')
    if not (request.user == note.owner):
        raise Http404()
    collab = get_object_or_404(Collaborator, pk=collab_id, note=note)
    collab.delete()
    messages.success(request, 'Collaborator removed.')
    return redirect('notes:share', pk=pk)

@login_required
def toggle_public(request, pk):
    note = _get_note_or_redirect(pk, request)
    if not note:
        return redirect('notes:list')
    if not (request.user == note.owner):
        raise Http404()
    note.is_public = not note.is_public
    note.save(update_fields=['is_public'])
    messages.success(request, f'Public sharing {"enabled" if note.is_public else "disabled"}.')
    return redirect('notes:share', pk=pk)

@login_required
def rotate_token(request, pk):
    import uuid
    note = _get_note_or_redirect(pk, request)
    if not note:
        return redirect('notes:list')
    if not (request.user == note.owner):
        raise Http404()
    note.public_token = uuid.uuid4()
    note.save(update_fields=['public_token'])
    messages.success(request, 'Public link rotated.')
    return redirect('notes:share', pk=pk)

def public_note(request, token):
    note = get_object_or_404(Note, public_token=token, is_public=True)
    return render(request, 'notes/note_detail.html', {
        'note': note,
        'public_readonly': True,
        'public_url': request.build_absolute_uri(reverse('notes:public', args=[note.public_token])),
        'can_edit': False,
        'comment_form': None,
        'attachment_form': None,
        'public_token': note.public_token,
    })

@login_required
def add_comment(request, pk):
    note = _get_note_or_redirect(pk, request)
    if not note:
        return redirect('notes:list')
    if not note.can_view(request.user):
        raise Http404()
    if request.method == 'POST':
        form = CommentForm(request.POST)
        if form.is_valid():
            Comment.objects.create(
                note=note,
                author=request.user,
                content=form.cleaned_data['content']
            )
            messages.success(request, 'Comment added.')
    return redirect('notes:detail', pk=pk)

@login_required
def search(request):
    form = SearchForm(request.GET or None)
    q = ''
    results = []
    if form.is_valid():
        q = form.cleaned_data.get('q', '')
        if q:
            results = Note.objects.filter(
                Q(owner=request.user) | Q(collaborators__user=request.user)
            ).filter(
                Q(title__icontains=q) | Q(content__icontains=q) | Q(tags__name__icontains=q) | Q(categories__name__icontains=q)
            ).distinct()
    return render(request, 'notes/search.html', {
        'form': form,
        'q': q,
        'results': results
    })

# Categories
@login_required
def category_index(request):
    accessible = Note.objects.filter(
        Q(owner=request.user) | Q(collaborators__user=request.user)
    ).distinct()
    categories = Category.objects.annotate(
        total=Count('notes', filter=Q(notes__in=accessible), distinct=True)
    ).filter(total__gt=0).order_by('name')
    return render(request, 'notes/categories.html', {'categories': categories})

@login_required
def category_notes(request, slug):
    category = get_object_or_404(Category, slug=slug)
    notes = Note.objects.filter(
        (Q(owner=request.user) | Q(collaborators__user=request.user)) & Q(categories=category),
        is_archived=False
    ).distinct().prefetch_related('tags', 'categories')
    return render(request, 'notes/category_notes.html', {
        'category': category,
        'notes': notes
    })

# Uploads
@login_required
def upload_attachments(request, pk):
    note = _get_note_or_redirect(pk, request)
    if not note:
        return JsonResponse({'ok': False, 'error': 'Note not found'}, status=404)
    if not note.can_edit(request.user):
        raise Http404()
    if request.method == 'POST':
        files = []
        files += request.FILES.getlist('files')
        files += request.FILES.getlist('file')
        files += request.FILES.getlist('files[]')
        if not files:
            return JsonResponse({'ok': False, 'error': 'No files received'}, status=400)
        created = 0
        for f in files:
            ct = getattr(f, 'content_type', '') or (guess_type(f.name)[0] or '')
            att = Attachment(
                note=note,
                file=f,
                uploaded_by=request.user,
                original_name=f.name,
                content_type=ct,
                size=getattr(f, 'size', 0) or 0,
            )
            att.save()
            created += 1
        if request.headers.get('x-requested-with') == 'XMLHttpRequest':
            return JsonResponse({'ok': True, 'count': created})
        messages.success(request, f'Uploaded {created} file(s).')
    return redirect('notes:detail', pk=pk)

@login_required
def download_attachment(request, pk, attachment_id):
    note = _get_note_or_redirect(pk, request)
    if not note:
        return redirect('notes:list')
    if not note.can_view(request.user):
        raise Http404()
    att = get_object_or_404(Attachment, pk=attachment_id, note=note)
    as_attachment = not (att.is_image or att.is_pdf)
    f = att.file.open('rb')
    resp = FileResponse(f, as_attachment=as_attachment)
    resp['Content-Type'] = att.content_type or 'application/octet-stream'
    disp = 'inline' if not as_attachment else 'attachment'
    resp['Content-Disposition'] = f'{disp}; filename="{att.original_name}"'
    return resp

def public_attachment(request, token, attachment_id):
    note = get_object_or_404(Note, public_token=token, is_public=True)
    att = get_object_or_404(Attachment, pk=attachment_id, note=note)
    as_attachment = not (att.is_image or att.is_pdf)
    f = att.file.open('rb')
    resp = FileResponse(f, as_attachment=as_attachment)
    resp['Content-Type'] = att.content_type or 'application/octet-stream'
    disp = 'inline' if not as_attachment else 'attachment'
    resp['Content-Disposition'] = f'{disp}; filename="{att.original_name}"'
    return resp

@login_required
def delete_attachment(request, pk, attachment_id):
    note = _get_note_or_redirect(pk, request)
    if not note:
        return redirect('notes:list')
    if not note.can_edit(request.user):
        raise Http404()
    att = get_object_or_404(Attachment, pk=attachment_id, note=note)
    att.file.delete(save=False)
    att.delete()
    messages.success(request, 'Attachment deleted.')
    return redirect('notes:detail', pk=pk)