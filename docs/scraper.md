# Scraper component

## Research
When writing a scraper, the most important point is to do research on the 
target website before any implementation.  
As I started my research, I looked into the structure of the OCW website, 
and how it constructs data into UI.  
It was soon obvious that we can easily query the API rather than digging into
the HTML that loads the page.

---

## Workflow
The scraper component is a script that is run periodically. It POSTs the query
in `services/scraper/course_query.json` to the MIT Open Learning search API and
publishes one message per course onto the `courses` queue, which notifies the
other components.

The query asks for up to 10,000 courses, so a run publishes the whole catalogue
rather than only the newest few — the parser is responsible for skipping
courses it has already stored.

The scraper also runs once when the stack starts, in addition to its schedule.

---

## Implementation
The code for the scraper is stored in the `services/scraper` directory.  
We use `docker compose` and `compose-scheduler` to run the scraper
periodically. You can see that in the `compose.yml` file.

The line `"net.reddec.scheduler.cron=*/10 * * * *"` is responsible for setting
the periodicity of the scraper — currently every ten minutes. The five fields
are the standard cron `minute hour day-of-month month day-of-week`, so to run
once a day at midnight the line would look like this:

`"net.reddec.scheduler.cron=0 0 * * *"`

To scrape once on demand without waiting for the schedule, run `just scrape`.

---

## Sources

Provider-specific code lives in `services/scraper/sources/`. Each module knows
how to talk to one kind of upstream catalogue and yields plain dicts; adding a
provider should never mean touching the parser.

### `openedx.py` — the generic Open edX adapter

edx.org is not special. Every Open edX install exposes
`/api/courses/v1/courses/` with the same envelope and the same 19 field names —
verified identical between `courses.edx.org` and `openlearninglibrary.mit.edu`.
So this is one adapter with a `SITES` table, not one module per platform. Adding
a platform is adding a row.

```commandline
$ just fetch edx        # -> data/edx-courses.ndjson
$ just fetch mit-oll
```

The endpoint is public and needs no credentials. Notes that matter:

- **Archived courses are excluded by default.** A course counts as archived once
  its `end` date has passed; `end: null` means self-paced, which is *not*
  archived. An unparseable date is kept rather than dropped. Pass
  `--include-archived` to keep everything.
- **`page_size` caps at 100** regardless of what you ask for — 376 pages for
  edx.org.
- **It is slow**: 15–35s per page server-side. Pages are fetched in a small
  thread pool (4 workers), which gets the full edx.org catalogue down to roughly
  25 minutes. This belongs in a nightly job, never on a request path.
- Output is NDJSON — one course per line, the upstream record plus `source` and
  `fetched_at`. Written to `data/`, which is gitignored.

The rich catalogue fields (subject, level, language, price, instructors) are
*not* in this API — they live in edX's Discovery service, which is
partner-gated. See the [roadmap](./roadmap.md#edx-via-the-lms-course-api).

### Queue durability
The `courses` queue is declared **durable**. RabbitMQ 4 refuses transient
non-exclusive queues, so both the scraper and the parser must declare it the
same way — if you change one, change the other.

### Architectural Decisions:
It's more popular to use tools like `celery beat`, however; given the
migration to the cloud these days, I opted to leave the scheduler on the 
infrastructure layer managed by a special container.

This allows give us flexibility when deploying to the cloud as we only need 
to change compose configuration, and use different cloud services without 
changing the code.
