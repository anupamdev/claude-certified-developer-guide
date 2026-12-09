# Chapter 17: REST, Versioning, Review: The Exam Beyond Claude

**Summary**: *A core pillar of Domain 2 (Applications and Integration, 20%—the heaviest domain on the exam) tests standard software engineering in AI scenarios rather than Claude trivia: REST contracts, tolerant JSON parsing, bounded concurrency, treating prompts like code in reviews, CI regression checks, and safe migrations. Missing these questions costs just as many points as missing Claude-specific ones.*

## Seven Named Topics Beyond Claude

The exam blueprint lists seven topics for this skill: REST APIs, JSON, asynchronous programming, version control, lifecycle integration, code review, and refactoring (at both small and large scale). Questions test engineering practices—such as handling forty call sites, a deprecated parameter, and a six-month migration window—using Claude as the backdrop.

A **model-shaped dependency** lives over a network and introduces five shifts to ordinary engineering practice:

| Property of the dependency | What it changes about ordinary practice |
|---|---|
| Output varies between runs on identical input | A test that checks for exact equality flags random variation instead of real regressions |
| Every call costs money in proportion to its size | Token spend becomes a type of regression to track, alongside latency |
| Versions retire on the publisher's schedule | Upgrading is planned engineering work, not optional maintenance |
| A failure can arrive as a well-formed answer | Error handling that only checks the HTTP status code misses failures inside the payload |
| Behaviour is defined in prose rather than in control flow | Prompt text acts like code and must live where your code lives |

## API Contracts: Promised vs. Reserved

- **REST and statelessness:** Claude uses a **RESTful API** with JSON requests and responses, returning a unique identifier on every call.<sup>[1]</sup> Because of **statelessness**, the server retains nothing between requests; client code must supply all ongoing context.
- **Version header:** Every request requires an `anthropic-version` header; using the latest version is recommended, while older versions are marked deprecated and may be unavailable to new users.<sup>[2]</sup> Pinning a version controls when you adopt changes—it does not freeze the API permanently.
- **Error versioning:** Errors return as JSON with a type, message, and request identifier, and the versioning policy warns that values inside those objects may grow over time.<sup>[3]</sup> Client code must:
  - **Handle known error types:** Write explicit handling for known types.
  - **Add a fallback branch:** Include a default branch for everything else.
  - **Log the request ID:** Record the request identifier instead of relying on error prose.
- **Error anti-patterns:** Writing an **exhaustive switch** over external enum values is an **anti-pattern** that crashes as soon as the provider adds a new value. Match on **typed exception classes** rather than message text (e.g., checking for `"rate limit"`), which is not part of the contract.<sup>[3]</sup>
- **JSON discipline:**
  - **Read fields by name:** Access fields like `response["content"]`, never by position.
  - **Ignore unrecognised fields:** Skip unknown keys (such as new metadata fields) instead of crashing.
  - **Separate missing from `null`:** Treat an omitted field and a `null` field as two different states.

## Process Concurrency vs. Service Batching

The exam separates two meanings of "asynchronous":
- **Server-side asynchronous processing:** Submitting a batch and picking up results later (Chapter 3); saves money rather than time.
- **Client-side asynchronous programming:** Running concurrent work inside your process via non-blocking code—overlapping network wait time rather than parallel CPU computation, so one process handles hundreds of active calls without hundreds of CPU cores.

High-volume concurrency scenarios test four rules:
- **Your code sets the real concurrency limit.** Firing ten thousand requests in an unconstrained loop—the **unbounded fan-out** failure pattern—hits API rate limits and wastes retry budget; a **bounded worker pool** paces traffic into a steady stream.
- **Completion order does not match submission order.** Attach an identifier key (like `custom_id`) to each work unit and match results by key; relying on list positions or shared array indexes silently updates the wrong customer record without throwing an error.
- **Retries and concurrency multiply each other.** Retry budget is shared across the process; dozens of workers independently retrying rate-limit errors sustain congestion and make client-side traffic look like an API outage in logs.
- **Every retried call must be safe to repeat.** When a request creates a database record, charges an account, or sends a message, attach a key that the receiving system recognises as already processed to prevent silent duplicate records.

**Exam rule:** When volume is high and no caller is waiting on an individual result immediately, use the API's built-in asynchronous batch submission—it is both smarter and cheaper.

## Version Control Holds Everything That Decides What Ships

If changing an artifact changes production behaviour, put it in version control and review it under the same standards as code:

| Artifact | Where it usually ends up | Why the repository is the right place |
|---|---|---|
| Prompt text | A string in a handler, or a database row nobody diffs | It defines behaviour, so an edit is a behaviour change with no commit behind it |
| Model identifier | Inline at the call site | It fixes capability, price, and a retirement date, and it appears in more than one file |
| Tool and output schemas | Alongside the code, usually correctly | They are the contract downstream consumers were written against |
| Evaluation sets and thresholds | A spreadsheet somebody owns | A pass threshold means nothing without a fixed set behind it |
| Credentials | Wherever they were first pasted | They do not belong in version control at all, and chapter 22 explains why |

- **Prompts are behaviour-defining code, not documentation:** Changing one sentence in a triage prompt can flip ticket routing; prompts require a single home, commit history, and code review rather than manual changelogs.
- **Claude Code configuration:**
  - **Shared configuration:** Commit the project settings file to version control so teammates' clones and cloud sessions receive it.
  - **Machine-specific configuration:** The local override file is automatically added to git excludes on first write so it stays out of commits.<sup>[4]</sup>
- **Anti-pattern:** A **prompt edited in production** lets a team explain what their system does today, but not what it did last month.

## Pipeline Stages: Two Conditions for Inclusion

A CI/CD pipeline stage earns its place only when it meets two conditions simultaneously:

- **Catch real regressions:** Detect quality drops or bugs before they reach production.
- **Allow valid rewording:** Pass when the model returns a valid answer phrased differently.

| Stage | The regression it catches | What keeps it green on a reworded answer |
|---|---|---|
| Scored evaluation against a versioned set | Quality falling after a prompt, model, or configuration change | A score threshold, not a required output |
| Contract tests over schemas and parsers | Tool schemas, output shapes, and downstream consumers drifting apart | Shape and field agreement, independent of wording |
| Token and cost regression check | A change that quietly multiplies tokens per request | A budget with a stated tolerance |

Two common checks fail half of this rule:

- **Exact-match assertion** (**anti-pattern**): Byte-for-byte comparison against a saved response (e.g., failing when `"Total: $12"` becomes `"The total is $12."`) breaks on valid rephrasing, causing false alarms until teams disable it.
- **Automatic remediation:** Rewriting a prompt on a score drop and deploying without human review erases the warning signal and bypasses human judgment instead of catching the regression.

### Reproducible Scripted Runs and Triggers

Non-interactive Claude Code runs (`-p`) load local settings from the working or home directory and run project hooks and configured servers without a trust prompt. Host-dependent configuration makes builds non-reproducible across runners.

- **`--bare`:** Skips automatic local discovery so scripted runs produce consistent results across every machine.
- **`--output-format json`:** Returns structured data a script can inspect and branch on.<sup>[5]</sup>
- **Repository workflows:** Authenticate Claude with a repository or organization secret<sup>[6]</sup> to respond to issue/PR mentions or run prompts on repository events.

## Automated Reviewers vs. Merge Gates

A reviewer (automated or human) produces findings; a **merge gate** is a separate rule deciding which findings stop a change.

- **Managed review service:** Runs automatically on PR open and each new push, posting inline comments and creating a check run.
- **Neutral check conclusion:** The check run always finishes with a **neutral conclusion** and never blocks merges via **branch protection** on its own; your pipeline must read the check run's severity breakdown to enforce a block.<sup>[7]</sup>

### Required Checks for Claude-Powered PRs

Require all three fixes before merging—each fails independently in production:

- **Hardcoded configuration:** Inline prompts or models prevent changes without redeploying and are not tracked as variable config.
- **Missing error handling:** Turns the first rate limit, timeout, or overload into an unhandled exception.
- **Missing tests:** Leaves no proof that configuration or error handling was fixed.

Partial approval mistakes:

- **Approving for the happy path:** Ships all three gaps to production.
- **Deferring error handling:** Omits the safeguard needed under real traffic.
- **Offering to fix it yourself:** Defeats code review, shifts work onto the reviewer, and leaves the author repeating the same mistakes.

PR reviewability baseline:

- **Focus:** Scope the change to one thing.
- **Proof of execution:** Include a runnable example (e.g., sample request and output).
- **Behavior tests:** Add tests that prove behavior rather than describing it.
- **Environment assumptions:** Briefly state what the change assumes about its environment.

## Refactoring: Small-Scale vs. Large-Scale Migrations

**Small-scale refactoring** improves code structure while leaving observable behavior unchanged (moving hardcoded values into configuration, naming clear boundaries, splitting functions with multiple jobs).

- **Mixed commit** (**anti-pattern**): Combining structural and behavior changes in one commit prevents isolating bug causes and blocks clean single-half reverts; keep them in separate commits.
- **Configuration extraction:** Fixes hardcoded-config review defects, enables per-environment rollout (e.g., staging before production) without redeploying, and prepares for migrations.

**Large-scale refactoring** addresses deprecated parameters across many call sites under a hard deadline:

- **Retirement lifecycle:** Active deployments receive at least 60 days' notice before public model retirement; requests to retired models fail outright; an API usage audit locates deprecated call sites.<sup>[8]</sup>
- **Semantics are the primary risk:** Replacements alter meaning and behavior rather than renaming parameters, so mechanical find-and-replace silently changes every call site:
  - **Manual extended thinking:** Explicit token budgets are unsupported on newest models and return an error with no direct replacement; thinking is adaptive, and the effort parameter controls output effort rather than a thinking budget.<sup>[9]</sup>
  - **Sampling parameters:** Deprecated starting from a stated generation; non-default values return an error, and one SDK removed them completely (raising a type error instead of ignoring them).<sup>[8]</sup>

Required migration order:

1. **Pin current behavior first:** Write **regression tests** while the old parameter still works.
2. **Migrate in small batches:** Keep batches small enough to trace any failure to a specific change.
3. **Validate every batch:** Run tests after each batch before starting the next.

Named migration failures:

- **Compatibility wrapper:** Keeps the old function signature while changing underlying behavior, hiding unmonitored shifts inside one function while the deprecated parameter still disappears on the retirement date.
- **Deadline-day migration:** Defers work until the end of the window, packing unvalidated behavior changes into one push with no recovery buffer.

## How Wrong Answers Are Built on This Material

Four assumptions drive most exam traps on engineering practice:

- **Treating semantic risk like schedule risk.** Focuses on *when* work happens (wrapper, batching plan, deferred release) instead of behavior safety. *Test:* Would this option still work with a deadline a year away? If yes, it ignores behavior risk and only fits a true drop-in rename.
- **Checks with no tolerance for rewording.** Exact string equality, fixed response length, or saved literal comparison fail on valid rephrasings (e.g., `"Paris is the capital"` vs. `"The capital of France is Paris"`), so noisy checks get disabled. *Test:* Does a correct-but-reworded answer pass?
- **Removing judgement where judgement was the whole point.** Automates a human-decision signal—auto-rewriting a prompt on a failing score, approving with a promise to fix privately, or treating an automated reviewer's presence as a merge gate. *Test:* Which human was meant to decide, and what decision signal remains?
- **Accepting a partial fix because it solves the biggest piece.** Closes only the largest of independent gaps (each failing in production alone); fixing two of three fails just like fixing none—only a complete fix works.

Match on scenario behavior rather than the technology named:

| When the scenario says | The answer is usually | The trap is usually |
|---|---|---|
| A parameter is deprecated and its replacement behaves differently | Test current behavior first, then migrate in small, traceable batches | Wrapper keeping the old signature, or one big deadline swap |
| A pipeline is designed for a Claude-backed service | Checks catching real regressions that stay green when wording shifts | Literal output comparison, or auto-rewriting and deploying prompts |
| A change hardcodes configuration, skips error handling, and has no tests | Require all three before merging (each fails independently) | Approving and fixing privately, or deferring error handling |
| The same job must behave identically on every machine | Pass all context explicitly; avoid host-specific state | Assuming scripted runs see a developer's local session |
| Prompts are edited by hand with no tracked change history | Single shared location, version control, and code-style review | Manual changelog, or optional review because prompts are text |
| Volume is high, units are independent, and nothing waits per item | Bounded concurrency with a correlation key, or async batch submission | Firing all calls at once, or a slow sequential loop |
| A retry fires and the same action lands twice | Repeatable work keyed so the receiver detects duplicates | Changing retry count or backoff (neither prevents duplicates) |
| An automated reviewer comments on every pull request | Read its findings in your pipeline and gate merges on severity | Treating the reviewer's presence as the merge gate |
| A response field gains an unexpected value | Branch on known values with a safe default fallback | Exhaustive switch, or matching raw error message text |

For each option, check which of the five **model-shaped dependency** traits it accounts for vs. ignores; wrong answers are usually sound practices aimed at a predictable dependency.

## What to Remember

- **Model-shaped dependency** (5 traits): identical inputs can produce different outputs; every call costs money; models retire on the publisher's schedule; HTTP success can still fail your task; behavior is written in prose, not strict code. Adapt standard practices to these traits.
- **API contract:** Errors always return JSON with `type`, `message`, and `request_id`. Because versioning allows error types to expand over time, handle expected types with a default fallback for others and never match on `message` text.
- **`anthropic-version` header:** Required on every request. Use the latest version (older ones deprecate and may close to new users); pinning makes upgrades deliberate without freezing service behavior.
- **Concurrency:** Overlapping wait times in one process, not parallel computation. Pace requests with a bounded worker pool; launching everything at once hits rate limits and drains queued retry budget.
- **Idempotency:** Concurrent retries are routine, so retried calls must be **idempotent** (safe to repeat). Writes, payments, and messages require a unique **idempotency key** so bug-free clients and servers do not create the same record twice.
- **Correlation key:** Concurrent tasks finish out of order. Attach a **correlation key** (e.g., `custom_id`) and return it with results; positional matching silently updates the wrong record.
- **Version control:** Track all production-shaping inputs—prompt text, model IDs, tool and output schemas, evaluation sets, pass/fail thresholds, and shared config. Exclude credentials and machine-specific settings.
- **Prompts as code:** Two prompt versions act like two different systems on the same input. Enforce a single source of truth, tracked history, and standard code review; manual changelogs drift.
- **Pipeline check bar:** Must (1) catch regressions that would ship and (2) pass when a correct answer is reworded. Word-for-word comparison fails (2) and gets disabled; auto-fixing failures in the pipeline fails (1) by erasing the signal.
- **Three LLM pipeline checks:** Scored evaluation against a versioned test set with a threshold; **contract tests** for schemas and downstream parsers (e.g., catching `"Here is your JSON:"`); token and cost regression checks.
- **Bare mode (`--bare`):** Non-interactive Claude Code reads working and home directories (including hooks and configured servers) by default. `--bare` skips auto-discovery so every machine produces the same result.
- **Reviewer vs. merge gate:** Claude's managed code review posts inline comments and a check run that always ends with a neutral conclusion (never blocks merges alone). Read the check run's severity breakdown in your pipeline to gate merges.
- **Three independent PR blockers:** Hardcoded config (cannot change without a deploy), missing error handling (rate limits throw unhandled exceptions), and missing tests (leaves both unverified). Require the author to fix all three rather than approving and fixing later.
- **Reviewable PR checklist:** Does one clear thing, includes a running example, proves behavior with a test, and briefly states environment assumptions.
- **Separate commits:** Keep restructuring and behavior changes in separate commits so history isolates future bug causes.
- **Refactor sizing:** Small refactors alter structure without changing observable behavior; large refactors often alter behavior. Lock behavior in tests first, then migrate in small batches to pinpoint failures.
- **Deprecations & retirements:** Replacing a deprecated parameter with a differently acting control is not a rename; compatibility wrappers keep the old signature while losing its meaning. Anthropic gives at least 60 days' notice before retiring a public model (post-retirement requests fail)—audit call sites early rather than packing behavior changes into one deadline push.

## Endnotes for this chapter

1. The Claude API is a RESTful API at `https://api.anthropic.com`. It requires `content-type: application/json` on every request and returns a `request-id` response header carrying a globally unique identifier for that request. Anthropic, *API overview* (Claude Platform Docs, accessed 2026-09-09), [https://platform.claude.com/docs/en/api/overview](https://platform.claude.com/docs/en/api/overview)

2. API requests must include an `anthropic-version` header, such as `anthropic-version: 2023-06-01`. Anthropic recommends using the latest API version whenever possible; older versions are considered deprecated and may be unavailable to new users. Anthropic, *Versions* (Claude Platform Docs, accessed 2026-09-09), [https://platform.claude.com/docs/en/api/versioning](https://platform.claude.com/docs/en/api/versioning)

3. Errors are always returned as JSON with a top-level `error` object containing `type` and `message` fields, alongside a `request_id` field. Under the versioning policy, the fields inside these objects may expand and the set of `type` values is expected to grow over time. The official SDKs raise typed exceptions instead of returning raw JSON, and the docs recommend catching those exception classes rather than matching strings in error messages. Anthropic, *Claude API errors* (Claude Platform Docs, accessed 2026-09-09), [https://platform.claude.com/docs/en/api/errors](https://platform.claude.com/docs/en/api/errors)

4. A project's `.claude/settings.json` only reaches a teammate's clone or a cloud session if it is committed to version control; otherwise, it stays only on one machine's disk. The companion file `.claude/settings.local.json` is added to the user's global git excludes the first time Claude Code writes it so it stays out of commits. Anthropic, *Claude Code settings* (Claude Code Docs, accessed 2026-09-09), [https://code.claude.com/docs/en/settings](https://code.claude.com/docs/en/settings)

5. Passing `-p` runs Claude Code non-interactively. It loads the same context as an interactive session—including anything configured in the working directory or `~/.claude`, running hooks from `.claude/settings.json`, and connecting servers from `.mcp.json`—without workspace trust dialogs or per-server approval prompts. Adding `--bare` speeds up startup by skipping auto-discovery of hooks, skills, custom commands, subagents, plugins, MCP servers, auto memory, and `CLAUDE.md`, making it useful for CI and scripts that need the same result on every machine. `--output-format json` returns structured JSON containing the result, session ID, and metadata. Anthropic, *Run Claude Code programmatically* (Claude Code Docs, accessed 2026-09-09), [https://code.claude.com/docs/en/headless](https://code.claude.com/docs/en/headless)

6. The Claude Code GitHub Action runs Claude Code inside a repository's workflows. It can respond to an `@claude` mention in a pull request or issue comment, or run automatically on any GitHub event when given a prompt, authenticating from a repository- or organisation-level Actions secret. Anthropic, *Claude Code GitHub Actions* (Claude Code Docs, accessed 2026-09-09), [https://code.claude.com/docs/en/github-actions](https://code.claude.com/docs/en/github-actions)

7. Reviews trigger when a pull request opens, on every push, or on manual request. Findings are posted as inline comments on the specific lines where issues were found alongside a summary in the review body, and each review populates a check run alongside the repository's other CI checks. That check run always completes with a neutral conclusion, so it never blocks merging through branch protection rules; gating merges on findings requires reading the severity breakdown from the check run output in your own CI. Anthropic, *Code Review* (Claude Code Docs, accessed 2026-09-09), [https://code.claude.com/docs/en/code-review](https://code.claude.com/docs/en/code-review)

8. Once a model is deprecated, all usage must be migrated to a replacement before the retirement date, and requests to models past the retirement date will fail. Anthropic notifies customers with active deployments, gives at least 60 days' notice before retiring publicly released models, and provides an API usage audit to help locate remaining usage of deprecated models. The `temperature`, `top_p`, and `top_k` parameters are deprecated from Claude Opus 4.7 onward and return a `400` error when set to a non-default value on those models; from v1.0 onward, the Python SDK removes them from its request types so passing them raises a `TypeError`. Anthropic, *Model deprecations* (Claude Platform Docs, accessed 2026-09-09), [https://platform.claude.com/docs/en/about-claude/model-deprecations](https://platform.claude.com/docs/en/about-claude/model-deprecations)

9. Manual extended thinking with an explicit `budget_tokens` value is not supported on the newest models and returns a `400` error. Because thinking is adaptive, `budget_tokens` has no direct replacement—the effort parameter is a separate output-level control rather than a thinking budget. Anthropic, *Migration guide* (Claude Platform Docs, accessed 2026-09-09), [https://platform.claude.com/docs/en/about-claude/models/migration-guide](https://platform.claude.com/docs/en/about-claude/models/migration-guide)
