---
title: "QEMU 11.2.0 Portable Builds Are Live on lab-qemu-portable (and in windows-headless 0.4.0-alpha)"
date: 2027-01-01T00:00:00Z
description: "Extract-and-run QEMU 11.2.0 archives for Linux (x64/ARM64), macOS (Apple Silicon), and Windows (x64/ARM64) are live under qemu-v11.2.0 with SHA-256 verification, and windows-headless 0.4.0-alpha is released against the new pins."
tags: ["qemu", "virtualization", "windows-headless", "wimlib", "virtio", "windows", "macos", "linux", "ci-cd", "automation"]
draft: false
cover_image: cover.png
cover_image_alt: "Cover graphic displaying the QEMU mascot logo beside a terminal window verifying QEMU emulator version 11.2.0 from lab-qemu-portable and an active SSH PowerShell session into a headless Windows 11 guest."
devto_id: 5435063
---
> Portable **QEMU 11.2.0** builds are live on [lab-qemu-portable](https://github.com/jzombie/lab-qemu-portable) across five host legs, with refreshed **wimlib**/**virtio-win** pins. [windows-headless](https://github.com/jzombie/windows-headless) `0.4.0-alpha` is [released on crates.io](https://crates.io/crates/windows-headless) against them, proven on macOS/Linux.

Getting QEMU 11.2.0 onto a machine without Homebrew, MSYS2, or an admin installer shouldn't require building from source. `lab-qemu-portable` now publishes extract-and-run `qemu-v11.2.0` archives across five host legs, with the early-11.2 x86_64 UEFI regression already caught and patched in CI. New here? The [lab-qemu-portable README](https://github.com/jzombie/lab-qemu-portable#downloads) has the live filename matrix, verification, and layout (background in the [GA announcement](/posts/10-lab-qemu-portable-ga/)).

## Current release pins

| Stream | Latest tag | What's inside |
|---|---|---|
| QEMU | `qemu-v11.2.0` | Host-arch emulator + `qemu-img` + firmware (SeaBIOS, EDK2, vgabios), 5 legs |
| wimlib | `wimlib-v1.14.5-67` | `wimlib-imagex` + libs (4 legs; no Windows ARM64) |
| virtio-win | `drivers-20261228` | SHA-256 verified mirror of Fedora `stable-virtio` (`virtio-win.iso`) |

Legs: Linux `x86_64`/`aarch64`, macOS Apple Silicon, Windows x64 (`UCRT64`), Windows ARM64 (`CLANGARM64`), named `qemu-portable-<os>-<arch>[-<env>]-<ver>.{zip,tar.xz,tar.gz}`.

Each release passes `smoke-qemu.sh`: version, accelerators (KVM, HVF, WHPX, TCG fallback), `qemu-img`, firmware, headless TCG probe, live VNC/RFB handshake. Tags never move; rebuilds take `qemu-v11.2.0-<run>`.

Early 11.2 builds broke x86_64 UEFI boot: upstream dropped 32-bit EDK2 firmware, but x86_64 descriptors still reference `edk2-i386-vars.fd` as NVRAM template. The fix backfills `edk2-i386-vars.fd` from `qemu-v11.1.4`, landed in the tagged commit, so published archives ship working. Smoke tests now fail closed on missing firmware and probe EDK2 CODE/VARS on x86_64, beyond SeaBIOS.

## What matters in QEMU 11.2.0 for portable and headless use

11.2.0 spans [3,900+ commits from 314 authors](https://www.qemu.org/2026/12/18/qemu-11-2-0), mostly new ARM, RISC-V, Hexagon, and PowerPC boards. What touches portable/headless work:

- **VNC and D-Bus:** stale-update fixes, plus VNC `ClipboardAvailability`, relevant to the smoke test's VNC/RFB handshake and windows-headless's optional VNC viewing.
- **VirtIO storage:** `virtio-blk` gains Force Unit Access (FUA) writes for synchronized I/O such as databases. Serials over 20 bytes used to truncate silently; now deprecated, a hard error later, so wrappers should shorten long serials.
- **Security boundaries:** `-compat insecure-input=reject|warn|accept|crash` formalizes CVE triage, with secure annotations on `kvm` and the `pc`/`q35`/`virt` machines. CI can run `warn` to flag ineligible inputs early.
- **Firmware:** 32-bit EDK2 (`arm`/`i386`) removed; matches our 64-bit matrix, backfill aside.
- **Windows and TCG:** `win32/vss` hardening, x86 TCG emulation of Intel APX, and `max-v8`/`max-v9` ARM models. No WHPX or HVF changes are listed in 11.2.0, so host acceleration is unchanged.

## Consuming `qemu-v11.2.0` in your own tool

Pin, verify `SHA256SUMS.txt`, extract, invoke. macOS Apple Silicon shown; swap archive/binary (`qemu-system-x86_64` on x64) per the [README](https://github.com/jzombie/lab-qemu-portable#downloads); on Linux use `sha256sum -c` for `shasum -a 256 -c`:

```bash
set -euo pipefail
TAG="qemu-v11.2.0"
BASE="https://github.com/jzombie/lab-qemu-portable/releases/download/${TAG}"
ARCHIVE="qemu-portable-macos-arm64-11.2.0.tar.gz"

curl -fsSLO "${BASE}/${ARCHIVE}"
curl -fsSLO "${BASE}/SHA256SUMS.txt"
awk -v f="${ARCHIVE}" '$2 == f || $2 == "*"f { found=1; print } END { exit !found }' SHA256SUMS.txt | shasum -a 256 -c -
tar -xf "${ARCHIVE}"
./qemu-portable/bin/qemu-system-aarch64 --version
```

Windows zips keep exes/DLLs at the root: no installer, admin prompt, or MSYS2.

## windows-headless 0.4.0-alpha: released against the new pins

[`windows-headless`](https://github.com/jzombie/windows-headless) `0.4.0-alpha` is released on [crates.io](https://crates.io/crates/windows-headless) (`cargo install windows-headless`, or [prebuilt binaries](https://github.com/jzombie/windows-headless/releases/tag/v0.4.0-alpha) for macOS/Linux/Windows). `src/pins.rs` pins [`qemu-v11.2.0`](https://github.com/jzombie/lab-qemu-portable/releases/tag/qemu-v11.2.0) (from `qemu-v11.1.3`), [`wimlib-v1.14.5-67`](https://github.com/jzombie/lab-qemu-portable/releases/tag/wimlib-v1.14.5-67), and [`drivers-20261228`](https://github.com/jzombie/lab-qemu-portable/releases/tag/drivers-20261228) (tag-only bump, identical ISO bytes).

Proven installs on these pins, logged in [`tested-isos.jsonl`](https://github.com/jzombie/windows-headless/blob/main/tested-isos.jsonl), 2027-01-01: macOS `aarch64`/HVF with an ARM64 guest, Linux `x86_64`/KVM (Ubuntu 26.04.1 LTS) with an amd64 guest, both to SSH. The full loop holds (see the [source](https://github.com/jzombie/windows-headless)): install, NetKVM injection, SSH, golden snapshot, rewind.

Caveats unchanged: Windows zips are CI smoke-tested only and Windows hosts untested; validated path stays macOS/Linux hosts driving Windows 11 guests over SSH. Windows reports welcome.

## Why five-leg parity matters

Third-party tools already pin these archives: [Podplane](https://podplane.dev/docs/reference/cli/commands/deps-bundle) bundles `jzombie/lab-qemu-portable` for zero-Homebrew QEMU on Apple Silicon and takes Linux from Linux-only `hermeticbuild/qemu-prebuilt`. On Windows, the widely used [Weil installers](https://qemu.weilnetz.de) had missing-DLL regressions throughout the 11.2.0 release candidates before switching to `CLANG64`. Neither covers five legs. One immutable pin does: no installer, no package manager, same contract on every host.

---

*Artifacts and checksums: [qemu-v11.2.0](https://github.com/jzombie/lab-qemu-portable/releases/tag/qemu-v11.2.0) · Filename table: [README](https://github.com/jzombie/lab-qemu-portable#downloads) · Downstream: [windows-headless](https://github.com/jzombie/windows-headless) · Issues: [github.com/jzombie/lab-qemu-portable/issues](https://github.com/jzombie/lab-qemu-portable/issues)*

*Cover mascot ("Kew the Angry Emu") by Benoît Canet, licensed under [CC BY 3.0](https://creativecommons.org/licenses/by/3.0/), unmodified. Independent packaging effort, not endorsed by QEMU (Software Freedom Conservancy / Fabrice Bellard) or Microsoft.*
