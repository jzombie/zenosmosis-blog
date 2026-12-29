#!/usr/bin/env python3
"""Stdlib unit tests for scripts/devto_sync.py.

Run: python3 -m unittest discover -s tests -v
"""

import io
import json
import os
import sys
import tempfile
import time
import unittest
import urllib.error
from datetime import datetime, timedelta, timezone
from email.utils import format_datetime
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))

import devto_sync


BASE = devto_sync.CANONICAL_BASE
CANON = f"{BASE}/posts/slug/"


def rewrite(body, canon=CANON, post_dir=None):
    return devto_sync.rewrite_relative_urls(body, canon, post_dir)


class TestRewriteLinksImages(unittest.TestCase):
    def test_root_relative_link(self):
        self.assertEqual(
            rewrite("See [Magnet](/posts/8-magnet-vector/) here."),
            f"See [Magnet]({BASE}/posts/8-magnet-vector/) here.",
        )

    def test_relative_link_resolved_against_canonical(self):
        self.assertEqual(
            rewrite("[x](other-post/)"),
            f"[x]({BASE}/posts/slug/other-post/)",
        )

    def test_link_title_suffix_preserved(self):
        self.assertEqual(
            rewrite('[Magnet](/posts/a/ "t")'),
            f'[Magnet]({BASE}/posts/a/ "t")',
        )

    def test_link_query_fragment_preserved(self):
        self.assertEqual(
            rewrite("[a](/posts/x/?q=1#frag)"),
            f"[a]({BASE}/posts/x/?q=1#frag)",
        )

    def test_anchor_only_untouched(self):
        self.assertEqual(rewrite("[g](#glossary)"), "[g](#glossary)")

    def test_absolute_untouched(self):
        self.assertEqual(
            rewrite("[M](https://example.com/x)"), "[M](https://example.com/x)"
        )

    def test_mailto_tel_data_untouched(self):
        for target in ("mailto:a@b.com", "tel:+123", "data:image/png;base64,xx"):
            with self.subTest(target=target):
                self.assertEqual(rewrite(f"[m]({target})"), f"[m]({target})")

    def test_image_root_relative(self):
        self.assertEqual(
            rewrite("![alt](/images/foo.png)"),
            f"![alt]({BASE}/images/foo.png)",
        )

    def test_image_relative_to_bundle(self):
        self.assertEqual(
            rewrite("![a](image.png)"),
            f"![a]({BASE}/posts/slug/image.png)",
        )

    def test_linked_image_outer_rewritten(self):
        self.assertEqual(
            rewrite("[![alt](img.png)](/target)"),
            f"[![alt]({BASE}/posts/slug/img.png)]({BASE}/target)",
        )

    def test_multiple_images_in_label(self):
        self.assertEqual(
            rewrite("[see ![a](b.png) and ![c](d.png)](/t)"),
            f"[see ![a]({BASE}/posts/slug/b.png) and "
            f"![c]({BASE}/posts/slug/d.png)]({BASE}/t)",
        )

    def test_reference_image_in_link_label(self):
        self.assertEqual(
            rewrite("[![alt][img-ref]](/t)"),
            f"[![alt][img-ref]]({BASE}/t)",
        )

    def test_literal_bracket_token_in_link_label(self):
        self.assertEqual(
            rewrite("[Rust #![no_std] guide](/t)"),
            f"[Rust #![no_std] guide]({BASE}/t)",
        )
        self.assertEqual(
            rewrite("[Wait![1]](/t)"),
            f"[Wait![1]]({BASE}/t)",
        )

    def test_adversarial_nesting_completes_fast(self):
        # Longest real post line is under 900 chars; these inputs are 20-40x
        # that. They guard against exponential backtracking (the old regexes
        # never finished N=100): polynomial parsing clears them easily.
        inputs = [
            "[" + "![![]()" * 2500,
            "[" * 5000,
            "[x](" + "a" * 5000,
            "![x](" + "a" * 5000,
        ]
        start = time.monotonic()
        for line in inputs:
            rewrite(line)
        self.assertLess(time.monotonic() - start, 1.0)
        # The nested-unclosed shape is marko's worst case (~0.9s at 35KB);
        # assert it still completes rather than hanging.
        start = time.monotonic()
        rewrite("[" + "![![]()" * 5000)
        self.assertLess(time.monotonic() - start, 5.0)


class TestInlineCode(unittest.TestCase):
    def test_inline_code_link_body_untouched(self):
        line = "Use `[label](/relative)` here"
        self.assertEqual(rewrite(line), line)

    def test_inline_code_html_untouched(self):
        line = 'Use `<a href="/posts/foo">` ok'
        self.assertEqual(rewrite(line), line)

    def test_inline_index_call_untouched(self):
        line = "Call `dispatch[idx](arg)` now"
        self.assertEqual(rewrite(line), line)

    def test_link_with_code_label_rewrites(self):
        self.assertEqual(
            rewrite("See [`git read-tree`](/posts/5-git-read-tree/) for details."),
            f"See [`git read-tree`]({BASE}/posts/5-git-read-tree/) for details.",
        )

    def test_image_with_code_alt_rewrites(self):
        self.assertEqual(
            rewrite(
                "![`term-wm` layout](term-wm-layout-modes.svg)",
                canon=f"{BASE}/posts/15-term-wm-spatial-desktop-over-ssh/",
            ),
            f"![`term-wm` layout]({BASE}/posts/15-term-wm-spatial-desktop-over-ssh/term-wm-layout-modes.svg)",
        )

    def test_prose_rewrites_around_code(self):
        self.assertEqual(
            rewrite("See [A](/posts/a/) and `[b](/nope)`"),
            f"See [A]({BASE}/posts/a/) and `[b](/nope)`",
        )

    def test_double_backtick_span(self):
        line = "``a`b`` and [L](/posts/x/)"
        self.assertEqual(
            rewrite(line), f"``a`b`` and [L]({BASE}/posts/x/)"
        )

    def test_single_backtick_span_with_inner_double_backticks(self):
        # marko normalizes the code-span delimiter (content has `` so ```
        # is used); the span itself is never rewritten, the prose link is.
        self.assertEqual(
            rewrite("`a``[nope](/x)` and [ok](/posts/y/)"),
            f"```a``[nope](/x)``` and [ok]({BASE}/posts/y/)",
        )

    def test_code_span_containing_brackets_in_label(self):
        self.assertEqual(
            rewrite("[`a[1]`](/posts/y/)"),
            "[`a[1]`](" + BASE + "/posts/y/)",
        )


class TestFences(unittest.TestCase):
    def test_backtick_fence_skipped(self):
        body = "```\n[skip](/posts/x/)\n```\n\n[go](/posts/y/)"
        out = rewrite(body)
        self.assertIn("[skip](/posts/x/)", out)
        self.assertIn(f"[go]({BASE}/posts/y/)", out)

    def test_tilde_fence_skipped(self):
        body = "~~~\n[skip](/posts/x/)\n~~~\n\n[go](/posts/y/)"
        out = rewrite(body)
        self.assertIn("[skip](/posts/x/)", out)
        self.assertIn(f"[go]({BASE}/posts/y/)", out)

    def test_four_backtick_block_holds_inner_fence(self):
        body = "````\n```\n[skip](/posts/x/)\n```\n````\n\n[go](/posts/y/)"
        out = rewrite(body)
        self.assertIn("[skip](/posts/x/)", out)
        self.assertIn(f"[go]({BASE}/posts/y/)", out)


class TestRefDefs(unittest.TestCase):
    def test_basic_ref_def_rewrites(self):
        self.assertEqual(
            rewrite("[ref]: /posts/8-magnet-vector/"),
            f"[ref]: {BASE}/posts/8-magnet-vector/",
        )

    def test_angle_ref_def_rewrites(self):
        self.assertEqual(
            rewrite("[ref]: </posts/8-magnet-vector/>"),
            f"[ref]: <{BASE}/posts/8-magnet-vector/>",
        )

    def test_titled_ref_def_rewrites(self):
        self.assertEqual(
            rewrite('[ref]: /posts/a/ "My Title"'),
            f'[ref]: {BASE}/posts/a/ "My Title"',
        )

    def test_prose_lookalikes_untouched(self):
        for line in (
            "[Note]: see the section below",
            "[TODO]: revisit this later",
            "[ERROR]: connection refused",
        ):
            with self.subTest(line=line):
                self.assertEqual(rewrite(line), line)

    def test_reference_link_round_trips(self):
        # link_ref_defs must stay in sync or the renderer expands
        # [label][ref] into an inline link with an orphaned definition.
        self.assertEqual(
            rewrite("[text][ref]\n\n[ref]: /posts/a/"),
            f"[text][ref]\n\n[ref]: {BASE}/posts/a/",
        )

    def test_reference_image_rewrites_dest(self):
        # marko's MarkdownRenderer always inlines images, so the
        # reference usage becomes inline while the definition is still
        # rewritten (no orphaned relative URL left behind).
        out = rewrite("![alt][img-ref]\n\n[img-ref]: /images/x.png")
        self.assertIn(f"![alt]({BASE}/images/x.png)", out)
        self.assertIn(f"[img-ref]: {BASE}/images/x.png", out)

    def test_link_only_svg_ref_preserves_svg(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        root = Path(tmp.name).resolve()
        post_dir = root / "post"
        post_dir.mkdir()
        (post_dir / "diagram.png").write_bytes(b"x")
        with mock.patch.object(devto_sync, "CONTENT_DIR", root):
            out = rewrite(
                "[Download][svg-ref]\n\n[svg-ref]: diagram.svg",
                post_dir=post_dir,
            )
        self.assertIn("diagram.svg", out)
        self.assertNotIn("diagram.png", out)

    def test_image_svg_ref_falls_back_to_png(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        root = Path(tmp.name).resolve()
        post_dir = root / "post"
        post_dir.mkdir()
        (post_dir / "diagram.png").write_bytes(b"x")
        with mock.patch.object(devto_sync, "CONTENT_DIR", root):
            out = rewrite(
                "![Diagram][svg-ref]\n\n[svg-ref]: diagram.svg",
                post_dir=post_dir,
            )
        self.assertIn("diagram.png", out)


class TestHtml(unittest.TestCase):
    def test_anchor_href_rewrites(self):
        self.assertEqual(
            rewrite('<a href="/posts/8-magnet-vector/">x</a>'),
            f'<a href="{BASE}/posts/8-magnet-vector/">x</a>',
        )

    def test_img_src_rewrites(self):
        self.assertEqual(
            rewrite('<img src="/images/a.png">'),
            f'<img src="{BASE}/images/a.png">',
        )

    def test_data_src_untouched(self):
        line = '<img data-src="/posts/x.png">'
        self.assertEqual(rewrite(line), line)

    def test_prefixed_attr_untouched(self):
        line = 'my_href="/posts/a" plain'
        self.assertEqual(rewrite(line), line)

    def test_mismatched_quotes_untouched(self):
        line = '<a href="/posts/a\'>x</a>'
        self.assertEqual(rewrite(line), line)

    def test_single_quotes_rewrite(self):
        self.assertEqual(
            rewrite("<a href='/posts/a'>x</a>"),
            f"<a href='{BASE}/posts/a'>x</a>",
        )


class TestSvgFallback(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()
        self.post_dir = self.root / "post"
        self.post_dir.mkdir()
        (self.post_dir / "diagram.png").write_bytes(b"x")
        (self.post_dir / "sub").mkdir()
        (self.post_dir / "sub" / "nested.png").write_bytes(b"x")
        self.patch = mock.patch.object(devto_sync, "CONTENT_DIR", self.root)
        self.patch.start()
        self.addCleanup(self.patch.stop)

    def test_markdown_svg_falls_back(self):
        self.assertEqual(
            rewrite("![a](diagram.svg)", post_dir=self.post_dir),
            f"![a]({BASE}/posts/slug/diagram.png)",
        )

    def test_html_src_svg_falls_back(self):
        self.assertEqual(
            rewrite('<img src="diagram.svg">', post_dir=self.post_dir),
            f'<img src="{BASE}/posts/slug/diagram.png">',
        )

    def test_refdef_svg_falls_back(self):
        self.assertEqual(
            rewrite("[diag]: diagram.svg", post_dir=self.post_dir),
            f"[diag]: {BASE}/posts/slug/diagram.png",
        )

    def test_subdirectory_svg_falls_back(self):
        self.assertEqual(
            rewrite("![a](sub/nested.svg)", post_dir=self.post_dir),
            f"![a]({BASE}/posts/slug/sub/nested.png)",
        )

    def test_href_svg_stays_svg(self):
        self.assertEqual(
            rewrite('<a href="diagram.svg">t</a>', post_dir=self.post_dir),
            f'<a href="{BASE}/posts/slug/diagram.svg">t</a>',
        )

    def test_root_relative_svg_unchanged(self):
        self.assertEqual(
            rewrite("![a](/images/x.svg)", post_dir=self.post_dir),
            f"![a]({BASE}/images/x.svg)",
        )

    def test_escaping_svg_outside_content_dir_not_rewritten(self):
        outer_tmp = tempfile.TemporaryDirectory()
        self.addCleanup(outer_tmp.cleanup)
        outer_root = Path(outer_tmp.name).resolve()
        (outer_root / "escape.png").write_bytes(b"x")
        rel = os.path.relpath(outer_root / "escape.svg", self.post_dir).replace(os.sep, "/")
        line = f"![a]({rel})"
        out = rewrite(line, post_dir=self.post_dir)
        self.assertIn(".svg", out)
        self.assertNotIn("escape.png", out)


class TestSanitizeTags(unittest.TestCase):
    def test_lowercase_and_strip_punctuation(self):
        self.assertEqual(devto_sync.sanitize_tags(["AI Agents"]), ["aiagents"])
        self.assertEqual(
            devto_sync.sanitize_tags(["systems-design"]), ["systemsdesign"]
        )

    def test_deduplication(self):
        self.assertEqual(
            devto_sync.sanitize_tags(["Rust", "rust", "RUST"]), ["rust"]
        )

    def test_thirty_char_truncation(self):
        self.assertEqual(devto_sync.sanitize_tags(["a" * 40]), ["a" * 30])

    def test_four_tag_limit(self):
        self.assertEqual(
            devto_sync.sanitize_tags(["a", "b", "c", "d", "e"]),
            ["a", "b", "c", "d"],
        )

    def test_drops_empty_tags(self):
        self.assertEqual(devto_sync.sanitize_tags(["!!!", "go"]), ["go"])


class TestCanonicalFor(unittest.TestCase):
    def test_default_slug(self):
        self.assertEqual(
            devto_sync.canonical_for("myslug", {}), f"{BASE}/posts/myslug/"
        )

    def test_slug_override(self):
        fm = {"slug": "custom"}
        slug = devto_sync.slug_for(Path("content/posts/whatever.md"), fm)
        self.assertEqual(slug, "custom")
        self.assertEqual(
            devto_sync.canonical_for(slug, fm), f"{BASE}/posts/custom/"
        )

    def test_directory_url_override(self):
        self.assertEqual(
            devto_sync.canonical_for("s", {"url": "/custom/path"}),
            f"{BASE}/custom/path/",
        )
        self.assertEqual(
            devto_sync.canonical_for("s", {"url": "posts/nolead"}),
            f"{BASE}/posts/nolead/",
        )

    def test_file_url_override_resolves_images_to_directory(self):
        canon = devto_sync.canonical_for("s", {"url": "/posts/example.html"})
        self.assertEqual(canon, f"{BASE}/posts/example.html")
        self.assertEqual(
            rewrite("![i](img.png)", canon=canon),
            f"![i]({BASE}/posts/img.png)",
        )


class TestRemoteTitle(unittest.TestCase):
    def test_draft_gets_prefix(self):
        self.assertEqual(
            devto_sync.remote_title("T", True), "[do-not-publish] T"
        )

    def test_draft_prefix_not_doubled(self):
        self.assertEqual(
            devto_sync.remote_title("[do-not-publish] T", True),
            "[do-not-publish] T",
        )

    def test_published_title_verbatim(self):
        self.assertEqual(devto_sync.remote_title("T", False), "T")

    def test_sha_includes_draft_flag(self):
        # Identical sent title (already prefixed), different draft flag:
        # digests must still differ so a draft flip triggers a PUT.
        published = devto_sync.sha_of("[do-not-publish] T", "B", [], "d", CANON, "", False)
        draft = devto_sync.sha_of("[do-not-publish] T", "B", [], "d", CANON, "", True)
        self.assertNotEqual(published, draft)


class TestCoverImage(unittest.TestCase):
    def test_bundle_relative(self):
        self.assertEqual(
            devto_sync.resolve_cover_image("cover.png", CANON),
            f"{BASE}/posts/slug/cover.png",
        )

    def test_root_relative(self):
        self.assertEqual(
            devto_sync.resolve_cover_image("/posts/x/cover.jpg", CANON),
            f"{BASE}/posts/x/cover.jpg",
        )

    def test_absolute_passthrough(self):
        url = "https://example.com/cover.png"
        self.assertEqual(devto_sync.resolve_cover_image(url, CANON), url)

    def test_unusable_values_omitted(self):
        for value in ("", None, "  ", "#frag", "data:image/png;base64,xx"):
            with self.subTest(value=value):
                self.assertEqual(devto_sync.resolve_cover_image(value, CANON), "")

    def _svg_case(self, png_exists):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        root = Path(tmp.name).resolve()
        post_dir = root / "post"
        post_dir.mkdir()
        if png_exists:
            (post_dir / "cover.png").write_bytes(b"x")
        with mock.patch.object(devto_sync, "CONTENT_DIR", root):
            return devto_sync.resolve_cover_image("cover.svg", CANON, post_dir)

    def test_svg_falls_back_to_png_sibling(self):
        self.assertEqual(self._svg_case(True), f"{BASE}/posts/slug/cover.png")

    def test_svg_without_png_sibling_stays_svg(self):
        self.assertEqual(self._svg_case(False), f"{BASE}/posts/slug/cover.svg")

    def test_sha_includes_main_image(self):
        without = devto_sync.sha_of("T", "B", [], "d", CANON, "")
        with_cover = devto_sync.sha_of(
            "T", "B", [], "d", CANON, f"{BASE}/posts/slug/cover.png"
        )
        same = devto_sync.sha_of(
            "T", "B", [], "d", CANON, f"{BASE}/posts/slug/cover.png"
        )
        self.assertNotEqual(without, with_cover)
        self.assertEqual(with_cover, same)

    def test_fallback_parser_captures_cover_fields(self):
        fm, _ = devto_sync._parse_frontmatter_fallback(
            "cover_image: cover.png\ncover_image_alt: Alt text\n", "b"
        )
        self.assertEqual(fm["cover_image"], "cover.png")
        self.assertEqual(fm["cover_image_alt"], "Alt text")


class TestFrontmatterYaml(unittest.TestCase):
    SAMPLE = (
        "---\n"
        'title: "Hello"\n'
        "description: A post\n"
        "date: 2026-01-01\n"
        "draft: false\n"
        "tags:\n"
        "  - Rust\n"
        "  - AI Agents\n"
        "devto_id: 123\n"
        "---\n"
        "Body here\n"
    )

    @unittest.skipIf(devto_sync.yaml is None, "PyYAML not installed")
    def test_yaml_path(self):
        fm, body = devto_sync.parse_frontmatter(self.SAMPLE)
        self.assertEqual(fm["title"], "Hello")
        self.assertEqual(fm["devto_id"], 123)
        self.assertFalse(fm["draft"])
        self.assertIn("Rust", fm["tags"])
        self.assertEqual(body, "Body here\n")

    def test_fallback_block_list(self):
        raw = "title: Hi\ntags:\n  - Rust\n  - ai-agents\n"
        fm, _ = devto_sync._parse_frontmatter_fallback(raw, "b")
        self.assertEqual(fm["tags"], ["Rust", "ai-agents"])

    def test_fallback_inline_comment(self):
        raw = "title: Hi # greeting\n"
        fm, _ = devto_sync._parse_frontmatter_fallback(raw, "b")
        self.assertEqual(fm["title"], "Hi")

    def test_fallback_block_scalar(self):
        raw = "description: |\n  line one\n  line two\n"
        fm, _ = devto_sync._parse_frontmatter_fallback(raw, "b")
        self.assertIn("line one", fm["description"])
        self.assertIn("line two", fm["description"])

    def test_fallback_used_when_yaml_missing(self):
        with mock.patch.object(devto_sync, "yaml", None):
            fm, body = devto_sync.parse_frontmatter(self.SAMPLE)
        self.assertEqual(fm["title"], "Hello")
        self.assertEqual(fm["devto_id"], 123)
        self.assertEqual(body, "Body here\n")

    def test_toml_skipped(self):
        fm, _ = devto_sync.parse_frontmatter("+++\ntitle = 'x'\n+++\nbody")
        self.assertEqual(fm.get("_toml"), True)


class TestWriteDevtoId(unittest.TestCase):
    def _post(self, text):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        p = Path(tmp.name) / "post.md"
        p.write_text(text)
        return p

    def test_insert(self):
        p = self._post("---\ntitle: T\n---\nBody\n")
        devto_sync.write_devto_id(p, 42, "https://dev.to/x")
        out = p.read_text()
        self.assertIn("devto_id: 42", out)
        self.assertTrue(out.endswith("Body\n"))
        self.assertNotIn("\n\n---", out)

    def test_replace(self):
        p = self._post("---\ntitle: T\ndevto_id: 1\n---\nBody\n")
        devto_sync.write_devto_id(p, 99, "https://dev.to/x")
        out = p.read_text()
        self.assertIn("devto_id: 99", out)
        self.assertNotIn("devto_id: 1", out)

    def test_body_mention_untouched(self):
        p = self._post("---\ntitle: T\n---\nBody\ndevto_id: 5\n")
        devto_sync.write_devto_id(p, 7, "https://dev.to/x")
        out = p.read_text()
        self.assertIn("\ndevto_id: 5\n", out)
        self.assertIn("devto_id: 7", out.split("---")[1])


def http_error(code, headers=None, body=b"err"):
    return urllib.error.HTTPError(
        "https://dev.to/api/articles", code, "err", headers or {}, io.BytesIO(body)
    )


def ok_response(payload=None):
    m = mock.MagicMock()
    m.read.return_value = json.dumps(payload or {}).encode()
    m.__enter__.return_value = m
    m.__exit__.return_value = False
    return m


class TestApiRetry(unittest.TestCase):
    def setUp(self):
        patcher = mock.patch("time.sleep")
        self.sleep = patcher.start()
        self.addCleanup(patcher.stop)

    def _urlopen(self, effects):
        return mock.patch("urllib.request.urlopen", side_effect=effects)

    def test_post_retries_429(self):
        with self._urlopen([http_error(429), ok_response({"id": 1})]):
            out = devto_sync.api_request("POST", "/articles", "k", {"a": 1})
        self.assertEqual(out, {"id": 1})

    def test_post_does_not_retry_500(self):
        m = self._urlopen([http_error(500), ok_response({"id": 1})])
        with m as u:
            with self.assertRaises(urllib.error.HTTPError):
                devto_sync.api_request("POST", "/articles", "k", {"a": 1})
            self.assertEqual(u.call_count, 1)

    def test_post_does_not_retry_network(self):
        m = self._urlopen([urllib.error.URLError("boom")])
        with m as u:
            with self.assertRaises(urllib.error.URLError):
                devto_sync.api_request("POST", "/articles", "k", {"a": 1})
            self.assertEqual(u.call_count, 1)

    def test_put_retries_500_and_network(self):
        with self._urlopen([http_error(500), ok_response({})]):
            devto_sync.api_request("PUT", "/articles/1", "k", {"a": 1})
        with self._urlopen([urllib.error.URLError("x"), ok_response({})]):
            devto_sync.api_request("PUT", "/articles/1", "k", {"a": 1})

    def test_retry_after_cap_fails_fast(self):
        with mock.patch.object(devto_sync, "MAX_RETRY_WAIT", 10.0):
            m = self._urlopen([http_error(429, {"Retry-After": "99999"})])
            with m as u:
                with self.assertRaises(urllib.error.HTTPError):
                    devto_sync.api_request("PUT", "/articles/1", "k", {"a": 1})
                self.assertEqual(u.call_count, 1)
        self.sleep.assert_not_called()

    def test_retry_after_http_date_retries(self):
        soon = datetime.now(timezone.utc) + timedelta(seconds=2)
        headers = {"Retry-After": format_datetime(soon, usegmt=True)}
        with self._urlopen([http_error(429, headers), ok_response({"id": 2})]):
            out = devto_sync.api_request("PUT", "/articles/1", "k", {"a": 1})
        self.assertEqual(out, {"id": 2})

    def test_retry_after_http_date_cap_fails_fast(self):
        far = datetime.now(timezone.utc) + timedelta(seconds=3600)
        headers = {"Retry-After": format_datetime(far, usegmt=True)}
        with mock.patch.object(devto_sync, "MAX_RETRY_WAIT", 10.0):
            m = self._urlopen([http_error(429, headers)])
            with m as u:
                with self.assertRaises(urllib.error.HTTPError):
                    devto_sync.api_request("PUT", "/articles/1", "k", {"a": 1})
                self.assertEqual(u.call_count, 1)
        self.sleep.assert_not_called()


class SiteCase(unittest.TestCase):
    def _start(self, patcher):
        mocked = patcher.start()
        self.addCleanup(patcher.stop)
        return mocked

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()
        self.content = self.root / "content" / "posts"
        self.content.mkdir(parents=True)
        self.state = self.root / ".devto.json"
        self.state.write_text('{"files": {}}')
        self._start(mock.patch.dict(os.environ, {"DEVTO_API_KEY": "k"}))
        self._start(mock.patch.object(devto_sync, "ROOT", self.root))
        self._start(mock.patch.object(devto_sync, "CONTENT_DIR", self.content))
        self._start(mock.patch.object(devto_sync, "WRITE_DELAY", 0))
        self._start(mock.patch("time.sleep"))

    def write_post(self, rel, frontmatter, body="Body.\n"):
        p = self.content / rel if not str(rel).startswith("content/") else self.root / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(f"---\n{frontmatter}\n---\n{body}")
        return p

    def run_main(self, *extra):
        argv = ["devto_sync.py", "--state", str(self.state), *extra]
        with mock.patch.object(sys, "argv", argv):
            return devto_sync.main()

    def state_files(self):
        return json.loads(self.state.read_text())["files"]


class TestMainStateMachine(SiteCase):
    def test_rename_drops_stale_path_without_unpublish(self):
        self.write_post(
            "new.md",
            "title: T\ndescription: d\ndevto_id: 7\ntags: [a]",
        )
        self.state.write_text(
            json.dumps({"files": {"content/posts/old.md": {"id": 7, "sha": "x", "url": "", "title": "T"}}})
        )
        calls = []
        with mock.patch.object(
            devto_sync, "api_request", side_effect=lambda *a, **k: calls.append(a) or {}
        ):
            rc = self.run_main()
        self.assertEqual(rc, 0)
        self.assertNotIn("content/posts/old.md", self.state_files())
        unpublishes = [
            c for c in calls if c[0] == "PUT" and c[3] == {"article": {"published": False}}
        ]
        self.assertEqual(unpublishes, [])

    def test_draft_transition_syncs_as_remote_draft(self):
        self.write_post("p.md", "title: T\ndescription: d\ndraft: true\ntags: [a]")
        self.state.write_text(
            json.dumps({"files": {"content/posts/p.md": {"id": 9, "sha": "x", "url": "", "title": "T"}}})
        )
        calls = []
        with mock.patch.object(
            devto_sync, "api_request", side_effect=lambda *a, **k: calls.append(a) or {}
        ):
            rc = self.run_main()
        self.assertEqual(rc, 0)
        self.assertEqual(len(calls), 1)
        self.assertEqual(calls[0][0], "PUT")
        self.assertEqual(calls[0][1], "/articles/9")
        article = calls[0][3]["article"]
        self.assertFalse(article["published"])
        self.assertEqual(article["title"], "[do-not-publish] T")
        entry = self.state_files()["content/posts/p.md"]
        self.assertEqual(entry["id"], 9)
        self.assertTrue(entry["draft"])
        self.assertEqual(entry["title"], "[do-not-publish] T")
        self.assertNotEqual(entry["sha"], "x")

    def test_new_local_draft_creates_remote_draft(self):
        post = self.write_post(
            "p.md", "title: T\ndescription: d\ndraft: true\ntags: [a]"
        )
        calls = []
        with mock.patch.object(
            devto_sync,
            "api_request",
            side_effect=lambda *a, **k: calls.append(a)
            or {"id": 55, "url": "https://dev.to/x"},
        ):
            rc = self.run_main()
        self.assertEqual(rc, 0)
        self.assertEqual(len(calls), 1)
        self.assertEqual(calls[0][0], "POST")
        article = calls[0][3]["article"]
        self.assertFalse(article["published"])
        self.assertEqual(article["title"], "[do-not-publish] T")
        entry = self.state_files()["content/posts/p.md"]
        self.assertEqual(entry["id"], 55)
        self.assertTrue(entry["draft"])
        self.assertIn("devto_id: 55", post.read_text())

    def test_undrafting_strips_prefix_on_next_sync(self):
        # Identical title/body/tags in both runs: only the draft flag
        # flips, so the PUT must be triggered by the sent-title change
        # alone (remote_title + sha_of(sent_title, ...)).
        self.write_post("p.md", "title: T\ndescription: d\ndraft: true\ntags: [a]")
        calls = []
        with mock.patch.object(
            devto_sync,
            "api_request",
            side_effect=lambda *a, **k: calls.append(a)
            or {"id": 55, "url": "https://dev.to/x"},
        ):
            self.assertEqual(self.run_main(), 0)
        self.assertEqual(self.state_files()["content/posts/p.md"]["title"], "[do-not-publish] T")

        self.write_post("p.md", "title: T\ndescription: d\ndraft: false\ntags: [a]")
        calls.clear()
        with mock.patch.object(
            devto_sync, "api_request", side_effect=lambda *a, **k: calls.append(a) or {}
        ):
            rc = self.run_main()
        self.assertEqual(rc, 0)
        self.assertEqual(len(calls), 1)
        self.assertEqual(calls[0][0], "PUT")
        article = calls[0][3]["article"]
        self.assertEqual(article["title"], "T")
        # Publishing on dev.to stays manual: no published field sent.
        self.assertNotIn("published", article)
        entry = self.state_files()["content/posts/p.md"]
        self.assertFalse(entry["draft"])
        self.assertEqual(entry["title"], "T")

    def test_prefixed_title_draft_flip_still_unpublishes(self):
        # Title already carries the prefix, so remote_title() is a
        # no-op across the flip; only the hashed draft flag differs.
        # The flip must still PUT published:false.
        self.write_post(
            "p.md", "title: '[do-not-publish] T'\ndescription: d\ndraft: false\ntags: [a]"
        )
        calls = []
        with mock.patch.object(
            devto_sync,
            "api_request",
            side_effect=lambda *a, **k: calls.append(a)
            or {"id": 66, "url": "https://dev.to/x"},
        ):
            self.assertEqual(self.run_main(), 0)

        self.write_post(
            "p.md", "title: '[do-not-publish] T'\ndescription: d\ndraft: true\ntags: [a]"
        )
        calls.clear()
        with mock.patch.object(
            devto_sync, "api_request", side_effect=lambda *a, **k: calls.append(a) or {}
        ):
            rc = self.run_main()
        self.assertEqual(rc, 0)
        self.assertEqual(len(calls), 1)
        self.assertEqual(calls[0][0], "PUT")
        self.assertEqual(calls[0][1], "/articles/66")
        article = calls[0][3]["article"]
        self.assertFalse(article["published"])
        self.assertEqual(article["title"], "[do-not-publish] T")
        self.assertTrue(self.state_files()["content/posts/p.md"]["draft"])

    def test_unreadable_file_pins_id(self):
        bad = self.content / "bad.md"
        bad.mkdir()
        self.state.write_text(
            json.dumps({"files": {"content/posts/bad.md": {"id": 5, "sha": "x", "url": "", "title": "T"}}})
        )
        calls = []
        with mock.patch.object(
            devto_sync, "api_request", side_effect=lambda *a, **k: calls.append(a) or {}
        ):
            rc = self.run_main()
        self.assertEqual(rc, 1)
        self.assertIn("content/posts/bad.md", self.state_files())
        self.assertEqual(calls, [])

    def test_midrun_failure_keeps_first_post(self):
        self.write_post("a.md", "title: A\ndescription: d\ntags: [a]")
        self.write_post("b.md", "title: B\ndescription: d\ntags: [a]")
        seq = [{"id": 111, "url": "https://dev.to/x"}, RuntimeError("boom")]

        def fake(*a, **k):
            r = seq.pop(0)
            if isinstance(r, Exception):
                raise r
            return r

        with mock.patch.object(devto_sync, "api_request", side_effect=fake):
            rc = self.run_main()
        self.assertEqual(rc, 1)
        files = self.state_files()
        self.assertEqual(files["content/posts/a.md"]["id"], 111)
        self.assertNotIn("content/posts/b.md", files)

    def test_cover_image_sent_on_create(self):
        post = self.write_post(
            "post/index.md",
            "title: T\ndescription: d\ntags: [a]\ncover_image: cover.png",
        )
        (post.parent / "cover.png").write_bytes(b"x")
        calls = []
        with mock.patch.object(
            devto_sync,
            "api_request",
            side_effect=lambda *a, **k: calls.append(a)
            or {"id": 42, "url": "https://dev.to/x"},
        ):
            rc = self.run_main()
        self.assertEqual(rc, 0)
        payload = calls[0][3]["article"]
        expected = f"{BASE}/posts/post/cover.png"
        self.assertEqual(payload["main_image"], expected)
        self.assertFalse(payload["published"])
        entry = self.state_files()["content/posts/post/index.md"]
        self.assertEqual(entry["main_image"], expected)

    def test_no_cover_omits_main_image(self):
        self.write_post("p.md", "title: T\ndescription: d\ntags: [a]")
        calls = []
        with mock.patch.object(
            devto_sync,
            "api_request",
            side_effect=lambda *a, **k: calls.append(a)
            or {"id": 43, "url": "https://dev.to/x"},
        ):
            rc = self.run_main()
        self.assertEqual(rc, 0)
        self.assertNotIn("main_image", calls[0][3]["article"])
        self.assertIsNone(
            self.state_files()["content/posts/p.md"]["main_image"]
        )

    def test_corrupt_state_exits_without_overwrite(self):
        self.state.write_text("{nope")
        before = self.state.read_text()
        with self.assertRaises(SystemExit) as ctx:
            devto_sync.load_state(self.state)
        self.assertNotEqual(ctx.exception.code, 0)
        self.assertEqual(self.state.read_text(), before)


if __name__ == "__main__":
    unittest.main()
