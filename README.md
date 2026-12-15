# The Indian Crease — Indian Cricket Magazine Blog

A full-stack Indian cricket magazine web application built with **strict frontend and backend separation**.

## Architecture

- **`backend/`** — Python, Django, Django REST Framework (`rest_framework.authtoken` + Django `django.contrib.auth`), CORS headers, and SQLite (`db.sqlite3`).
- **`frontend/`** — Static HTML5, CSS3, Bootstrap 5.3, local cricket artwork (`images/`), and a single clean JavaScript file (`js/app.js`) communicating with the backend exclusively via the Fetch API.

## Key Features

- **Cricket Magazine Home (`index.html`):** Light pastel hero card with `01 / 02 / 03` story switcher, category filtering (`Test & Red-Ball`, `IPL & T20`, `Tactics & Analytics`), modern hover-lift blog cards, and Light/Dark mode toggle (`data-bs-theme`).
- **Editorial Reader (`article.html`):** Reading progress bar, framed cover artwork, drop-cap magazine prose, tags, related stories, like & bookmark toggles, and comment threads.
- **Write Story Studio (`editor.html`):** Create or edit articles with preset cover selection, image file upload, quick Markdown formatting helpers (`H2`, `Quote`, `B`, `I`), live word-count preview, and Save Draft / Publish workflow.
- **Author Desk (`dashboard.html`):** Manage drafts and published articles with read/like stats, publish/unpublish toggling, and delete controls.
- **Saved Reading List (`bookmarks.html`) & Press Profile (`profile.html`):** Manage bookmarked articles, update profile details/badge color, and change password.
- **Django Authentication (`auth.html`):** Sign In, Create Account, Sign Out (server-side token revocation), and Change Password powered by Django's built-in `auth` + DRF `TokenAuthentication`.

## Project Structure

```text
blog/
├── backend/
│   ├── accounts/          # Django Auth, Registration, AuthorProfile, DRF TokenAuth
│   ├── articles/          # Categories, Articles, Draft/Publish, Likes, Bookmarks, Comments
│   ├── cricket_blog/      # Django project settings & URL routing
│   ├── manage.py
│   ├── requirements.txt
│   └── db.sqlite3
└── frontend/
    ├── index.html         # Magazine homepage (hero switcher, category filters, blog grid)
    ├── article.html       # Article reader, likes, bookmarks, comments
    ├── editor.html        # Write Story studio with live preview & cover upload
    ├── dashboard.html     # Author Desk (drafts & published management + stats)
    ├── bookmarks.html     # Saved reading list
    ├── profile.html       # Press profile & Change Password
    ├── auth.html          # Sign In & Create Account
    ├── css/styles.css     # Light/Dark mode & modern Bootstrap 5 styling
    ├── js/app.js          # Single Fetch API & UI script
    └── images/            # Crest logo & cricket cover photography
```

## Running the Application

### 1. Start the Django REST API (`backend/`)
```powershell
cd backend
.\.venv\Scripts\python.exe manage.py migrate
# Run seed_cricket only once on initial setup (skips if articles already exist):
.\.venv\Scripts\python.exe manage.py seed_cricket
.\.venv\Scripts\python.exe manage.py runserver 8000
```
*(Pass `--reset` to `seed_cricket` only if you intentionally want to wipe all blogs and restore the 3 starter posts.)*
API runs at `http://127.0.0.1:8000/api/`.

### 2. Start the Static Frontend (`frontend/`)
In a second terminal:
```powershell
cd frontend
python -m http.server 5500 --bind 127.0.0.1
```
Open **`http://127.0.0.1:5500/index.html`** (or `http://localhost:5500/index.html`) in your browser.

### Pre-seeded Author Account
- **Author:** Yash Joshi
- **Username:** `yash_joshi` *(or `yash.joshi@indiancrease.in`)*
- **Password:** `Cricket2026!`

## Running Backend Tests
```powershell
cd backend
.\.venv\Scripts\python.exe manage.py test -v 2
```

## Key REST Endpoints

- `POST /api/auth/register/` — Register account & receive Django auth token
- `POST /api/auth/login/` — Login by username or email & receive Django auth token
- `POST /api/auth/logout/` — Revoke current Django auth token
- `GET, PATCH /api/auth/me/` — Retrieve or update authenticated profile
- `POST /api/auth/change-password/` — Update password for authenticated user & rotate token
- `GET /api/categories/` — List cricket magazine sections
- `GET, POST /api/articles/` — List published stories / create article
- `GET /api/articles/my/` — Authenticated author's drafts & published stories
- `GET /api/articles/bookmarks/` — Authenticated user's bookmarked articles
- `GET, PATCH, DELETE /api/articles/<slug>/` — Read, edit, or delete article
- `POST /api/articles/<slug>/publish/` & `unpublish/` — Workflow status transitions
- `POST /api/articles/<slug>/like/` & `bookmark/` — Toggle likes and bookmarks
- `GET, POST /api/articles/<slug>/comments/` — Read & post comments
- `DELETE /api/articles/<slug>/comments/<id>/` — Delete comment
