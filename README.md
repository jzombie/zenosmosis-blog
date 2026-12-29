# zenOSmosis blog

This repository contains a minimal Hugo blog and a Dockerfile that builds the site with Hugo and serves the generated static files with nginx.

## Features at a glance

- **Blog layout:** Hero header with CTA, recent posts grid, cards with tags, and a helpful sidebar so the homepage feels like a real publication.
- **Search overlay:** Click the search icon or press `/` to open it, then type text to filter against the Hugo-generated JSON index.
- **Per-post table of contents:** Every article automatically renders a TOC (built via Hugo’s `TableOfContents`) to jump between sections quickly.
- **Live-reload dev environment:** A Compose-powered `hugo server` watches the repo and refreshes the browser the moment content, layouts, or static assets change.
- **Activity feeds:** Hugo now emits RSS, Atom, and JSON Feed streams rooted at `/activity.*` so any reader can subscribe.

## Quick start (build + run)

```bash
# build the image
docker build -t zenosmosis-blog .

# run the container and map port 1313 locally to container port 80
docker run --rm -p 1313:80 zenosmosis-blog
```

Then open http://localhost:1313 in your browser.

## Generate static files only

When you just need fresh artifacts for GitHub Pages (without rebuilding the nginx image), run the official Hugo builder image against this repo:

```bash
docker run --rm -v "$PWD":/src klakegg/hugo:ext-alpine
```

That command mounts the repository at `/src` inside the container and executes `hugo`, which populates the `public/` directory with the full static site. Commit or deploy the contents of `public/` directly to your Pages branch.

## Activity feeds

Every build emits three matching streams of the latest posts (up to 20 entries) that you can wire into any RSS/Atom/JSON-feed reader:

- RSS 2.0 → `https://blog.zenosmosis.com/activity.xml`
- Atom 1.0 → `https://blog.zenosmosis.com/activity.atom`
- JSON Feed 1.1 → `https://blog.zenosmosis.com/activity.json`

When running locally, swap the origin for `http://localhost:1313`. Each file is generated during `hugo` builds, so deploying the `public/` directory automatically publishes the updated feeds.

## Using docker compose

```bash
# build the image and bake the latest Hugo content
docker compose build

# run nginx serving the generated site on http://localhost:1313
docker compose up
```

This flow mirrors production: the Dockerfile runs `hugo --minify` in a builder stage, copies the generated `public/` directory into an nginx image, and serves it on port 80 (mapped to 1313 locally).

## Live-reload development (hot reloading)

For faster iteration use the included `docker-compose.dev.yml`, which mounts the repo into a Hugo server container:

```bash
docker compose -f docker-compose.dev.yml up --remove-orphans
```
- `--remove-orphans` cleans up the production-style `web` service if you previously ran `docker compose up` so the two stacks don’t conflict on port 1313.

The dev service runs `hugo server -D --bind 0.0.0.0 --port 1313 --baseURL http://localhost:1313` inside the `klakegg/hugo:ext-alpine` image while mounting the current folder at `/src`. Any edits to content, layouts, or static assets trigger Hugo’s live-reload pipeline automatically; your browser refreshes as soon as files change.

Check logs at any time with:

```bash
docker compose -f docker-compose.dev.yml logs --tail=50 -f
```

Stop the dev container with `docker compose -f docker-compose.dev.yml down` when you’re done.

If you want a different theme or added content, edit the files in the repository and re-build the image with `docker build`.

## dev.to syndication

Hugo posts in `content/posts/` sync to dev.to via the Forem Articles API (`scripts/devto_sync.py`, workflow `.github/workflows/devto.yml`).

Behavior:

- Draft-first: creates use `published:false`. Publish manually on dev.to.
- Local drafts sync as dev.to drafts: a `draft:true` post is created/updated with `published:false` and its title prefixed `[do-not-publish] `, so it can be previewed on dev.to before going live (flipping a published article to `draft:true` likewise unpublishes it remotely). Flipping back to `draft:false` strips the prefix on the next sync (the sent title and the draft flag are both hashed, so the flip always triggers an update — the first sync after the draft flag joins the hash re-PUTs every synced article once); actually publishing on dev.to remains manual. Caveat: Hugo's production build excludes drafts, so a draft's canonical URL and bundle images are not live until it is published locally and deployed — the dev.to draft preview works for text/code, with images resolving only after that flip.
- Updates use `PUT /api/articles/{id}` with no `published` field (non-draft locals), so manual publish state is preserved.
- Local delete moves the remote back to draft (`published:false`). No hard delete exists in the user API.
- Rename-safe: stale path keys are forgotten without touching an ID still active elsewhere.
- Tracking: `.devto.json` (committed) + `devto_id` frontmatter. After the first real run they map all posts, drafts included.
- Local is source of truth: a later local edit overwrites remote-only edits. Remote delete is not auto-detected; remove its `devto_id` + state entry to re-create (otherwise the next edit 404s).
- Tags: Forem alphanumeric only, max 4, 30 chars each (`systems-design` becomes `systemsdesign`).
- Images: relative targets resolved with `urljoin` against the post canonical, so `url:` overrides work. Bodies are parsed with `marko` (CommonMark + GFM), so fenced code blocks and inline code spans are never rewritten. `[label][ref]` reference links round-trip as references (`doc.link_ref_defs` is updated in lockstep). Remote SVGs are stripped by dev.to, so a relative `.svg` referenced by an image falls back to a committed `.png` sibling when one exists (blog keeps the SVG); hyperlink references keep `.svg`. PNGs are rendered automatically, see below.
- Cover image: `cover_image:` frontmatter (bundle-relative filename in a leaf bundle, optional `cover_image_alt:`) is sent as the Forem `main_image`, rendered as the Hugo post hero and `og:image`, and emitted per item in the RSS (`media:content`/enclosure), Atom (enclosure link), and JSON Feed (`image`) outputs. Use a 1200x630 JPG/PNG; for SVG art point it at the generated `.png` sibling. Do not also embed the same image as the first body image, or it appears twice on dev.to. Without `cover_image` the field is omitted from the payload, preserving a cover set manually on dev.to; removing it locally does not clear a remote cover (clear that on dev.to). The first live run after this change re-PUTs every synced article once because the change-detection hash now includes `main_image`.
- Normalization: bodies are re-serialized with marko's `MarkdownRenderer`, which normalizes formatting outside URL targets. The first live run after deploying marko `PUT`s normalized Markdown to already-synced articles (one-time resync); later runs are stable.
- Canonical: `canonical_url` defaults to `https://blog.zenosmosis.com/posts/<slug>/` (honoring `slug:`/`url:` frontmatter overrides and `DEVTO_CANONICAL_BASE`), plus an "Originally published at" footer. Publish dates are not backfilled; dev.to stamps its own date.
- Rate limits: ~10 writes/30s. Baseline delay 3.2s (`DEVTO_WRITE_DELAY`), 429/5xx retry with `Retry-After` capped at 120s (`DEVTO_MAX_RETRY_WAIT`). `POST` retries 429 only to avoid duplicate drafts.

Setup:

1. Create a key at `dev.to/settings/extensions`, add it as repo secret `DEVTO_API_KEY`.
2. The `devto.yml` workflow runs after the `Build and Deploy` workflow succeeds (so image URLs exist), or manually via `workflow_dispatch` with `dry_run` boolean. It installs `pyyaml==6.0.2` and `marko==2.2.5`, runs the sync, then commits back `.devto.json` and `devto_id` changes.

Local runs (requires `pyyaml` and `marko`, e.g. `pip install "pyyaml==6.0.2" "marko==2.2.5"`):

```bash
python3 scripts/devto_sync.py --dry-run
python3 scripts/devto_sync.py  # requires DEVTO_API_KEY exported in the environment
```

Do not run a live local sync while the `Sync to dev.to` workflow is running (local runs bypass its `concurrency` lock). Commit and push `.devto.json` and any `devto_id` frontmatter updates immediately after a live local run, or CI will create duplicate drafts.

## SVG fallbacks

Referencing a relative `.svg` in a post requires no manual export. `scripts/render-svg-fallbacks.mjs` (via `npm run render-svg`) scans `content/posts/` for `.svg` image targets outside code fences and renders missing or content-changed `.png` siblings at `SVG_FALLBACK_WIDTH` (default 1520) using the pinned `@resvg/resvg-js`. Staleness is tracked by content hash in the committed `.svg-fallbacks.json` manifest, so fresh checkouts behave deterministically.

Rendering runs inside `Build and Deploy` before the Hugo build, so the deployed artifact always includes new PNGs; that job commits them (plus the manifest) back with `[skip ci]`. The dev.to sync fires afterwards via `workflow_run` and picks up PNG URLs that are already live. Locally, just run `npm run render-svg` before committing a post with new SVGs.
