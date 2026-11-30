# Classophile

Classophile tracks free and open online courses and makes them searchable.
Today it pulls the MIT OpenCourseWare catalogue from the MIT Open Learning
search API, parses each course into a structured record, and exposes the result
over a GraphQL API and a web UI.

Where it is going — many more course providers, a filterable dashboard, and
natural-language search — is in the [roadmap](./docs/roadmap.md).

## Usage
`just up` starts the whole local stack and serves the UI on
`http://localhost:6001` — the only port published to your machine.
Run `just` on its own to list every shortcut.

For anything more, please refer to this [document](./docs/usage.md).


## Architecture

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
    API --> UI
    UI --> BROWSER
```

Four application components (scraper, parser, api, ui), one message bus, one
database, and a scheduler. Only the UI publishes a host port — 6001.

### Scraper
On a cron schedule a job runs to query the MIT Open Learning catalogue for
courses. Each course found is published as a message on the message bus.
more details [document](./docs/scraper.md)

### Parser
A worker that listens on the message bus. For each message it parses the
content into Course, Instructor, and Topic records and stores them in Postgres.
more details [document](./docs/parser.md)

### Course API
A GraphQL API over the stored courses, served at `/graph`. This component is
mainly a search engine on the database.
more details [document](./docs/api.md)

### UI
The web front end — a Qwik City app, and the only part of the stack published
to your machine.
more details [document](./docs/ui.md)

## Roadmap
See [docs/roadmap.md](./docs/roadmap.md) for where this is headed: multi-source
ingestion, a faceted dashboard, and LLM-powered search.
