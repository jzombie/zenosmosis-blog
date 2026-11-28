---
title: "A Real Desktop Over Plain SSH (term-wm)"
date: 2026-11-28T00:00:00Z
description: "Floating windows, BSP tiling, and persistent sessions over plain SSH. Built in Rust for Linux, macOS, and Windows: no X11, no VNC, no tmux prefix chords."
tags: ["rust", "systems-design", "terminal", "ssh", "tui", "window-manager", "term-wm", "cross-platform"]
draft: true
---

> [term-wm](https://github.com/jzombie/term-wm) is the spatial terminal desktop environment for plain SSH. Written against v0.10.19-alpha, November 2026.

Every remote engineer eventually hits the same wall.

You SSH into a headless Linux box to debug a failing build, tail a daemon log, and edit a config file at the same time. If the machine is sitting across international borders (a few thousand miles and a handful of hops away), you hit an ugly trade-off immediately: either drag a sluggish VNC or X11 session over a high-latency link just to get a spatial desktop, or fall back to 1980s-era multiplexer prefix chords (`Ctrl+B` gymnastics, mouse selection that silently breaks, scrollback that vanishes when a pane closes).

Remote environments should not feel like second-class citizens.

That is why I built [term-wm](https://github.com/jzombie/term-wm): a spatial terminal desktop environment written in Rust, running natively on Linux, macOS, and Windows. It operates one level above tmux. It is a full desktop compositor for the [ANSI/VT character-cell grid](https://github.com/jzombie/term-wm-vt100), and it gives you floating windows, BSP tiling, zero-prefix input routing, and persistent multi-viewer sessions over the exact same plain SSH connection you already use.

With Rust installed, it is one command away: `cargo install term-wm`, or `cargo run --release` from a clone. Nothing to configure first.

<!-- HERO: 10-second loop. Floating window snaps into a BSP split, Ctrl+A opens the nucleo Command Palette, a .term-wm/tasks.json build launches, then the SSH client closes and reattaches. Until that lands: -->

![term-wm on Linux, floating windows over a tiled background](term-wm-0.9.28-alpha-linux.png "term-wm v0.9.28-alpha on Linux")

No X11. No Wayland. No VNC. Just a single headless daemon that keeps your workspaces and running tasks alive when your laptop lid closes, and hands them straight back to you when you reattach.

## When VNC fails across borders

Two status quos dominate life over SSH, and both lose in a different way.

**Graphical remoting** (VNC, RDP, X11 forwarding) is spatial and intuitive on a local network. Push it across international borders and the illusion collapses fast: every window drag, scroll, and keystroke fights round-trip latency and pixel-frame bandwidth, assuming your minimal cloud box even has a display server or GPU to run it on. I got tired of waiting for a remote desktop to repaint across a 3,000-mile link just to move two terminal windows around.

**Terminal multiplexers** (tmux, GNU screen) are rock solid. They persist, they are everywhere, and they cost nothing to start. They also treat the character grid as a rigid planar matrix governed by memorized chords. Your work is a flat stack of splits. It has no depth, no overlap, no z-order. And the moment an application wants a mouse, the abstraction starts leaking: you learn which keys the multiplexer eats, which keys the app inside it eats, and which combination you are supposed to hold to escape. Newer multiplexers have started adding floating windows. I have not tried them all, and from initial reviews none looked like the natural desktop experience I wanted, plus I wanted to build one.

The day-to-day version of that is juggling: parallel builds, logs, editors, and shells, all on a machine you cannot put a window on. Manageable, until it is not.

What actually breaks is rhythm. Flow stops every time an SSH pipe drops, a nested TUI app takes your mouse and hands it back wrong, or a build error scrolls off the top of a pane you already closed. None of that is a hard technical problem. It is the friction of doing real work through a screen that will not hold still.

And none of it should be necessary. Remote headless boxes are where most of the work happens, and you should not have to give up spatial ergonomics just because your only wire is SSH.

## One level above tmux: a compositor for the character grid

The shift in the mental model is small and total. tmux asks, how do I divide this rectangle? term-wm asks, what does a desktop look like when its pixels are characters?

That reframing buys four things, and each one exists to delete a specific frustration.

### Three layout modes, one engine

There are exactly three ways to arrange windows, and they sit one fuzzy search apart in the Command Palette as `Toggle Tiling` and `Toggle Monocle Mode`.

* **Floating.** Free overlap. Drag a window by its title bar, hover an edge or a corner, and a dashed ghost outline shows where it will land before you commit. Overlapping windows carry drop shadows and depth shading, all drawn in box-drawing characters.
* **Tiled.** The BSP/N-ary tree from [`term-wm-layout-engine`](https://github.com/jzombie/term-wm/tree/main/crates/term-wm-layout-engine): mathematically precise splits, balanced leaf areas, aspect-ratio rebalancing when the viewport changes shape.
* **Monocle.** One window fills the viewport while everything else stays open behind it. On a narrow viewport this engages automatically, with a touch Floating Action Button that dodges content, which is how a tablet gets a usable desktop instead of a squashed grid.

All three run on the same window tree, so switching modes rearranges the windows you already have instead of tearing the session down.

Because the engine is a pure tree transformation with no I/O, its invariants are testable the boring way: property tests via `proptest`, with shrunk regression seeds committed so a failure in CI replays deterministically. Layout correctness is not a thing you eyeball.

### Input routing with no prefix chord

The routing deserves precision, so here is exactly how it works.

`term-wm` continuously parses the PTY byte stream (through the forked [`term-wm-vt100`](https://github.com/jzombie/term-wm-vt100) parser) with a `PtyStateTracker`, and a `DirectInputTracker` turns that state into a routing decision; both live in [`term-wm-pty-engine/src/pty_state_tracker.rs`](https://github.com/jzombie/term-wm/blob/main/crates/term-wm-pty-engine/src/pty_state_tracker.rs). The decision is a snapshot with two independent dimensions:

* **Keyboard direct.** When a child app requests the alternate screen buffer or defines custom scroll margins, every keystroke passes through unfiltered: zero delay, no buffering, no interception. `vim`, `emacs`, `htop` get exactly the input they asked for.
* **Mouse capture.** Only when the app explicitly requests mouse tracking does `term-wm` yield the mouse.

The two are granted separately, which is the detail that matters. `nano` sits on the alternate screen without requesting mouse tracking, so it keeps native click-and-drag selection and wheel scrolling. `htop` requests the mouse and gets raw forwarded events. A brief toast names the transition: `Direct Input Mode (keyboard and mouse) enabled for vim`. Different windows run different apps in different modes simultaneously. You never configure it, and you never learn a chord to escape it, because `Ctrl+A` still summons the Command Palette.

Hold **Shift** (or **Option** on macOS) to force native selection even inside an app that captured the mouse.

### A daemon that outlives your terminal

One self-contained binary embeds both the window manager and a background session gateway. On first launch a detached copy of the same binary spawns itself. Your windows are drawn by the foreground process, but every workspace channel, PTY, and running task lives inside the daemon. Close the app, close the terminal, drop the SSH connection: the work keeps running.

Reattach from another machine and your workspace is exactly where you left it. Multiple viewers can attach to one workspace channel over the same connection, each carrying a per-viewer connection ID through the [`muxio`](https://github.com/jzombie/rust-muxio) RPC pipeline, so **Detach Viewer** can remove one participant without killing a single process.

Daemon endpoints are [generation-scoped](https://github.com/jzombie/term-wm/blob/main/crates/term-session-muxio-service-definitions/src/channel.rs): the `<hash8>` suffix keeps one build generation from cross-wiring IPC against another. In practice a newly installed binary will not talk to the old daemon at all, it orphans it and spawns its own, so shut the old gateway down first with Stop Gateway Daemon (it confirms with totals) before upgrading. That upgrade path should get smoother once there is an actual binary installer to manage the handoff. For a long run that must survive a local term-wm upgrade, run it under screen or tmux inside the window. Nested term-wm inside term-wm is designed with the same idea in mind, with one tradeoff: the inner instance cannot share the outer backend daemon, so it must point at a different gateway or run with `--no-session-persistence`.

The three ways out are distinct, and picking the wrong one is the only real footgun:

| Action | What ends | What survives |
| :--- | :--- | :--- |
| **Detach Viewer** | Only your viewing connection | Everything: the workspace runs headless with all windows and tasks alive; reattach anytime |
| **Exit UI** | That workspace's window-manager process, with its windows and tasks | Your other workspaces and the gateway daemon |
| **Stop Gateway Daemon** | Every workspace session, then the daemon | Nothing session-related; a fresh daemon auto-spawns next launch |

### Tasks that fail loudly

`.term-wm/tasks.json` files are discovered by walking up from the launch folder and surface as searchable entries in the `nucleo`-powered Command Palette. Each task runs in a dedicated PTY window that stays open with an explicit exit marker when it finishes, so a failed build never scrolls away or dies with its pane.

The file is JSONC, so it takes comments. Fields cover `cwd`, `env`, platform and environment gating, and `background` runs with `expected_exit_codes`. The launch folder's own name becomes the workspace name, and the Command Palette lists every workspace with live counts of open windows and running tasks, so you know where work is active before you switch.

## How it compares

Honest rows, including where term-wm loses.

| Capability | term-wm | tmux / GNU screen | VNC / RDP / X11 |
| :--- | :--- | :--- | :--- |
| Transport | Plain SSH, no display server | Plain SSH | Its own protocol; X11 forwarding over SSH |
| Window model | Floating, tiled (BSP/N-ary), and Monocle in one tree; z-order, shadows, edge snapping | Flat grid of panes and windows | Pixel desktop with true overlap |
| Input routing | Automatic, from PTY state: no prefix chords, keyboard and mouse decided independently | Manual prefix chords, `Ctrl+B` | OS-level mouse and keyboard, native by definition |
| Persistence | Embedded gateway auto-spawns; sessions survive terminal restarts and drops | Persistent, manually managed | Requires a live display server or an always-on desktop |
| Multi-viewer | Attributed per-viewer channels; evict one participant without killing PTYs | Shared sockets with permissive permissions or wrappers | One viewer per session in practice |
| Tasks | `.term-wm/tasks.json`, fuzzy palette, exit markers | Shell scripts outside the tool | Whatever the desktop environment offers |
| Dependencies | Single Rust binary on Linux, macOS, or Windows; UTF-8, truecolor recommended | Almost always preinstalled, Unix-centric on Windows | Display server, GPU or framebuffer, high bandwidth |
| Where it loses | No pixel-accurate web browser over the wire | No floating, overlap, or z-order | Heavy on headless boxes; latency under typing load |

## Under the hood

Layout calculation, rendering, PTY I/O, and IPC are decoupled so the UI thread never blocks on I/O: async work runs on separate threads and Tokio tasks, funnelling into one `crossbeam-channel` `UnifiedEventSource` that a single-threaded loop drains each frame, with a pacer targeting 60 FPS and a power profile that drops frame rate when idle.

```text
[ muxio / network IPC ] --(Tokio runtime)----+
                                             +--> [ UnifiedEventSource ] --> [ UI loop ]
[ PTYs & keyboard input ] --(OS threads)------+        (crossbeam channel)     (single &mut)
```

* [`term-wm-core`](https://github.com/jzombie/term-wm/tree/main/crates/term-wm-core): state engine, generational `WindowKey` slotmaps where a closed key is never reused, command palette, `Reaper` thread.
* [`term-wm-layout-engine`](https://github.com/jzombie/term-wm/tree/main/crates/term-wm-layout-engine): BSP and N-ary tree layout, aspect-ratio rebalancing.
* [`term-wm-pty-engine`](https://github.com/jzombie/term-wm/tree/main/crates/term-wm-pty-engine): dedicated PTY reader threads, drain-sync resize, direct-input detection.
* [`term-wm-console`](https://github.com/jzombie/term-wm/tree/main/crates/term-wm-console) / [`term-wm-render`](https://github.com/jzombie/term-wm/tree/main/crates/term-wm-render) / [`term-wm-events`](https://github.com/jzombie/term-wm/tree/main/crates/term-wm-events): Crossterm backend, `DrawPlanRenderer`, screen-space `HitboxRegistry` that routes mouse hits to the right component, input translation.
* [`term-session`](https://github.com/jzombie/term-wm/tree/main/crates/term-session) plus [`muxio`](https://github.com/jzombie/rust-muxio): detachable client/server session protocol, workspaces, sizing.
* [`term-clipboard`](https://github.com/jzombie/term-wm/tree/main/crates/term-clipboard) / [`term-sys-io`](https://github.com/jzombie/term-wm/tree/main/crates/term-sys-io): cross-platform clipboard over `arboard` and OSC 52.

Hardening is where the credibility comes from. Components render into in-memory buffers with test doubles, so layout and PTY scroll sync are verified without a terminal, including property tests for scroll sync. The test determinism policy treats flakiness as a product bug: no blind sleeps, virtual clocks for every timer, RAII drop guards on spawned daemons and PTY children, unique gateway names per run, and captured diagnostics that CI archives on failure. Coverage runs through `cargo-llvm-cov` and reports to Coveralls.

Cross-platform, stated honestly. The test matrix and Clippy run on Ubuntu, macOS, and Windows runners, so all three targets are built and exercised on every push, and the platform-specific plumbing is real rather than incidental: on Windows the gateway detaches with `CREATE_NEW_PROCESS_GROUP | DETACHED_PROCESS` and PTY children are held in a Win32 Job Object so killing a session takes the whole process tree with it, while on Unix it is plain `setsid()`. The caveat I would want stated before reading it: the nightly soak job (7 channels, 6 workloads, a 15-minute run at 02:00 UTC) covers only Ubuntu and macOS. Unix has historically been tested harder than Windows, and Windows gets the same correctness tests but fewer overnight hours.

## What building it taught me

Two lessons expensive enough to be worth writing down.

### Terminal interfaces are hard, even on top of good libraries

[Ratatui](https://github.com/ratatui/ratatui), [Crossterm](https://github.com/crossterm-rs/crossterm), and the [vt100](https://github.com/doy/vt100-rust) parser (forked as [`term-wm-vt100`](https://github.com/jzombie/term-wm-vt100)) do the genuinely hard mechanics: escape-sequence parsing, cell diffing, layout, backend plumbing. Getting all of that for free is a large head start, and it is still not the product.

What sits on top is the part nobody hands you: a z-ordered draw plan, a screen-space hitbox registry so a click at column 40 resolves to the component underneath it, frame pacing with a power profile that backs off when idle, scrollback synchronized to the PTY, line reflow on resize, drag and snap gestures expressed in character cells, a clipboard that behaves differently on every host, and an input-routing state machine that has to guess what a child app is about to ask for. Customizing beyond the library's defaults means owning essentially all of it. The embedding API I expose is still unsolidified on purpose: I would rather ship an honest alpha than freeze a shape I have not finished thinking about.

### Terminals are not just text

This one cost more than anything else here, so it is worth being precise.

A terminal is not a stream you append bytes to. It is a screen you keep in sync, and the libraries understand the difference. [`Terminal::flush`](https://docs.rs/ratatui) diffs the previous `Buffer` against the current one and hands the backend only what changed: `(col, row, cell)` triples, where a cell compares on symbol, foreground, background, modifiers, and underline color. That is cell-level, not byte-level and not strictly row-level, though contiguous changed cells on a row collapse into one cursor move and one run of characters, so on the wire it looks row-wise. The point is the ratio: changing a single character on screen costs something like twenty bytes.

The bug was a layer that quietly discarded all of that. The inner window manager emitted its ~20-byte diff correctly, and the session client one layer out repainted the entire viewport on every frame, driven by a 100 ms idle timer plus every PTY chunk that arrived. The arithmetic in [issue #400](https://github.com/jzombie/term-wm/issues/400) works out to a 50 KB/s floor with nothing changing and up to 2+ MB/s with a colored TUI on screen, and the write happened on the same thread that was draining input, so once the socket backed up, keystrokes queued behind the output backlog. What it looked like from the outside was three to five seconds between pressing a key and seeing it.

What made it genuinely confusing, a little ironic given that escaping VNC lag was the whole reason I built this, is that it behaved like weather rather than like software. Some hours it was fine. Other hours it was unusable. I was watching from roughly 3,000 miles away, over an international path whose capacity changed with the time of day, so the timing read like blame rather than cause.

The same lag showed up identically in two different clients, which is how I knew the terminal emulator was not the variable. The blue block under the pointer made the volume worse than it had to be as well: [`render_cursor_overlay`](https://github.com/jzombie/term-wm/blob/main/crates/term-wm-console/src/draw_plan_renderer.rs) repainted the single cell under the mouse on every move, so each movement was another reason to repaint the whole viewport. The byte figures in that issue were derived from the code path with the formulas written out rather than measured live, because at the time I could not restart the running process; the fix went in as [PR #406](https://github.com/jzombie/term-wm/pull/406).

The fix was small and the lesson was not. A diff is only worth what every downstream layer does with it, and rendering correctly is not the same as transmitting correctly.

## How I actually use it

I want to be clear that this is not a tool I built and abandoned in a demo folder. It is the environment I work in.

The typical shape is many editor windows open at once on one remote machine, each one a different project, floating where I want them and tiled where I do not want to think about them. Because the launch folder names the workspace, `~/src/api-server` and `~/src/ledger-worker` are separate workspaces on the same daemon, each with its own windows, its own running tasks, and its own count visible in the palette before I switch. I do not reconstruct context when I change projects; I pick a name out of a fuzzy list.

My sessions are heavy and always on, 24/7: terminals that output a lot of lines, left running for weeks between my own upgrades. As I write this I have 19 workspaces open, each with at least two windows, one with nine, around 50 windows running in total. Most workspace processes sit at 0% CPU and under 30 MB while the system idles near 90%, with hours of accumulated CPU time behind them; the few large outliers are scrollback from the highest-output terminals. Left alone, I expect it would run for months or years.

![Histogram of term-wm per-process memory](term-wm-process-memory.svg "All 31 workspace processes by memory (macOS ps RSS, November 2026): 27 of 31 sit under 30 MB, tailing to 51 MB of scrollback-heavy output. Nearly all idle at 0% CPU.")

The part that changed my habits is the second screen. I regularly connect to the same machine from a tablet, in bed, at night: flip between projects, check whether the overnight build or the agent run finished, and plan what a remote AI agent should do next while the machine is otherwise idle. A narrow viewport drops into Monocle automatically and the touch Floating Action Button appears, so the phone or tablet case is a designed path rather than a broken desktop. The terminal side of it stays up on my desktop the whole time, so nothing I start from the tablet is orphaned when I close it.

That is the actual payoff of the architecture: the desktop is not on my laptop, it is on the machine, and any screen I happen to have becomes a window onto it. Each project lives in its own complete, persistent workspace, and when I drop into it without waiting on pixel frames to cross a border, a computer 3,000 miles away stops feeling remote. It feels like it is sitting right on my desk.

## Who this is for

**Built for** engineers who live over SSH, especially across long-haul or international links where VNC turns to mud, who want spatial organization and persistence without a display server, and would rather read a Rust workspace than a YAML spec.

**Not built for** someone who just needs one local shell tab, or someone who needs a pixel-accurate web browser over the wire. Buy a VNC session for that; it is the correct tool.

## Current status and trade-offs

Worth knowing before you commit to anything: this is an alpha, but a remarkably stable one in daily use. The library API is unsolidified and changes fast. Truecolor is strongly recommended for the shading and drop shadows, though it degrades to 256-color, 16-color, and raw Linux VTs. It needs UTF-8 and a font that draws box-drawing characters. That is a deliberate constraint: modern terminal features are avoided where possible so stock terminals keep working, including Terminal.app, the stock Ubuntu terminal, Command Prompt, and PowerShell. It runs natively on Linux, macOS, and Windows, with the Unix testing caveat noted above. It is dual-licensed MIT / Apache-2.0.

One behavior deserves a warning rather than a footnote: stopping the gateway is explicit and confirms with totals first, because it terminates every workspace's PTY processes.

## Getting started

Three steps, and that is the whole setup.

1. **Install (source only for now).** There are no prebuilt binaries yet; downloadable binaries for each platform are planned. For now you need a [modern Rust toolchain](https://rustup.rs/) (Rust 1.85+ for edition 2024), then `cargo install term-wm`, or clone and `cargo run --release`.
2. **Launch over SSH.** Pass commands as arguments to see the shape of it: `term-wm -n 4 -r "vim README.md" -r "htop"` opens four windows, the first two already running what you named. `Ctrl+A` opens the Command Palette.
3. **Detach and come back.** Close the laptop. Drop the connection. Reattach from anywhere, pick the workspace out of the palette, and everything is still running.

### Not much to memorize

The design target was that you should never have to open a manual to get productive. There is exactly one chord, `Ctrl+A`, and pressing it twice sends that keystroke through to the app you are focused on, so it cannot trap you. Everything else is discovery inside the app:

* **Type English, not bindings.** The palette is fuzzy and searches command names: `monocle`, `tiling`, `new terminal`, `detach`, `stop gateway`. You do not learn an escape sequence, you start typing the thing you want.
* **The screen tells you what is possible.** A bottom panel shows up to six keybinding hints for the current context, and the palette carries a `Help` entry for the full list.
* **Mode changes announce themselves.** A toast reports `Direct Input Mode (keyboard) enabled for nano` as it happens, coalescing rapid shifts into one message, so you are never guessing which layer has your keyboard.
* **Nothing to set up first.** No config file, no daemon to start by hand, no workspace to register. The defaults are already the right ones: the launch folder becomes your workspace name, and a `.term-wm/tasks.json` in any parent directory shows up in the palette.

The mental model is that you learn one key and then read the screen. Everything past that is optional depth.

----

Start with the [repository and quick start](https://github.com/jzombie/term-wm#quick-start). If you would rather inspect the internals before running anything, the [development guide](https://github.com/jzombie/term-wm/blob/main/docs/development.md) has the crate responsibility map, the [tasks file specification](https://github.com/jzombie/term-wm/blob/main/docs/tasks.md) has the full schema, and `term-wm-layout-engine` is small enough to read in one sitting. This is the loose tie to the [Magnet Vector](/posts/8-magnet-vector/) idea: one coordinate, dense enough that a skimming human and a summarizing agent both land in the same place and can route deeper from there.
