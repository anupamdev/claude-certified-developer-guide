# Chapter 23: Deploy Is a Phase Boundary, Not the End

**Summary**: *A release date ends development and begins an open-ended operational phase that runs until decommissioning. This phase adds three jobs: watching metrics, acting when numbers change, and planning around external model retirements. This chapter covers the Claude application lifecycle and the decision gates that govern phase transitions.*

## Go-Live Starts an Unbounded Schedule

- Development ends at release because it has a defined scope, definition of done, and target date.
- **Standing phase**: the ongoing operations and maintenance period starting at go-live, with no end date or completion criteria; relied-upon systems must be monitored, supported, and kept up to date as long as they run.
- Post-launch exam questions typically present four plausible choices, only one of which runs on the system's ongoing clock:
  - A single post-launch activity rather than the whole phase.
  - System ownership (who owns it) instead of lifecycle work (what happens to it).
  - End-of-life decommissioning (skipping to the end).
  - The ongoing standing phase (**correct**).

## A Gate That Cannot Say No Is Not a Gate

- A phase gate only matters if concrete criteria (e.g., requiring a passing eval score before launch) let it reject promotion.
- Teams skip gates because a checkpoint's one-day delay is visible, while the prevented bug or outage is not.

| What the gate looks at | What it refuses to let through | What ships when nobody looks |
|---|---|---|
| A constraint with no named source behind it | A platform chosen on familiarity | A deployment nobody can defend at review |
| A build the current eval has never scored | Promotion to production traffic | A regression nobody can attribute to anything |
| A model reference that moves without a change record | An unrecorded pin | An upstream release nobody logged |
| Metrics not emitting, with no name attached to the alert | Go-live itself | A failure whose first reporter is a user |
| A production finding with no requirement it contradicts | Closing the ticket | Folklore held by whoever was on shift |

- Skipping gates lets a system work on launch day while leaving future teammates unable to explain its behavior months later.
- Anti-pattern: **treating deployment as a completion milestone**—caused by handing off from a finite-schedule build team to unbounded operational work.

## Three Standing-Phase Jobs (Only One Is Debugging)

- **Instrumentation**: track three core metrics from day one of production traffic:
  - **Cost**: what each call spends
  - **Latency**: how long each call takes
  - **Failure rate**: how often calls fail
- **Cost telemetry** is an estimate: Claude Code's exported cost metric is documented as an approximation, while official billing data comes from the API provider rather than the exporter.<sup>[1]</sup> Use it for trends and alerts, not finance or billing questions.
- Failure-count trap: a refusal arrives inside a successful response stream rather than as an HTTP error, so the API error event never fires; track refusals using the separate **refusal event**.<sup>[2]</sup> Error rates tracking only transport failures stay flat even as unusable responses rise.
- **Active ownership**: someone must respond when metrics move; unowned alerts are just a passive dashboard.
- **Planned evolution**: frequently under-planned because deployed configs appear static.

## Dependencies Retire on Somebody Else's Calendar

- Unlike typical software dependencies, models retire on external schedules.
- Pinning a specific **model ID** keeps the underlying model constant for that ID's lifetime; this guarantee applies to the ID itself, not convenience aliases accepted for some earlier models.<sup>[3]</sup> Pinning stabilizes behavior, not availability.
- Retirement schedules:
  - Publicly released models: Anthropic notifies customers with active deployments at least 60 days before retirement; requests sent after that date fail.<sup>[4]</sup>
  - Partner-operated platforms (Amazon Bedrock, Google Cloud): set their own retirement schedules, so model status and dates can differ from Anthropic-operated platforms—check the calendar for your deployment platform.<sup>[4]</sup>
- Assuming **the dependency is frozen** turns planned migrations into emergency incidents under external deadlines; make migrations a planned backlog item with an owner and date well inside the notice window.
- Current-model migrations are mostly drop-in; focus checks on three areas:<sup>[5]</sup>
  - Features that are no longer available
  - Changed thinking behavior
  - Refusal behavior that differs between the old and new models
- Validate replacements by running an **evaluation suite** scored against the outgoing version's baseline (evals: Chapter 19; pinning: Chapter 18); skipping both leaves you unable to tell what a forced upgrade broke.

## Production Findings Must Update Requirements

- Production exposes what test sets miss: actual user inputs, instructions users read differently than written, and where costs pile up.
- **Iteration**: take a production observation back to the requirement it contradicts so it re-enters the lifecycle as a gated change—for example, if users hit an edge case your prompt handles poorly, update the requirement and re-run your eval gate rather than leaving a note in chat or a ticket (which becomes tribal knowledge).
- Decommissioning stops traffic, not retention clocks:
  - Local session transcripts: stored for six years by default (or an organization's custom finite conversation retention period, where set).
  - Activity Feed data: retained for six years.<sup>[6]</sup>

## How Wrong Answers Are Built on This Material

Wrong answers usually describe real team tasks while mixing up what category of thing they are:

- **A single activity promoted to a phase.** Launch reviews, retrospectives, load tests, and handover documents all end; a phase is an open-ended stage spanning many tasks (only right when asked what to schedule next week).
- **Ownership offered as lifecycle progress.** Moving to a platform team, splitting across two groups, or hiring answers *who* does the work, not *what* lifecycle work exists (only right for responsibility, escalation, or staffing questions).
- **Assuming a dependency is frozen.** Model retirement dates and provider schedules still shift even if nobody touches your system (only right when your team independently controls the version).
- **Skipping a phase before its evidence hurts.** Shipping before an eval scores the build, going live before metrics emit, or closing a finding without updating requirements removes proof needed later.

| When the scenario says | The answer is usually | The trap is usually |
|---|---|---|
| System just entered production; asks about its next stage | The ongoing phase opening at go-live: watch it, own it, plan updates | A one-time task, staffing change, or shutting the system down |
| New version is ready for production traffic | Score it against the baseline before promoting it | Promoting first and watching production for differences |
| Nobody knows live cost or useful-response failure rate | Emit cost, latency, and failures; check what failure counts include | Guessing from the last load test, or trusting counts that omit refusals |
| A notice, retirement date, or provider schedule appears | Planned work with an owner and date inside the notice window | Waiting until the date forces an unplanned migration |
| Something learned in production needs a destination | Feed it back into the contradicted requirement as a gated change | Logging it in an incident record and calling it handled |
| A checkpoint is skipped to hold a date | Name what that gate would have refused | Accepting the schedule excuse |

**Quick elimination test**: ask whether the option ends. Tasks finish, ownership stays put, and retirement closes the system down; only the ongoing phase runs as long as the system stays live—making it the answer whenever a question describes a launch.

## What to Remember

- **Standing phase**: starts at go-live, covers operation and maintenance until switched off, and has no completion criterion (development finishes; this phase does not).
- **Gate**: a proceed decision only real if it can say no based on concrete proof—a sourced constraint, eval score against a baseline, recorded pin, live metric, or routed finding.
- Skipping a gate causes no immediate error and ships a launch-day-working system you cannot reason about later—which is why schedule pressure wins when deadlines override checks.
- Track three production metrics from day one: cost per call, latency, and failures. Cost telemetry is an estimate for trends and alerts only; official billing comes from the provider (never reconcile finance numbers against telemetry).
- Track **refusal events** separately: refusals never produce HTTP errors, arriving on a successful response stream (e.g., the model politely declines instead of failing to connect), so transport-only failure counts read flat while useful answers drop.
- A **model ID** pins you to that exact model for the ID's lifetime (convenience aliases accepted for some earlier models lack this guarantee); pinning keeps behavior steady, not availability.
- Publicly released models retire on Anthropic's schedule with at least 60 days' notice, after which requests fail; partner platforms (Amazon Bedrock, Google Cloud) publish separate dates on different calendars.
- Moving between current models is mostly a drop-in swap, but check for removed features, changed thinking behavior, and changed refusal behavior, and run an eval against the outgoing baseline for regressions.
- **Iteration** routes a production finding back to the requirement it contradicts so it re-enters the lifecycle as a gated change, rather than leaving fragile knowledge held by one person on one shift in an incident record.
- Data retention outlives the application (switching off stops traffic and settles nothing already stored): local session transcripts remain stored for six years by default (or the organization's configured retention period), and Activity Feed data is also kept for six years.

## Endnotes for this chapter

1. The exported cost metric helps you track usage trends, spot high-usage sessions, and assign spend, though these numbers are only estimates. Official billing data comes from your API provider (Claude Console, Amazon Bedrock, or Google Cloud's Agent Platform). Anthropic, *Monitoring* (Claude Code Docs, accessed 2026-09-10), [https://code.claude.com/docs/en/monitoring-usage](https://code.claude.com/docs/en/monitoring-usage)

2. An API error event is logged when an API request to Claude fails. It includes an HTTP status code, unless the failure happens outside HTTP (such as a connection error). A refusal returns `stop_reason: "refusal"` over a successful response stream instead of as an HTTP error, so it does not trigger an API error event. Instead, a separate refusal event lets you track and group how often refusals happen. Anthropic, *Monitoring* (Claude Code Docs, accessed 2026-09-10), [https://code.claude.com/docs/en/monitoring-usage](https://code.claude.com/docs/en/monitoring-usage)

3. Each Claude model ID points to a pinned model version, and the underlying model stays the same for as long as that ID exists. This guarantee applies only to full model IDs, not to the convenience aliases that the Claude API accepts for some older models. Anthropic, *Model IDs and versioning* (Claude Platform Docs, accessed 2026-09-10), [https://platform.claude.com/docs/en/about-claude/models/model-ids-and-versions](https://platform.claude.com/docs/en/about-claude/models/model-ids-and-versions)

4. As newer models launch, Anthropic regularly retires older ones. For publicly released models, Anthropic notifies customers with active deployments at least 60 days before retirement, and requests made after the retirement date fail. Published dates apply only to Anthropic-operated platforms; partner platforms (Amazon Bedrock and Google Cloud) set their own schedules, so a model's status and retirement dates may differ there. Anthropic, *Model deprecations* (Claude Platform Docs, accessed 2026-09-10), [https://platform.claude.com/docs/en/about-claude/model-deprecations](https://platform.claude.com/docs/en/about-claude/model-deprecations)

5. Upgrading to current models is mostly a drop-in change using the same Messages API and tool use patterns. The main things to check are removed features, changes to thinking output, and safety classifier refusals if the new model includes classifiers that the old model did not have. Anthropic, *Migration guide* (Claude Platform Docs, accessed 2026-09-10), [https://platform.claude.com/docs/en/about-claude/models/migration-guide](https://platform.claude.com/docs/en/about-claude/models/migration-guide)

6. Local session transcripts from Cowork and Claude Code on users' machines are stored for six years by default—or for the organization's custom conversation retention period if a finite limit is set—and Activity Feed data is kept for six years. Anthropic, *API and data retention* (Claude Platform Docs, accessed 2026-09-10), [https://platform.claude.com/docs/en/manage-claude/api-and-data-retention](https://platform.claude.com/docs/en/manage-claude/api-and-data-retention)
