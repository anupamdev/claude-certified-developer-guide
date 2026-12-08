# Chapter 4: A Model Choice Is Three Numbers You Were Not Given

**Summary**: *Choosing a model requires explicit accuracy, latency, and cost targets; with only functional requirements, any tier is defensible because the problem is underspecified. This chapter covers those three missing numbers, model tier pricing and capacity limits, independent reasoning and speed controls, and why pinned or upgraded models still drift.*

## When Requirements Lack a Quality Bar, Latency Ceiling, and Cost Per Unit

Functional requirements and acceptance criteria alone never determine a model. Gather the **unstated triple** from stakeholders before evaluating tiers:
- **Quality bar:** Required output accuracy or reliability to pass.
- **Latency ceiling:** Maximum acceptable wait time for a user or system.
- **Cost per unit:** Maximum affordable spend per unit of work.

Three common shortcuts skip this step and fail:
- **Borrowed leaderboard:** Relying on public benchmarks for someone else's workload never sets a passing bar for yours.
- **Mid-tier hedge:** Picking the middle tier to guess all three targets without writing any down.
- **Top of the range by default:** Maximizing quality while leaving speed and cost unbudgeted (the most common and expensive mistake).

## Four Tiers, Ordered by Price and Capability

From lowest cost/capability to frontier: Claude Haiku 4.5, Claude Sonnet 5, Claude Opus 5, and Claude Fable 5.<sup>[1]</sup>

| Tier, cheapest first | Per million tokens, in then out | Documented for |
|---|---|---|
| Claude Haiku 4.5 | $1 and $5 | Real-time work, high volume, subagents<sup>[2]</sup> |
| Claude Sonnet 5 | $2 and $10 | Code, analysis, content, visual understanding, tool use<sup>[2]</sup> |
| Claude Opus 5 | $5 and $25 | Multihour coding agents, refactors, vision-heavy work<sup>[2]</sup> |
| Claude Fable 5 | $10 and $50 | Long-horizon agents, deep reasoning, research<sup>[2]</sup> |

- Verify current names and prices when building; each tier up roughly doubles per-token price alongside capability.
- Hard capacity limits can disqualify a tier before quality testing:
  - Claude Opus 5: 1M token context window by default, up to 128k output tokens.<sup>[2]</sup>
  - Claude Haiku 4.5: 64k output token cap<sup>[3]</sup> (rules it out for single-call outputs above 64k, e.g., an 80k-token file).

## Price on Cost Per Completed Task and the Hardest Tenth

Measure **cost per completed task**, not per-token price—stronger models often finish in fewer turns with less backtracking, offsetting higher token rates.<sup>[1]</sup>
- **Frontier efficiency:** On a research benchmark, the frontier model at `low` effort was more accurate and ~10% cheaper per task than the mid-tier model.<sup>[1]</sup>
- **Mid-upper parity:** On a coding subset, Claude Opus 5 matched Claude Fable 5's accuracy at ~60% of the cost.<sup>[1]</sup>
- **Tail-driven spend:** Easy requests look similar across tiers, but failed tasks charge initial tokens, retries, and downstream problems—in one 20-problem run, 2 problems drove 43% of total spend.<sup>[1]</sup>
- **Budget tier trade-off:** On a graduate-level question set, Claude Haiku 4.5 cost 1/10th per question of Claude Opus 5 and scored 63% vs. 92%.<sup>[1]</sup> Use cheaper tiers when verification is cheap (e.g., unit tests or JSON schema validation), not when undetected errors propagate.
- Drive tier changes with evals (Chapter 19): step up when hardest cases fail; step down when evals prove a cheaper tier meets the bar.

## Reasoning Depth and Raw Speed Are Separate From Capability

Model, thinking, and effort are independent settings (Chapter 1), but tier support varies and can dictate your model before cost matters.
- **`effort` (no beta header required):** Defaults to `high`; accepts `low`, `medium`, `high`, `xhigh`, and `max` (highest levels unavailable on some models).<sup>[4]</sup> Lowering effort reduces latency: `low` effort averaged 4.5 minutes/problem vs. 7.9 minutes at default.<sup>[1]</sup>
- **Adaptive thinking** and **interleaved thinking**:
  - Claude Fable 5 and Claude Mythos 5: adaptive thinking is always on; disabling it returns an error.<sup>[2]</sup>
  - Claude Opus 5: adaptive thinking defaults to on; `thinking: {"type": "disabled"}` is accepted only at `high` effort or below.<sup>[5]</sup>
  - Claude Haiku 4.5: does not support **interleaved thinking**.<sup>[6]</sup>
- **Fast mode:** Runs the exact same model on faster inference with identical quality—up to 2.5x output tokens/sec on Claude Opus 5 and Claude Opus 4.8, priced at $10/$50 per million tokens instead of $5/$25.<sup>[7]</sup>
- **Latency rule:** When quality already meets the bar, lower `effort`, use streaming, or enable fast mode to keep output intact; dropping to a smaller tier changes what is produced.<sup>[8]</sup>

## Frozen Model IDs vs. Changing Systems and Upgrades

- **ID semantics:** From generation 4.6 onward, dateless model IDs name one fixed snapshot—weights never change under an existing ID. On earlier models, dateless short names are moving pointers to the newest dated snapshot.<sup>[9]</sup>
- **Serving layer drift:** Infrastructure around the weights (**serving layer**: router, classifiers, sampling logic) continues to update and can shift behavior on a pinned ID.<sup>[9]</sup>
- **Retirements:** Models deprecate and retire with at least 60 days' notice; post-retirement requests fail, and partner platforms follow their own schedules.<sup>[10]</sup>
- **Upgrades are not drop-in string swaps:**
  - On Claude Opus 4.7+, sending non-default `temperature`, `top_p`, `top_k`, manual thinking budgets, or assistant prefill returns `400`.
  - Omitting `thinking` ran without thinking on Claude Opus 4.8, but enables thinking on Claude Opus 5<sup>[5]</sup>—reasoning tokens consume `max_tokens` and can exhaust tight limits before the final answer.
  - Legacy prompt workarounds are followed literally by newer models and silently inflate spend: prompts tuned for Claude Opus 4.8 cost 36% more/ticket on Claude Opus 5 with no accuracy gain; cleaning them cut cost 14% and raised accuracy.<sup>[1]</sup> (Chapter 18 covers version pinning.)

## How Wrong Answers Are Built on This Material

Wrong exam choices sound like good habits (checking benchmarks, picking mid-tier, upgrading to latest) while hiding one of three flaws:
- **Guessing a target instead of gathering it:** Picking a tier, model, or public benchmark while quality, latency, and cost targets remain blank.
- **Optimizing one metric while leaving two unbudgeted:** Treating a three-way trade-off as a single variable (e.g., max capability breaking cost or latency).
- **Treating a release as a string swap:** Assuming old prompts, settings, and `max_tokens` math carry over—causing `400` errors or silent cost inflation.

| When the scenario says | The answer is usually | The trap is usually |
|---|---|---|
| Functional requirements only, with no numbers for speed, spend, or quality | Gather all three targets first, then choose against them | Naming a tier or benchmark before those numbers exist |
| Spend is the problem, and output quality holds | Cost per completed task, priced on the hardest tenth | Judging per-token price on a typical request |
| Latency is the problem, and output quality holds | A lever that leaves output alone: effort, streaming, or paid speed | Dropping to a smaller tier, which changes what is produced |
| A working integration moves to a newer release | Re-baseline settings, prompts, and token counts | Assuming a drop-in swap because the request shape still works |
| A model in production has a retirement date | Migrate before that date, because later requests fail | Treating deprecation as advisory, or trusting one platform's dates |

**Exam habit:** For every answer choice, identify which of the three numbers it changes and which two it leaves unstated.

## What to Remember

- **Unstated triple** (quality bar, latency ceiling, cost per unit of work): gather all three before shortlisting; no model choice is defensible without them.
- **Capability and price** rise together across Claude Haiku 4.5, Claude Sonnet 5, Claude Opus 5, and Claude Fable 5 (roughly 2× per-token price per step); lineups go stale, so confirm current models and pricing when building.
- Compare **cost per completed task**, not per token—stronger models use fewer turns. Price the hardest tenth: failed tasks charge for tokens, retries, and downstream damage.
- Let **evaluations** drive changes both ways: step up when a tier misses the quality bar on hardest cases; step down when a cheaper tier still holds it.
- **Reasoning options** vary by model: some lack `xhigh` and `max`; **adaptive thinking** is always on and cannot be disabled at the frontier; Claude Haiku 4.5 has no **interleaved thinking**.
- **Fast mode** buys latency only (no capability change): same model at 2.5× output tokens/sec for 2× the standard rate.
- A **dateless model ID** is a fixed snapshot (never a pointer to the newest release), whereas pre-4.6 short names point to the latest dated snapshot; weights stay fixed while the **serving layer** changes.
- A **release** changes behavior, not just the ID string; **model retirement** fails requests after 60 days' notice. Loud breaks: `400` errors on sampling parameters, thinking budgets, and prefill; quiet cost: money lost when stale instructions are obeyed literally.

## Endnotes for this chapter

1. Covers cost and intelligence trade-offs, including how the current models rank from lowest to highest cost and capability, and why you should compare models by cost per completed task (a more capable model finishes in fewer turns with less backtracking). Key results and rules of thumb: on DeepResearch Bench II, the frontier model at low effort was more accurate and about 10% cheaper per task than the mid-tier model; on a SWE-bench Pro subset, Claude Opus 5 alone matched Claude Fable 5 within run-to-run noise at about 60% of the cost; you should price the hardest tenth of a workload rather than the median (in a WideSearch run, two of twenty problems carried 43% of the spend); on GPQA Diamond, Claude Haiku 4.5 cost about a tenth as much per question as Claude Opus 5 at 63% accuracy against 92%; latency averaged 4.5 minutes per problem at low effort compared to 7.9 minutes at the default setting; and in a support-desk audit, prompts written for Claude Opus 4.8 cost 36% more per ticket on Claude Opus 5 with no change in accuracy, while running the audit made the same work 14% cheaper and raised accuracy from 92% to 97% of tickets. Anthropic, *Optimizing for cost and intelligence* (Claude Platform Docs, accessed 2026-09-09), [https://platform.claude.com/docs/en/about-claude/models/optimizing-for-cost-and-intelligence](https://platform.claude.com/docs/en/about-claude/models/optimizing-for-cost-and-intelligence)

2. Covers the documented starting points and example use cases for the four current tiers (Fable 5, Opus 5, Sonnet 5, Haiku 4.5), along with Claude Opus 5's default 1M token context window and 128k maximum output tokens. Also notes that Claude Fable 5 and Claude Mythos 5 have always-on adaptive thinking (no thinking configuration is needed, and a disabled setting returns an error), and lists the per-tier prices of $10 and $50, $5 and $25, $2 and $10, and $1 and $5 per million input and output tokens. Anthropic, *Choosing the right model* (Claude Platform Docs, accessed 2026-09-09), [https://platform.claude.com/docs/en/about-claude/models/choosing-a-model](https://platform.claude.com/docs/en/about-claude/models/choosing-a-model)

3. Lists output limits by model: the current frontier and Opus-class models, together with Sonnet 5, Opus 4.6, and Sonnet 4.6, support up to 128k output tokens per request, while Haiku 4.5, Sonnet 4.5, and Opus 4.5 support up to 64k. Anthropic, *Thinking* (Claude Platform Docs, accessed 2026-09-09), [https://platform.claude.com/docs/en/build-with-claude/thinking](https://platform.claude.com/docs/en/build-with-claude/thinking)

4. Explains the effort parameter, which works on all supported models with no beta header. It defaults to high and offers the levels low, medium, high, xhigh, and max (xhigh is a newer level that some models supporting max do not offer). Anthropic, *Effort* (Claude Platform Docs, accessed 2026-09-09), [https://platform.claude.com/docs/en/build-with-claude/effort](https://platform.claude.com/docs/en/build-with-claude/effort)

5. Details migration changes across recent releases: thinking runs by default on Claude Opus 5 (whereas a request without a thinking field ran without thinking on Claude Opus 4.8), and `max_tokens` remains a hard limit on combined thinking and response text. Disabling thinking is accepted only at effort high or below and is checked on every request. On Claude Opus 4.7 and later, setting `temperature`, `top_p`, or `top_k` to a non-default value returns a `400` error; manual extended thinking with `budget_tokens` returns a `400` error; and prefilling the assistant message returns a `400` error. Anthropic, *Migration guide* (Claude Platform Docs, accessed 2026-09-09), [https://platform.claude.com/docs/en/about-claude/models/migration-guide](https://platform.claude.com/docs/en/about-claude/models/migration-guide)

6. Notes that interleaved thinking runs automatically on every model that supports adaptive thinking without needing a beta header, and that Claude Haiku 4.5 does not support interleaved thinking. Anthropic, *Thinking* (Claude Platform Docs, accessed 2026-09-09), [https://platform.claude.com/docs/en/build-with-claude/thinking](https://platform.claude.com/docs/en/build-with-claude/thinking)

7. Describes fast mode, which delivers up to 2.5 times higher output tokens per second from Claude Opus 5 and Claude Opus 4.8 at premium pricing. It runs the same model on a faster inference configuration with no change to intelligence or capabilities, and is priced at $10 per million input tokens and $50 per million output tokens on the supported models. Anthropic, *Fast mode* (Claude Platform Docs, accessed 2026-09-09), [https://platform.claude.com/docs/en/build-with-claude/fast-mode](https://platform.claude.com/docs/en/build-with-claude/fast-mode)

8. Notes that choosing the right model is one of the most direct ways to reduce latency—with Claude Haiku 4.5 offering the fastest response times—alongside minimizing input and output tokens and streaming responses to improve perceived speed. Anthropic, *Reducing latency* (Claude Platform Docs, accessed 2026-09-09), [https://platform.claude.com/docs/en/test-and-evaluate/strengthen-guardrails/reduce-latency](https://platform.claude.com/docs/en/test-and-evaluate/strengthen-guardrails/reduce-latency)

9. Explains model IDs and versioning: each model ID points to a pinned version whose underlying model stays constant for the lifetime of that ID. From the 4.6 generation onward, IDs are dateless and each serves as a fixed snapshot rather than an evergreen pointer to the latest or best-performing version, with updates shipping under a new ID (models before that generation have short aliases on the Claude API that resolve to the most recent dated snapshot). However, the serving infrastructure around a model—including the request router, safety classifiers, and sampling logic—can change and occasionally cause minor differences in observable behavior on an unchanged model ID. Anthropic, *Model IDs and versioning* (Claude Platform Docs, accessed 2026-09-09), [https://platform.claude.com/docs/en/about-claude/models/model-ids-and-versions](https://platform.claude.com/docs/en/about-claude/models/model-ids-and-versions)

10. Covers model deprecations: Anthropic gives at least 60 days' notice before retiring a publicly released model, and requests to models past the retirement date will fail. Partner-operated platforms including Amazon Bedrock and Google Cloud set their own retirement schedules, so a model's lifecycle status and dates can differ there. Anthropic, *Model deprecations* (Claude Platform Docs, accessed 2026-09-09), [https://platform.claude.com/docs/en/about-claude/model-deprecations](https://platform.claude.com/docs/en/about-claude/model-deprecations)
