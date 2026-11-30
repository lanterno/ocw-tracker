# Roadmap

Where Classophile is going: **many course providers, a dashboard with real
filters, and natural-language search**.

The phases are ordered so each one ships something usable on its own. Phase 0 is
a blocker — nothing else matters while the database stays empty.

> **On edX: there are two different APIs, and only one of them is gated.**
> The **Discovery** service (`discovery.edx.org`, `api.edx.org/catalog/v1`) —
> which holds subjects, level, language, price, and partner data — is
> partner-gated and returns 401. But the **LMS Course API** on
> `courses.edx.org/api/courses/v1/` is public, unauthenticated, documented at
> [`courses.edx.org/api-docs/`](https://courses.edx.org/api-docs/), and lists
> **37,571 courses**. It gives thinner metadata than Discovery, but it is real
> catalogue access. Details in [Phase 2](#edx-via-the-lms-course-api).

---

## Phase 0 — Make the pipeline store data

Right now the scraper publishes ~350 courses per run, the parser consumes every
one of them, and **zero reach the database**. Three bugs, all in the data layer:

| # | Bug | Where |
|---|---|---|
| 1 | `description` is `String(150)`; real descriptions are longer → `StringDataRightTruncation` | `services/parser/models.py` |
| 2 | The failed session is never rolled back, so the first bad course poisons every later one | `services/parser/listener.py` |
| 3 | `get_db_session()` calls `drop_all()` at import — starting or reloading the api wipes the DB | `services/parser/database.py` |

Fixes: widen the text columns (`Text`, not a bounded `String`), add
`session.rollback()` to the exception path, and remove `drop_all()`/`create_all()`
in favour of **Alembic** migrations. Migrations are a prerequisite for every
schema change below, so this is where they land.

---

## Phase 1 — A multi-source data model

The current schema assumes one provider and de-duplicates on `course_number`.
Neither holds once a second source exists.

- Add `source` and `source_id`, with a unique constraint on the pair. That
  becomes the identity key instead of `course_number`.
- Split the fields where providers genuinely disagree, rather than forcing one
  vocabulary:
  - **`academic_level`** (`undergraduate`, `graduate`, `high_school`,
    `noncredit`) and **`difficulty`** (`introductory`, `intermediate`,
    `advanced`) are *different axes* — a graduate course can be introductory.
    MIT mixes both into one enum; Coursera only has difficulty.
  - **`enrollment_free`** and **`certificate_free`** separately, plus a derived
    `access_model` (`open_materials` | `free_audit` | `free_with_paid_cert` |
    `paid`). "Free" means three different things across OCW, Coursera, and
    FUN MOOC.
  - **`pace`** / **`format`** / **`availability`** as three orthogonal fields —
    self-paced-vs-cohort doesn't collapse cleanly into one.
- Add a `CourseRun` table. MIT Learn, Open edX, and Richie all model runs;
  Coursera doesn't. Keep a denormalised `best_run_id`.
- Keep the untransformed payload in a `raw` JSONB column. It costs little and
  makes re-parsing possible without re-fetching.
- Add **`metadata_redistributable`** (bool). This gates whether a description
  renders publicly — see the licensing notes in Phase 2. It is a data-model
  concern, not a UI one.
- Don't add a `rating` column. **No source in this set exposes ratings via
  API.** Class Central has them and is both unscrapeable and a competitor.

---

## Phase 2 — Multi-source ingestion

Restructure `services/scraper` into one module per source behind a common
interface, each emitting the normalised record from Phase 1:

```
services/scraper/
  sources/
    __init__.py      # registry
    base.py          # Source protocol: iter_courses() -> Iterator[CourseRecord]
    mit_learn.py
    ocw.py
    openedx.py       # generic — edx.org, MIT OLL, and any other Open edX install
    richie.py        # generic — FUN MOOC and any other Richie install
    coursera.py
```

Configure `openedx.py` with a list of `(name, base_url)` pairs rather than
subclassing per site — edx.org and MIT Open Learning Library return the same
envelope and the same field names, so they are one adapter with two entries.

Give each source its own cron label in `compose.yml` rather than one scraper
that does everything. The edX sweep is slow enough (see below) that it wants a
nightly schedule of its own, not the ten-minute cadence the MIT scraper uses.

### Source viability

| Source | Access | Auth | Size | Verdict |
|---|---|---|---|---|
| **MIT Learn** | `api.learn.mit.edu/api/v1/courses/` — documented OpenAPI | none | 3,010 courses / 12,468 resources | **Primary. Build on this.** |
| **MIT OCW direct** | `ocw.mit.edu/courses/<slug>/data.json` + `sitemap.xml` | none | ~2,585 | Enrichment; best licence story |
| **Coursera** | `api.coursera.org/api/courses.v1` | none | 23,318 courses | Works, but **link out, don't mirror** |
| **Open edX (generic)** | `<host>/api/courses/v1/courses/` | none | per-install | **High leverage** — one adapter, many sites |
| **Richie (generic)** | e.g. `fun-mooc.fr/api/v1.0/courses/` | none | 513 at FUN MOOC | Easy win |
| **edX — LMS Course API** | `courses.edx.org/api/courses/v1/courses/` | **none** | **37,571 courses** | **Viable.** Thin metadata, slow listing |
| **edX — Discovery API** | `discovery.edx.org/api/v1/`, `api.edx.org/catalog/v1/` | OAuth2, manual approval | — | 401. This is where the rich facets live |
| Khan Academy | API returns HTTP 410 — removed | — | — | Not viable |
| Stanford Online, OpenLearn, Udacity, Class Central | bot-protected or no API | — | — | Not viable |

**The highest-leverage decision here is the two generic adapters.** Open edX
ships its course API enabled by default, and Richie likewise — so one adapter
each unlocks dozens of institutional MOOC platforms instead of one site per
scraper. That is what "and similar sites" should mean in practice.

### edX via the LMS Course API

> **Built.** `services/scraper/sources/openedx.py` implements this; run it with
> `just fetch edx`. It writes NDJSON to `data/` — landing the records in
> Postgres still needs Phase 0 and Phase 1.

**edx.org is, for this endpoint, just another Open edX install** — the response
envelope and field names are identical to MIT Open Learning Library's. The
generic `openedx` adapter covers it with a different base URL; no bespoke edX
scraper is needed.

Verified live against `courses.edx.org/api/courses/v1/courses/`, no auth:

| | |
|---|---|
| Catalogue size | **37,571** courses (`pagination.count`) |
| Auth | none — anonymous works |
| Pagination | `page` + `page_size`; deep pages reachable |
| Filters that work anonymously | `org=`, `search_term=` |
| Documented at | `courses.edx.org/api-docs/` (spec: `/swagger.json`, needs `Accept: application/json`) |

**Fields in the list response** (19): `id`, `course_id`, `name`, `number`,
`org`, `short_description`, `start`, `end`, `enrollment_start`,
`enrollment_end`, `start_display`, `start_type`, `pacing`, `effort`, `media`
(course + banner image), `mobile_available`, `hidden`, `invitation_only`,
`blocks_url`. The **detail** endpoint
(`/api/courses/v1/courses/{course_id}`) adds `overview` — the full HTML course
description — and `certificate_available_date`.

**Fields it does not have**, all of which live in the gated Discovery service:
subject/topic taxonomy, level, language, price and enrollment modes,
instructors, partner display name (you only get an org code like `MITx`), and
the marketing URL. `/api/course_modes/v1/` and `/api/commerce/v1/` both return
401, so price is not reachable this way.

**Consequence for the dashboard:** edX rows will have sparser facets than MIT
Learn rows. Phase 3 filters must treat missing values as "unknown" and show
them in facet counts rather than silently dropping those courses.

**Performance is the real constraint, not access.** Measured:

| Request | Time |
|---|---|
| Course detail | ~0.4 s |
| List, `org`-filtered | 1–19 s |
| List, `search_term`-filtered | ~14 s |
| List, unfiltered | **~37 s per page** |

So: run it as a slow nightly backfill, never on the request path. Paginate with
a large `page_size`, prefer `org=`-scoped sweeps over unfiltered ones, and pull
`overview` per course only for courses you actually surface — 37k detail calls
at 1/sec is about ten hours. This slowness is also why an earlier pass concluded
the endpoint was dead: a 25-second client timeout makes it look like a hang.

**Terms of service:** edX's ToS §11.6 prohibits "spiders, robots, crawlers, and
data mining tools", and `robots.txt` sets `Crawl-delay: 10`. Calling a
documented, public, unauthenticated API is a different posture from crawling the
site, but the clause is broad enough to cover it on a literal reading. Your
call — if you want it airtight, edX has an affiliate programme and a partner
route to Discovery. Either way, honour the crawl delay and identify yourself
with a real `User-Agent`.

### Migrate the MIT scraper first

The current endpoint, `open.mit.edu/api/v0/search/`, still responds but is a
legacy deployment: an **undocumented raw-Elasticsearch passthrough** that
appears in no published OpenAPI schema and is hard-capped at 10,000 hits — which
is almost certainly why `course_query.json` asks for exactly `"size": 10000`.

Move to `api.learn.mit.edu/api/v1/courses/?platform=ocw&limit=100&offset=N`:
unauthenticated, documented (`/api/v1/schema/`), typed fields, real filters, no
10k ceiling. Lowest risk and highest value of anything in this phase. MIT
publishes [`mitodl/ocw_oer_export`](https://github.com/mitodl/ocw_oer_export) as
a worked example of bulk metadata extraction through this same API.

### Licensing — read before shipping descriptions

This is the part that is easy to get wrong and awkward to undo.

- **MIT OCW content is CC BY-NC-SA 4.0.** Metadata can be redistributed with
  attribution, non-commercially. The **NC** clause constrains monetisation later.
- **Coursera does not license republication.** Their own docs say the catalog
  copyright belongs to university partners and the API "does not grant you a
  license to republish this material". Store `title`, `url`, `slug`, `partner`,
  `language`, `workload` and **link out**; don't mirror descriptions. This is
  what `metadata_redistributable` is for.
- **MIT Learn's terms** contain a broad anti-bulk-download clause and a clause
  against use for "developing, training, or improving artificial intelligence
  systems or large language models" — which sits in tension with the API
  self-describing as a public API, being unauthenticated and CORS-open, and MIT
  publishing a bulk-export demo against it. Worth one email to MIT Open Learning
  for written confirmation; it removes the only real legal ambiguity in the
  plan. Note the Phase 4 design does **retrieval over metadata**, not training,
  which stays clear of the AI clause either way.
- Be a good citizen regardless: ~1 req/sec, a real `User-Agent` with a contact
  URL, and honour any `Retry-After`.

---

## Phase 3 — Search and the filtered dashboard

**Build full-text search before any LLM work.** It is the fallback that every
later stage degrades to, so it has to exist regardless — and for a large share
of course queries, FTS plus real filter dropdowns is genuinely enough.

### Search
Postgres `tsvector` + GIN index, weighted title > topics/instructors >
description. Topics are many-to-many, so the parser should denormalise them into
a `search_blob` column at write time — a generated column can only read its own
row.

`postgres:18` already ships `pg_trgm` and `unaccent`, which cover fuzzy matching
and accent-insensitive search. No image change needed.

### API
Extend the GraphQL schema with a single filter input object covering provider,
topic, academic level, difficulty, language, access model, certificate, pace,
duration, and year — plus pagination, sorting, and **facet counts** so the UI can
show result counts per filter value.

### UI
Replace the placeholder cards in `services/ui/src/routes/index.tsx` with a real
results grid and a faceted filter sidebar. Remember that only port 6001 is
published, so the UI must query the api **server-side** at
`http://api:8000/graph` over the compose network — a browser-side call to
`localhost:8000` will not work.

---

## Phase 4 — LLM search via OpenRouter

**The design idea that keeps this small: the LLM's job is to fill in the
dashboard's filter form, not to retrieve anything.** Retrieval stays plain SQL +
the Phase 3 full-text search.

That one decision collapses most of the complexity:

- The filter dashboard and LLM search become **the same code path**. The LLM
  writes into the same filter object the dropdowns write into.
- Hallucination becomes visible and user-correctable — return the parsed filter,
  render it as editable chips. A wrong guess is a chip the user deletes, not a
  mystery.
- **The LLM never emits SQL**, which removes the entire
  prompt-injection-to-database risk class.
- Degradation is trivial: no filter object → raw query into FTS. The search box
  cannot break.

### Where it lives
A module inside the existing api service — not a new service. It is one
outbound HTTP call that needs the same DB session.

```
services/api/search/
  vocabulary.py   # topics/levels/platforms, SELECT DISTINCT from the DB, cached
  filters.py      # CourseFilter + apply_filter(query, f)
  fts.py          # Phase 3 full-text search — the fallback, no LLM
  llm.py          # OpenRouter: parse_query(text, vocab) -> CourseFilter | None
  cache.py        # Postgres-backed parse cache + daily budget counter
```

### OpenRouter, and only OpenRouter

No provider abstraction layer, no LangChain. One endpoint, one JSON body, a
plain `httpx` POST — `requests` is already a dependency.

```
POST https://openrouter.ai/api/v1/chat/completions
Authorization: Bearer $OPENROUTER_API_KEY
Content-Type: application/json
```

`HTTP-Referer` and `X-OpenRouter-Title` are optional attribution headers;
nothing breaks without them.

Constrain the output with a JSON schema so the decoder structurally cannot
invent a level or a provider:

```jsonc
{
  "model": "<from $OPENROUTER_MODEL>",
  "max_tokens": 200,
  "messages": [
    {"role": "system", "content": "Convert the user's query into course search filters."},
    {"role": "user", "content": "<query, truncated to ~200 chars, in delimiters>"}
  ],
  "response_format": {
    "type": "json_schema",
    "json_schema": {
      "name": "course_filter",
      "strict": true,
      "schema": {
        "type": "object",
        "properties": {
          "topics":   {"type": "array", "items": {"type": "string"}},
          "level":    {"type": ["string", "null"], "enum": ["undergraduate", "graduate", null]},
          "provider": {"type": ["string", "null"], "enum": ["mit_ocw", "coursera", null]},
          "text":     {"type": "string"}
        },
        "required": ["topics", "level", "provider", "text"],
        "additionalProperties": false
      }
    }
  },
  "provider": {
    "require_parameters": true,
    "max_price": {"prompt": "0.5", "completion": "2"}
  }
}
```

`require_parameters` restricts routing to providers that actually honour the
schema; `max_price` hard-caps spend per request. The JSON arrives as a *string*
in `choices[0].message.content` — parse it, then validate with Pydantic.

**Put the model slug in config, never in source.** OpenRouter's catalogue churns
constantly (336 chat models live, with several generations of the same family
coexisting). Two env vars is the whole configuration surface:

| Variable | Purpose |
|---|---|
| `OPENROUTER_API_KEY` | Unset ⇒ the LLM path is disabled at import and the app boots fine |
| `OPENROUTER_MODEL` | A cheap structured-output-capable slug |

Find current candidates with
`GET /api/v1/models?supported_parameters=structured_outputs&sort=pricing-low-to-high`.
Filter parsing is a small, easy task — a cheap fast model is the right default,
not a frontier one.

### Anti-hallucination
1. Enums in the JSON schema for small vocabularies — invention becomes
   structurally impossible.
2. Post-validate everything anyway. Any value not in the DB vocabulary is
   **dropped, not rejected**, and its text is appended to `filter.text` so FTS
   still gets a shot. A hallucinated topic degrades to a keyword, never to an
   error or an empty result.
3. Generate the vocabulary from the database and include a `vocab_version` hash
   in the cache key.

### Cost, caching, and degradation
Cache the **parsed filter, not the results** — results change as the scraper
runs, filters don't. A Postgres table keyed on
`sha256(normalised_query | vocab_version | model | prompt_version)` is the right
size of solution; adding Redis for a hobby query cache is exactly the
over-engineering to avoid.

At a cheap model this runs roughly **$0.00015/query**, so a $5/month cap is tens
of thousands of parses — and far more user searches once the cache is warm. Set
a hard credit limit on the OpenRouter key itself as the real backstop, so a bug
cannot exceed a number you chose.

One rule for failures: **every failure path returns FTS results with
`degraded: true`.** Search never errors, never spins, never returns empty
because of the LLM.

| Trigger | Behaviour |
|---|---|
| Timeout (hard cap ~1.5s) | FTS on the raw query |
| 429 / 5xx | FTS, no retry on the user path |
| Invalid JSON | at most one repair retry, else FTS |
| Unknown vocabulary values | drop, fold into `filter.text`, continue |
| Daily budget exceeded | skip the LLM entirely, no API call |
| `OPENROUTER_API_KEY` unset | LLM path disabled, app boots normally |

A ~15-line circuit breaker (skip the LLM for 60s after N consecutive failures)
stops a dead OpenRouter from adding 1.5s to every request.

### Prove it beats plain search
Before keeping any of this, measure it against Phase 3 with a golden set of
realistic queries. **If text-to-filter doesn't beat full-text search, delete
it.** That check is the point of building FTS first.

### If — and only if — that succeeds
OpenRouter also exposes `/api/v1/rerank`. Reranking the top ~50 FTS hits is a
genuinely small add: one HTTP call, no schema change, no backfill, and it
degrades to the ordering you already had. Free rerank models exist.

**Skip pgvector.** It is available (`pgvector/pgvector:pg18` is a drop-in — same
`PGDATA` layout, so the existing volume mount works unchanged), but course
queries are overwhelmingly filter-shaped: "free graduate ML courses from MIT
with video". Embeddings blur hard constraints like `level` and `provider` into
vibes, so you end up re-adding SQL filters on top — at which point you have the
Phase 4 design plus a backfill pipeline and a re-embed hook on every parser
write. Revisit only if the golden set shows a specific paraphrase-recall failure
that filters demonstrably cannot fix.

---

## Phase 5 — Operational hardening

Carried forward from the original roadmap, plus what the current code makes
obvious:

- **There are no tests.** Add them, and CI.
- **Configuration is hardcoded.** The Postgres DSN in `database.py` and the
  RabbitMQ host in `messaging.py` are literals, which is why the services can't
  run outside docker. Move to env vars. (This closes the two stale `ToDo`
  comments in the source — note the one in `messaging.py` is already wrong: it
  says "replace localhost" but the code already uses `rabbitmq`.)
- **No reconnect logic.** `listener.py` sleeps 10 seconds and hopes. The
  compose healthcheck now covers startup, but a mid-run broker restart still
  kills the parser.
- **The scraper runs at `just up`** as well as on its cron schedule. It should
  only run on schedule.
- **The parser is a single container.** One container per message was the
  original ambition; a consumer pool is the more realistic version.
- **Improve the database layer abstraction** — the original roadmap item. The
  concrete form is: Alembic migrations, a repository layer that isn't
  constructed per-call, and connection handling that doesn't drop tables.

---

## Deliberately not doing

- A multi-provider LLM abstraction. OpenRouter is already a router across
  hundreds of models; wrapping a router in another router buys nothing.
- LangChain or a similar framework. This is one HTTP call.
- A vector database, or pgvector, until measurement justifies it.
- Crawling HTML off sites that block it — Class Central, Stanford Online,
  OpenLearn. Documented public APIs are a separate question, decided per source.
- Mirroring Coursera descriptions.
- Ratings — no source in this set provides them.

---

## Open questions

1. **Commercial intent?** OCW's CC BY-NC-SA licence permits non-commercial reuse
   only. If this might ever be monetised, that constrains what can be stored and
   shown, and the answer changes Phase 2.
2. **Ask MIT for written blessing** on bulk metadata use via the MIT Learn API.
   One email; removes the plan's only real legal ambiguity.
3. **Do you want edX's rich facets, or is thin enough?** The public LMS API gets
   37,571 courses but no level, language, subject, or price. If the dashboard
   needs those for edX rows, the only routes are edX's affiliate programme or a
   Discovery partner agreement — both slow, neither guaranteed. If thin rows
   with "unknown" facets are acceptable, no gate to pass.
4. **Are you comfortable with edX's ToS §11.6** covering a documented public
   API? See the note in Phase 2 — it's a judgement call, not a technical one.
