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

Public-repository discounts made every Actions minute in the report through December 29 net $0.00, so the $4,009 is a retail shadow price rather than a bill. Across the full year, OxDock burned $8,390 of the $9,988 Actions gross across 31 repositories, 84%, while the $202.77 billed elsewhere in 2026 was Copilot and GHAS credits.

## How a research project grew a release treadmill

A few years ago I was laid off from a crypto job. I spent a while asking myself how a person earns a living without convincing anyone of his skillset, and without trying to sell anybody anything. Investing looked like the only avenue that could possibly do that on its own terms.

I had already been studying machine learning, so stock market research became my ML research. I wrote about that trade-off in [Post 2](https://blog.zenosmosis.com/posts/2-a-new-set-of-tradeoffs/). I put together a pile of Python scripts and Jupyter notebooks. It worked, mostly, until the whole thing became rudimentary spaghetti code I was too afraid to touch.

So I started writing my tools in Rust instead, including [rust-sec-fetcher](https://github.com/jzombie/rust-sec-fetcher) for pulling fundamental data directly from the SEC. What I wanted next was a quick way to script those tools together. I considered adopting somebody else's tool, and decided I wanted the satisfaction of doing it myself.

That became OxDock, a small native Rust scripting and release language. It is more intended as a cross-platform orchestration language than a replacement programming language. For the orchestration work it replaces, it runs about twice as fast as Bash.

It is the antithesis of the Python setup in other ways: nowhere near the same tooling, and about twice as slow at math operations. I accepted both trades to get a small language I understood end to end.

I started shipping my own Rust binaries around mid-2024. I built them locally and published only code to crates.io. GitHub Actions pipelines, mostly LLM-assisted and hand-written, handled testing and linting, while releases were manual pushes.

The first binaries I actually published were for [lab-qemu-portable](https://github.com/jzombie/lab-qemu-portable), starting 22 September 2026. I wanted portable archives covering most modern platforms, still no FreeBSD or OpenBSD. Each release carried BUILD-INFO files and SHA256SUMS.

OxDock published its first binaries on 9 October 2026, version v0.24.0-alpha. Installer smoke steps migrated to native OxDock DSL on October 10. On October 11 the language grew INSTALL and ARCHIVE commands because the release pipeline needed them that day. By October 15 a pinned earlier release was driving CI. November compounded on that bootstrap base.

## 93% of December was one repository

| Period | Months | Total gross | Avg gross / mo | Total billed | Share of annual gross |
| --- | --- | --- | --- | --- | --- |
| Pre-OxDock (Jan to Sep 2026) | 9 | $1,236.29 | $137.37 | $2.78 | 11.89% |
| Post-OxDock (Oct to Dec 2026) | 3 | $9,165.56 | $3,055.19 | $199.99 | 88.11% |
| October 2026 | 1 | $1,749.29 | $1,749.29 | $19.96 | 16.82% |
| November 2026 | 1 | $3,406.82 | $3,406.82 | $180.03 | 32.75% |
| December 2026 | 1 | $4,009.45 | $4,009.45 | $0.00 | 38.55% |
| Full year 2026 | 12 | $10,401.85 | $866.82 | $202.77 | 100% |

Nearly nine tenths of the year's gross compute landed in the last three months. The table's December figure is the monthly export's $4,009.45 snapshot. December's summarized report reads $4,035.14 gross, $25.69 higher because December 29 finished after that snapshot was taken.

![Bar chart of gross monthly GitHub Actions usage in 2026: a 137 dollar monthly average from January to September, 282 dollars in September, then 1749, 3407, and 4009 dollars in October, November, and December](oxdock-2026-rampup.svg "Gross monthly usage against the nine month average. December is the spike.")

The December split explains the shape. `rust-oxdock` used $3,752.88 gross in December, 93.0% of the month's $4,035.14 summarized total. Remove it and the other 25 active repositories total $282.26, essentially September's $282.04 account total.

Across the full year through December 29, OxDock totaled $8,390.42, 84.0% of $9,988.42 in Actions gross. That is 5.25 times the other 30 repositories combined at $1,598.00. The workbench consumed far more CI than the woodworking.

November's billed line also reconciles cleanly. The $180.03 billed in November is not Actions. It is a GHAS AI credit (`code_security_ai_credit`), the same SKU that billed $19.96 in October. The summarized report shows Actions net at $0.00 in every month. The rest of the year's billed total is $2.78 of Copilot premium requests in February and March.

## macOS was 55.5% of December compute cost

GitHub's 2026 standard rates, effective January 1, 2026 and including the $0.002 per minute platform charge, price one five-platform matrix minute like this:

| Platform leg | Rate / min | Share of one $0.093 matrix minute |
| --- | --- | --- |
| Linux x64, 2-core | $0.006 | 6.5% |
| Linux ARM64, 2-core | $0.005 | 5.4% |
| Windows x64, 2-core | $0.010 | 10.8% |
| Windows ARM64, 2-core | $0.010 | 10.8% |
| macOS, 3 or 4-core | $0.062 | 66.7% |

Shares are rounded, so they sum to a hair over 100%.

On an equal-runtime assumption, macOS would carry 66.7% of one matrix minute. December did not run equally. It ran 288,982 runner minutes in total: Linux x64 157,176, Windows x64 48,724, macOS 36,046, Windows ARM64 25,505, and Linux ARM64 21,531. macOS was 12.5% of minutes, yet at $0.062 per minute it produced 55.5% of December minute charges. Linux volume pulled the actual share well below the equal-runtime model.

Three billing rules make the burn rate worse than it looks. GitHub rounds every job up to a whole minute, so a 61 second smoke test bills as two minutes, and parallel jobs sum rather than share.

Standard runners are free on public repositories, but larger runners bill even there, and private usage draws down monthly allowances ($12 on Free, $18 on Pro and Team, $300 on Enterprise Cloud) at full operating system rates.

## Five platforms, on purpose

To build good, well-rounded software, I think you should build native software that runs cross-platform. One machine hides too much. Five machines expose the edge cases early. Those edge cases force refactors you would never have considered from a single platform.

The matrix is the mechanical multiplier. There will always be YAML, because GitHub depends on it to make anything happen. I keep the programmable aspect of CI in code instead: the release caller workflow is 143 lines with zero run blocks, and OxDock code resolves the build matrix as JSON for YAML to fan out.

The install smoke suite is the honest exception. Its OS lists are YAML, repeated across 13 jobs at five operating systems each, while the steps themselves run as `shell: oxdock --script` DSL. Sixty-five legs of redundant testing per run is what the bill buys. Watching it stay green is also what convinced me the DSL was shaping into something usable.

Small frictions kept the language, and therefore the matrix, moving. `APPEND_LINE` appends exactly one trailing LF, which killed a whole species of bug in GitHub output files and installer PATH updates. [ENV_CONTRACTS.md](https://github.com/jzombie/rust-oxdock/blob/main/ENV_CONTRACTS.md) generates from the engine's own environment policy, and scripts fail loudly at spawn naming the missing `INHERIT_ENV` declaration they need.

## Free runners, portable scripts

I also try to use the free allowances cloud providers offer. There is far more there than a solo project can consume, and I think that is a good thing. The headroom makes ambitious experiments possible without paying retail for every minute.

I also try not to become dependent on any of it. OxDock is native software, so the same oxfiles could run a workflow on a dedicated Mac, just as any other software can. I have been a customer of [MacMiniVault](https://macminivault.com/) for nearly six and a half years. GitHub hosts the runners today, and the programmable part travels with the script.

I have self-hosted runners several times in the past. I tend to keep that colocated machine's load predictable and its resources pretty tight, because it already runs a lot of my operations, mostly native code I compiled myself. Portable is insurance against dependency. It does not mean every burst belongs on that machine.

My burn is basically my education and the cost of building something new. The repository is [jzombie/rust-oxdock](https://github.com/jzombie/rust-oxdock), one star and counting carefully. December alone ran 288,982 runner minutes and $4,035.14 gross in the summarized report, $3,752.88 of it OxDock itself. Copy this five-platform setup into a private repository and that shadow price arrives at full retail.
