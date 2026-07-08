# API overview

The application exposes the REST surface from the PRD and adds authentication and
human-review endpoints.

## Auth

- `POST /auth/register`
- `POST /auth/login`
- `GET /auth/me`
- `POST /auth/logout`

## Mail

- `GET /emails`
- `POST /emails`
- `GET /emails/{id}`
- `GET /emails/search?q=invoice`
- `POST /emails/reprocess`
- `POST /watch/start`
- `POST /watch/stop`
- `POST /labels/apply`

## Business objects

- `GET /tasks`
- `GET /invoices`
- `GET /meetings`
- `GET /reports/daily`
- `GET /reports/weekly`
- `GET /reports/monthly`
- `POST /calendar/sync`

## Human in the loop

- `GET /actions`
- `POST /actions/{action_id}/approve`
- `POST /actions/{action_id}/reject`
