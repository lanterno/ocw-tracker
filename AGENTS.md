# AGENTS.md

**What it is for:** one catalogue of the free and open courses scattered over many sites, so
that a person can find the one to take. **Where it is heading:** more than one source under
one data model, then search and filters, then a page that shows real courses. Today it has
one source and the page is a mock-up. The order is in the GitHub issues.

Rules, traps and a code map for whoever edits Classophile next. `README.md` says how to
run it; `docs/ARCHITECTURE.md` says how the pieces fit.

## Rules

- **Never run `just nuke` to tidy up.** It deletes the Postgres volume and every stored
  course. `just down` keeps the data.
- **Only the UI publishes a host port, and only on loopback (`127.0.0.1:6001`).**
  Docker's published ports bypass a host firewall. Anything else that needs reaching
  from the host goes in `compose.debug.yml`, bound to `127.0.0.1` too: the short
  `3031:8000` form listens on every interface and would put an unauthenticated
  playground and a superuser Postgres on the network.
- **Scheduling stays in compose labels**, not in code: the scraper is a one-shot the
  scheduler starts, never a loop.
- **Declare the `courses` queue identically everywhere** (durable, in
  `services/scraper/messaging.py` and `services/parser/listener.py`): RabbitMQ 4
  refuses transient non-exclusive queues and rejects a redeclaration that differs.
- **Coursera descriptions are never stored or shown** once that source exists: its
  terms grant no licence to republish them. Link out instead.

## Traps

- **A model change does not reach the database by itself.** `create_tables()` only
  creates missing tables. Changing a column on an existing model needs a migration;
  there is no migration tool yet, so add one with the first such change. Never make
  `create_tables()` drop tables: it runs on every parser start, and that once emptied
  the catalogue until the next scrape.
- **The scheduler remembers the scraper by container ID**, read once at its own start.
  Recreate the scraper (a rebuild does) and the scheduler never runs it again, silently.
  `just up-detached` force-recreates the scheduler for that reason; after a hand-run
  `docker compose up`, do the same.
- **The UI's `node_modules` is an anonymous volume** that outlives a plain `up`. After a
  change to `services/ui/package.json` or `bun.lock`, `just rebuild ui`, or the old
  dependency tree keeps serving with no error.
- **`just health` is the only honest signal.** A compose stack started with `up -d`
  looks "up" whatever its containers do; `just health` checks the six long-running
  containers, the scraper's last finish and the course count. The scraper is never
  "running" by design, so do not add it to the running list.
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
