# Architecture

```mermaid
flowchart LR
    OCW[MIT Open Learning API]
    BROWSER[Browser]

    subgraph stack [compose stack]
        SCH[scheduler]
        SCR[scraper]
        MQ[(RabbitMQ)]
        PAR[parser]
        DB[(Postgres)]
        API[api]
        UI[ui]
    end

    SCH -->|cron| SCR
    OCW --> SCR
    SCR -->|publish| MQ
    MQ -->|consume| PAR
    PAR --> DB
    DB --> API
    UI --> BROWSER
```

Seven compose services in `compose.yml`: four of our own (scraper, parser, api, ui), a
message bus, a database and a scheduler. The three Python services share one image
(`Dockerfile`, uv, Python 3.13) and bind-mount `services/`, so code edits reach them
without a rebuild. Only the UI publishes a host port, 6001; `compose.debug.yml` adds the
api on 127.0.0.1:3031 and Postgres on 127.0.0.1:3032. The UI does not query the api yet,
which is why the diagram has no edge between them.

## Scraper — `services/scraper/`

A one-shot job: `python -m services.scraper` POSTs the query in `course_query.json` to
`open.mit.edu/api/v0/search/` and publishes one message per course on the `courses`
queue, then exits. That endpoint is a legacy Elasticsearch passthrough capped at 10,000
hits, which is why the query asks for exactly 10,000 and why every run republishes the
whole catalogue; the parser skips what it already has.

**Scheduling** is infrastructure, not code. `ghcr.io/reddec/compose-scheduler` reads the
label `net.reddec.scheduler.cron=*/10 * * * *` on the scraper service and starts that
container on the cron schedule (standard five fields: `0 0 * * *` would be daily at
midnight). Keeping the schedule in compose rather than in something like celery beat
means a cloud deployment changes configuration, not code. The scheduler enumerates
containers once, at its own start, and remembers the scraper by container ID: a
recreated scraper is a container it never runs again, which is why `just up-detached`
force-recreates the scheduler after every `up`. The scraper also runs once whenever the
stack starts.

**Sources.** `services/scraper/sources/openedx.py` is a generic Open edX adapter, run by
hand with `just fetch <site>`. Every Open edX install exposes
`/api/courses/v1/courses/` with the same envelope and field names (verified identical on
`courses.edx.org` and `openlearninglibrary.mit.edu`), so it is one adapter with a `SITES`
table: adding a platform is adding a row. What to know about that API:

- Public and unauthenticated. `page_size` caps at 100, and pages take 15–35 s
  server-side, so pages are fetched four at a time; a full edx.org sweep is about half
  an hour. Nightly-job material, never a request path.
- A course is archived once its `end` has passed; `end: null` means self-paced and is
  kept, and an unparseable date is kept rather than dropped. `--include-archived` keeps
  everything.
- It has no subject, level, language, price or instructors: those are in edX's
  partner-gated Discovery service.
- Output is NDJSON in `data/` (gitignored), one upstream record per line plus `source`
  and `fetched_at`. It does not reach Postgres yet.

## Message bus — RabbitMQ 4

One queue, `courses`, declared **durable** by both the scraper
(`services/scraper/messaging.py`) and the parser (`services/parser/listener.py`).
RabbitMQ 4 refuses transient non-exclusive queues, and a queue must be declared the same
way by every client, so change both or neither. The image is pinned to a major for that
reason, and its healthcheck uses `check_port_connectivity` rather than `ping`, which
passes before the AMQP listener accepts connections.

## Parser — `services/parser/`

A long-running consumer (`python -m services.parser`). For each message it builds a
Course, its Instructors and its Topics (`course_parser.py`) and stores them through the
SQLAlchemy models in `models.py`. Courses are de-duplicated on `course_number`;
instructors and topics are `get_or_create`d and shared across courses through two
many-to-many tables. A failed insert rolls the session back, so one bad course cannot
poison the ones after it. `description` is `Text`: OCW descriptions run to thousands of
characters.

There are no migrations. `get_db_session()` in `database.py` runs `drop_all()` and
`create_all()`, and both the parser and the api call it at import, so starting either
container empties every table; the next scrape refills them. That is a bug, tracked in
the issues.

## API — `services/api/app.py`

FastAPI with Strawberry GraphQL, mounted at `/graph` on port 8000 inside the network.
One query, `courses`, filterable by `level` and `topicName`; `instructors` and `topics`
are resolved per course, and `imageUrl` prefixes the OCW host to the stored path.
Uvicorn runs with `--reload` against the bind-mounted source, so any edit under
`services/` restarts it.

## Postgres — `postgres:18`

Pinned to a major because 18 keeps its data in a version-specific subdirectory: the
volume is mounted at `/var/lib/postgresql`, not `.../data`. The healthcheck probes
`127.0.0.1` over TCP, because during first-boot `initdb` the temporary server answers on
the unix socket before the real one exists.

## UI — `services/ui/`

Qwik City on Vite, styled with Tailwind CSS v4 and daisyUI. Dependencies are managed by
bun (`bun.lock`), but Vite runs on node (the image is `node:24-slim` with the bun binary
copied in), because some dependencies want a Node-API runtime.

| Path | What it is |
|---|---|
| `src/routes/index.tsx` | The landing page: a static mock-up, a search box and placeholder cards |
| `src/root.tsx` | Document shell |
| `src/entry.ssr.tsx` | SSR entry, used by dev, preview and build |
| `src/components/router-head/` | `<head>` contents |

In the stack the container runs `bun run dev` (Vite in SSR mode) with `services/ui`
bind-mounted, so host edits hot-reload. `just ui-dev` runs the same server on the host
instead. Both bind 6001 with `strictPort`, so the second one fails loudly rather than
drifting to another port.

The container installs dependencies into the image and mounts an anonymous volume over
`/app/node_modules`, so the bind mount does not hide them. Two consequences: the
justfile creates `services/ui/node_modules` before `up`, or Docker would create it on
the host as root; and the volume survives a plain `up`, so after changing `package.json`
or `bun.lock` run `just rebuild ui`, or the container keeps the old dependency tree with
no error.

When the UI starts calling the api, it must do so server-side at
`http://api:8000/graph`: only 6001 is published, so a browser-side call cannot reach it.
