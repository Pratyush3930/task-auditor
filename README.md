# Real-Time Task Auditor

Containerized FastAPI service with MongoDB persistence and WebSocket broadcasting for task changes.

## Features

- `POST /tasks` creates tasks.
- `GET /tasks` lists tasks from MongoDB.
- `PATCH /tasks/{id}` updates task details or status.
- `GET /health` health check endpoint.
- `WS /ws/notifications` broadcasts task create/update events to all connected clients.

## Configuration

Create a local environment file from the template:

```bash
cp .env.example .env
```

Available variables:

- `MONGODB_URI` (default template: `mongodb://db:27017`)
- `MONGODB_DB` (default template: `tasks_db`)

Configuration precedence at runtime:

1. Exported shell environment variables
2. Values in `.env`
3. Defaults in `app/main.py`

## Run with Docker Compose

```bash
docker compose up --build
```

Application will be available at `http://localhost:8000`.

Stop the stack:

```bash
docker compose down
```

## API Examples

Create task:

```bash
curl -X POST http://localhost:8000/tasks \
  -H "Content-Type: application/json" \
  -d '{"title":"Write docs","description":"README","status":"todo"}'
```

List tasks:

```bash
curl http://localhost:8000/tasks
```

Update task:

```bash
curl -X PATCH http://localhost:8000/tasks/<task_id> \
  -H "Content-Type: application/json" \
  -d '{"status":"done"}'
```

## WebSocket Broadcasting

Connect clients to `ws://localhost:8000/ws/notifications`.

Quick connection options:

- `wscat`:

```bash
npx wscat -c ws://localhost:8000/ws/notifications
```

- Browser console:

```js
const ws = new WebSocket("ws://localhost:8000/ws/notifications");
ws.onopen = () => ws.send("ready");
ws.onmessage = (event) => console.log("notification:", event.data);
```

- Postman:
  - Create a new WebSocket request.
  - Use `ws://localhost:8000/ws/notifications`.
  - Click **Connect**.

Note: this endpoint is notification-only. Messages you send (for example `ping`) are consumed by the server but are not echoed back.

How it works (implementation overview):

- A single in-memory `ConnectionManager` is created at app startup and stored on `app.state.ws_manager`.
- `WS /ws/notifications` accepts clients and registers/unregisters them with the manager.
- `POST /tasks` and `PATCH /tasks/{id}` broadcast `task.created` / `task.updated` events after the database operation completes.
- Broadcast is best-effort: if sending to a client fails, that connection is dropped from the manager.

Whenever a task is created or updated, each connected client receives JSON:

```json
{
  "event": "task.created",
  "task": {
    "id": "...",
    "title": "...",
    "description": "...",
    "status": "todo",
    "created_at": "...",
    "updated_at": "..."
  }
}
```

For updates, `event` is `task.updated`.

## Manual Verification

Run these checks after the stack is up:

```bash
curl http://localhost:8000/health
```

```bash
curl -X POST http://localhost:8000/tasks \
  -H "Content-Type: application/json" \
  -d '{"title":"Smoke Test","description":"created manually","status":"todo"}'
```

```bash
curl http://localhost:8000/tasks
```

WebSocket + API end-to-end check:

1. Connect a WebSocket client to `ws://localhost:8000/ws/notifications`.
2. Create or update a task using Postman or `curl`.
3. Confirm the WebSocket client receives:
   - `event: "task.created"` for `POST /tasks`
   - `event: "task.updated"` for `PATCH /tasks/{id}`

## Local Test Run

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python -m pytest -q
```

## Trade-offs and Assumptions

- WebSocket delivery is best-effort and non-durable (no replay queue for disconnected clients).
- In-memory connection manager is suitable for single-process runtime (multiple workers/instances will not share connections).
- Authentication and authorization are out of scope.
