# Background Jobs API with FastAPI and Inngest

## How to run it
1. **Start the API:** `uvicorn main:app --port 8000`
2. **Start the Dev Server:** `npx inngest-cli@latest dev -u http://localhost:8000/api/inngest`

## Endpoints & Functions
| Route / Function | Type | Description |
|------------------|------|-------------|
| `GET /health` | Request | Returns `{"status": "ok"}` |
| `POST /reports` | Request | Accepts fast, returns 202, queues job |
| `GET /reports/:id`| Request | Status endpoint (pending -> done) |
| `say-hello` | Job | Sleep 5s test |
| `make-report` | Job | 8s sleep, 2 retries on failure |
| `heartbeat` | Cron | Runs every minute `* * * * *` |

## Proof of 202 & Polling
`POST /reports` with `{"topic": "cats"}` returns `{"id": "abc", "status": "pending"}` in ~5ms.
`GET /reports/abc` returns `{"id": "abc", "topic": "cats", "status": "pending"}` immediately.
After 10 seconds, `GET /reports/abc` returns `{"id": "abc", "topic": "cats", "status": "done"}`.

## Questions
* **Missing Topic Difference:** A missing topic returns a 400 Bad Request instantly at the API door because a wrong input must be rejected immediately. A "fail" topic triggers retries in the background job because bad timing or temporary service issues deserve a retry.
* **Cron Expressions:** `0 8 * * *` runs every day at 08:00. `0 22 * * 0` runs every Sunday at 22:00.
