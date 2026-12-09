# Chapter 8: Cost Follows What You Resend, Not What You Ask

**Summary**: Each turn in a conversation costs more than the last because every request resends the entire growing conversation history. Token budgeting, usage tracking, and caching all reduce to three questions: what are you resending, what rate are you paying, and what can you reuse instead of reprocessing?

## Carried Cost Across Multi-Turn Conversations

Every API request resends the entire conversation history: the system prompt, tool definitions, every previous message, and every tool result. A 40-turn task sends its first turn 40 times, so total cost grows roughly with the square of the turn count rather than linearly.<sup>[1]</sup>

- **Carried cost:** The charge to resend text already sent and paid for on earlier turns. Although that history does useful work, it grows while your questions stay the same size and outweighs savings from trimming the newest turn.
- **Per-request averages:** Estimates built from an average per-request cost undercount long sessions unless that average came from real multi-turn sessions.
- **Reuse over deletion:** The strongest lever for cutting costs is getting repeated bytes billed at a tenth of normal price via caching, not deleting history.

## Token Pricing: Input, Output, and Cache Rates

A **cost model** starts with one rule: not all tokens cost the same.

| What is charged | Rate, against base input | Quantity |
|---|---|---|
| Input | 1x | The whole request, history included |
| Output | Higher, the pricier side per token | The task, capped by `max_tokens` |
| Cache write, 5 minutes | 1.25x | What is new behind your checkpoint |
| Cache write, 1 hour | 2x | The same, held longer |
| Cache read | 0.1x | What matched a live entry |

- **Output multiplier:** The frontier model prices output tokens at 5x its input rate; **reasoning tokens** count on the output side and are billed at that higher rate.
- **Why output costs more:**
  - **Input:** Processed in a single pass across the entire prompt.
  - **Output:** Generated one token at a time; each new token requires its own pass over all preceding text.
- **Separate budget lines:** Keep input and output separate; using a single averaged token rate underestimates any design that generates substantial text.
- **Fast payback:** A cache read costs a tenth (0.1x) of base input. Five-minute caching (1.25x write) pays back after 1 hit; one-hour caching (2x write) pays back after 2 hits.
- **Stacking multipliers:** Pricing multipliers stack rather than replace each other. Asynchronous submission gives half off every token—including cached tokens—applying directly on top of a cache read.<sup>[2]</sup><sup>[6]</sup>
- **Caps vs. budgets:** Lowering `max_tokens` never makes Claude write more concisely because the cap is invisible to the model; turns needing more room are cut off, discarded, and billed anyway. A **task budget** is visible to the model and changes how it paces its work.<sup>[1]</sup>

## Five Pre-Launch Projection Quantities

| Quantity | Where the number comes from before launch | What losing it does |
|---|---|---|
| Requests per period | The forecast, or the traffic this replaces | You have a rate with no volume to multiply |
| Tokens sent per request | Counted, not estimated: the counting endpoint takes a real request body and returns the count for free without running inference<sup>[5]</sup> | The largest term becomes a guess |
| Tokens returned per request | A sample run across representative inputs | You miss the pricier side of the bill |
| Rates for the model and features chosen | Published per model, per operation | You price a design somebody else built |
| Share of input expected from cache | The prefix you can hold stable | A cached prefix can be overstated tenfold |

Avoid two planning traps:
- **Borrowed baseline:** Scaling last year's per-request cost or another team's numbers imports someone else's token profile and price list.
- **Deferred number:** Claiming token counts cannot be known until production omits the exact quantities your bill depends on.

## Usage Attribution Before Optimization

Log three values on every API call: tokens in, tokens out, and which feature triggered it. Because a single step usually carries most of the spend, **attribution** must precede optimization to avoid degrading everything across the board:
- **Uniform cut:** Forces every feature to shrink regardless of cost contribution or whether it can absorb the cut.
- **Blanket downgrade:** Sacrifices model quality across all traffic to lower spend concentrated in one place.

Three tracking mechanics ensure accurate numbers:
- **Parallel tool calls:** Calls in a single turn share an identifier and repeat the same usage figures; deduplicate instead of adding them up.
- **Subagents:** The plain usage field undercounts when spawning subagents; read the per-model breakdown for the full tree's spend.
- **Multi-call sessions:** Usage totals are reported per call; your code must sum across calls in a session.<sup>[7]</sup>
- **Claude Code metrics:** Attributes recent usage to skills, subagents, plugins, and MCP servers, and exports per-user metrics over OpenTelemetry.<sup>[8]</sup>

## Prompt Caching Mechanics and Failure Modes

Cutting history (keeping only the last two messages, summarizing every turn, or dropping tool results) hurts the product—and summarizing adds an extra billed call per turn. **Prompt caching** reuses repeated history intact.<sup>[1]</sup>

- **Prefix evaluation order:** Built strictly as `tools`, then `system`, then `messages`. Matching is exact, byte for byte; changing anything at one level invalidates that level and everything after it (e.g., changing one tool definition forces the system prompt and all messages to reprocess).
- **Cache checkpoint:** Marks where a reusable stretch ends (up to 4 per request); cache writes happen only at checkpoints. On a miss, a request hashes its checkpoint and walks backward through up to 20 positions looking for an earlier entry.<sup>[3]</sup>
- **Single, layered, and rolling breakpoints:** Place **single** checkpoints after one static prefix, **layered** checkpoints by change cadence (e.g., one after static `tools` + `system` shared across all users, and a second after per-customer docs changing a few times a day so each layer caches independently), and **rolling** checkpoints on recent turns as multi-turn history grows. Never place a checkpoint *after* unique per-request input (like the user's question), or every prefix becomes unique and nothing hits.
- **Dynamic checkpoints:** Placing a checkpoint on a block that changes every request pays for every write and reads nothing back.
- **Moving prefix:** Placing changing text (such as a timestamp or request ID) ahead of stable instructions breaks caching. In an Anthropic test, a 25-token status line at the front of a system prompt pushed a run from $0.59 to $4.24—worse than turning caching off.<sup>[1]</sup> Put per-request changing text at the end, in the newest user turn.

All three conditions must hold together, or caching provides no benefit:

| Condition | Why it matters |
|---|---|
| The prefix is identical | One added word ahead of the checkpoint forces a full reprocess |
| It recurs inside the lifetime | Five minutes by default, refreshed free on each hit, timed from the start of the request rather than the end of the response |
| It clears the minimum length | Varies by model, and a short prompt runs with no caching and no error<sup>[3]</sup> |

- **Silent minimum-length failure:** Prompts below the model's minimum length run with both cache usage counters at zero and no error message.
- **Usage vs. cache diagnostics:** **Usage** tells you *whether* the cache hit; **cache diagnostics** tell you *what changed* by naming the first divergence across `model`, `system`, `tools`, and `messages`.<sup>[4]</sup>
- **Human-in-the-loop lifetime:** Agent loops waiting on humans often resume in minutes rather than seconds, letting 5-minute entries expire unused. A 1-hour cache write costs 2x base input and pays for itself on the very first miss it prevents.<sup>[1]</sup>

## How Wrong Answers Are Built on This Material

Cost wrong answers apply a real cost-saving tactic to the wrong problem via four faulty assumptions:

- **Deleting context when reuse was available.** Truncating history, summarizing every turn, or dropping tool results fits unneeded context (Chapter 7)—not a stable prefix the conversation still needs.
- **Leaving a term out of the cost model.** Never skip output tokens, defer token counts to production, or borrow another app's per-request cost (e.g., short Q&A averages break on long documents).
- **Using an untargeted fix for an unlocated problem.** Uniform cuts, cheapest-model downgrades, and accepting cost growth assume even spend; measure per feature first to find the driver.
- **Treating an invisible control as a budget.** Lowering `max_tokens` only truncates surviving output; it neither stops model work nor lowers spend.

| When the scenario says | The answer is usually | The trap is usually |
|---|---|---|
| Cost per exchange climbs as conversations grow while requests stay constant | Cache the stable prefix (resent history bills at read rate) | Truncating to recent turns or summarizing every turn |
| Unknown which feature drives the bill | Measure token usage per feature first, then decide | Uniform cut, model downgrade, or accepting growth |
| Pre-launch projection needed | Estimate volume, input tokens, output tokens, model rates, and expected cache reads | Scaling a per-request cost from another app |
| Caching is on and read counter sits at zero | Find the byte changing ahead of the checkpoint | Adding checkpoints or using a longer cache lifetime |
| High volume; nobody waits on any single result | Submit requests asynchronously to discount every token | Treating the job as interactive or cutting quality |
| Spend must be capped without wrecking hard turns | Use a model-visible budget backed by a hard limit | Lowering `max_tokens` (discards work, still bills it) |

Ask what each option actually changes: tokens processed, token rate, or bill location—reporting cuts nothing alone, and deleting history is only one lever.

## What to Remember

- **Carried cost:** Resending full history every turn makes long-task cost grow roughly with the square of turn count, even when questions stay the same size (e.g., turn 10 pays to resend turns 1–9).
- **Four pricing rates, not one:** Input costs `1x` (output costs more per token); cache writes cost `1.25x` (5-min) or `2x` (1-hr); cache reads cost `0.1x`, repaying a 5-min write in 1 hit and a 1-hr write in 2 hits; multipliers stack with the asynchronous discount.
- **Five quantities for a projection:** Measure pre-launch: request volume, input tokens, output tokens, model rates, and expected cache share; the counting endpoint returns input token counts free without running inference.
- **Attribution before optimization:** Log input tokens, output tokens, and calling feature per call (blind fixes hurt non-offending features); deduplicate parallel tool calls sharing one identifier, read subagent spend from the per-model breakdown, and sum per-call totals yourself.
- **Prompt caching:** Reuses stable prefixes instead of truncating or per-turn summarizing while history is needed; prefix order is `tools` → `system` → `messages`, and changing one level invalidates it and everything after it.
- **Cache checkpoints:** Mark reusable prefix ends (max 4 per request); writes happen only at checkpoints, and reads walk back up to 20 blocks; never checkpoint per-request changing content (e.g., a live timestamp) or you pay every write and read nothing back.
- **Three caching conditions:** Identical bytes, prefix over the model's minimum length, and repeat hits within 5 minutes (each hit refreshes the 5-min timer free); misses fail silently (no error, both usage counters at zero), and cache diagnostics name the first mismatch among `model`, `system`, `tools`, and `messages`.
- **Task budget vs. `max_tokens`:** A **task budget** is visible to the model and changes what Claude does, whereas `max_tokens` caps responses invisibly—lowering it discards needed turns while still billing them.

## Endnotes for this chapter

1. Every turn in an agentic task resends the entire growing conversation. That means a 40-turn task sends its first turn 40 times, and total cost grows roughly with the square of the turn count. Caching does not stop the resending, but it bills each resend at the cache-read rate (a tenth of the input price), so you pay the 1.25x cache-write rate only on new content. If you put content that changes on every request—like a timestamp or queue position—before the stable prefix, every request turns into a full cache write. In one example, a 25-token status line at the front of the system prompt cost $4.24 per run instead of $0.59, which was more expensive than turning caching off. For a loop that waits on humans between turns, the 1-hour cache duration costs 2x the input price to write instead of 1.25x and pays for itself on the first miss it prevents. A task budget saves money because the model sees a live token countdown and paces itself, whereas `max_tokens` is a safety cap that saves nothing: it limits a single response without the model seeing it, so turns that needed more room get discarded and are still billed. Anthropic, *Optimizing for cost and intelligence* (Claude Platform Docs, accessed 2026-09-09), [https://platform.claude.com/docs/en/about-claude/models/optimizing-for-cost-and-intelligence](https://platform.claude.com/docs/en/about-claude/models/optimizing-for-cost-and-intelligence)

2. Prompt caching multiplies the base input token rate: a 5-minute cache write costs 1.25x the base input price, a 1-hour cache write costs 2x, and a cache read costs 0.1x. That means caching pays for itself after one cache read for the 5-minute duration, or after two reads for the 1-hour duration. These multipliers stack with other pricing modifiers, such as the Batch API discount and data residency. The published rate card lists Claude Fable 5 at $10 per million base input tokens and $50 per million output tokens. Anthropic, *Pricing* (Claude Platform Docs, accessed 2026-09-09), [https://platform.claude.com/docs/en/about-claude/pricing](https://platform.claude.com/docs/en/about-claude/pricing)

3. Cache prefixes are built in the order `tools`, `system`, and then `messages`. Changing anything at one level invalidates that level and everything after it, because a cache hit requires 100% identical prompt segments up to and including the block marked with cache control. You can set up to 4 cache breakpoints. Cache writes happen only at a breakpoint: on each request, the system hashes the prefix at the breakpoint and walks backward one block at a time through a 20-block lookback window to find entries written by earlier requests. If you put the breakpoint on content that changes on every request, the lookback finds nothing—so place it on the last block whose prefix stays identical across the requests that should share a cache. The default cache lifetime is 5 minutes, and it refreshes at no extra cost each time the cached content is used, measured from the start of the request that writes or reads the entry rather than the end of its response. Each model also has a minimum cacheable prompt length. Requests below that minimum run without caching and return no error; you can check this by seeing that both `cache_creation_input_tokens` and `cache_read_input_tokens` are 0. Anthropic, *Prompt caching* (Claude Platform Docs, accessed 2026-09-09), [https://platform.claude.com/docs/en/build-with-claude/prompt-caching](https://platform.claude.com/docs/en/build-with-claude/prompt-caching)

4. Without cache diagnostics, the only sign of a miss is `usage.cache_read_input_tokens` dropping to zero, which does not tell you what changed. When you pass the previous response `id` in `diagnostics.previous_message_id`, the API compares the two requests and reports the first difference as `model_changed`, `system_changed`, `tools_changed`, or `messages_changed` (reporting only the earliest point where they diverge). In short, diagnostics tells you whether the request changed, while `usage.cache_read_input_tokens` tells you whether the cache hit. Anthropic, *Cache diagnostics* (Claude Platform Docs, accessed 2026-09-09), [https://platform.claude.com/docs/en/build-with-claude/cache-diagnostics](https://platform.claude.com/docs/en/build-with-claude/cache-diagnostics)

5. The token counting endpoint takes the same structured inputs you pass when creating a message—including system prompts, tools, images, and PDFs—and returns the total input token count without running the model. It is free to use on all active models and is meant for managing costs ahead of time and routing requests to the right model. Anthropic, *Token counting* (Claude Platform Docs, accessed 2026-09-09), [https://platform.claude.com/docs/en/build-with-claude/token-counting](https://platform.claude.com/docs/en/build-with-claude/token-counting)

6. The Message Batches API runs large volumes of requests asynchronously, cutting costs by 50% and increasing throughput. Most batches finish in under 1 hour, and results are ready within 24 hours. The 50% discount applies to every token in a request, including cached tokens. Anthropic, *Batch processing* (Claude Platform Docs, accessed 2026-09-09), [https://platform.claude.com/docs/en/build-with-claude/batch-processing](https://platform.claude.com/docs/en/build-with-claude/batch-processing)

7. When Claude uses multiple tools in one turn, every message in that turn shares the same ID and reports identical usage data, so deduplicate by ID to avoid counting tokens twice. The result message includes `total_cost_usd` and cumulative usage for that call. When the agent spawns subagents, use the per-model usage map to get full token accounting across the whole tree, because the plain `usage` field undercounts once subagents are nested. Each call returns its own total and the SDK does not track a session-level total, so an app making multiple calls has to add them up itself. Anthropic, *Track cost and usage* (Claude Code Docs, accessed 2026-09-09), [https://code.claude.com/docs/en/agent-sdk/cost-tracking](https://code.claude.com/docs/en/agent-sdk/cost-tracking)

8. The `/usage` command shows detailed token usage for your current session. On a plan, it also breaks recent usage down as a percentage of the total across skills, subagents, plugins, and individual MCP servers, and raises behavior flags when patterns like long context or cache misses make up 10% or more of recent usage. OpenTelemetry export works on every setup and is the only way to stream per-user token and cost metrics into an organization's own observability stack in near real time. Anthropic, *Manage costs effectively* (Claude Code Docs, accessed 2026-09-09), [https://code.claude.com/docs/en/costs](https://code.claude.com/docs/en/costs)
