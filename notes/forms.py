from django import forms
from django.contrib.auth.models import User
from django.forms import ClearableFileInput
from .models import Note, Comment, Collaborator, Tag, Category

class SignupForm(forms.Form):
    username = forms.CharField(max_length=150)
    password1 = forms.CharField(widget=forms.PasswordInput)
    password2 = forms.CharField(widget=forms.PasswordInput)

    def clean_username(self):
        username = self.cleaned_data['username']
        if User.objects.filter(username__iexact=username).exists():
            raise forms.ValidationError("Username already taken")
        return username

    def clean(self):
        cleaned = super().clean()
        p1 = cleaned.get('password1')
        p2 = cleaned.get('password2')
        if p1 and p2 and p1 != p2:
            self.add_error('password2', "Passwords do not match")
        return cleaned

    def save(self):
        return User.objects.create_user(
            username=self.cleaned_data['username'],
            password=self.cleaned_data['password1']
        )

class NoteForm(forms.ModelForm):
    tags_csv = forms.CharField(
        required=False,
        help_text="Tags: comma-separated (e.g., exam, revision)"
    )
    categories_csv = forms.CharField(
        required=False,
        help_text="Categories: comma-separated (e.g., previous year question paper, maths, os)"
    )

    class Meta:
        model = Note
        fields = ['title', 'content', 'is_archived']  # model fields only

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if self.instance and self.instance.pk:
            existing_tags = ', '.join(self.instance.tags.values_list('name', flat=True))
            self.fields['tags_csv'].initial = existing_tags
            existing_cats = ', '.join(self.instance.categories.values_list('name', flat=True))
            self.fields['categories_csv'].initial = existing_cats

    def save(self, owner=None, commit=True):
        note = super().save(commit=False)
        if owner and not note.pk:
            note.owner = owner
        if commit:
            note.save()

            # tags
            tags_raw = (self.cleaned_data.get('tags_csv') or '')
            tag_names = [t.strip() for t in tags_raw.split(',') if t.strip()]
            tag_objs = []
            for name in tag_names:
                tag, _ = Tag.objects.get_or_create(name=name)
                tag_objs.append(tag)
            note.tags.set(tag_objs)

            # categories
            cats_raw = (self.cleaned_data.get('categories_csv') or '')
            cat_names = [c.strip() for c in cats_raw.split(',') if c.strip()]
            cat_objs = []
            for name in cat_names:
                cat, _ = Category.objects.get_or_create(name=name)
                cat_objs.append(cat)
            note.categories.set(cat_objs)

        return note

class CommentForm(forms.ModelForm):
    class Meta:
        model = Comment
        fields = ['content']

class CollaboratorInviteForm(forms.Form):
    username = forms.CharField()
    role = forms.ChoiceField(choices=Collaborator.Role.choices)

    def clean_username(self):
        username = self.cleaned_data['username']
        try:
            self.user_obj = User.objects.get(username=username)
        except User.DoesNotExist:
            raise forms.ValidationError("No such user")
        return username

    def get_user(self):
        return getattr(self, 'user_obj', None)

class SearchForm(forms.Form):
    q = forms.CharField(required=False, label='Search')

class MultiFileInput(forms.ClearableFileInput):
    allow_multiple_selected = True

class AttachmentUploadForm(forms.Form):
    attachments = forms.FileField(
        widget=MultiFileInput(attrs={'multiple': True}),
        required=False
    )