# Parser component

## Research
After inspecting the course data format that we got from the scraping, 
in this module, we parse the data into 3 entities
1. Course
2. Instructor
3. Topic

It also seems that all the courses have the same structure, which eliminated
special cases.

---

## Workflow
The parser component is deployed as a separate container. This container 
listens on the RabbitMQ queue called `courses`, and for each new course, it
creates a callback that stores the new course in the database (if it didn't
already exist).

Courses are de-duplicated on `course_number`. Instructors and topics are
`get_or_create`d, so they are shared across courses via many-to-many tables.

---

## Implementation and limitations
Currently, this is implemented as a single container listening on the RMQ.
However, ideally we need to spawn a different container for each new message.

The queue is declared **durable** to satisfy RabbitMQ 4, which refuses
transient non-exclusive queues. The scraper declares it the same way.

### Known issues
These are real and currently prevent courses from being stored at all. They are
tracked as Phase 0 of the [roadmap](./roadmap.md).

1. **`description` is `String(150)`.** Real OCW descriptions are longer, so the
   insert fails with `StringDataRightTruncation`.
2. **The session is never rolled back.** `handle_message` catches the exception
   but leaves the SQLAlchemy session in a failed transaction, so the first bad
   course poisons every course after it.
3. **`get_db_session()` calls `drop_all()`.** It runs at import time in both the
   parser and the api, so starting or reloading either service wipes the
   database. There are no migrations.
