#!/usr/bin/env python3
"""Sync Hugo posts in content/posts to dev.to via the Forem Articles API.

Behavior (per repo decision):
- Draft-first: POST with published:false on create.
- Updates: PUT /api/articles/{id} without touching published status,
  so a draft you manually publish on dev.to stays published.
- Deletes and draft:true transitions: PUT published:false to move remote
  back to draft (rename-safe: never unpublish an ID still active elsewhere).
- Selection: all non-draft posts under content/posts.
- Tracking: .devto.json state file + devto_id written back to frontmatter.

Usage:
  DEVTO_API_KEY=xxx python3 scripts/devto_sync.py --dry-run
  DEVTO_API_KEY=xxx python3 scripts/devto_sync.py
"""

from __future__ import annotations

import argparse
import hashlib
import http.client
import json
import os
import re
import socket
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
from pathlib import Path

try:
    import yaml  # type: ignore
except ImportError:
    yaml = None  # type: ignore

ROOT = Path(__file__).resolve().parent.parent
CONTENT_DIR = ROOT / "content" / "posts"
DEFAULT_STATE = ROOT / ".devto.json"
API_BASE = os.environ.get("DEVTO_API_BASE", "https://dev.to/api")
CANONICAL_BASE = os.environ.get("DEVTO_CANONICAL_BASE", "https://blog.zenosmosis.com").rstrip("/")
USER_AGENT = os.environ.get("DEVTO_USER_AGENT", "zenosmosis-blog-devto-sync/1.0")
# Forem allows roughly 10 writes / 30s. Stay well under it.
WRITE_DELAY = float(os.environ.get("DEVTO_WRITE_DELAY", "3.2"))
# Hard ceiling for Retry-After sleeps so one large header cannot hold
# the devto-sync concurrency lock until job timeout.
MAX_RETRY_WAIT = float(os.environ.get("DEVTO_MAX_RETRY_WAIT", "120.0"))

FRONTMATTER_RE = re.compile(r"^---\s*\r?\n(.*?)\r?\n---\s*\r?\n(.*)$", re.DOTALL)
TOML_MARKER = "+++"
IMAGE_RE = re.compile(r"(!\[[^\]]*\]\()([^)\s]+)([^)]*\))")
LINK_RE = re.compile(r"((?<!\!)\[(?:!\[[^\]]*\]\([^)]*\)|[^\]])*\]\()([^)\s]+)([^)]*\))")
REF_DEF_RE = re.compile(
    r'^(\s{0,3}\[[^\]]+\]:\s*)(?:<([^>\s]+)>|([^\s]+))(\s*(?:"[^"]*"|\'[^\']*\'|\([^)]*\))?\s*)$'
)
HTML_TAG_RE = re.compile(r"<[a-zA-Z][^>]*>")
HTML_ATTR_RE = re.compile(
    r'(\s+(href|src)\s*=\s*(["\']))([^"\'\s>]+)(\3)',
    re.IGNORECASE,
)
INLINE_CODE_RE = re.compile(r"(?<!`)(`+)(?!`).*?(?<!`)\1(?!`)")
ABSOLUTE_URI_RE = re.compile(r"^[a-zA-Z][a-zA-Z0-9+.-]*:")
FENCE_OPEN_RE = re.compile(r"^\s*(`{3,}|~{3,})")


def parse_frontmatter(text: str) -> tuple[dict, str]:
    """Parse YAML frontmatter. Returns (fields, body).

    Prefers PyYAML when available (CI installs it). Falls back to a
    small stdlib parser that handles flow and block tag lists.
    TOML (`+++`) frontmatter is explicitly unsupported and skipped.
    """
    normalized = text.replace("\r\n", "\n")
    if normalized.startswith(f"{TOML_MARKER}\n"):
        return {"_toml": True}, normalized
    m = FRONTMATTER_RE.match(normalized)
    if not m:
        return {}, normalized
    raw, body = m.group(1), m.group(2)
    if yaml is not None:
        try:
            data = yaml.safe_load(raw) or {}
        except Exception as e:
            print(f"::warning ::YAML parse failed, using fallback: {e}", file=sys.stderr)
            data = None
        if isinstance(data, dict):
            fm: dict = {}
            fm["title"] = str(data.get("title", "") or "")
            fm["description"] = str(data.get("description", "") or "")
            fm["date"] = str(data.get("date", "") or "")
            fm["slug"] = str(data.get("slug", "") or "")
            fm["url"] = str(data.get("url", "") or "")
            draft_val = data.get("draft", False)
            fm["draft"] = draft_val is True or str(draft_val).lower() in ("true", "yes", "1")
            for key in ("devto_id", "devto_article_id"):
                if data.get(key) is not None:
                    try:
                        fm["devto_id"] = int(str(data[key]).strip().strip("\"'"))
                    except ValueError:
                        pass
                    break
            tags_val = data.get("tags", [])
            if isinstance(tags_val, list):
                fm["tags"] = [str(x) for x in tags_val]
            elif isinstance(tags_val, str):
                fm["tags"] = [p.strip() for p in tags_val.split(",") if p.strip()]
            else:
                fm["tags"] = []
            for k, v in data.items():
                if k not in fm:
                    fm[k] = v
            fm["_raw"] = raw
            return fm, body
    return _parse_frontmatter_fallback(raw, body)


def _strip_inline_comment(line: str) -> str:
    """Remove an unquoted ` # comment` suffix."""
    in_single = in_double = False
    for idx, ch in enumerate(line):
        if ch == "'" and not in_double:
            in_single = not in_single
        elif ch == '"' and not in_single:
            # Ignore escaped quotes.
            backslashes = 0
            j = idx - 1
            while j >= 0 and line[j] == "\\":
                backslashes += 1
                j -= 1
            if backslashes % 2 == 0:
                in_double = not in_double
        elif ch == "#" and not in_single and not in_double:
            if idx == 0 or line[idx - 1] in (" ", "\t"):
                return line[:idx].rstrip()
    return line


def _parse_frontmatter_fallback(raw: str, body: str) -> tuple[dict, str]:
    fm: dict = {}
    lines = raw.splitlines()
    i = 0
    while i < len(lines):
        line = lines[i]
        if not line.strip() or line.lstrip().startswith("#"):
            i += 1
            continue
        if ":" not in line:
            i += 1
            continue
        if line[:1] in (" ", "\t"):
            i += 1
            continue
        key, _, val = line.partition(":")
        key = key.strip()
        val = _strip_inline_comment(val.strip())
        if key == "tags":
            tags, consumed = parse_tags_block(val, lines, i)
            fm["tags"] = tags
            i = consumed
            continue
        # Block scalars: description: | / >
        if val in ("|", ">", "|+", "|-", ">+", ">-"):
            collected: list[str] = []
            j = i + 1
            while j < len(lines) and (lines[j].startswith((" ", "\t")) or not lines[j].strip()):
                collected.append(lines[j].strip())
                j += 1
            fm[key] = "\n".join(collected) if val.startswith("|") else " ".join(collected)
            i = j
            continue
        if key == "draft":
            fm[key] = val.lower() in ("true", "yes", "1")
        elif key in ("devto_id", "devto_article_id"):
            try:
                fm["devto_id"] = int(val.strip().strip("\"'"))
            except ValueError:
                pass
        elif key in ("title", "description", "date", "slug", "url"):
            fm[key] = strip_quotes(val)
        else:
            fm[key] = strip_quotes(val)
        i += 1
    fm["_raw"] = raw
    return fm, body


def parse_tags_block(val: str, lines: list[str], idx: int) -> tuple[list[str], int]:
    """Parse flow- or block-style tags. Returns (tags, next_index)."""
    if val.startswith("["):
        try:
            items = json.loads(val.replace("'", '"'))
            if isinstance(items, list):
                return [str(x) for x in items], idx + 1
        except json.JSONDecodeError:
            pass
        inner = val.strip().strip("[]")
        return [strip_quotes(p.strip()) for p in inner.split(",") if p.strip()], idx + 1
    if val:
        return [strip_quotes(p.strip()) for p in val.split(",") if p.strip()], idx + 1
    tags: list[str] = []
    j = idx + 1
    while j < len(lines):
        item = lines[j]
        mm = re.match(r"^\s*-\s*(.+?)\s*$", item)
        if mm:
            tags.append(strip_quotes(_strip_inline_comment(mm.group(1))))
            j += 1
            continue
        if not item.strip() or item.lstrip().startswith("#"):
            j += 1
            continue
        break
    return tags, j


def strip_quotes(s: str) -> str:
    s = s.strip()
    if len(s) >= 2 and s[0] == s[-1] and s[0] in ("\"", "'"):
        inner = s[1:-1]
        if s[0] == '"':
            inner = inner.replace('\\"', '"').replace("\\\\", "\\")
        return inner
    return s


def sanitize_tags(tags: list[str], limit: int = 4) -> list[str]:
    """Forem tags: lowercase alphanumeric only, max 30 chars each, max 4."""
    clean: list[str] = []
    for t in tags:
        s = re.sub(r"[^a-z0-9]", "", t.strip().lower())[:30]
        if s and s not in clean:
            clean.append(s)
        if len(clean) >= limit:
            break
    return clean[:limit]


def slug_for(path: Path, fm: dict) -> str:
    override = str(fm.get("slug", "")).strip().strip("/")
    if override:
        return override.split("/")[-1]
    if path.name == "index.md":
        return path.parent.name
    return path.stem


def canonical_for(slug: str, fm: dict) -> str:
    url_override = str(fm.get("url", "")).strip()
    if url_override:
        if not url_override.startswith("/"):
            url_override = f"/{url_override}"
        last_segment = url_override.rsplit("/", 1)[-1]
        if last_segment and "." not in last_segment:
            if not url_override.endswith("/"):
                url_override = f"{url_override}/"
        return f"{CANONICAL_BASE}{url_override}"
    return f"{CANONICAL_BASE}/posts/{slug}/"


def _should_skip_target(target: str) -> bool:
    """True for fragments, absolute URIs (http, mailto, tel, data, ...)."""
    if not target or target.startswith("#"):
        return True
    return bool(ABSOLUTE_URI_RE.match(target))


def rewrite_relative_urls(body: str, canonical: str, post_dir: Path | None = None) -> str:
    """Rewrite relative image AND link targets against the post canonical URL.

    dev.to renders the markdown without the blog's base URL, so a
    root-relative link like `/posts/8-magnet-vector/` would resolve to
    `dev.to/posts/...` upstream. Absolute HTTP(S) targets, `#fragment`
    links, and other URI schemes (mailto:, tel:, data:) pass through.

    Skips fenced code blocks detected by a line-start fence state
    machine (``` or ~~~), so inline backticks cannot flip parity.
    `canonical` is passed straight to urljoin: directory URLs end with
    `/`, file-extension URLs do not (see canonical_for).

    dev.to strips remote SVGs, so a relative `.svg` image target falls
    back to a committed `.png` sibling when one exists on disk (the blog
    keeps serving the crisp SVG).
    """

    def svg_fallback(target: str) -> str:
        if post_dir is None:
            return target
        # Split off query/fragment, swap .svg -> .png on the path part.
        path = target.split("?", 1)[0].split("#", 1)[0]
        if not path.lower().endswith(".svg") or path.startswith("/"):
            return target
        rel_png = Path(path).with_suffix(".png")
        png_disk = (post_dir / rel_png).resolve()
        if png_disk.is_relative_to(CONTENT_DIR) and png_disk.exists():
            return rel_png.as_posix() + target[len(path):]
        return target

    def _resolve_target(target: str, use_svg_fallback: bool = False) -> str:
        """Resolve one URL target: skip rules, optional SVG fallback, urljoin."""
        if _should_skip_target(target):
            return target
        if use_svg_fallback:
            target = svg_fallback(target)
        try:
            return urllib.parse.urljoin(canonical, target)
        except ValueError:
            return target

    def image_repl(m: re.Match) -> str:
        prefix, target, suffix = m.group(1), m.group(2), m.group(3)
        return f"{prefix}{_resolve_target(target, True)}{suffix}"

    def link_repl(m: re.Match) -> str:
        prefix, target, suffix = m.group(1), m.group(2), m.group(3)
        return f"{prefix}{_resolve_target(target, False)}{suffix}"

    def rewrite_ref_def_line(stripped: str) -> str | None:
        """Handle a reference-definition line once. Returns None if not a valid def."""
        m = REF_DEF_RE.match(stripped)
        if not m:
            return None
        prefix, angled, bare, suffix = m.group(1), m.group(2), m.group(3), m.group(4)
        target = angled if angled is not None else bare
        resolved = _resolve_target(target, True)
        if angled is not None:
            return f"{prefix}<{resolved}>{suffix}"
        return f"{prefix}{resolved}{suffix}"

    def rewrite_html_tags(segment: str) -> str:
        def tag_repl(tm: re.Match) -> str:
            tag = tm.group(0)

            def attr_repl(am: re.Match) -> str:
                prefix, attr_name, target = am.group(1), am.group(2), am.group(4)
                closing_quote = am.group(5)
                resolved = _resolve_target(target, attr_name.lower() == "src")
                return f"{prefix}{resolved}{closing_quote}"

            return HTML_ATTR_RE.sub(attr_repl, tag)

        return HTML_TAG_RE.sub(tag_repl, segment)

    def rewrite_prose_segment(segment: str) -> str:
        segment = IMAGE_RE.sub(image_repl, segment)
        segment = LINK_RE.sub(link_repl, segment)
        segment = rewrite_html_tags(segment)
        return segment

    def rewrite_line(line: str) -> str:
        # Reference definitions are handled once, before inline rewriting.
        newline = ""
        core = line
        if line.endswith("\r\n"):
            newline = "\r\n"
            core = line[:-2]
        elif line.endswith("\n"):
            newline = "\n"
            core = line[:-1]
        ref_rewritten = rewrite_ref_def_line(core)
        if ref_rewritten is not None:
            return ref_rewritten + newline
        # Mask inline code spans so link/image patterns stay intact
        # across code labels, then restore them after rewriting.
        spans: list[str] = []

        def _mask(cm: re.Match) -> str:
            idx = len(spans)
            spans.append(cm.group(0))
            return f"\x00CODE{idx}\x00"

        masked = INLINE_CODE_RE.sub(_mask, line)
        rewritten = rewrite_prose_segment(masked)
        for idx, span in enumerate(spans):
            rewritten = rewritten.replace(f"\x00CODE{idx}\x00", span, 1)
        return rewritten

    out_lines: list[str] = []
    in_fence = False
    fence_char = ""
    fence_len = 0
    for line in body.splitlines(keepends=True):
        fm_match = FENCE_OPEN_RE.match(line)
        if fm_match:
            mark = fm_match.group(1)
            if not in_fence:
                in_fence = True
                fence_char = mark[0]
                fence_len = len(mark)
            elif mark[0] == fence_char and len(mark) >= fence_len and line[fm_match.end():].strip() == "":
                in_fence = False
            out_lines.append(line)
            continue
        out_lines.append(line if in_fence else rewrite_line(line))
    return "".join(out_lines)


def rewrite_relative_images(body: str, canonical: str, post_dir: Path | None = None) -> str:
    """Backwards-compatible alias for rewrite_relative_urls."""
    return rewrite_relative_urls(body, canonical, post_dir)


def build_body(body: str, canonical: str, post_dir: Path | None = None) -> str:
    fixed = rewrite_relative_urls(body.strip(), canonical, post_dir)
    footer = f"\n\n---\n\n_Originally published at [{CANONICAL_BASE}]({canonical})._\n"
    if "Originally published at" in fixed:
        return fixed + "\n"
    return fixed + footer


def sha_of(title: str, body_md: str, tags: list[str], description: str, canonical: str) -> str:
    h = hashlib.sha256()
    h.update(json.dumps([title, body_md, tags, description, canonical], sort_keys=True).encode())
    return h.hexdigest()


def _retry_after_seconds(headers) -> float | None:
    if not headers:
        return None
    raw = headers.get("Retry-After")
    if not raw:
        return None
    raw = raw.strip()
    try:
        return max(0.0, float(raw))
    except ValueError:
        pass
    try:
        dt = parsedate_to_datetime(raw)
        if dt is None:
            return None
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        return max(0.0, (dt - datetime.now(timezone.utc)).total_seconds())
    except (ValueError, TypeError, OverflowError):
        return None


def api_request(method: str, path: str, api_key: str, payload: dict | None = None) -> dict:
    """POST is non-idempotent: retry only on 429. PUT retries 429/5xx/net errors."""
    url = f"{API_BASE}{path}"
    data = json.dumps(payload).encode() if payload is not None else None
    is_post = method.upper() == "POST"
    last: Exception | None = None
    for attempt in range(5):
        req = urllib.request.Request(url, data=data, method=method)
        req.add_header("api-key", api_key)
        req.add_header("Accept", "application/vnd.forem.api-v1+json")
        req.add_header("Content-Type", "application/json")
        req.add_header("User-Agent", USER_AGENT)
        try:
            with urllib.request.urlopen(req, timeout=30) as resp:
                raw = resp.read().decode()
                return json.loads(raw) if raw else {}
        except urllib.error.HTTPError as e:
            detail = e.read().decode(errors="replace") if hasattr(e, "read") else str(e)
            retryable = e.code == 429 or (not is_post and 500 <= e.code < 600)
            if retryable and attempt < 4:
                wait = 5 * (2 ** attempt)
                ra = _retry_after_seconds(e.headers)
                if ra is not None:
                    if ra > MAX_RETRY_WAIT:
                        print(
                            f"::error ::{method} {path} -> Retry-After {ra}s exceeds cap {MAX_RETRY_WAIT}s, failing fast",
                            file=sys.stderr,
                        )
                        raise
                    if ra > wait:
                        wait = ra
                wait = min(wait, MAX_RETRY_WAIT)
                print(
                    f"::warning ::{method} {path} -> HTTP {e.code}, retry {attempt + 1}/5 in {wait}s",
                    file=sys.stderr,
                )
                time.sleep(wait)
                last = e
                continue
            print(f"::error ::{method} {path} -> HTTP {e.code}: {detail[:2000]}", file=sys.stderr)
            raise
        except (urllib.error.URLError, TimeoutError, ConnectionError, http.client.HTTPException, socket.timeout) as e:
            # Network failures: safe to retry idempotent PUT, not POST.
            if is_post or attempt >= 4:
                print(f"::error ::{method} {path} -> network error: {e}", file=sys.stderr)
                raise
            wait = 5 * (2 ** attempt)
            wait = min(wait, MAX_RETRY_WAIT)
            print(
                f"::warning ::{method} {path} -> network error ({e}), retry {attempt + 1}/5 in {wait}s",
                file=sys.stderr,
            )
            time.sleep(wait)
            last = e
            continue
    assert last is not None
    raise last


def load_state(state_path: Path) -> dict:
    if state_path.exists():
        try:
            return json.loads(state_path.read_text())
        except json.JSONDecodeError as e:
            print(f"::error ::{state_path} is corrupt ({e}); refusing to overwrite. Fix or delete manually.", file=sys.stderr)
            sys.exit(1)
    return {"files": {}}


def save_state(state_path: Path, state: dict) -> None:
    tmp = state_path.with_suffix(state_path.suffix + ".tmp")
    tmp.write_text(json.dumps(state, indent=2, sort_keys=True) + "\n")
    os.replace(tmp, state_path)


def write_devto_id(post_path: Path, article_id: int, article_url: str) -> None:
    """Insert or replace devto_id strictly inside the frontmatter block."""
    raw_text = post_path.read_text(encoding="utf-8").replace("\r\n", "\n")
    m = FRONTMATTER_RE.match(raw_text)
    if not m:
        print(f"::warning ::{post_path} has no YAML frontmatter, skipping devto_id writeback")
        return
    raw, body = m.group(1), m.group(2)
    if re.search(r"^devto_id\s*:", raw, re.MULTILINE):
        new_raw = re.sub(r"^devto_id\s*:.*$", f"devto_id: {article_id}", raw, flags=re.MULTILINE)
    else:
        new_raw = raw.rstrip("\n") + f"\ndevto_id: {article_id}"
    post_path.write_text(f"---\n{new_raw}\n---\n{body}", encoding="utf-8")
    try:
        rel = post_path.relative_to(ROOT)
    except ValueError:
        rel = post_path
    print(f"  wrote devto_id: {article_id} into {rel} ({article_url})")


def collect_posts() -> list[Path]:
    return sorted(p for p in CONTENT_DIR.rglob("*.md") if p.name != "_index.md")


def main() -> int:
    ap = argparse.ArgumentParser(description="Sync Hugo posts to dev.to (draft-first).")
    ap.add_argument("--dry-run", action="store_true", help="Do not call POST/PUT, just print actions.")
    ap.add_argument("--state", default=str(DEFAULT_STATE), help="State file path.")
    ap.add_argument("--no-unpublish-deletes", action="store_true", help="Skip unpublishing deleted posts.")
    ap.add_argument("--force", action="store_true", help="Update even if content hash unchanged.")
    args = ap.parse_args()

    api_key = os.environ.get("DEVTO_API_KEY", "")
    if not api_key and not args.dry_run:
        print("::error ::DEVTO_API_KEY is not set. Use --dry-run or export the key.", file=sys.stderr)
        return 1

    state_path = Path(args.state)
    state = load_state(state_path)
    files_state: dict = state.setdefault("files", {})

    posts = collect_posts()
    seen: set[str] = set()
    active_ids: set[int] = set()
    created = updated = skipped = 0
    failed = 0

    for post_path in posts:
        rel = str(post_path.relative_to(ROOT))
        try:
            text = post_path.read_text(encoding="utf-8")
        except OSError as e:
            # Never treat an unreadable file as deleted: keep it pinned
            # so the unpublish pass cannot touch the live article.
            print(f"::error ::cannot read {rel}: {e}", file=sys.stderr)
            failed += 1
            seen.add(rel)
            tracked_id = files_state.get(rel, {}).get("id")
            if isinstance(tracked_id, int):
                active_ids.add(tracked_id)
            continue
        fm, body = parse_frontmatter(text)

        if fm.get("_toml"):
            print(f"::warning ::{rel} uses TOML frontmatter, skipping (YAML only)")
            continue

        if fm.get("draft") is True:
            # Intentionally NOT added to seen/active_ids so the
            # deletion pass below moves a previously synced article
            # back to draft instead of leaving it live with no warning.
            print(f"skip (draft): {rel}")
            continue

        seen.add(rel)

        title = str(fm.get("title", "")).strip()
        if not title:
            print(f"::warning ::{rel} has no title, skipping")
            continue
        description = str(fm.get("description", "")).strip()
        tags = sanitize_tags(fm.get("tags", []) or [])
        slug = slug_for(post_path, fm)
        canonical = canonical_for(slug, fm)
        body_md = build_body(body, canonical, post_path.parent)
        digest = sha_of(title, body_md, tags, description, canonical)

        tracked = files_state.get(rel, {})
        article_id = fm.get("devto_id") or tracked.get("id")
        if isinstance(article_id, int):
            active_ids.add(article_id)

        if article_id and tracked.get("sha") == digest and not args.force:
            skipped += 1
            print(f"unchanged: {rel} (dev.to id {article_id})")
            continue

        payload_article: dict = {
            "title": title,
            "body_markdown": body_md,
            "tags": tags,
            "description": description,
            "canonical_url": canonical,
        }
        if not tags:
            payload_article.pop("tags", None)

        if not article_id:
            payload_article["published"] = False
            print(f"create (draft): {rel} tags={tags}")
            created += 1
            if args.dry_run:
                continue
            try:
                resp = api_request("POST", "/articles", api_key, {"article": payload_article})
            except Exception:
                failed += 1
                continue
            new_id = resp.get("id")
            new_url = resp.get("url", "")
            if not new_id:
                print(f"::error ::No id returned for {rel}: {resp}", file=sys.stderr)
                failed += 1
                continue
            active_ids.add(int(new_id))
            files_state[rel] = {"id": new_id, "sha": digest, "url": new_url, "title": title}
            save_state(state_path, state)
            write_devto_id(post_path, new_id, new_url)
            time.sleep(WRITE_DELAY)
        else:
            print(f"update: {rel} (id {article_id}) tags={tags}")
            updated += 1
            if args.dry_run:
                continue
            # NOTE: published is intentionally omitted so we never
            # accidentally revert a manually published post to draft.
            try:
                resp = api_request("PUT", f"/articles/{article_id}", api_key, {"article": payload_article})
            except Exception:
                failed += 1
                continue
            files_state[rel] = {
                "id": article_id,
                "sha": digest,
                "url": resp.get("url", tracked.get("url", "")),
                "title": title,
            }
            save_state(state_path, state)
            time.sleep(WRITE_DELAY)

    if not args.no_unpublish_deletes:
        for rel in sorted(set(files_state) - seen):
            entry = files_state[rel]
            article_id = entry.get("id")
            if not isinstance(article_id, int):
                del files_state[rel]
                if not args.dry_run:
                    save_state(state_path, state)
                continue
            if article_id in active_ids:
                # Rename/move: same article is now tracked under a new path.
                # Drop the stale path key without touching the remote article.
                print(f"forget stale path (still active as id {article_id}): {rel}")
                if args.dry_run:
                    continue
                del files_state[rel]
                save_state(state_path, state)
                continue
            print(f"unpublish (deleted locally or set to draft): {rel} (id {article_id})")
            if args.dry_run:
                continue
            try:
                api_request("PUT", f"/articles/{article_id}", api_key, {"article": {"published": False}})
            except Exception:
                print(f"::warning ::failed to unpublish {rel}, keeping state entry")
                failed += 1
                continue
            del files_state[rel]
            save_state(state_path, state)
            time.sleep(WRITE_DELAY)

    if not args.dry_run:
        save_state(state_path, state)

    print(f"done: created={created} updated={updated} skipped={skipped} failed={failed}")
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
