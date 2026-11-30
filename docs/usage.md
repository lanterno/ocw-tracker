
## Requirements
To run this project, you need 
1. Docker
2. Docker Compose
3. [just](https://github.com/casey/just) as the command runner

The containers carry their own toolchains. [bun](https://bun.sh) and
[uv](https://docs.astral.sh/uv/) are only needed for the host-side recipes
(`just ui-*`, `just sync`).

## Setup
to start the project, use the following command
```commandline
$ just up  # builds the images and runs the containers
```
`just` on its own lists every available shortcut.

## Usage
The stack publishes exactly one port to your machine: the UI on
`http://localhost:6001`. Everything else stays on the compose network, so the
project can run alongside other local stacks without fighting over ports.

To reach the internals, start the stack with the debug overlay instead:
```commandline
$ just debug  # same stack, plus api on :3031 and postgres on :3032
```
That makes the GraphQL UI available at `http://localhost:3031/graph`, where you
can test the API.

A good test example:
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
The scraper runs once at startup and then every ten minutes, so courses arrive
on the queue within a minute or so of `just up`.

**Known issue:** none of them currently reach the database. `CourseModel.description`
is a `String(150)` and real OCW descriptions are longer, so the insert raises
`StringDataRightTruncation`; because `handle_message` never rolls the session
back, the first failure poisons it and every later course fails too. Separately,
`get_db_session()` calls `drop_all()` on import, so an `api` reload wipes the
tables. Until those are fixed, expect `courses` to stay empty. Fixing them is
Phase 0 of the [roadmap](./roadmap.md).
