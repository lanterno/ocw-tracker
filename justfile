# Classophile -- local development shortcuts.
#
# The stack publishes exactly one host port: the UI on 6001. Everything else
# stays on the compose network so this project does not collide with other
# local stacks. Run `just` with no arguments to list every recipe.
#
# Requires: just >= 1.40, docker compose v2, and (for the host-side recipes)
# bun and uv.

set shell := ["bash", "-euo", "pipefail", "-c"]
set positional-arguments := true

compose := "docker compose"
debug_compose := "docker compose -f compose.yml -f compose.debug.yml"
ui_url := "http://localhost:6001"

# Show all available recipes
default:
    @just --list

# The ui service mounts an anonymous volume at /app/node_modules, inside the
# bind-mounted source tree. On a fresh clone that path does not exist yet, so
# dockerd creates it on the host as root -- which then locks the host user out
# of `bun install` and every editor tool. Creating it first keeps it ours.
[private]
_ui-node-modules:
    @mkdir -p {{justfile_directory()}}/services/ui/node_modules

# ---------------------------------------------------------------- stack ---

# Build what is stale and run the whole stack in the foreground
[group('stack')]
up: _ui-node-modules
    @echo "UI -> {{ui_url}}"
    {{compose}} up --build --remove-orphans

# Same as `up`, but leave it running in the background
[group('stack')]
up-detached: _ui-node-modules
    {{compose}} up --build --detach --remove-orphans
    # The scheduler finds the scraper by container ID once, at its own start;
    # a rebuilt scraper is a new container it would never run again.
    {{compose}} up --detach --force-recreate --no-deps scheduler
    @echo "UI -> {{ui_url}}"

# Stop and remove the containers, keeping the database volume. ui and rabbitmq
# go first with -v: each has an anonymous volume (ui's /app/node_modules,
# rabbitmq's /var/lib/rabbitmq) that a plain `down` leaves behind, and the next
# `up` makes a fresh one, so every down/up orphaned ~233 MB. postgres_data is
# named and untouched.
[group('stack')]
down:
    {{compose}} rm --stop --force -v ui rabbitmq
    {{compose}} down --remove-orphans

# Stop the containers without removing them
[group('stack')]
stop:
    {{compose}} stop

# Restart the named services, or all of them
[group('stack')]
restart *services:
    {{compose}} restart "$@"

# Show the status of every service
[group('stack')]
ps:
    {{compose}} ps

# Follow logs for the named services, or all of them
[group('stack')]
logs *services:
    {{compose}} logs --follow --tail 100 "$@"

# For something that dispatches this and expects it to finish (the root's
# `just logs classophile`; `logs` above never would, since it follows forever).
#
# Last 100 lines, no follow
[group('stack')]
tail *services:
    {{compose}} logs --tail 100 "$@"

# The stack's own unit is a oneshot: once `docker compose up -d` returns,
# systemd considers it permanently "active" regardless of what happens to the
# containers afterward, so postgres or rabbitmq dying overnight would
# otherwise go unnoticed. scraper is deliberately excluded -- scheduler runs
# it as a one-shot cron job that is SUPPOSED to start and exit every 10 minutes.
#
# Exit 0 only if every core container is actually running
[group('stack')]
health:
    #!/usr/bin/env bash
    set -euo pipefail
    want="rabbitmq postgres scheduler api parser ui"
    up="$({{compose}} ps --services --filter status=running)"
    missing=""
    for s in $want; do
        grep -qx "$s" <<< "$up" || missing="$missing $s"
    done
    if [ -n "$missing" ]; then
        echo "not running:$missing" >&2
        exit 1
    fi
    # The scraper is a one-shot the scheduler starts every 10 minutes, so it is
    # never "running" -- but it must have finished recently. Without this the
    # scheduler lost the scraper (it remembers a container ID from startup and
    # the scraper had been recreated) and nothing was scraped for days with
    # this check green.
    scraper="$({{compose}} ps -aq scraper)"
    finished="$(docker inspect -f '{{{{.State.FinishedAt}}' "$scraper" 2>/dev/null || true)"
    if [ -z "$finished" ]; then
        echo "scraper container missing" >&2
        exit 1
    fi
    age=$(( $(date +%s) - $(date -d "$finished" +%s) ))
    if [ "$age" -gt 1800 ]; then
        echo "scraper last finished $(( age / 60 )) minutes ago" >&2
        exit 1
    fi
    # A scrape that finishes but stores nothing is not healthy either: the
    # parser refused every course for months (description was VARCHAR(150)).
    courses="$({{compose}} exec -T postgres psql -U postgres -d classophile -tAc 'SELECT count(*) FROM courses' 2>/dev/null || echo 0)"
    if [ "${courses:-0}" -eq 0 ]; then
        echo "no courses stored" >&2
        exit 1
    fi

# Print the fully resolved compose configuration
[group('stack')]
config:
    {{compose}} config

# ---------------------------------------------------------------- build ---

# Build images for the named services, or all of them
[group('build')]
build *services:
    {{compose}} build "$@"

# Use this after changing services/ui/package.json or bun.lock. The anonymous
# volume holding the ui's node_modules survives a plain `up`, so a rebuilt
# image would otherwise keep serving the old dependency tree, silently.
[group('build')]
[doc('Rebuild from scratch and recreate, discarding the ui node_modules volume')]
rebuild *services: _ui-node-modules
    {{compose}} build --no-cache --pull "$@"
    {{compose}} up --detach --force-recreate --renew-anon-volumes "$@"

# Pull newer versions of the third-party images
[group('build')]
pull:
    {{compose}} pull --ignore-buildable

# ---------------------------------------------------------------- debug ---

# Run the stack with the internals published too: api on :3031, postgres on :3032
[group('debug')]
debug: _ui-node-modules
    @echo "UI -> {{ui_url}} | GraphQL -> http://localhost:3031/graph"
    {{debug_compose}} up --build --remove-orphans

# Open a shell inside a running service
[group('debug')]
shell service="api":
    {{compose}} exec {{service}} bash

# Open psql against the stack's database
[group('debug')]
psql *args:
    {{compose}} exec postgres psql --username postgres --dbname classophile "$@"

# Open an IPython REPL with the project dependencies importable
[group('debug')]
repl:
    uv run ipython

# ------------------------------------------------------------------- data ---

# Scrape OCW once right now, instead of waiting for the cron schedule
[group('data')]
scrape:
    {{compose}} run --rm scraper

# Fetch a full Open edX catalogue to data/<site>-courses.ndjson, archived excluded.
# Sites are listed in services/scraper/sources/openedx.py; edx.org takes ~1 hour.
[group('data')]
[doc('Fetch a full Open edX catalogue to NDJSON (archived excluded)')]
fetch site="edx":
    uv run python -m services.scraper.sources.openedx --site {{site}} --out data/{{site}}-courses.ndjson

# A pg_dump snapshot -- the scraped catalogue is re-crawlable, but this is the
# postgres volume, and losing it means every course record starts from zero.
[group('data')]
backup dir="backups":
    #!/usr/bin/env bash
    set -euo pipefail
    mkdir -p {{dir}}
    # -Fc: pg_dump's own compressed/custom format, restorable with pg_restore
    # regardless of what postgres version reads it back later.
    {{compose}} exec -T postgres pg_dump --username postgres --dbname classophile -Fc \
        > "{{dir}}/classophile-$(date -u +%Y%m%dT%H%M%SZ).dump"

# A dump on stdin. It goes into a new database, which then takes the old one's name:
# loaded over tables that exist, the link tables stay empty with no page showing it,
# and this way the old one may be damaged. It is kept under another name; the swap
# is refused while something is connected to it.
[group('data')]
[doc('Replace the catalogue with a dump: just restore < <file>.dump')]
restore:
    #!/usr/bin/env bash
    set -euo pipefail
    {{compose}} up --detach --wait postgres </dev/null
    psql() { {{compose}} exec -T --env PGOPTIONS="--client-min-messages=warning" postgres psql --username postgres --dbname postgres -qX --set ON_ERROR_STOP=1 "$@" </dev/null; }
    before="classophile_before_$(date -u +%Y%m%dt%H%M%Sz)"
    trap 'psql -c "DROP DATABASE IF EXISTS classophile_restore" || true' EXIT
    psql -c "DROP DATABASE IF EXISTS classophile_restore" -c "CREATE DATABASE classophile_restore"
    {{compose}} exec -T postgres pg_restore --username postgres --dbname classophile_restore \
        --single-transaction --exit-on-error
    psql --single-transaction -c "ALTER DATABASE classophile RENAME TO $before" \
        -c "ALTER DATABASE classophile_restore RENAME TO classophile"
    echo "what was there before is the database $before in the same postgres; when you no longer want it:"
    echo "  docker compose exec postgres dropdb --username postgres $before"

# ------------------------------------------------------------------- ui ---

# Install the UI dependencies on the host (for editor tooling and `just ui-dev`)
[group('ui')]
[working-directory('services/ui')]
ui-install:
    bun install --frozen-lockfile

# Run the UI dev server directly on the host, outside docker (also on :6001)
[group('ui')]
[working-directory('services/ui')]
ui-dev: ui-install
    bun run dev

# Build the UI for production
[group('ui')]
[working-directory('services/ui')]
ui-build:
    bun run build

# Lint the UI sources
[group('ui')]
[working-directory('services/ui')]
ui-lint:
    bun run lint

# Format the UI sources with prettier
[group('ui')]
[working-directory('services/ui')]
ui-fmt:
    bun run fmt

# Type-check the UI sources
[group('ui')]
[working-directory('services/ui')]
ui-types:
    bun run build.types

# Run every UI check: lint, types, and formatting
[group('ui')]
[working-directory('services/ui')]
ui-check: ui-lint ui-types
    bun run fmt.check

# --------------------------------------------------------------- python ---

# Sync the local python virtualenv to uv.lock exactly
[group('python')]
sync:
    uv sync --locked

# Re-resolve python dependencies and update uv.lock
[group('python')]
lock:
    uv lock

# ---------------------------------------------------------------- clean ---

# Delete python bytecode caches and UI build output
[group('clean')]
clean:
    find {{justfile_directory()}} -name '__pycache__' -type d -prune -exec rm -rf -- {} +
    rm -rf {{justfile_directory()}}/services/ui/dist {{justfile_directory()}}/services/ui/server {{justfile_directory()}}/services/ui/tmp

# Tear the stack down and delete its volumes -- drops the scraped database
[group('clean')]
[confirm('This deletes the postgres volume and all scraped courses. Continue?')]
nuke:
    {{compose}} down --volumes --remove-orphans
