# Task Reminder Backend

A production-style REST API for a task manager with **automatic email reminders**, built to demonstrate backend engineering with **Django, JWT authentication, Redis, a relational database, Celery, Gunicorn, WhiteNoise and Docker**.

<p align="left">
  <img alt="Python" src="https://img.shields.io/badge/Python-3.14-3776AB?logo=python&logoColor=white">
  <img alt="Django" src="https://img.shields.io/badge/Django-REST_Framework-092E20?logo=django&logoColor=white">
  <img alt="JWT" src="https://img.shields.io/badge/Auth-JWT-000000?logo=jsonwebtokens&logoColor=white">
  <img alt="Redis" src="https://img.shields.io/badge/Redis-Cache_and_Broker-DC382D?logo=redis&logoColor=white">
  <img alt="Celery" src="https://img.shields.io/badge/Celery-Beat_and_Worker-37814A?logo=celery&logoColor=white">
  <img alt="Gunicorn" src="https://img.shields.io/badge/Gunicorn-WSGI_Server-499848?logo=gunicorn&logoColor=white">
  <img alt="WhiteNoise" src="https://img.shields.io/badge/WhiteNoise-Static_Files-4B8BBE">
  <img alt="Docker" src="https://img.shields.io/badge/Docker-Compose-2496ED?logo=docker&logoColor=white">
</p>

## Skills Demonstrated

| Skill | How it is used in this project |
| --- | --- |
| **Django & Django REST Framework** | `ModelViewSet` with a router, serializers, per-user querysets, permissions, CORS and the admin site |
| **JWT authentication** | Login and token refresh with SimpleJWT. Every task endpoint requires a Bearer token, and users can only access their own data |
| **Redis** | Caches each user's task list, with signal-based cache invalidation. Also serves as the Celery message broker |
| **Database** | Django ORM models and migrations, a foreign key to `User` with cascade delete, and queries optimised with `select_related` |
| **Celery & Celery Beat** | A scheduled job runs every minute and emails users when a task reminder is due |
| **Gunicorn** | Production WSGI server configured in `gunicorn.conf.py` (4 workers, bound to `0.0.0.0:8000`, access logs to stdout). Used as the container entrypoint instead of `runserver` |
| **WhiteNoise** | Serves static files directly from the Django app with no separate web server. Uses `CompressedManifestStaticFilesStorage` for gzip/brotli compression and cache-busting hashed filenames |
| **Docker** | A Dockerfile plus a Compose stack of 4 services: Redis, web, Celery worker and Celery Beat |

## Architecture

```
 Client (React/Vite)
        │  JWT
        ▼
 ┌──────────────────────────────┐
 │ Gunicorn (4 workers)         │
 │  └─ Django + DRF             │──────► Database (Django ORM)
 │      └─ WhiteNoise (static)  │──────► Redis DB 1 (task list cache)
 └──────────────────────────────┘

 ┌──────────────┐  every minute   ┌────────────────┐   SMTP
 │ Celery Beat  │ ──────────────► │ Celery Worker  │ ───────► User's inbox
 └──────────────┘  Redis DB 2     └────────────────┘
                   (broker)
```

## Features

- Register-free token login: `POST /api/token/` returns an access and refresh token
- Full CRUD for tasks, scoped to the authenticated user
- Optional **reminder time** on every task
- **Automatic email reminders** for tasks that are due, not completed and not yet reminded
- **Redis caching** of the task list (5-minute TTL), invalidated whenever a task is created, updated or deleted
- Served by **Gunicorn** (4 workers) with static files handled by **WhiteNoise**, so the container is self-contained
- CORS configured for a local frontend at `http://localhost:5173`

## Tech Stack

Python · Django · Django REST Framework · SimpleJWT · django-filter · django-cors-headers · Redis (`django-redis`) · Celery · Gunicorn · WhiteNoise · Docker · Docker Compose

## Project Structure

```
TaskReminderBackend/
├── TaskProject/            # Project config
│   ├── settings.py         # DRF, JWT, CORS, Redis cache, Celery, email
│   ├── celery.py           # Celery app + task autodiscovery
│   └── urls.py
├── TaskApp/                # Main app
│   ├── models.py           # TaskTable model
│   ├── serilizeres.py      # DRF serializer
│   ├── views.py            # TaskTableViewSet (CRUD + cached list)
│   ├── urls.py             # Router + JWT endpoints
│   ├── tasks.py            # Celery task: send_due_task_reminders
│   ├── signalis.py         # post_save / post_delete cache invalidation
│   └── CacheKey.py         # Cache key helper
├── Dockerfile
├── docker-compose.yml
├── gunicorn.conf.py        # Gunicorn: workers, bind, access log
└── requirements.txt
```

## Data Model

**`TaskTable`**: `title`, `description` (optional), `user` (FK to `User`), `completed`, `reminder_time` (optional), `reminder_sent`

## API Endpoints

Task endpoints need the header `Authorization: Bearer <access_token>`.

| Method | Endpoint | Description |
| --- | --- | --- |
| POST | `/api/token/` | Get access and refresh tokens |
| POST | `/api/token/refresh/` | Refresh the access token |
| GET | `/api/tasks/` | List my tasks (served from Redis cache when available) |
| POST | `/api/tasks/` | Create a task |
| GET | `/api/tasks/{id}/` | Retrieve a task |
| PUT / PATCH | `/api/tasks/{id}/` | Update a task |
| DELETE | `/api/tasks/{id}/` | Delete a task |

**Example**

```bash
# Login
curl -X POST http://localhost:8000/api/token/ \
  -H "Content-Type: application/json" \
  -d '{"username": "alice", "password": "secret"}'

# Create a task with a reminder
curl -X POST http://localhost:8000/api/tasks/ \
  -H "Authorization: Bearer <access_token>" \
  -H "Content-Type: application/json" \
  -d '{"title": "Submit report", "description": "Send Q4 report", "reminder_time": "2026-12-05T09:30:00Z"}'
```

## How It Works

### Redis caching
`GET /api/tasks/` checks Redis for the key `task_<user_id>`. On a **hit** it returns the cached response. On a **miss** it queries the database and caches the result for 300 seconds. Django signals (`post_save` and `post_delete` on `TaskTable`) delete the user's key on any change, so users never see stale data.

### Celery reminders
Celery Beat schedules `send_due_task_reminders` every minute. The worker picks up tasks where `reminder_time <= now`, `completed = False` and `reminder_sent = False`, emails the owner, then sets `reminder_sent = True` so each reminder goes out only once.

### Gunicorn and WhiteNoise
- **Gunicorn** runs `TaskProject.wsgi:application` using the settings in `gunicorn.conf.py`: 4 worker processes, port 8000, and request logging to stdout so `docker logs` shows every request.
- **WhiteNoise** sits in the middleware stack right after `SecurityMiddleware`. On startup, `collectstatic` gathers assets into `staticfiles/`, and WhiteNoise serves them compressed with hashed filenames for long-term browser caching (for example, the Django admin's CSS and JS).
- In Docker Compose, the `web` service runs `collectstatic`, then `migrate`, then starts Gunicorn, so a single command brings up a working API.

## Getting Started

### Run with Docker (recommended)

1. Create a `.env` file in the project root:

   ```env
   REDIS_URL=redis://redis:6379/1
   EMAIL_HOST_USER=your-email@gmail.com
   EMAIL_HOST_PASSWORD=your-app-password
   DEFAULT_FROM_EMAIL=your-email@gmail.com
   ```

2. Build and start everything:

   ```bash
   docker compose up --build
   ```

3. Create a user (give it an email address so it can receive reminders):

   ```bash
   docker compose exec web python manage.py createsuperuser
   ```

The API is now live at `http://localhost:8000/api/`.

| Service | Role |
| --- | --- |
| `redis` | Cache (DB 1) and Celery broker (DB 2) |
| `web` | Runs `collectstatic`, `migrate`, then Gunicorn (with WhiteNoise for static files) on port 8000 |
| `celery` | Background worker |
| `celery-beat` | Scheduler for the reminder job |

### Run locally

```bash
python -m venv venv && source venv/bin/activate
pip install -r requirements.txt
python manage.py migrate
python manage.py createsuperuser
python manage.py runserver

# in separate terminals (requires a local Redis)
celery -A TaskProject worker -l info
celery -A TaskProject beat -l info
```

> Locally, point the Redis URLs in `settings.py` to `localhost` instead of the Docker hostname `redis`.

## Author

**Mahanthi Leela Krishna Prasad**
GitHub: [@mahanthileelakrishnaprasad-alt](https://github.com/mahanthileelakrishnaprasad-alt)
