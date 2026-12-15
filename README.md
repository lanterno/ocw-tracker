# Classophile

Classophile tracks free and open online courses and makes them searchable. Today it
pulls the MIT OpenCourseWare catalogue from the MIT Open Learning search API every ten
minutes, parses each course into a structured record in Postgres, and serves it over a
GraphQL API. A web UI exists but is still a static mock-up that does not query the API.

How the pieces fit is in [docs/ARCHITECTURE.md](./docs/ARCHITECTURE.md). Open work
(more providers, search, the real dashboard) is in the GitHub issues.

## Requirements

- Docker with Compose v2
- [just](https://github.com/casey/just) 1.40 or later

The containers carry their own toolchains. [bun](https://bun.sh) and
[uv](https://docs.astral.sh/uv/) are only needed for the host-side recipes: the
`ui-*` group (`just ui-dev`, `just ui-check`, ...), `just sync`, `just repl` and
`just fetch`.

## Running it

```commandline
$ just up            # build what is stale, run the stack in the foreground
$ just up-detached   # the same, in the background
$ just down          # stop and remove the containers, keeping the database
```

The stack publishes exactly one port: the UI on `http://localhost:6001`. Everything
else stays on the compose network, so it runs beside other local stacks without
fighting over ports. `just` on its own lists every recipe.

The scraper runs once when the stack starts and then every ten minutes, so courses
reach the database within a minute or so of `just up`. `just scrape` runs it once on
demand. `just health` exits 0 only if every core container is running, the scraper
finished in the last half hour, and at least one course is stored.

## Querying the API

The API is not published by default. Start the stack with the debug overlay instead:

```commandline
$ just debug   # the same stack, plus the api on :3031 and postgres on :3032
```

Both are bound to 127.0.0.1. The GraphQL playground is then at
`http://localhost:3031/graph`:

```graphql
{
  courses(level: "Graduate", topicName: "Engineering") {
    title
    instructors { title firstName lastName }
    topics { name }
  }
}
```

`just psql` opens a shell on the database without the overlay.

## Fetching other catalogues

`just fetch edx` (or `just fetch mit-oll`) downloads a whole Open edX catalogue to
`data/<site>-courses.ndjson`, archived courses excluded. edx.org takes about half an
hour. These files do not reach the database yet.

## Data

The scraped catalogue lives in the `postgres_data` volume. `just backup [dir]` writes a
`pg_dump -Fc` snapshot (default `backups/`). To restore one: `pg_restore -U postgres
-d classophile --clean --if-exists --single-transaction --exit-on-error`, fed through
`docker compose exec -T postgres`. Without `--clean`, the tables the app made at its
first start keep the link tables empty, and the page still looks healthy. `just nuke` deletes the volume and every
stored course, and asks first.
