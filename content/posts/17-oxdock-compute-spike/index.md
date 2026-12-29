---
title: "How to burn $4,009/mo on a solo Rust project with one star"
date: 2026-12-29T00:00:00Z
description: "Maximum industrial output, minimal audience, provisional invoice"
tags: ["oxdock", "rust", "github-actions", "ci-cd"]
draft: true
devto_id: 5400005
cover_image: cover.png
cover_image_alt: "Cover text reading How to burn $4,009/mo on a solo Rust project with one star, beside a bar chart rising from a $137 monthly average to $4,009 in December"
---

My GitHub Actions usage hit $4,009 gross in December, almost all of it ($3,753) from [OxDock](https://github.com/jzombie/rust-oxdock), a 1-star scripting language I started releasing in October.

Standard runners on public repositories are free, so the $4,009 is a retail shadow price. Across the full year, OxDock burned $8,390 of the $9,988 Actions gross across 31 repositories, 84%, while the $202.77 billed elsewhere in 2026 was Copilot and GHAS credits.

## How a research project grew a release treadmill

A few years ago I was laid off from a crypto job following an aquisition. I spent a while asking myself how a person earns a living without convincing anyone of his skillset, and without trying to sell anybody anything. Investing looked like the only avenue that could possibly do that on its own terms.

I had already been studying machine learning, so stock market research became my ML research. I wrote about that trade-off in [Post 2](https://blog.zenosmosis.com/posts/2-a-new-set-of-tradeoffs/). I put together a pile of Python scripts and Jupyter notebooks. It worked, mostly, until the whole thing became rudimentary spaghetti code I was too afraid to touch.

### Parallel jobs, multiple OSes, and CI programmed largely in itself

The gross goes to the legs. One workflow fans out into parallel jobs, and the matrix duplicates those jobs across operating systems and architectures. GitHub prices every leg's minutes separately, so five platforms means five runtimes in the bill, not one job that merely took longer on the wall clock. That multiplication is the burn.

OxDock also runs itself in CI for CI. OxDock scripts drive its own checks, installer smoke tests, and release builds, interpreted by the engine under test. YAML fans the legs out and calls the engine; OxDock does the programmable work.

The redundancy buys peace of mind. I built this CI for my own needs first, not just to build it. That downstream crates can adopt the same tools and reusable workflows is a bonus: proving them here, on every OS leg, proves them there too.

Part of why I concentrated on using it in CI is that I built OxDock as a Docker replacement for a large part of my workflow. I also built it to run inside Rust as a macro, so tools from other ecosystems can produce assets during the Cargo build and ship them inside the binary.

### I choose to build things myself

I do not try to reinvent the wheel, but sometimes you just do.

I have an aversion to building on proprietary stacks or relying on data vendors who can change conditions at any time.

So I started writing my tools in Rust instead, including [rust-sec-fetcher](https://github.com/jzombie/rust-sec-fetcher) for pulling fundamental data directly from the SEC. What I wanted next was a quick way to script those tools together. I considered adopting somebody else's tool, and decided I wanted the satisfaction of doing it myself.

That became OxDock, a small interpreted scripting and release language with an interpreter implemented in Rust. I consider it a pipeline language: it scripts together other processes rather than doing the work itself. It is not a general replacement programming language. For my tooling, the mixture of Rust and OxDock is what replaced Python, for the most part at least. For orchestration work, OxDock runs about twice as fast as Bash.

Streams are managed rather than improvised. Pipe handles materialize lazily on first binding: script buffers in Rust by default, OS kernel pairs for a pure single-`RUN` pipeline. Both are fast paths, with no descriptor or temp-file juggling in script code.

It also provides declared types, checked before the first step runs, and utilities Bash and PowerShell do not ship: an ephemeral user-space SSH server and client, and an MCP server mode for exported functions.

### Building cross-platform

To build good, well-rounded software, I think you should build native software that runs cross-platform. One machine hides too much. Five machines expose the edge cases early. Those edge cases force refactors you would never have considered from a single platform.

I do most of my work on macOS, with Linux secondary. I also compile for Windows, because on the days I ever have to use a Windows computer, I want my tools to run natively there as well. It also comes in handy for testing stuff out on older hardware running a Windows VM without screaming.

### Getting as close to the metal as possible

The closer you get to the metal, the cheaper your compute costs will be.

I do not use Docker much any longer. On Linux Docker is fine, but I want cross-platform solutions I can run as natively as possible, the same workflow on any machine. That is a large part of why I developed the language.

With this language, I can script together other programs I wrote natively in Rust, instead of having one huge gigantic single binary that tries to do everything. I did consider that once.

It's amazing how much stuff you can get running at once when you run closer to the metal.

The irony is that OxDock itself is an interpreted language, likely further from the metal than other interpreted DSLs. It has not had the years of optimizations an established language has, which probably makes it even further from the metal. But it runs the same everywhere, including inside an agent, where functions can be natively exported as MCP functions with a simple runtime switch.

When something needs to get closer to the metal, OxDock can call Rust functions directly from the DSL, acting much like FFI, without wrangling [PyO3](https://pyo3.rs/) to link Rust into Python. That partly rectifies the speed trade. I accepted the remaining trades to get a small language I understood end to end.

Behavior is the same on Linux, macOS, and Windows, except `RUN`, which shells out to the host OS. Platform guards fence the steps that must differ.

### What a perfect pipeline language would be

If Docker ran natively, sandboxed across multiple platforms, and had a sprinkle of scripting ability, it would be nearly the perfect language for my kind of pipeline development. I do still use Docker, and sometimes run OxDock inside it.

OxDock can also talk to itself over a framed binary protocol carried by anything that provides stdio, such as SSH or a container exec session, so sealed `REMOTE` blocks can run on another machine. The interpreter is relatively lightweight, and I am still prototyping the full mechanics.

It is the antithesis of the Python setup in other ways: nowhere near the same ecosystem, and about twice as slow at math operations in the DSL itself.

I started shipping my own Rust binaries around mid-2024. I built them locally and published only code to crates.io. GitHub Actions pipelines, mostly LLM-assisted and hand-written, handled testing and linting, while releases were manual pushes.

The first binaries I actually published were for [lab-qemu-portable](https://github.com/jzombie/lab-qemu-portable), starting 22 September 2026. I wanted portable archives covering most modern platforms, still no FreeBSD or OpenBSD. Each release carried BUILD-INFO files and SHA256SUMS.

OxDock published its first binaries on 9 October 2026, version v0.24.0-alpha. Installer smoke steps migrated to OxDock DSL on October 10. On October 11 the language grew INSTALL and ARCHIVE commands because the release pipeline needed them that day. By October 15 a pinned earlier release was driving CI. November compounded on that bootstrap base.

## 93% of December was one repository

![Pie chart of December gross usage totaling $4,035.14: rust-oxdock slice $3,752.88 (93.0%) and other 25 repositories slice $282.26 (7.0%), just above September's $282.04 account total](oxdock-december-concentration.svg "December gross by repository, December 1-29 summarized report.")

Nearly nine tenths of the year's gross compute landed in the last three months. The ramp chart's December figure is the monthly export's $4,009.45 snapshot. December's summarized report reads $4,035.14 gross, $25.69 higher because December 29 finished after that snapshot was taken.

![Bar chart of gross monthly GitHub Actions usage in 2026: a 137 dollar monthly average from January to September, 282 dollars in September, then 1749, 3407, and 4009 dollars in October, November, and December](oxdock-2026-rampup.svg "Gross monthly usage against the nine month average. December is the spike.")

The December split explains the shape. `rust-oxdock` used $3,752.88 gross in December, 93.0% of the month's $4,035.14 summarized total. Remove it and the other 25 active repositories total $282.26, essentially September's $282.04 account total.

Across the full year through December 29, OxDock totaled $8,390.42, 84.0% of $9,988.42 in Actions gross. That is 5.25 times the other 30 repositories combined at $1,598.00. The workbench consumed far more CI than the woodworking.

November's billed line also reconciles cleanly. The $180.03 billed in November is not Actions. It is a GHAS AI credit (`code_security_ai_credit`), the same SKU that billed $19.96 in October. The summarized report shows Actions net at $0.00 in every month. The rest of the year's billed total is $2.78 of Copilot premium requests in February and March.

## macOS was 55.5% of December compute cost

GitHub's 2026 standard rates, effective January 1, 2026 and including the $0.002 per minute platform charge, price one five-platform matrix minute like this:

![Pie chart of one $0.093 five-platform matrix minute: macOS $0.062/min (66.7%), Windows x64 $0.010/min (10.8%), Windows ARM64 $0.010/min (10.8%), Linux x64 $0.006/min (6.5%), and Linux ARM64 $0.005/min (5.4%)](oxdock-matrix-minute-pie.svg "2026 standard GitHub Actions rates by platform leg.")

On an equal-runtime assumption, macOS would carry 66.7% of one matrix minute. December did not run equally. It ran 288,982 runner minutes in total: Linux x64 157,176, Windows x64 48,724, macOS 36,046, Windows ARM64 25,505, and Linux ARM64 21,531. macOS was 12.5% of minutes, yet at $0.062 per minute it produced 55.5% of December minute charges. Linux volume pulled the actual share well below the equal-runtime model.

Three billing rules make the burn rate worse than it looks. GitHub rounds every job up to a whole minute, so a 61 second smoke test bills as two minutes, and parallel jobs sum rather than share.

Standard runners are free on public repositories, but larger runners bill even there, and private usage draws down monthly allowances ($12 on Free, $18 on Pro and Team, $300 on Enterprise Cloud) at full operating system rates.

## Five platforms, on purpose

The matrix is the mechanical multiplier. There will always be YAML, because GitHub depends on it to make anything happen. I keep the programmable aspect of CI in code instead: the release caller workflow is 143 lines with zero run blocks, and OxDock code resolves the build matrix as JSON for YAML to fan out.

The install smoke suite is the honest exception. Its OS lists are YAML, repeated across 13 jobs at five operating systems each, while the steps themselves run as `shell: oxdock --script` DSL. Sixty-five legs of redundant testing per run is what the bill buys. Watching it stay green is also what convinced me the DSL was shaping into something usable.

Small frictions kept the language, and therefore the matrix, moving. `APPEND_LINE` appends exactly one trailing LF, which killed a whole species of bug in GitHub output files and installer PATH updates. [ENV_CONTRACTS.md](https://github.com/jzombie/rust-oxdock/blob/main/ENV_CONTRACTS.md) generates from the engine's own environment policy, and scripts fail loudly at spawn naming the missing `INHERIT_ENV` declaration they need.

## Where the December money went

Pricing every completed December job in `rust-oxdock` at GitHub's 2026 standard rates attributes its $3,752.88 summarized gross by workflow. The job-timestamp estimate totals $3,877.78, within 3.3% of the summarized report, so read the dollars below as attribution estimates rather than ledger lines.

| Workflow | December runs | Estimated gross |
|---|---:|---:|
| `install-smoke` | 414 | $2,144.10 |
| `rust-checks` | 410 | $1,064.14 |
| `miri-nightly` | 29 | $619.61 |
| `release` | 24 | $30.48 |
| Everything else | 319 | $19.45 |

The release pipeline itself is not the burn. Its caller dispatches prepare: resolve, validate, and stage on Ubuntu, a build matrix of two bins (`oxdock` and `oxdock-render`) across five targets, then one Ubuntu finalize job. Full December releases summed to 79 to 99 runner minutes across legs and priced at $1.23 to $1.78 each. All 24 release runs cost $30.48 estimated.

Repetition is the burn. `install-smoke` and `rust-checks` run on `pre-release` pushes and pull requests: 414 and 410 December runs. The install-smoke build leg alone estimated $262.88, and its eleven downstream install legs ran about $165 each. `rust-checks` spent $940.26 of its $1,064.14 on one test job, four OSes by two flag sets.

`miri-nightly` is the opposite shape: 29 scheduled runs, 103,269 estimated minutes, $619.61 estimated. About 100 Ubuntu shards per night split a workspace Miri run that timed out at six hours unsharded. Linux x64 minutes are cheap at $0.006, so Miri produced 37.5% of estimated minutes for 16.0% of estimated gross.

December bought repeated verification on every push and pull request, nightly Miri checks, and only incidentally releases.

## Free runners, portable scripts

I also try to use the free allowances cloud providers offer. There is far more there than a solo project can consume, and I think that is a good thing. The headroom makes ambitious experiments possible without paying retail for every minute.

I also try not to become dependent on any of it. The OxDock interpreter ships as [native binaries](https://github.com/jzombie/rust-oxdock/releases), so the same oxfiles could run a workflow on a dedicated Mac, just as any other software can. I have been a customer of [MacMiniVault](https://macminivault.com/) for nearly six and a half years. GitHub hosts the runners today, and the programmable part travels with the script.

I have self-hosted runners several times in the past. I tend to keep that colocated machine's load predictable and its resources pretty tight, because it already runs a lot of my operations, mostly native code I compiled myself. Portable is insurance against dependency. It does not mean every burst belongs on that machine.

My burn is basically my education and the cost of building something new. The repository is [jzombie/rust-oxdock](https://github.com/jzombie/rust-oxdock), one star and counting carefully. December alone ran 288,982 runner minutes and $4,035.14 gross in the summarized report, $3,752.88 of it OxDock itself. Copy this five-platform setup into a private repository and that shadow price arrives at full retail.
