# Crawler Admin System

FastAPI backend skeleton for a system that combines:

- website information crawling task management
- structured content storage
- analysis and reporting
- admin user and permission management

## Quick Start

1. Install dependencies.
2. Configure `DATABASE_URL` if needed.
3. Start:

```bash
uvicorn app.main:app --reload
```

Start a Celery worker in another terminal:

```bash
celery -A app.worker.celery_app.celery_app worker --loglevel=info
```

For local debugging without Redis/Celery, set:

```env
CRAWL_RUN_MODE=sync
```

For object storage:

- default mode is local file storage under `OBJECT_STORAGE_LOCAL_DIR`
- to enable MinIO, set `OBJECT_STORAGE_ENABLED=true` and `OBJECT_STORAGE_MODE=minio`
- then point `OBJECT_STORAGE_ENDPOINT`, `OBJECT_STORAGE_ACCESS_KEY`, `OBJECT_STORAGE_SECRET_KEY`, and `OBJECT_STORAGE_BUCKET`

## Database Setup

Initialize PostgreSQL with:

```sql
\i sql/init_postgres.sql
```

Or create tables from SQLAlchemy:

```python
from app.db.init_db import init_db
init_db()
```

Seed a default admin user:

```python
from app.db.seed import seed_initial_data
seed_initial_data()
```

Default admin credentials:

- username: `admin`
- password: `admin123`

## Current Status

- JWT login is wired in
- core admin, site, crawl, and content APIs use SQLAlchemy sessions
- analysis and system modules are DB-backed
- crawl job execution can run through Celery + Redis or a local sync fallback
- list tasks can discover detail links from `site_rules.list_selector` and enqueue detail tasks automatically
- list tasks can also follow `next_page_selector` when `is_pagination=true`, up to `max_depth`
- rule test API can fetch a sample URL or use raw HTML to preview extracted links and detail fields
- `increment` jobs skip URLs that already exist in `parsed_contents`, and detail tasks mark duplicates via `dedup_status`
- raw HTML can be persisted to local storage or MinIO-compatible object storage
- raw HTML can be previewed back through content and task raw endpoints
- you should replace the default secret key in production
- you should change the default admin password immediately in non-local environments
