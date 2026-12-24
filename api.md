# API

Use `Authorization: Bearer <JWT>` after login.

- POST `/api/auth/login`
- GET `/api/auth/me`
- GET `/api/junctions`
- GET `/api/traffic/live`
- GET `/api/health/{junction_id}`
- GET `/api/predictions?junction_id=1`
- GET `/api/signals/{junction_id}`
- POST `/api/signal/recommend`
- POST `/api/signal/approve`
- POST `/api/signal/reject`
- POST `/api/signal/rollback?junction_id=1`
- GET `/api/incidents`
- PATCH `/api/incidents/{incident_id}`
- GET `/api/analytics`
- GET `/api/audit-logs`
- GET `/api/admin/users`
- GET `/api/admin/junctions`
- WebSocket `ws://localhost:8000/ws/traffic`

Swagger: http://localhost:8000/docs
