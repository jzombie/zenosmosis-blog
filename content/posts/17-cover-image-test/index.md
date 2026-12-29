---
title: "Cover Image Test Draft"
date: 2026-12-28T00:00:00Z
description: "A throwaway draft for testing the cover_image hero, social cards, feeds, and dev.to draft sync."
tags: ["testing", "hugo", "devto"]
draft: true
cover_image: cover.png
cover_image_alt: "Flat geometric test cover: coral sun over layered teal mountains on a navy dotted background"
devto_id: 5400005
---
This post exists to be tested, not read. It is a leaf bundle with a `cover_image` pointing at `cover.png`, a flat geometric 1200 by 630 test image drawn for this purpose. Everything this draft exercises is listed below.

## What to check on the blog

Run Hugo locally with drafts enabled (for example `hugo server -D`) and open this post:

- The cover renders once, as the hero figure below the header.
- Clicking the hero opens the original 1200 by 630 PNG. Nothing should be upscaled to a larger size.
- The page source shows `og:image` pointing at `cover.png`, with width 1200, height 630, and the alt text from the frontmatter.
- After flipping `draft` to `false` and deploying, the same image shows up in the RSS feed as media content and as an enclosure with a byte length, in the Atom enclosure link, and as the JSON Feed `image` field.

### Why the body does not embed the cover

The cover is deliberately not repeated as an image in the body. Embedding the same file at the top of the post would make it appear twice on dev.to: once as the article cover and once as a body image. The frontmatter field alone drives the hero, the social card, the feeds, and the syndication cover.

## What to check on dev.to

While this post stays a draft, the next sync should create or update a dev.to draft titled "[do-not-publish] Cover Image Test Draft", with this image as its cover. The blog title itself stays unprefixed. After flipping `draft` to `false`, the next sync strips the prefix and sends the clean title, while publishing on dev.to remains a manual step.

One known caveat while testing: the production Hugo build excludes drafts, so this post and its bundle image are not deployed until the draft flag comes off. The dev.to preview can therefore show a broken image URL until then, even though the sync itself works. Use a local drafts enabled build to preview the hero before publishing.

## Heading hierarchy check

### A nested subsection

This subsection sits under a top level section, so the table of contents should nest it instead of listing it flat. That is the whole point of this throwaway post: once the checks above pass, delete the bundle or repurpose it as a real article.
