---
title: "How to burn $4,035/mo on a solo Rust project with one star"
date: 2026-12-29T00:00:00Z
description: "Maximum industrial output, minimal audience, provisional invoice."
tags: ["oxdock", "rust", "github-actions", "ci-cd"]
draft: false
devto_id: 5400005
cover_image: cover.png
cover_image_alt: "Cover text reading How to burn $4,035/mo on a solo Rust project with one star, beside a bar chart rising from a $138 monthly average to $4,035 through December 29"
---

My GitHub Actions usage hit $4,035 gross in December through the 29th, almost all of it ($3,753) from [OxDock](https://github.com/jzombie/rust-oxdock), a 1-star scripting language I started releasing in October. The month had two days left to run when the report closed, so the closed December total will be higher than the figure in the title.

Standard runners on public repositories are free, so the $4,035 is a retail shadow price. Across the year through December 29, OxDock burned $8,390 of the $9,988 Actions gross across 31 repositories, 84%, while the $202.77 billed elsewhere in that period was Copilot and GHAS credits.

## How a research project grew a release treadmill

A few years ago I was laid off from a crypto job following an acquisition. I spent a while asking myself how a person earns a living without convincing anyone of his skillset, and without trying to sell anybody anything. Investing looked like the only avenue that could possibly do that on its own terms.

I had already been studying machine learning, so stock market research became my ML research. I wrote about that trade-off in [Post 2](https://blog.zenosmosis.com/posts/2-a-new-set-of-tradeoffs/). I put together a pile of Python scripts and Jupyter notebooks. It worked, mostly, until the whole thing became rudimentary spaghetti code I was too afraid to touch.

### I choose to build things myself

I do not try to reinvent the wheel, but sometimes you just do.

I have an aversion to building on proprietary stacks or relying on data vendors who can change conditions at any time.

So I started writing my tools in Rust instead, including [rust-sec-fetcher](https://github.com/jzombie/rust-sec-fetcher) for pulling fundamental data directly from the SEC. What I wanted next was a quick way to script those tools together. Shell languages get cumbersome across platforms, Bash here, PowerShell there, the same steps written twice. I considered adopting somebody else's tool, and decided I wanted the satisfaction of doing it myself.

That became OxDock, a small interpreted scripting and release language with an interpreter implemented in Rust. I consider it a pipeline language: it scripts together other processes rather than doing the work itself. It is not a general replacement programming language. For my tooling, the mixture of Rust and OxDock mostly replaced Python. It has nowhere near Python's ecosystem or tooling, and its loops run slower (about half as fast as Python and twice as fast as Bash, per the [bench](https://github.com/jzombie/rust-oxdock/blob/main/scripts/bench/bench.oxdock)). I accepted both trades for a small language I understood end to end, running natively across operating systems.

I built OxDock chiefly as a Docker replacement for a large part of my workflow. It also runs inside Rust as a macro, so tools from other ecosystems can produce assets during the Cargo build and ship them inside the binary.

OxDock checks declared types before execution and handles streams natively across operating systems, with no temp-file juggling in script code.

### Building cross-platform

To build good, well-rounded software, I think you should build native software that runs cross-platform. One machine hides too much. Five machines expose the edge cases early. Those edge cases force refactors you would never have considered from a single platform.

I do most of my work on macOS, with Linux secondary. I also compile for Windows, because on the days I ever have to use a Windows computer, I want my tools to run natively there as well. It also comes in handy for testing stuff out on older hardware running a Windows VM without screaming.

Closer to the metal usually means cheaper compute, and with OxDock I can script together other programs I wrote natively in Rust instead of one gigantic binary that tries to do everything. I did consider that once, briefly.

The irony is that OxDock itself is an interpreted language, likely further from the metal than other interpreted DSLs, with none of an established language's years of optimizations to lean on. What saves it is uniformity: behavior is the same on Linux, macOS, and Windows, except `RUN`, which shells out to the host OS, with platform guards fencing the steps that must differ. When something genuinely needs to get closer to the metal, OxDock can call Rust functions directly from the DSL, acting much like FFI, without wrangling [PyO3](https://pyo3.rs/) to link Rust into Python. That partly rectifies the speed trade.

I started publishing Rust libraries around mid-2024. I built binaries locally and published only library code to crates.io. GitHub Actions pipelines, mostly LLM-assisted and hand-written, handled testing and linting, while releases were manual pushes.

The first binaries I actually published were for [lab-qemu-portable](https://github.com/jzombie/lab-qemu-portable), starting 22 September 2026. I wanted portable archives covering most modern platforms, still no FreeBSD or OpenBSD. Each release carried BUILD-INFO files and SHA256SUMS.

### October was the bootstrap

OxDock published its first binaries on 9 October 2026, version v0.24.0-alpha. Installer smoke steps migrated to OxDock DSL on October 10. On October 11 the language grew `INSTALL` and `ARCHIVE` commands because the release pipeline needed them that day. By October 15 a pinned earlier release was driving CI. November compounded on that bootstrap base. Once that machinery existed, every pre-release push and pull request started verifying the release and installer paths. The treadmill was the verification, releases included.

## 93% of December was one repository

![Pie chart of December gross usage totaling $4,035.14: rust-oxdock slice $3,752.88 (93.0%) and other 25 repositories slice $282.26 (7.0%), just above September's $282.04 account total](oxdock-december-concentration.svg "December gross by repository, December 1-29 summarized report.")

On the chart's total account basis, the last three months were $9,191.25 of the year's $10,429.22 account gross, or 88.1%, nearly nine tenths. December's summarized report (December 1-29) reads $4,035.14 gross for the account. The October and November bars are total account gross, so they include Copilot and GHAS gross as well as Actions; the Actions-only share of the $9,988.42 below is not the same number.

![Bar chart of gross monthly GitHub account usage in 2026: a 138 dollar monthly average from January to September, 282 dollars in September, then 1749, 3407, and 4035 dollars in October, November, and December](oxdock-2026-rampup.svg "Gross monthly usage against the nine month average. December is the spike.")

The December split explains the shape. `rust-oxdock` used $3,752.88 gross in December, 93.0% of the month's $4,035.14 summarized total. Remove it and the other 25 active repositories total $282.26, essentially September's $282.04 account total, though September's figure is account-wide while the December split is Actions-only.

Across the year through December 29, OxDock totaled $8,390.42, 84.0% of $9,988.42 in Actions gross. That is 5.25 times the other 30 repositories combined at $1,598.00. The workbench consumed far more CI than the woodworking.

November's billed line also reconciles cleanly. The $180.03 billed in November is not Actions. It is a GHAS AI credit (`code_security_ai_credit`), the same SKU that billed $19.96 in October. The summarized report shows Actions net at $0.00 in every month. The rest of the year's billed total is $2.78 of Copilot premium requests in February and March.

## macOS was 55.5% of December minute charges

GitHub's 2026 standard rates, effective January 1, 2026 and including the $0.002 per minute platform charge, price one five-platform matrix minute like this:

![Pie chart of one $0.093 five-platform matrix minute: macOS $0.062/min (66.7%), Windows x64 $0.010/min (10.8%), Windows ARM64 $0.010/min (10.8%), Linux x64 $0.006/min (6.5%), and Linux ARM64 $0.005/min (5.4%); labels rounded to one decimal and sum to 100.2%](oxdock-matrix-minute-pie.svg "2026 standard GitHub Actions rates by platform leg.")

On an equal-runtime assumption, macOS would carry 66.7% of one matrix minute. December through the 29th did not run equally. It ran 288,982 runner minutes in total: Linux x64 157,176, Windows x64 48,724, macOS 36,046, Windows ARM64 25,505, and Linux ARM64 21,531. macOS was 12.5% of minutes, yet at $0.062 per minute it produced 55.5% of December minute charges. Pricing those minutes at the rates above totals $4,027.85, which is $7.29 (0.18%) below the $4,035.14 summarized total, so macOS is 55.5% of minute charges priced this way and 55.4% of the summarized total. Linux volume pulled the actual share well below the equal-runtime model.

Three billing rules make the burn rate worse than it looks. GitHub rounds every job up to a whole minute, so a 61 second smoke test bills as two minutes, and parallel jobs sum rather than share.

Standard runners are free on public repositories, but larger runners bill even there, and private usage draws down monthly allowances ($12 on Free, $18 on Pro and Team, $300 on Enterprise Cloud) at full operating system rates.

## 65 legs of [mostly] redundancy

Sixty-five legs per run is the multiplier behind the December bill. The install smoke suite defines 13 matrix jobs (build, eleven install scenarios, and a short release-path leg), each fanned across five operating systems.

![Grid of 65 cells in 13 rows labeled build, install, render, pipe, unpacked, default, ephemeral, newest, reuse, offline, isolated, prebuilt, and release-path, crossed with five operating system columns: macOS, Windows x64, Windows ARM64, Linux x64, and Linux ARM64. The release-path row is faded as the short leg.](oxdock-65-legs.svg "install-smoke: one leg per job per platform, 13 by 5.")

It earns the name install smoke because it proves installation itself. A build job compiles the current branch and stages the release archive, checksums, and installer scripts locally. Eleven scenario jobs then install that build different ways, through the installer stubs, unpacked by hand, offline, piped in, default PATH placement, and similar variations, with one leg fetching the newest published release instead. Each leg runs the installed binary to prove the fetched bytes actually execute. An archive layout, checksum, or PATH mistake on any OS turns a leg red before users find it.

The redundancy is real, and mostly earned. The same installer steps run on every OS, so most legs repeat work already proven elsewhere. Each leg still gets its own chance to surface a path separator, shell, or archive quirk that only that platform has. That slim remainder is why the count stays at 65 instead of collapsing to a single platform.

The payoff is peace of mind. I built this CI for my own needs first. Downstream crates adopt the same tools and reusable workflows, so proving them here on every OS leg proves them there too. Watching the smoke legs stay green is also what convinced me the DSL was shaping into something usable.

The complexity is paid up front, here, so downstream repos stay thin. A crate declares its release bins, targets, and installer variant in a `[workspace.metadata.release.github]` table in its root `Cargo.toml`, calls the reusable pipeline, and inherits staging, matrix resolution, archives, checksums, and installer generation.

Elsewhere I keep the programmable aspect of CI in code. There will always be YAML for GitHub to fan jobs out, and the release caller stays code first at 143 lines with zero `run:` blocks, with OxDock resolving the build matrix as JSON for YAML to consume.

The smoke suite is the one YAML-heavy exception. Its OS lists stay in YAML, repeated job by job. The steps themselves run through one mechanism worth naming: GitHub Actions lets a step declare a custom shell instead of Bash or PowerShell, writing the step text to a temp file and running a named program against it. There the named program is the OxDock engine itself, invoked as `shell: oxdock --script`, so the DSL steps execute directly inside the pipeline testing that engine.

Small frictions kept the language, and therefore the matrix, moving. `APPEND_LINE` appends exactly one trailing LF, which killed a whole species of bug in GitHub output files and installer PATH updates. [ENV_CONTRACTS.md](https://github.com/jzombie/rust-oxdock/blob/main/ENV_CONTRACTS.md) generates from the engine's own environment policy, and scripts fail loudly at spawn naming the missing `INHERIT_ENV` declaration they need.

## Where the December money went

For OxDock alone, pricing every completed December job (through the 29th) in `rust-oxdock` at GitHub's 2026 standard rates attributes its $3,752.88 summarized gross by workflow, against the title's $4,035 account-wide summarized total. The job-timestamp estimate totals $3,877.78, within 3.3% of summarized OxDock gross, so read the dollars below as attribution estimates rather than ledger lines. The final rows switch basis to the summarized report, bridging OxDock alone to the account total.

| Workflow / scope | December runs | Gross |
|---|---:|---:|
| `install-smoke` | 414 | $2,144.10 |
| `rust-checks` | 410 | $1,064.14 |
| `miri-nightly` | 29 | $619.61 |
| `release` | 24 | $30.48 |
| Everything else | 319 | $19.45 |
| **Total, OxDock estimate** | **1,196** | **$3,877.78** |
| Timestamp estimate variance | — | -$124.90 |
| `rust-oxdock`, summarized | — | $3,752.88 |
| Other 25 repositories, summarized | — | $282.26 |
| **Account total, summarized report** | — | **$4,035.14** |

The release pipeline itself is not the burn. Its caller dispatches prepare: resolve, validate, and stage on Ubuntu, a build matrix of two bins (`oxdock` and `oxdock-render`) across five targets, then one Ubuntu finalize job. Full releases through December 29 summed to 79 to 99 runner minutes across legs and priced at $1.23 to $1.78 each. All 24 release runs cost $30.48 estimated.

Repetition is the burn. `install-smoke` and `rust-checks` run on `pre-release` pushes and pull requests: 414 and 410 December runs. In December the install-smoke build job alone estimated $262.88 across the month's 414 runs. Its eleven full downstream install jobs each totaled $164 to $170 across those same runs, the short release-path matrix job added $43.33 across the month, and the single parse and verdict jobs added $5.45. That is $5.18 per run in all ($2,144.10 / 414), not $164 to $170 per run. Build plus those twelve downstream matrix jobs are the 13 matrix jobs above, 65 legs per run, and all fifteen jobs sum to $2,144.10. `rust-checks` spent $940.26 of its $1,064.14 on one test job, four OSes by two flag sets.

`miri-nightly` is the opposite shape: 29 scheduled runs (one per night, December 1-29), 103,269 estimated minutes, $619.61 estimated. About 100 Ubuntu shards per night split a workspace Miri run that timed out at six hours unsharded, although the sharded total is 3,561 minutes per night (about 36 minutes per shard at 100 shards), so unsharded it was nowhere near finishing inside six hours. Linux x64 minutes are cheap at $0.006, so Miri produced 37.5% of estimated minutes (103,269 of 275,384 estimated OxDock minutes) for 16.0% of estimated gross.

December bought repeated verification on every push and pull request, nightly Miri checks, and only incidentally releases.

## Free runners, portable scripts

I also try to use the free allowances cloud providers offer. There is far more there than a solo project can consume, and I think that is a good thing. The headroom makes ambitious experiments possible without paying retail for every minute.

I also try not to become dependent on any of it. The OxDock interpreter ships as [native binaries](https://github.com/jzombie/rust-oxdock/releases), so the same oxfiles could run a workflow on a dedicated Mac, just as any other software can. I have been a customer of [MacMiniVault](https://macminivault.com/) for nearly six and a half years. GitHub hosts the runners today, and the programmable part travels with the script.

I have self-hosted runners several times in the past. I tend to keep that colocated machine's load predictable and its resources pretty tight, because it already runs a lot of my operations, mostly native code I compiled myself. Much of it is the data work behind the stock research that started all this, SEC pipelines included. Portable is insurance against dependency. It does not mean every burst belongs on that machine.

My burn is basically my education and the cost of building something new. The repository is [jzombie/rust-oxdock](https://github.com/jzombie/rust-oxdock), one star and counting carefully. December through the 29th alone ran 288,982 runner minutes (parallel legs summed) and $4,035.14 gross in the summarized report, $3,752.88 of it OxDock itself, with two days of December still to come. That total was the price of testing up front, paid in this repository so the pipeline arrives proven. Downstream repos inherit that proof and pay only for their own runs.
