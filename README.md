# PeerNotes (Django-only)

Collaborative notes with sharing, tags, search, comments, version history, and file attachments with drag-and-drop uploads. Pure Django.

Features
- Auth: signup, login, logout
- Notes: create, edit, delete
- Share: collaborators (viewer/editor), public link via token
- Tags + search
- Comments and version history
- Attachments: upload any file type, drag-and-drop, inline image preview, inline PDF open, download others

Quick start
1) Setup
   - python -m venv .venv
   - source .venv/bin/activate   # Windows: .venv\Scripts\activate
   - pip install -r requirements.txt

2) Initialize DB
   - python manage.py makemigrations
   - python manage.py migrate
   - python manage.py createsuperuser  # optional

3) Run
   - python manage.py runserver
   - http://127.0.0.1:8000

Uploads (dev)
- Files are stored in ./media
- Media served via Django when DEBUG=True