---
title: "A Real Desktop Over Plain SSH (term-wm)"
date: 2026-11-28T00:00:00Z
description: "Floating windows, BSP tiling, and persistent sessions over plain SSH. Built in Rust for Linux, macOS, and Windows: no X11, no VNC."
tags: ["rust", "systems-design", "terminal", "ssh", "tui", "window-manager", "term-wm", "cross-platform"]
draft: false
---

> _[term-wm](https://github.com/jzombie/term-wm) is a spatial terminal desktop environment for plain SSH. Written against v0.10.19-alpha, November 2026._

You want your remote machine to feel like it is sitting on your desk.

If you work over SSH all day, you want floating windows, tiling, and sessions that survive a dropped connection, without running VNC or X11. I built [term-wm](https://github.com/jzombie/term-wm) for exactly that: a terminal desktop compositor written in Rust, running natively on Linux, macOS, and Windows, over the same SSH connection you already use, in your terminal of choice.

I actively use it on Terminal.app (macOS), Command Prompt & PowerShell (Windows), and xfce4-terminal (Linux), and it also works great inside of Visual Studio Code and Zed IDEs in their own terminal environments.

Run it on a headless box or inside a container and it feels like a GUI, with no display server on the remote end. On your end, a terminal with mouse support gets you the most out of it.

![term-wm on Linux, floating windows over a tiled background](term-wm-0.9.28-alpha-linux.png "term-wm v0.9.28-alpha on Linux")

## Why build this?

Terminal multiplexers exist, and a pixel desktop over VNC works until the link gets slow.

I wanted neither a new workflow to learn nor a display server to feed.

The desktop concepts I already know, floating windows and all, inside the terminal I already live in. `term-wm` draws overlapping windows in the character-cell grid itself, so it works over plain SSH. No X11. No Wayland. No VNC.

## How it works

Three modes share one window tree.

- **Floating windows** drag by their headers, snap to edges with a solid green preview, carry drop shadows drawn in box-drawing characters, and offer close, maximize, and minimize controls in the header.
- **Tiled Mode** splits the same tree with BSP layout that rebalances when the viewport changes shape.
- **Monocle Mode** fills the viewport with one window and engages automatically on narrow screens, which is how a tablet gets a usable desktop.

The transition between modes is typically automatic, and overridable.  Dragging a window while in Tiled Mode will float it, and moving to a small screen will automatically switch to Monocle Mode.

> _The switches are workspace independent, so certain workspaces you may have a workflow where you want to force Monocle Mode to stay active regardless of the screen size, and you can easily configure that by opening the Command Palette, typing "Mon" and toggling the current Monocle Mode setting._

![Three layout modes on the same window tree: floating overlap, BSP tiling, and Monocle](term-wm-layout-modes.svg "Floating, BSP tiled, and Monocle views of the same three windows.")

Each window is its own PTY sized to the window, so the app thinks it owns a fullscreen terminal, down to `term-wm` answering its cursor-position probes itself.

`term-wm` watches what each app asks for and grants keyboard and mouse independently: alternate screen or scroll margins gets raw keys, a mouse-tracking request gets the mouse. It reads the requests straight out of the PTY byte stream: alt-screen and scroll-margin sequences route the keyboard direct, mouse-tracking sequences hand over the mouse. `vim` gets keys, `htop` gets the mouse, `nano` and `edit` (Windows) keep native click-and-drag selection while their keys go direct. You never configure it.

One hotkey, `Ctrl+A`, opens a Command Palette resembling an OS menu, with every window and command a fuzzy search away; pressing it twice passes it through to the focused window, so it cannot trap you.

![Input routing as two independent dimensions: alternate screen and mouse tracking](term-wm-input-routing.svg "Keyboard directness and mouse capture are decided separately, so nano, vim, and htop each get what they asked for.")

The `term-wm` binary also embeds a background session gateway.

Closing the terminal or dropping the SSH connection leaves every workspace running, and reattaching restores it exactly. Whatever directory you launch from becomes the workspace name, and launching from anywhere else lists every workspace you have running, so you pick one out of the Command Palette instead of rebuilding context. The three ways out do what they say: `Detach Viewer` cuts one viewing connection, `Exit UI` ends one workspace, and `Stop Gateway` ends every session (it confirms with totals first, because that one kills PTYs).

`.term-wm/tasks.json` files act as a quick-access list: any build, test run, or watcher in a parent directory pins to the top of the Command Palette, and each task runs in its own PTY window with an exit marker so a failed build stays visible instead of scrolling away.

## Running it

Install is from [source](https://github.com/jzombie/term-wm) for now (prebuilt binaries are planned), so it needs a [modern Rust toolchain](https://rustup.rs/) (1.85+ for edition 2024).

```sh
cargo install term-wm
term-wm            # two terminals by default; Ctrl+A for everything else
term-wm --no-session-persistence   # no daemon: closing the terminal ends the session

# four windows, the first two already running vim and htop:
term-wm -n 4 -r "vim README.md" -r "htop"
```

Close the laptop. Drop the connection. Reattach from anywhere, pick the workspace out of the Command Palette, and everything is still running.

## Status and caveats

This is an alpha, stable in daily use (I leave it running 24/7 and typically run more than 15 workspaces and 30+ windows in all).

It runs on Linux, macOS, and Windows, with the caveat that overnight soak testing covers Ubuntu and macOS only. Dual-licensed MIT / Apache-2.0.

Upgrading it currently takes care: each build generation gets its own daemon endpoint, so a new binary cannot see the old daemon's sessions. Stop the old daemon first (`term-wm --stop-daemon -f`, or Stop Gateway Daemon from the Command Palette), then switch builds, or live sessions get orphaned. _This should be more automatic once a proper installer is written for it._

It wants UTF-8 and a font that draws box-drawing characters, with truecolor recommended for the shading. From a GUI terminal that is usually covered by your platform; it only matters on minimal terminals like the raw Linux console.

Start with the [repository and quick start](https://github.com/jzombie/term-wm#quick-start). The [development guide](https://github.com/jzombie/term-wm/blob/main/docs/development.md) has the crate map, and the [tasks file specification](https://github.com/jzombie/term-wm/blob/main/docs/tasks.md) has the full schema.
