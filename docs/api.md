# API component

## Implementation
Using FastAPI, Strawberry GraphQL, and PostgreSQL makes this 
component an attempt at utilising some new technologies,
and python libraries.

The schema is defined in `services/api/app.py`. It exposes a single `courses`
query, filterable by `level` and `topicName`; `instructors` and `topics` are
resolved per course. Uvicorn runs with `--reload` against the bind-mounted
source, so edits to `services/` restart the api.

## Example usage
The api is not published to the host by default -- the local stack only exposes
the UI on port 6001. Start the stack with `just debug` to reach the playground:

http://localhost:3031/graph
```graphql
{
  courses(level: "Graduate", topicName: "Engineering") {
    title,
    instructors {
    	title,
      firstName,
      lastName
    },
    topics {
      name
    }
  }
}
```

## Known issues
`services/api/app.py` calls `get_db_session()` at import time, which calls
`drop_all()` — so every api start or `--reload` restart wipes the database. See
[parser.md](./parser.md#known-issues).

## Improvements
Filters on every field, faceted search, and LLM-powered natural-language search
are planned — see the [roadmap](./roadmap.md).
