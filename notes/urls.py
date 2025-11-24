from django.urls import path
from . import views

urlpatterns = [
    path('', views.note_list, name='list'),
    path('create/', views.note_create, name='create'),
    path('create/draft/', views.create_draft, name='create_draft'),

    path('categories/', views.category_index, name='categories'),                  # NEW
    path('categories/<slug:slug>/', views.category_notes, name='category_notes'), # NEW

    path('<int:pk>/', views.note_detail, name='detail'),
    path('<int:pk>/edit/', views.note_update, name='edit'),
    path('<int:pk>/delete/', views.note_delete, name='delete'),

    path('<int:pk>/share/', views.note_share, name='share'),
    path('<int:pk>/share/add/', views.add_collaborator, name='add_collaborator'),
    path('<int:pk>/share/remove/<int:collab_id>/', views.remove_collaborator, name='remove_collaborator'),
    path('<int:pk>/share/toggle-public/', views.toggle_public, name='toggle_public'),
    path('<int:pk>/share/rotate-token/', views.rotate_token, name='rotate_token'),

    path('p/<uuid:token>/', views.public_note, name='public'),
    path('p/<uuid:token>/files/<int:attachment_id>/', views.public_attachment, name='public_attachment'),

    path('<int:pk>/comments/add/', views.add_comment, name='add_comment'),
    path('search/', views.search, name='search'),

    path('<int:pk>/attachments/upload/', views.upload_attachments, name='upload_attachments'),
    path('<int:pk>/attachments/<int:attachment_id>/download/', views.download_attachment, name='download_attachment'),
    path('<int:pk>/attachments/<int:attachment_id>/delete/', views.delete_attachment, name='delete_attachment'),
]