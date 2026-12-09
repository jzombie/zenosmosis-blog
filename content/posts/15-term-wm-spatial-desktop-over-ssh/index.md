---
title: "A Floating Window Manager Over Plain SSH Without X11 or VNC (term-wm)"
date: 2026-11-28T00:00:00Z
lastmod: 2026-12-06T00:00:00Z
description: "Single-binary Rust terminal window manager with floating windows, BSP tiling, and mouse-driven multi-viewer collaboration, running natively on Windows, macOS, Linux, and raw Linux VTs."
tags: ["rust", "systems-design", "terminal", "ssh", "tui", "window-manager", "term-wm", "cross-platform", "tmux-alternative", "terminal-multiplexer"]
draft: false
devto_id: 5225127
---
> _[term-wm](https://github.com/jzombie/term-wm) is a tmux alternative with native Windows support: floating windows and persistent multi-viewer workspaces over plain SSH. Written against v0.10.19-alpha, November 2026. (Screenshot is from v0.9.28-alpha.)_

The goal is to maximize the productivity and management that can be achieved over SSH terminal interfaces.

Working over SSH all day calls for floating windows, tiling, Monocle Mode, and sessions that survive a dropped connection and transfer across devices, adapting to different screen sizes and paradigms. I built [term-wm](https://github.com/jzombie/term-wm) for exactly that: a single headless Rust binary delivering a mouse-capable, multi-viewer floating desktop, running natively on Linux, macOS, and Windows, over the same SSH connection you already use, in your terminal of choice. No X11. No Wayland. No VNC. Persistent workspaces also give autonomous coding agents a place to live: an agent TUI keeps running in its own window whether you are attached or not.

I leave it running 24/7 with 15+ workspaces and 30+ windows as my daily working load.

Run it on a headless box or inside a container and it feels like a GUI, with no display server on the remote end and no heavy GUI client on yours. On your end, a terminal with mouse support gets you the most out of it.

![term-wm on Linux, floating windows over a tiled background](term-wm-0.9.28-alpha-linux.png "term-wm v0.9.28-alpha on Linux")

Structurally, it is distinct in four ways:

- Single headless Rust binary.
- Spatial, mouse-capable, multi-viewer collaborative desktop entirely over plain SSH.
- No X11, no VNC, and no heavy GUI client.
- Native on Windows, macOS, Linux, and raw Linux virtual terminals (the TTYs available before any desktop environment boots).

## Why SSH Workflows Still Force a Bad Tradeoff {#why-build-this}

Terminal multiplexers exist, and a pixel desktop over VNC works until the link gets slow.

If your daily driver is Windows, tmux was never really an option without a compatibility layer. `term-wm` is a single native binary on Windows, macOS, and Linux, down to raw Linux virtual terminals (the text consoles available before any desktop environment boots).

I wanted neither a new workflow to learn nor a display server to feed.

There is also the smaller tax: losing the mental layout of logs, editors, and shells when Wi-Fi drops, or fighting prefix key-chords when you just want to drag a window out of the way.

The desktop concepts you already know, floating windows and all, inside the terminal you already live in. `term-wm` is a desktop compositor over the ANSI cell grid: it composites window borders, title bars, and overlapping application buffers directly into the character cells, so it works over plain SSH, with no display server on either end.

## One Window Tree Across Floating, Tiled, and Tablet Screens {#how-it-works}

Three modes share one window tree.

- **Floating windows** drag by their headers, snap to edges with a solid green preview, carry drop shadows drawn in box-drawing characters, and offer close, maximize, and minimize controls in the header.
- **Tiled Mode** splits the same tree with BSP layout that rebalances when the viewport changes shape.
- **Monocle Mode** fills the viewport with one window and engages automatically on narrow screens, which is how a tablet gets a usable desktop.

The transition between modes is typically automatic, and overridable. Dragging a window while in Tiled Mode will float it, and moving to a small screen will automatically switch to Monocle Mode.

> _The switches are workspace independent, so for certain workspaces you may want to force Monocle Mode to stay active regardless of screen size, and you can easily configure that by opening the Command Palette, typing "Mon" and toggling the current Monocle Mode setting._

![Three layout modes on the same window tree: floating overlap, BSP tiling, and Monocle](term-wm-layout-modes.svg "Floating, BSP tiled, and Monocle views of the same three windows.")

## Zero-Config Input Routing Straight From the PTY Byte Stream

Each window is its own PTY sized to the window, so the app thinks it owns a fullscreen terminal, down to `term-wm` answering its cursor-position probes itself.

`term-wm` reads each app's requests straight out of the PTY byte stream and grants keyboard and mouse independently: alt-screen or scroll-margin sequences route keys direct, mouse-tracking sequences hand over the mouse. `vim` gets keys, `htop` gets the mouse, `nano` and `edit` (Windows) keep native click-and-drag selection while their keys go direct. You never configure it. The tracker behind this is `DirectInputTracker`, and recent work cut pointer lag further: [PR #406](https://github.com/jzombie/term-wm/pull/406) coalesces mouse bursts so only the latest position in each burst is dispatched, and remote sessions now send only changed screen rows instead of repainting the whole viewport on every frame.

One hotkey, `Ctrl+A`, opens a Command Palette resembling an OS menu, with every window and command a fuzzy search away; pressing it twice passes it through to the focused window, so it cannot trap you.

![Input routing as two independent dimensions: alternate screen and mouse tracking](term-wm-input-routing.svg "Keyboard directness and mouse capture are decided separately, so nano, vim, and htop each get what they asked for.")

## Surviving Dropped Connections (and Pinning Project Tasks)

The `term-wm` binary also embeds a background session gateway.

Closing the terminal or dropping the SSH connection leaves every workspace running, and reattaching restores it exactly. Whatever directory you launch from becomes the workspace name, and launching from anywhere else lists every workspace you have running, so you pick one out of the Command Palette instead of rebuilding context. The three ways out do what they say: `Detach Viewer` cuts one viewing connection, `Exit UI` ends one workspace, and `Stop Gateway` ends every session (it confirms with totals first, because that one kills PTYs). Multiple viewers can attach to the same workspace over SSH with attributed input, so detaching one viewer never disturbs the rest.

`.term-wm/tasks.json` files act as a quick-access list: any build, test run, or watcher in a parent directory pins to the top of the Command Palette, and each task runs in its own PTY window with an exit marker so a failed build stays visible instead of scrolling away.

## Try It {#running-it}

Install is from [source](https://github.com/jzombie/term-wm) for now (prebuilt binaries are planned), so it needs a [modern Rust toolchain](https://rustup.rs/) (1.85+ for edition 2024).

Tested on Terminal.app (macOS), Command Prompt and PowerShell (Windows), xfce4-terminal (Linux), and inside Visual Studio Code and Zed terminal panels.

```sh
cargo install term-wm
term-wm            # two terminals by default; Ctrl+A for everything else
term-wm --no-session-persistence   # no daemon: closing the terminal ends the session

# four windows, the first two already running vim and htop:
term-wm -n 4 -r "vim README.md" -r "htop"
```

Close the laptop. Drop the connection. Reattach from anywhere, pick the workspace out of the Command Palette, and everything is still running.

## Alpha Boundaries, Upgrade Gotchas, and What's Next {#status-and-caveats}

This is an alpha, stable in daily use. It is modularized into subcrates including `term-wm-core` and `term-wm-sys-ui-components`, with coverage tracked on [Coveralls](https://coveralls.io/github/jzombie/term-wm?branch=main) (86.3% across 63,979 lines at last count). Underneath, the compositor reuses my Rust stack primitives: [`muxio`](https://github.com/jzombie/rust-muxio) for multiplexed transport, [`oxdock`](https://github.com/jzombie/rust-oxdock), and [`line-ending`](https://github.com/jzombie/rust-line-ending).

It runs on Linux, macOS, and Windows, with the caveat that overnight soak testing covers Ubuntu and macOS only. Dual-licensed MIT / Apache-2.0.

Upgrading it currently takes care: each build generation gets its own daemon endpoint, so a new binary cannot see the old daemon's sessions. Stop the old daemon first (`term-wm --stop-daemon -f`, or Stop Gateway Daemon from the Command Palette), then switch builds, or live sessions get orphaned. _This should be more automatic once a proper installer is written for it._

It wants UTF-8 and a font that draws box-drawing characters, with truecolor recommended for the shading. From a GUI terminal that is usually covered by your platform; it only matters on minimal terminals like the raw Linux console.

Start with the [repository and quick start](https://github.com/jzombie/term-wm#quick-start). The [development guide](https://github.com/jzombie/term-wm/blob/main/docs/development.md) has the crate map, and the [tasks file specification](https://github.com/jzombie/term-wm/blob/main/docs/tasks.md) has the full schema.
