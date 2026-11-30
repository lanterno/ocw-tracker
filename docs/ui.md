# UI component

The web front end, and the only part of the stack published to your machine —
`http://localhost:6001`.

## Implementation
[Qwik City](https://qwik.dev/) on Vite 5, styled with Tailwind CSS v4 and
daisyUI. Dependencies are managed with **bun** (`bun.lock`); there is no
`package-lock.json`.

Source lives in `services/ui`:

| Path | What it is |
|---|---|
| `src/routes/` | Directory-based routing; `index.tsx` is the landing page |
| `src/components/` | Shared components |
| `src/root.tsx` | Document shell — `<head>`, `<body>`, router outlet |
| `src/entry.ssr.tsx` | SSR entry point used by dev, preview, and build |
| `public/` | Static assets served as-is |

## Running it
Inside the docker stack (the default — `just up`) the service runs
`bun run dev`, which starts Vite in SSR mode. `services/ui` is bind-mounted, so
edits on the host hot-reload in the container.

To run it on the host instead, outside docker:

```commandline
$ just ui-dev
```

Both bind port **6001**, so only one can run at a time — `vite.config.ts` sets
`strictPort`, meaning the second one fails loudly instead of silently picking
another port.

Other shortcuts: `just ui-lint`, `just ui-fmt`, `just ui-types`, and
`just ui-check` to run all three.

### The node_modules mount
The container installs dependencies into the image, then mounts an anonymous
volume over `/app/node_modules` so the bind-mounted host directory doesn't hide
them. Two consequences:

- The justfile pre-creates `services/ui/node_modules` before `up`, because
  otherwise Docker creates that mount point on the host as `root`.
- The volume survives a plain `just up`. After changing `package.json` or
  `bun.lock`, run `just rebuild ui` — otherwise the container keeps serving the
  old dependency tree with no error.

## Status
The landing page is currently a static mock-up: a search box and three
placeholder cards. It does not call the GraphQL API yet.

Wiring it to the api and turning it into a faceted dashboard is Phase 3 of the
[roadmap](./roadmap.md). Note that only port 6001 is published, so browser-side
calls to `localhost:8000` will not work — the UI should query the api
server-side at `http://api:8000/graph`, over the compose network.
