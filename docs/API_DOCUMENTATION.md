# ClassPulse REST API Documentation

- `GET /health` — Service health check.
- `POST /api/auth/login` — Authenticate with `{ "email": "...", "password": "..." }` and receive JWT bearer token.
- `GET /api/dashboard/overview` — Live KPIs and active classroom session statuses.
- `GET /api/cameras` | `POST /api/cameras` | `POST /api/cameras/{id}/test` — Manage CCTV cameras (passwords are masked).
- `GET /api/classrooms` | `POST /api/classrooms` — Manage classrooms.
- `GET /api/teachers` | `POST /api/teachers` — Manage teachers.
- `GET /api/timetable` | `POST /api/timetable` | `POST /api/timetable/import-csv` — Manage schedules with overlap prevention.
- `POST /api/attendance/observe` — Internal AI endpoint to submit teacher presence & confidence observations.
- `GET /api/reports/class-start` — Report 1 (Late start & Not attended classes).
- `GET /api/reports/early-end` — Report 2 (Early end classes with return times).
- `GET /api/reports/summary` — Full class summaries with 75% presence criterion check.
- `GET /api/reports/export/csv` & `GET /api/reports/export/pdf` — Downloadable reports.
