---
title: "How Going All-In on a Custom DSL Turned $137/mo Into $4,009/mo of CI"
date: 2026-12-29T00:00:00Z
description: "My December GitHub Actions tab read $4,009 in gross compute and $0 billed. Both numbers are true. This is how a homegrown five platform release plane in Rust got me there."
tags: ["oxdock", "rust", "github-actions", "ci-cd"]
draft: true
devto_id: 5400005
cover_image: cover.png
cover_image_alt: "Bar chart on a navy dotted background: a long flat baseline, then three rapidly rising bars with an arrow climbing to the top right"
---

> _[OxDock](https://github.com/jzombie/rust-oxdock) is a statically typed pipeline DSL that releases Rust binaries natively on Linux, macOS, and Windows, with no container daemon and no virtual machine. Alpha software, Apache-2.0, and currently the most expensive hobby I compile._

Open my GitHub billing export and sort by month. September sits at $282.04 in gross nominal usage. October jumps to $1,749.29. November hits $3,406.82. December, provisional through the 29th, lands at $4,009.45. Nine months of quiet, then a hockey stick on the wrong axis: the revenue shaped curve founders put in pitch decks, except mine measures spend, and the repository's only star did not come from me.

Except nobody sent me a $4,009 bill. The full year reads $10,401.85 gross and $202.77 billed, an effective rate of 1.95%. The other 98.05% evaporated into public repository discounts and included allowances. Both numbers are true, and confusing them is the fastest way to misread everything that follows. Gross usage is a shadow price. It tells you how much compute you burned, priced as if every minute were retail. The invoice tells you what the discount left behind.

So the real questions are more interesting than the scary one. What solo project burns that much compute in a month? And why did it need a custom language to do it?

I did not set out to build a language. I set out to stop writing release glue five times: bash for Linux, PowerShell for Windows, something apologetic for macOS, and a prayer that file permissions and line endings survived the trip. Every time a workflow hit friction, the glue grew a special case. Eventually the special cases grew a grammar. That grammar is OxDock, and the billing curve is what happens when the tool that ships your software also ships itself, on five platforms, every time you touch it.

## The year the curve bent

From January to September 2026 my gross usage averaged $137.37 a month. The trough was $54.24 in June. Then October happened: up 520% in a single month, followed by 95% in November and a comparatively polite 18% in December. Growth is cooling. The level is not. December alone, at a provisional $4,009.45 through the 29th, is 29 times that nine month average and 74 times the June trough. The elbow between September and October is about when I started pushing regular commits to OxDock.

| Period | Months | Total gross | Avg gross / mo | Total billed | Share of annual gross |
| --- | --- | --- | --- | --- | --- |
| Pre-OxDock (Jan to Sep 2026) | 9 | $1,236.29 | $137.37 | $2.78 | 11.89% |
| Post-OxDock (Oct to Dec 2026) | 3 | $9,165.56 | $3,055.19 | $199.99 | 88.11% |
| October 2026 | 1 | $1,749.29 | $1,749.29 | $19.96 | 16.82% |
| November 2026 | 1 | $3,406.82 | $3,406.82 | $180.03 | 32.75% |
| December 2026 | 1 | $4,009.45 | $4,009.45 | $0.00 | 38.55% |
| Full year 2026 | 12 | $10,401.85 | $866.82 | $202.77 | 100% |

Nearly nine tenths of the year's compute landed in the last three months.

![Bar chart of gross monthly GitHub Actions usage in 2026: a 137 dollar monthly average from January to September, 282 dollars in September, then 1749, 3407, and 4009 dollars in October, November, and December](oxdock-2026-rampup.svg "Gross monthly usage against the nine month average. December is the spike, not a typo.")

One line in the table still smells: November billed $180.03 while December billed nothing at all. I have not finished reconciling that charge against private usage, larger runner SKUs, or storage, and I am not going to invent an explanation here. Flag it, keep digging, move on.

A smaller honesty note: a daily screenshot of December sums to $4,007.91, off by $1.54 from the monthly export, and December 29 was still partial when I took it. Monthly export wins ties.

## OxDock in sixty seconds

Skip the syntax. Here is the whole mental model.

OxDock looks like a Dockerfile and behaves like a typed program. It runs natively on Linux, macOS, and Windows. No Docker daemon. No Linux VM. No hypervisor quietly taxing every step. Only explicit `RUN` instructions touch your host shell. Everything else executes inside scoped blocks in the Rust engine, and when the block exits, its `LET` variables, `ENV` values, `WORKDIR`, and `WORKSPACE` revert cleanly. Variables from your host environment do not leak in by default. A script gets them by declaring `INHERIT_ENV`, or gets a clean slate with `ISOLATED`.

If you need a comparison you already have in your head:

| Tool | Execution model | Container runtime needed | Trade-off against OxDock |
| --- | --- | --- | --- |
| OxDock | Statically typed uppercase DSL, native on Linux, macOS, and Windows | No | Alpha APIs, tiny ecosystem, shaped by my own repositories |
| Dagger | Pipelines as code in Go, TypeScript, Python, or Rust, evaluated lazily as a DAG | Yes, Docker or BuildKit | Mature caching and isolation, but needs a container runtime and SDK boilerplate |
| Earthly | Dockerfile like targets with artifact saving and optional remote satellites | Yes, BuildKit | Gentle for Docker users, still container bound |
| Just | Command runner that replaces make aliases | No | Effortless, but delegates to host shells with no typed pipeline or artifact rendering |
| cargo-xtask | Rust convention for build tasks inside a Cargo workspace | No | No DSL to learn, but couples automation to Cargo recompiles |

## Read the diagram from the bottom up

Pictures first, prose second. This is the release plane OxDock grew out of, and the bottom row explains the billing table better than any paragraph I can write.

![OxDock release pipeline plane feeding windows-headless, Schema Seal, SIMD R Drive, and term-wm, with five platform binaries along the bottom](oxdock-five-platform-releases.png "The release pipeline plane. Solid arrows are OxDock. Dashed arrows are not, yet.")

Start at the bottom: Linux x64, Linux ARM64, macOS ARM64, Windows x64, Windows ARM64. Five binaries per release, per project, every time anything changes. That row is the multiplier behind the hockey stick.

The middle row is the projects doing the multiplying. windows-headless provisions an unattended Windows 11 machine from a retail ISO over portable QEMU and records the results as provenance logs. Schema Seal fingerprints JSON contracts, diffs them for compatibility, and signs them with Ed25519. SIMD R Drive publishes across all five platforms. term-wm embeds OxDock directly and keeps persistent SSH workspaces alive for coding agents, mine included.

Now the top. OxDock has a loop arrow back into itself, labelled dogfooded, producing installers, checksums, and live usage. That loop is the cost story in one glyph. `oxdock` and `oxdock-render` ship through the same `release_bins` machinery they provide to everyone else, and `oxdock-render` generates the installer scripts and `ENV_CONTRACTS.md` from the same source. Every language change therefore triggers a real five platform release of the language itself before any downstream project even wakes up. I built the treadmill, then ran on it.

The most honest part of the diagram is what is dashed. lab-qemu-portable feeds windows-headless with QEMU, wimlib, and virtio-win over a dashed arrow, and Schema Seal locks windows-headless JSON contracts over another. Dashed means dependency, not OxDock automation. lab-qemu-portable still builds through GitHub Actions workflows, wimlib ships on four of the five legs (Windows ARM64 is missing), and migrating that automation into OxDock is planned, not done. windows-headless sits where the solid and dashed arrows collide, which is why its ISO to SSH test grid, run from October 2 to December 15 across Ubuntu and macOS hosts, burns matrix minutes out of all proportion to its size.

The timeline backs the billing curve with artifacts instead of vibes. Around October 10, term-wm bumped its embedded OxDock from 0.17.0 to 0.21.0. On October 29 and 30, oxdock-pty cut four releases in two days. By late December, rust-oxdock had passed fifty releases, through v0.57.0-alpha up to v0.60.0-alpha, and split into the `oxdock` and `oxdock-render` pairing you see at the top.

## macOS is not a leg. It is two thirds of the bill.

Here is the part of GitHub's 2026 pricing that turns a five platform matrix into a bonfire. Under the standard rates effective January 1, 2026, including the $0.002 per minute platform charge:

| Platform leg | Rate / min | Share of one $0.093 matrix minute |
| --- | --- | --- |
| Linux x64, 2-core | $0.006 | 6.5% |
| Linux ARM64, 2-core | $0.005 | 5.4% |
| Windows x64, 2-core | $0.010 | 10.8% |
| Windows ARM64, 2-core | $0.010 | 10.8% |
| macOS, 3 or 4-core | $0.062 | 66.7% |

Shares are rounded, so they sum to a hair over 100%.

One minute of wall clock across all five legs costs $0.093 gross. Two thirds of that is a single macOS runner billing at ten times the Linux rate. Convert December at that blended price and you get roughly 43,112 matrix minutes: 718.5 matrix hours, or 215,562 individual runner minutes if every leg ran for exactly the same time. September's baseline converts to about 1,477 matrix minutes. I keep calling those equivalents modelled, because they are. Real legs do not balance. Rust cross compilation, QEMU boot smoke tests, and macOS jobs each keep their own schedule, and if the macOS legs ran longest, fewer wall clock minutes would still mint the same $4,009 headline.

Three rules make the burn rate worse than it looks. GitHub rounds every job up to a whole minute, so a 61 second smoke test bills as two minutes and parallel jobs sum rather than share. Standard runners are free on public repositories, but larger runners bill even there, and private usage draws down monthly allowances ($12 on Free, $18 on Pro and Team, $300 on Enterprise Cloud) at full operating system rates. And gross is a shadow price: my habits cost $202.77 billed this year, and the identical habits in a private organization repository would cost three to four thousand dollars a month. The discount is doing a lot of quiet work in this story. I would rather say that out loud than let anyone copy the setup and meet the undiscounted version.

## The DSL grew where it hurt

Every language feature below exists because a real release broke first. That order matters. Nobody sat down and designed a permission primitive for fun.

### Friction: executable bits and line endings

Scripts grew on one operating system and failed on another for reasons that had nothing to do with logic. `SET_EXECUTABLE` now marks a file executable in place on Unix through the same mode `INSTALL` uses on its atomic stage and rename path, and does nothing elsewhere. `APPEND_LINE` appends exactly one trailing LF, every time, which killed a whole species of bug in GitHub output files and installer PATH updates. These are tiny primitives. They also delete entire categories of shell script I used to maintain.

### Friction: composing my own scripts

As the scripts multiplied, names collided. OxDock grew multi name imports, namespaced file imports that scope exports behind an alias, and multi line export lists with generic shapes. Boring on paper. The difference between a script library and five scripts with the same helper names.

### Friction: releasing five binaries by hand

Multi binary releases used to mean bespoke packaging per project. Now `release_bins` resolves straight out of `Cargo.toml` workspace metadata, so `oxdock`, `oxdock-render`, and helpers like `oxdock-render-child` package into per platform archives through one mechanism, with product and binary overrides for the installer scripts. The dogfooding loop at the top of the diagram runs on this. It has to. It is the first consumer of every fix.

### Friction: environment drift

Scripts half worked on one OS because an environment variable leaked in from my shell. `ENV_CONTRACTS.md` now generates from the engine's own environment policy through `oxdock-render`, and scripts fail loudly at spawn time naming the exact `INHERIT_ENV` declaration they need. Fail fast beat fail mysterious, every single time.

### Friction: agents need doors

Finally, OxDock grew an MCP mode that exposes exported functions as Model Context Protocol tools over stdio. That connects straight to term-wm, where coding agents already live in persistent windows over SSH. The release plane stopped being only a release plane the moment the agents started using it as one.

None of this argues that everyone should write a DSL. It argues that when one engineer maintains a five platform Rust portfolio, the glue either becomes a language or becomes five incompatible dialects of shell. I picked the option I could type check.

## What breaks next

Two stress tests are queued. lab-qemu-portable is the obvious migration: portable QEMU archives, verified checksums, provenance files, and headless boot smoke tests, all still driven by hand written workflows today. Moving that into OxDock deletes the last hand maintained pipeline and probably bends the compute curve again. The other is docker-embed, a private prototype with no public repository yet. It stays out of the diagram until there is a link worth clicking, because a release story with a dead link ages badly.

Try OxDock if you want to break an alpha: APIs change without deprecation shims, the ecosystem is me, and the documentation is generated by the tool it documents. That last part is either reassuring or alarming depending on your day.

The curve in the first table is my honest summary. $137 a month became $4,009 in gross compute because a solo project started shipping itself five ways at once, through a language that improved every time the shipping hurt. The billed total was $202.77. The modelled matrix hours were 718.5. Neither number is the story alone. Together they are the receipt for building the plane instead of renting somebody else's.
