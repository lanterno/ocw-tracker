# AGENTS.md

Rules, traps and a code map for whoever edits Classophile next. `README.md` says how to
run it; `docs/ARCHITECTURE.md` says how the pieces fit. Open work is in the GitHub
issues.

## Rules

- **Never run `just nuke` to tidy up.** It deletes the Postgres volume and every stored
  course. `just down` keeps the data.
- **Only the UI publishes a host port (6001).** Anything else that needs reaching from
  the host goes in `compose.debug.yml`, bound to `127.0.0.1`: the short `3031:8000`
  form listens on every interface and would put an unauthenticated playground and a
  superuser Postgres on the network.
- **Scheduling stays in compose labels**, not in code: the scraper is a one-shot the
  scheduler starts, never a loop.
- **Declare the `courses` queue identically everywhere** (durable, in
  `services/scraper/messaging.py` and `services/parser/listener.py`): RabbitMQ 4
  refuses transient non-exclusive queues and rejects a redeclaration that differs.
- **Coursera descriptions are never stored or shown** once that source exists: its
  terms grant no licence to republish them. Link out instead.

## Traps

- **Starting the api or the parser empties the database.** `get_db_session()` in
  `services/parser/database.py` calls `drop_all()` before `create_all()`, and both
  services call it at import. Uvicorn's `--reload` watches the bind-mounted
  `services/`, so editing any Python file wipes every table until the next scrape (at
  most ten minutes) refills them. Do not take a backup or judge the parser by the
  course count straight after a restart. Tracked as an issue.
- **The scheduler remembers the scraper by container ID**, read once at its own start.
  Recreate the scraper (a rebuild does) and the scheduler never runs it again, silently.
  `just up-detached` force-recreates the scheduler for that reason; after a hand-run
  `docker compose up`, do the same.
- **The UI's `node_modules` is an anonymous volume** that outlives a plain `up`. After a
  change to `services/ui/package.json` or `bun.lock`, `just rebuild ui`, or the old
  dependency tree keeps serving with no error.
- **`just health` is the only honest signal.** A compose stack started with `up -d`
  looks "up" whatever its containers do. The recipe checks the six long-running
  containers, that the scraper finished within half an hour, and that at least one
  course is stored. The scraper is never "running" by design.
- **Images are pinned to a major on purpose**: `rabbitmq:4` (queue durability, above)
  and `postgres:18` (its data lives in a versioned subdirectory, so the volume mounts at
  `/var/lib/postgresql`). Moving either is a migration, not a bump.
- **Connection details are literals**: the DSN in `services/parser/database.py` and the
  host `rabbitmq` in the scraper and parser. The Python services run only on the compose
  network.

## Code map

```
compose.yml            the stack; compose.debug.yml publishes api :3031, postgres :3032
Dockerfile             the one image for scraper, parser and api (uv, Python 3.13)
justfile               every verb; `just` lists them
pyproject.toml         Python deps, locked in uv.lock
services/
  scraper/             one-shot: scraper.py (MIT query -> queue), messaging.py (RabbitMQ),
                       course_query.json, sources/openedx.py (Open edX -> NDJSON, `just fetch`)
  parser/              consumer: listener.py (queue), course_parser.py (record -> models),
                       models.py (SQLAlchemy tables, Repository), database.py (engine, session)
  api/app.py           FastAPI + Strawberry GraphQL at /graph
  ui/                  Qwik City app; src/routes/index.tsx is the landing page
data/                  NDJSON written by `just fetch` (gitignored)
```

There are no tests yet.
