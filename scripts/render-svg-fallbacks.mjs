#!/usr/bin/env node
// Render .png fallbacks for relative .svg image refs in content/posts.
// dev.to strips remote SVGs; the sync rewrites .svg to a committed .png
// sibling when one exists. This script creates/refreshes those siblings
// so no manual export is ever needed.
//
// Scans markdown image targets outside fenced code blocks, resolves them
// against the post directory, and renders PNGs at SVG_FALLBACK_WIDTH
// (default 1520) whenever the PNG is missing or the SVG content hash
// changed. Hashes live in the committed .svg-fallbacks.json manifest,
// which is deterministic across fresh checkouts (git drops mtimes).
//
// Usage: npm run render-svg   (or: node scripts/render-svg-fallbacks.mjs)

import { createHash } from "node:crypto";
import { readdir, readFile, writeFile } from "node:fs/promises";
import { dirname, join, relative, resolve, sep } from "node:path";
import { fileURLToPath } from "node:url";
import { Resvg } from "@resvg/resvg-js";

const ROOT = resolve(dirname(fileURLToPath(import.meta.url)), "..");
const POSTS = join(ROOT, "content", "posts");
const MANIFEST = join(ROOT, ".svg-fallbacks.json");
const WIDTH = Number(process.env.SVG_FALLBACK_WIDTH || "1520");
const IMAGE_RE = /!\[[^\]]*\]\(([^)\s]+)[^)]*\)/g;
const FENCE_RE = /^\s*(`{3,}|~{3,})/;

async function* walk(dir) {
  for (const e of await readdir(dir, { withFileTypes: true })) {
    const p = join(dir, e.name);
    if (e.isDirectory()) yield* walk(p);
    else if (e.name.endsWith(".md")) yield p;
  }
}

function stripFences(text) {
  const out = [];
  let fenced = false;
  let mark = "";
  let fenceLen = 0;
  for (const line of text.split("\n")) {
    const m = line.match(FENCE_RE);
    if (m) {
      if (!fenced) {
        fenced = true;
        mark = m[1][0];
        fenceLen = m[1].length;
      } else if (
        m[1][0] === mark &&
        m[1].length >= fenceLen &&
        line.slice(m[0].length).trim() === ""
      ) {
        fenced = false;
      }
      continue;
    }
    if (!fenced) out.push(line);
  }
  return out.join("\n");
}

function svgTargets(prose) {
  const found = new Set();
  for (const m of prose.matchAll(IMAGE_RE)) {
    const t = m[1];
    if (t.startsWith("#") || t.startsWith("data:")) continue;
    if (/^(https?:)?\/\//.test(t)) continue;
    const path = t.split("?", 1)[0].split("#", 1)[0];
    if (!path.toLowerCase().endsWith(".svg") || path.startsWith("/")) continue;
    found.add(path);
  }
  return found;
}

function digest(svgBytes) {
  return createHash("sha256").update(svgBytes).update(`:${WIDTH}`).digest("hex");
}

async function loadManifest() {
  try {
    const raw = await readFile(MANIFEST, "utf8");
    const data = JSON.parse(raw);
    if (data && typeof data === "object" && data.files) return data.files;
  } catch {
    // Missing or corrupt: rebuild from scratch below.
  }
  return {};
}

let created = 0;
let fresh = 0;
const manifest = await loadManifest();
const seen = new Set();
for await (const md of walk(POSTS)) {
  const dir = dirname(md);
  const text = await readFile(md, "utf8");
  for (const target of svgTargets(stripFences(text))) {
    const svgPath = resolve(dir, target.split("?", 1)[0].split("#", 1)[0]);
    if (svgPath !== POSTS && !svgPath.startsWith(POSTS + sep)) {
      console.warn(`escaping reference skipped: ${target} (in ${md})`);
      continue;
    }
    const pngPath = svgPath.replace(/\.svg$/i, ".png");
    const rel = relative(ROOT, svgPath).split(sep).join("/");
    seen.add(rel);
    let svgBytes;
    try {
      svgBytes = await readFile(svgPath);
    } catch {
      console.warn(`missing svg: ${svgPath} (referenced by ${md})`);
      continue;
    }
    const hash = digest(svgBytes);
    if (manifest[rel] === hash) {
      try {
        await readFile(pngPath);
        fresh++;
        continue;
      } catch {
        // Manifest claims fresh but PNG absent: render below.
      }
    }
    const png = new Resvg(svgBytes, { fitTo: { mode: "width", value: WIDTH } })
      .render()
      .asPng();
    await writeFile(pngPath, png);
    manifest[rel] = hash;
    created++;
    console.log(`rendered ${pngPath} (${png.length} bytes)`);
  }
}
// Drop entries for SVGs no longer referenced.
for (const key of Object.keys(manifest)) {
  if (!seen.has(key)) delete manifest[key];
}
await writeFile(
  MANIFEST,
  JSON.stringify(
    {
      version: 1,
      width: WIDTH,
      files: Object.fromEntries(
        Object.entries(manifest).sort(([a], [b]) => a.localeCompare(b)),
      ),
    },
    null,
    2,
  ) + "\n",
);
console.log(`done: rendered=${created} fresh=${fresh}`);
