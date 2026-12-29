---
title: "How to burn $4,009/mo on a solo Rust project with one star"
date: 2026-12-29T00:00:00Z
description: "My December GitHub Actions tab read $4,009 in gross compute and $0 billed. Both numbers are true. This is how a homegrown five platform release plane in Rust got me there."
tags: ["oxdock", "rust", "github-actions", "ci-cd"]
draft: true
devto_id: 5400005
cover_image: cover.png
cover_image_alt: "Cover text reading How to burn $4,009/mo on a solo Rust project with one star, beside a bar chart rising from a $137 monthly average to $4,009 in December"
---

I opened my GitHub Actions billing export for 2026 and sorted it by month. From January through September, gross usage averaged $137.37. October jumped to $1,749.29. November hit $3,406.82. December, provisional through the 29th, is at $4,009.45.

Nobody sent me a $4,009 bill. The full year reads $10,401.85 gross and $202.77 billed, an effective rate of 1.95%. Public-repository discounts and included allowances erased the rest. Gross usage is a shadow price: what the compute would cost at retail. The invoice is what the discount left behind.

Even at $0 billed in December, burning four grand of nominal CI on a solo account takes work. Most of it came from building and shipping Rust binaries across Linux, macOS, and Windows, and from the fact that I started writing my own release tool, [OxDock](https://github.com/jzombie/rust-oxdock), to stop maintaining duplicate shell and PowerShell scripts. Every time I touched it, CI rebuilt and tested the tool itself across every OS and architecture target.

What solo project burns that much compute in a month? Why did it need a custom language to get there?

Long story short: I am building a reusable CI release pipeline, learning new tricks as I go. It centers on a custom scripting language, OxDock, that increasingly uses itself to build itself.

OxDock is not a self-hosted language. It plays an important part in deploying itself, so every language change triggers a real release of the tool across every OS and architecture target.

A few years ago I was laid off from a crypto job. I spent a while asking myself how a person earns a living without convincing anyone of his skillset, and without trying to sell anybody anything. Investing looked like the only avenue that could possibly do that on its own terms.

I had already been studying machine learning, so stock market research became my ML research. I put together a pile of Python scripts and Jupyter notebooks. It worked, mostly, until the whole thing became rudimentary spaghetti code I was too afraid to touch.

So I started writing my tools in Rust instead. What I wanted next was a quick way to script them together. I considered adopting somebody else's tool for that, and decided I wanted the satisfaction of doing it myself.

OxDock is the antithesis of the Python setup in a few ways. It has nowhere near the same tooling, and it runs about twice as slow at math operations. I accepted both trades to get a small language I understood end to end.

I set out to stop writing release glue five times: bash for Linux, PowerShell for Windows, something apologetic for macOS, and a prayer that file permissions and line endings survived the trip. Every time a workflow hit friction, the glue grew a special case.

Eventually the special cases grew a grammar. That grammar is OxDock, and the billing curve is what happens when the tool that ships your software also ships itself on five platforms, every time you touch it, a habit that started in October.

To build good, well-rounded software, I think you should build native software that runs cross-platform. One machine hides too much. Five machines expose the edge cases early.

Those edge cases force refactors you would never have considered from a single platform. That is the uncomfortable benefit underneath the bill: the matrix is expensive, and it is also a forcing function for better software.

I also try to use the free allowances cloud providers offer. There is far more there than a solo project can consume, and I think that is a good thing. The headroom makes ambitious experiments possible without paying retail for every minute.

I also try not to become dependent on any of it. OxDock is native software, so the same oxfiles could run a workflow on a dedicated Mac, just as any other software can. I have been a customer of [MacMiniVault](https://macminivault.com/) for nearly six and a half years. GitHub hosts the runners today, and the programmable part travels with the script.

I have self-hosted runners several times in the past. I tend to keep that colocated machine's load predictable and its resources pretty tight, because it already runs a lot of my operations, mostly native code I compiled myself. Portable is insurance against dependency. It does not mean every burst belongs on that machine.

I also think companies burn a lot more money than I do hosting inefficient software that requires a lot of machines to scale. My burn is basically my education and the cost of building something new.

## October was the bootstrap

I started shipping my own Rust binaries around mid-2024. I built them locally and published only code to crates.io. GitHub Actions pipelines, mostly LLM-assisted and hand-written, handled testing and linting. Releases themselves were manual pushes.

The first binaries I actually published were for lab-qemu-portable, starting 22 September 2026. I wanted portable archives covering most modern platforms, still no FreeBSD or OpenBSD. Each release carried BUILD-INFO files and SHA256SUMS, which became habits the generalized pipeline kept.

OxDock published its first binaries on 9 October 2026, version v0.24.0-alpha. Installer smoke steps migrated to native OxDock DSL on October 10. On October 11 the language grew INSTALL and ARCHIVE commands because the release pipeline needed them that day. By October 15 a pinned earlier release was driving CI.

There will always be YAML. GitHub depends on it to make anything happen. I keep the programmable aspect of CI in code instead. The release caller workflow is 143 lines with zero run blocks. It names an oxfile, and OxDock code resolves the build matrix as JSON for YAML to fan out.

The install smoke suite is the honest exception. Its OS lists are YAML, repeated across 13 jobs at five operating systems each, while the steps themselves run as `shell: oxdock --script` DSL. Sixty-five legs of redundant testing per run is what the bill buys. Watching it stay green is also what convinced me the DSL was shaping into something usable.

## From $137 a month to $3,055

From January to September 2026 my gross usage averaged $137.37 a month. The trough was $54.24 in June. Then October happened: up 520% in a single month, followed by 95% in November and 18% in December.

December alone, at a provisional $4,009.45 through the 29th, is 29 times that nine month average and 74 times the June trough. The percentage growth rate is falling while the monthly level stays near $4,000. The elbow between September and October is about when I started pushing regular commits to OxDock.

October's jump was commit and test volume on the engine itself, plus the bootstrap week: first OxDock binaries on October 9, DSL steps running installer smoke checks by October 11. November compounded on that base as five-platform release matrices repeated across every change.

| Period | Months | Total gross | Avg gross / mo | Total billed | Share of annual gross |
| --- | --- | --- | --- | --- | --- |
| Pre-OxDock (Jan to Sep 2026) | 9 | $1,236.29 | $137.37 | $2.78 | 11.89% |
| Post-OxDock (Oct to Dec 2026) | 3 | $9,165.56 | $3,055.19 | $199.99 | 88.11% |
| October 2026 | 1 | $1,749.29 | $1,749.29 | $19.96 | 16.82% |
| November 2026 | 1 | $3,406.82 | $3,406.82 | $180.03 | 32.75% |
| December 2026 | 1 | $4,009.45 | $4,009.45 | $0.00 | 38.55% |
| Full year 2026 | 12 | $10,401.85 | $866.82 | $202.77 | 100% |

Nearly nine tenths of the year's compute landed in the last three months.

![Bar chart of gross monthly GitHub Actions usage in 2026: a 137 dollar monthly average from January to September, 282 dollars in September, then 1749, 3407, and 4009 dollars in October, November, and December](oxdock-2026-rampup.svg "Gross monthly usage against the nine month average. December is the spike.")

The November line now reconciles. The $180.03 billed in November is not Actions. It is a GHAS AI credit (`code_security_ai_credit`), the same SKU that billed $19.96 in October. The summarized report shows Actions net at $0.00 in every month. The rest of the year's billed total is $2.78 of Copilot premium requests in February and March.

A smaller honesty note: a daily screenshot of December sums to $4,007.91, off by $1.54 from the monthly export above, because December 29 was still partial in both. December's summarized usage report, complete through the 29th, reads $4,035.14 gross. The $25.69 gap is that day finishing after the monthly snapshot was taken.

## A typed DSL with scoped blocks

OxDock looks like a Dockerfile and behaves like a typed program. It runs natively on Linux, macOS, and Windows, with no container daemon, no Linux VM, and no hypervisor layer. Only explicit `RUN` instructions touch your host shell.

Everything else executes inside scoped blocks in the Rust engine, and when the block exits, its `LET` variables, `ENV` values, `WORKDIR`, and `WORKSPACE` revert cleanly. Variables from your host environment do not leak in by default. A script gets them by declaring `INHERIT_ENV`, or gets a clean slate with `ISOLATED`.

Syntax is documented in the [rust-oxdock README](https://github.com/jzombie/rust-oxdock), where every fenced example is executed by the crate's [docs-conformance tests](https://github.com/jzombie/rust-oxdock/blob/main/crates/oxdock-logic-tests/tests/docs_conformance.rs), so the surface described here matches the shipped parser.

Against the tools most Rust teams already know:

| Tool | Execution model | Container runtime needed | Trade-off against OxDock |
| --- | --- | --- | --- |
| OxDock | Statically typed uppercase DSL, native on Linux, macOS, and Windows | No | Alpha APIs, tiny ecosystem, shaped by my own repositories |
| Dagger | Pipelines as code in Go, TypeScript, Python, or Rust, evaluated lazily as a DAG | Yes, Docker or BuildKit | Mature caching and isolation, but needs a container runtime and SDK boilerplate |
| Earthly | Dockerfile like targets with artifact saving and optional remote satellites | Yes, BuildKit | Gentle for Docker users, still container bound |
| Just | Command runner that replaces make aliases | No | Effortless, but delegates to host shells with no typed pipeline or artifact rendering |
| cargo-xtask | Rust convention for build tasks inside a Cargo workspace | No | No DSL to learn, but couples automation to Cargo recompiles |

## Five binaries multiply every release

This is the release plane OxDock grew out of. The bottom row explains the billing table.

![OxDock release pipeline plane feeding windows-headless, Schema Seal, SIMD R Drive, and term-wm, with five platform binaries along the bottom](oxdock-five-platform-releases.png "The release pipeline plane. Solid arrows are OxDock automation. Dashed arrows are external dependencies.")

Start at the bottom: Linux x64, Linux ARM64, macOS ARM64, Windows x64, Windows ARM64. Five binaries per release, per project, every time anything changes. That row is the multiplier behind the hockey stick.

The middle row is the projects doing the multiplying. [windows-headless](https://github.com/jzombie/windows-headless) provisions an unattended Windows 11 machine from a retail ISO over portable QEMU and records the results as provenance logs.

[Schema Seal](https://github.com/jzombie/rust-schema-seal) fingerprints JSON contracts, diffs them for compatibility, and signs them with Ed25519. [SIMD R Drive](https://github.com/jzombie/rust-simd-r-drive) publishes across all five platforms. [term-wm](https://github.com/jzombie/term-wm) embeds OxDock directly and keeps persistent SSH workspaces alive for coding agents, mine included.

Now the top. OxDock has a loop arrow back into itself, labelled dogfooded, producing installers, checksums, and live usage. That loop is the cost story in one glyph.

`oxdock` and [`oxdock-render`](https://github.com/jzombie/rust-oxdock/tree/main/oxdock-render) ship through the same `release_bins` machinery they provide to everyone else, and `oxdock-render` generates the installer scripts and [ENV_CONTRACTS.md](https://github.com/jzombie/rust-oxdock/blob/main/ENV_CONTRACTS.md) from the same source. Every language change therefore triggers a real five platform release of the language itself before any downstream project even wakes up. I built the treadmill, then ran on it.

Dashed arrows mark external dependencies. [lab-qemu-portable](https://github.com/jzombie/lab-qemu-portable) feeds [windows-headless](https://github.com/jzombie/windows-headless) with QEMU, wimlib, and virtio-win over a dashed arrow, and [Schema Seal](https://github.com/jzombie/rust-schema-seal) locks [windows-headless](https://github.com/jzombie/windows-headless) JSON contracts over another.

[lab-qemu-portable](https://github.com/jzombie/lab-qemu-portable) still builds through GitHub Actions workflows, and wimlib ships on four of the five legs (Windows ARM64 is missing).

OxDock has no direct role in that build today. I have just started using its archives indirectly, through the [windows-headless](https://github.com/jzombie/windows-headless) release pipeline that consumes them.

[windows-headless](https://github.com/jzombie/windows-headless) sits where the solid and dashed arrows collide, which is why its ISO to SSH test grid, run from October 2 to December 15 across Ubuntu and macOS hosts, burns matrix minutes out of all proportion to its size.

Release dates line up with the billing curve. Around October 10, [term-wm](https://github.com/jzombie/term-wm) bumped its embedded OxDock from 0.17.0 to 0.21.0. On October 29 and 30, oxdock-pty cut four releases in two days.

By late December, [rust-oxdock](https://github.com/jzombie/rust-oxdock) had passed fifty releases, through v0.57.0-alpha up to v0.60.0-alpha, and split into the `oxdock` and `oxdock-render` pairing you see at the top.

## macOS carries 66.7% of matrix cost

GitHub's 2026 standard rates, effective January 1, 2026 and including the $0.002 per minute platform charge, price one five-platform matrix minute like this:

| Platform leg | Rate / min | Share of one $0.093 matrix minute |
| --- | --- | --- |
| Linux x64, 2-core | $0.006 | 6.5% |
| Linux ARM64, 2-core | $0.005 | 5.4% |
| Windows x64, 2-core | $0.010 | 10.8% |
| Windows ARM64, 2-core | $0.010 | 10.8% |
| macOS, 3 or 4-core | $0.062 | 66.7% |

Shares are rounded, so they sum to a hair over 100%.

One minute of wall clock across all five legs costs $0.093 gross. Two thirds of that is a single macOS runner billing at ten times the Linux rate.

December's summarized usage report removes the guesswork. From December 1 to 29 the five legs ran 288,982 runner minutes in total: Linux x64 157,176, Windows x64 48,724, macOS 36,046, Windows ARM64 25,505, and Linux ARM64 21,531. Minute charges come to $4,027.85, plus $7.28 of Actions storage.

macOS produced 55.5% of those minute charges from 36,046 minutes, because each macOS minute bills at $0.062. The Linux legs ran far longer than macOS did, which pulls the actual macOS share below the 66.7% equal-runtime share in the table above.

`rust-oxdock` alone accounts for $3,752.88, 93.0% of December's gross in the report. The tool shipping itself is not a metaphor in this data.

September's summarized report replaces the estimate with actuals. Actions ran 17,815 runner minutes for $282.04 gross: Linux x64 10,115 minutes, Windows 4,353, macOS 2,810, and Linux ARM64 537, plus $0.91 of storage. macOS was 61.8% of September Actions gross.

Three rules make the burn rate worse than it looks. GitHub rounds every job up to a whole minute, so a 61 second smoke test bills as two minutes and parallel jobs sum rather than share.

Standard runners are free on public repositories, but larger runners bill even there, and private usage draws down monthly allowances ($12 on Free, $18 on Pro and Team, $300 on Enterprise Cloud) at full operating system rates.

And gross is a shadow price: my habits cost $202.77 billed this year, and the identical habits in a private organization repository would cost three to four thousand dollars a month. Public-repository discounts erase 98.05% of the gross total on this account. Copy this setup on a private repository and the undiscounted version arrives at full price.

## Each primitive came from a broken release

Every language feature below came from a release that broke first. Permission primitives grew from the same failures.

### Friction: executable bits and line endings

Scripts grew on one operating system and failed on another for reasons that had nothing to do with logic. `SET_EXECUTABLE` now marks a file executable in place on Unix through the same mode `INSTALL` uses on its atomic stage and rename path, and does nothing elsewhere.

`APPEND_LINE` appends exactly one trailing LF, every time, which killed a whole species of bug in GitHub output files and installer PATH updates. These are tiny primitives. They also delete entire categories of shell script I used to maintain.

### Friction: composing my own scripts

As the scripts multiplied, names collided. OxDock grew multi name imports, namespaced file imports that scope exports behind an alias, and multi line export lists with generic shapes. On paper these look boring. In practice they separate a script library from five scripts with copy-pasted helper names.

### Friction: releasing five binaries by hand

Multi binary releases used to mean bespoke packaging per project. Now `release_bins` resolves straight out of `Cargo.toml` workspace metadata, so `oxdock`, `oxdock-render`, and helpers like `oxdock-render-child` package into per platform archives through one mechanism, with product and binary overrides for the installer scripts.

The self-deploying loop at the top of the diagram runs on this. It has to. It is the first consumer of every fix.

### Friction: environment drift

Scripts half worked on one OS because an environment variable leaked in from my shell. [ENV_CONTRACTS.md](https://github.com/jzombie/rust-oxdock/blob/main/ENV_CONTRACTS.md) now generates from the engine's own environment policy through `oxdock-render`, and scripts fail loudly at spawn time naming the exact `INHERIT_ENV` declaration they need. Naming the missing declaration at spawn beats debugging a half-configured environment later.

### Friction: agents need doors

Finally, OxDock grew an MCP mode that exposes exported functions as Model Context Protocol tools over stdio. That connects straight to [term-wm](https://github.com/jzombie/term-wm), where coding agents already live in persistent windows over SSH. The release plane stopped being only a release plane the moment the agents started using it as one.

When one engineer maintains a five-platform Rust portfolio, release glue either becomes a language or five incompatible dialects of shell. I picked the language I could type check.

## Two projects stay at arm's length

[lab-qemu-portable](https://github.com/jzombie/lab-qemu-portable) sits outside OxDock today. Its [portable QEMU archives](https://github.com/jzombie/lab-qemu-portable/releases), verified checksums, provenance files, and headless boot smoke tests still run through hand written GitHub Actions workflows.

The connection to OxDock runs one step removed, through [windows-headless](https://github.com/jzombie/windows-headless), whose release pipeline I have just started routing through OxDock and which consumes those archives. A direct migration would change that relationship, and probably bend the compute curve again.

The second loose end is docker-embed, a private prototype with no public repository yet. It stays out of the diagram until there is a link worth clicking, because a release story with a dead link ages badly.

Try OxDock if you want to break an alpha: APIs change without deprecation shims, the ecosystem is me, and the documentation is generated by the tool it documents. That last part is either reassuring or alarming depending on your day.

Go deeper in the [rust-oxdock repository](https://github.com/jzombie/rust-oxdock), the generated [ENV_CONTRACTS.md](https://github.com/jzombie/rust-oxdock/blob/main/ENV_CONTRACTS.md), and the self-verifying [hello.oxfile](https://github.com/jzombie/rust-oxdock/blob/main/hello.oxfile) (`oxdock hello.oxfile` from a checkout). The diagram's projects: [windows-headless](https://github.com/jzombie/windows-headless), [term-wm](https://github.com/jzombie/term-wm), [lab-qemu-portable](https://github.com/jzombie/lab-qemu-portable), and [SIMD R Drive](https://github.com/jzombie/rust-simd-r-drive).

The curve in the first table is my honest summary. $137 a month became $4,009 in gross compute because a solo project started shipping itself five ways at once, through a language that improved every time the shipping hurt. The year's receipt: $10,401.85 gross, $202.77 billed, and 288,982 actual runner minutes in December alone.
