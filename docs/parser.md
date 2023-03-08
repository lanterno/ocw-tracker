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

---

## Implementation and limitations
Currently, this is implemented as a single container listening on the RMQ.
However, ideally we need to spawn a different container for each new message.
