---
title: "Why I Built a Spatial Desktop Compositor for Plain SSH (term-wm)"
date: 2026-11-28T00:00:00Z
description: "term-wm is a cross-platform spatial terminal desktop in Rust: floating, tiled, and monocle layouts plus persistent multi-viewer sessions over the plain SSH connection you already use."
tags: ["rust", "systems-design", "terminal", "ssh", "tui", "window-manager", "term-wm", "cross-platform", "magnet-vector"]
draft: true
---

> _Written at v0.10.19-alpha. `term-wm` is early and moving fast; where a detail is version-specific I say so._

Every remote engineer eventually hits the same wall.

You SSH into a headless Linux box to debug a failing build, tail a daemon log, and edit a config file at the same time. Suddenly you are forced into an ugly trade-off: either wrestle with 1980s-era multiplexer prefix chords (`Ctrl+B` gymnastics, mouse selection that silently breaks, scrollback that vanishes when a pane closes), or drag a laggy VNC or X11 tunnel across the wire just to get a spatial desktop.

Remote environments should not feel like second-class citizens.

That is why I built [term-wm](https://github.com/jzombie/term-wm): a spatial terminal desktop environment written in Rust, running natively on Linux, macOS, and Windows. It operates one level above tmux. It is a full desktop compositor for the [ANSI/VT character-cell grid](https://github.com/jzombie/term-wm-vt100), and it gives you floating windows, BSP tiling, zero-prefix input routing, and persistent multi-viewer sessions over the exact same plain SSH connection you already use.

It is one command away, and the first launch is already configured: `cargo install term-wm`, or `cargo run --release` from a clone. You get two windows and a background gateway without writing anything.

<!-- HERO: 10-second loop. Floating window snaps into a BSP split, Ctrl+A opens the nucleo Command Palette, a .term-wm/tasks.json build launches, then the SSH client closes and reattaches. Until that lands: -->

![term-wm on Linux, floating windows over a tiled background](https://github.com/jzombie/live-assets/blob/main/term-wm-0.9.28-alpha-linux.png?raw=true "term-wm v0.9.28-alpha on Linux")

No X11. No Wayland. No VNC. Just a single headless daemon that keeps your workspaces and running tasks alive when your laptop lid closes, and hands them straight back to you when you reattach.

## The false choice of remote work

Two status quos dominate life over SSH, and both lose in a different way.

**Terminal multiplexers** (tmux, GNU screen) are rock solid. They persist, they are everywhere, and they cost nothing to start. They also treat the character grid as a rigid planar matrix governed by memorized chords. Your work is a flat stack of splits. It has no depth, no overlap, no z-order. And the moment an application wants a mouse, the abstraction starts leaking: you learn which keys the multiplexer eats, which keys the app inside it eats, and which combination you are supposed to hold to escape.

**Graphical remoting** (VNC, RDP, X11 forwarding) is spatial and intuitive, and it is also heavy, laggy, and frequently impossible on a minimal cloud box with no display server, no GPU, and a 30-megabit link.

The external problem is management: parallel builds, logs, editors, and shells, all on a machine you cannot put a window on. The internal problem is the one that actually decides adoption. You feel clumsy and interrupted. Flow breaks every time an SSH pipe drops, a nested TUI app hijacks your mouse, or a build error scrolls off the top of a pane you already closed.

The philosophical problem is simpler than either: remote headless environments should not be second-class. You should not have to give up spatial ergonomics just because your only wire is SSH.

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

This is the part no other tool describes precisely, so it is worth being exact.

`term-wm` continuously parses the PTY byte stream (through the forked [`term-wm-vt100`](https://github.com/jzombie/term-wm-vt100) parser) with a `PtyStateTracker`, and a `DirectInputTracker` turns that state into a routing decision; both live in [`term-wm-pty-engine/src/pty_state_tracker.rs`](https://github.com/jzombie/term-wm/blob/main/crates/term-wm-pty-engine/src/pty_state_tracker.rs). The decision is a snapshot with two independent dimensions:

* **Keyboard direct.** When a child app requests the alternate screen buffer or defines custom scroll margins, every keystroke passes through unfiltered: zero delay, no buffering, no interception. `vim`, `emacs`, `htop` get exactly the input they asked for.
* **Mouse capture.** Only when the app explicitly requests mouse tracking does `term-wm` yield the mouse.

The two are granted separately, which is the detail that matters. `nano` sits on the alternate screen without requesting mouse tracking, so it keeps native click-and-drag selection and wheel scrolling. `htop` requests the mouse and gets raw forwarded events. A brief toast names the transition: `Direct Input Mode (keyboard and mouse) enabled for vim`. Different windows run different apps in different modes simultaneously. You never configure it, and you never learn a chord to escape it, because `Ctrl+A` still summons the Command Palette.

Hold **Shift** (or **Option** on macOS) to force native selection even inside an app that captured the mouse.

### A daemon that outlives your terminal

One self-contained binary embeds both the window manager and a background session gateway. On first launch a detached copy of the same binary spawns itself. Your windows are drawn by the foreground process, but every workspace channel, PTY, and running task lives inside the daemon. Close the app, close the terminal, drop the SSH connection: the work keeps running.

Reattach from another machine and your workspace is exactly where you left it. Multiple viewers can attach to one workspace channel over the same connection, each carrying a per-viewer connection ID through the [`muxio`](https://github.com/jzombie/rust-muxio) RPC pipeline, so **Detach Viewer** can remove one participant without killing a single process.

Daemon endpoints are [generation-scoped](https://github.com/jzombie/term-wm/blob/main/crates/term-session-muxio-service-definitions/src/channel.rs): the `<hash8>` suffix is a compile-time identity, so a freshly built binary can never cross-wire IPC against a daemon from an older build. Upgrade becomes a deliberate, safe operation instead of a slot machine.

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
| Where it loses | No pixel-parallel web browser over the wire | No floating, overlap, or z-order | Heavy on headless boxes; latency under typing load |

## Under the hood

The workspace is split so that layout math, PTY I/O, rendering, and IPC never touch each other directly. Layout calculation, rendering, and PTY I/O are decoupled so the UI thread never blocks on I/O: async work runs on separate threads and Tokio tasks, funnelling into one `crossbeam-channel` `UnifiedEventSource` that a single-threaded loop drains each frame, with a pacer targeting 60 FPS and a power profile that drops frame rate when idle.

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

What made it genuinely confusing is that it behaved like weather rather than like software. Fine some hours, unusable at others, watched from roughly 3,000 miles away over a path whose capacity changed with the time of day, and showing up identically in two different clients, which is how I knew the terminal emulator was not the variable. The blue block under the pointer made the volume worse than it had to be as well: [`render_cursor_overlay`](https://github.com/jzombie/term-wm/blob/main/crates/term-wm-console/src/draw_plan_renderer.rs) repainted the single cell under the mouse on every move, so each movement was another reason to repaint the whole viewport. The byte figures in that issue were derived from the code path with the formulas written out rather than measured live, because at the time I could not restart the running process; the fix went in as [PR #406](https://github.com/jzombie/term-wm/pull/406).

The fix was small and the lesson was not. A diff is only worth what every downstream layer does with it, and rendering correctly is not the same as transmitting correctly.

## How I actually use it

I want to be clear that this is not a tool I built and abandoned in a demo folder. It is the environment I work in.

The typical shape is many editor windows open at once on one remote machine, each one a different project, floating where I want them and tiled where I do not want to think about them. Because the launch folder names the workspace, `~/src/api-server` and `~/src/ledger-worker` are separate workspaces on the same daemon, each with its own windows, its own running tasks, and its own count visible in the palette before I switch. I do not reconstruct context when I change projects; I pick a name out of a fuzzy list.

The part that changed my habits is the second screen. I regularly connect to the same machine from a tablet, in bed, at night: flip between projects, check whether the overnight build or the agent run finished, and plan what a remote AI agent should do next while the machine is otherwise idle. A narrow viewport drops into Monocle automatically and the touch Floating Action Button appears, so the phone or tablet case is a designed path rather than a broken desktop. The terminal side of it stays up on my desktop the whole time, so nothing I start from the tablet is orphaned when I close it.

That is the actual payoff of the architecture: the desktop is not on my laptop, it is on the machine, and any screen I happen to have becomes a window onto it.

## Getting started

Three steps, and none of them is a configuration file.

1. **Install.** `cargo install term-wm`, or clone and `cargo run --release`. Rust 1.85+, edition 2024, no extra toolchain.
2. **Launch over SSH.** `term-wm` opens a `default` workspace with two windows and auto-spawns its gateway. Pass commands as arguments: `term-wm -n 4 -r "vim -l" -r "htop"`. Hit `Ctrl+A` for the Command Palette.
3. **Detach and come back.** Close the laptop. Drop the connection. Reattach from anywhere, pick the workspace out of the palette, and everything is still running.

### Nothing to memorize

The design target was that you should never have to open a manual to get productive. There is exactly one chord, `Ctrl+A`, and pressing it twice sends that keystroke through to the app you are focused on, so it cannot trap you. Everything else is discovery inside the app:

* **Type English, not bindings.** The palette is fuzzy and searches command names: `monocle`, `tiling`, `new terminal`, `detach`, `stop gateway`. You do not learn an escape sequence, you start typing the thing you want.
* **The screen tells you what is possible.** A bottom panel shows up to six keybinding hints for the current context, and the palette carries a `Help` entry for the full list.
* **Mode changes announce themselves.** A toast reports `Direct Input Mode (keyboard) enabled for nano` as it happens, coalescing rapid shifts into one message, so you are never guessing which layer has your keyboard.
* **The first run is already correct.** Two windows, a gateway spawned for you, the folder name as your workspace, any `.term-wm/tasks.json` found by walking upward from where you launched. There is no config file you are expected to write before the thing is useful.

The mental model is that you learn one key and then read the screen. Everything past that is optional depth.

### The agreement

What the post will not pretend: this is an alpha (`0.10.19-alpha` at writing), the library API is unsolidified and changes fast, and truecolor is strongly recommended for the shading and drop shadows, though it degrades to 256-color, 16-color, and raw Linux VTs. It needs UTF-8 and a font that draws box-drawing characters. It runs natively on Linux, macOS, and Windows, with the Unix testing caveat noted above. It is dual-licensed MIT / Apache-2.0. Stopping the daemon is explicit and warns you with totals first, because it terminates every workspace's PTY processes.

### Who this is for

**Built for** engineers who live over SSH and care about latency, want spatial organization and persistence without a display server, and would rather read a Rust workspace than a YAML spec.

**Not built for** someone who just needs one local shell tab, or someone who needs a pixel-accurate web browser over the wire. Buy a VNC session for that; it is the correct tool.

## Where it lands

Before: six SSH tabs, forgotten tmux bindings, mouse capture fights in vim and nano, running processes lost the moment the connection drops.

After: one calm spatial ANSI/VT desktop over plain SSH. Floating, tiled, and Monocle layouts in one tree, a fuzzy command palette, a persistent multi-viewer daemon, and input routing that gets out of your way by itself.

The one-liner, if you want it: most remote engineers are stuck choosing between cryptic multiplexers and laggy remote desktops. [term-wm](https://github.com/jzombie/term-wm) is a spatial terminal desktop environment in Rust that gives you floating windows, BSP tiling, and persistent multi-viewer sessions over plain SSH, so your remote workspace finally feels like home.

Start with the [repository and quick start](https://github.com/jzombie/term-wm#quick-start). If you would rather inspect the internals before running anything, the [development guide](https://github.com/jzombie/term-wm/blob/main/docs/development.md) has the crate responsibility map, the [tasks file specification](https://github.com/jzombie/term-wm/blob/main/docs/tasks.md) has the full schema, and `term-wm-layout-engine` is small enough to read in one sitting. This is the loose tie to the [Magnet Vector](/posts/8-magnet-vector/) idea: one coordinate, dense enough that a skimming human and a summarizing agent both land in the same place and can route deeper from there.
