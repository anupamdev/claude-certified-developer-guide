# Chapter 12: Known Steps Take a Chain; Unknown Ones an Agent

**Summary**: Control flow—whether code or the model decides what happens next—governs cost, predictability, and flexibility. Giving an agent settled steps wastes a planning call and can push fan-out costs to 15x a regular chat; forcing rigid code onto unpredictable inputs breaks on edge cases. Architecture comes down to one question: what is genuinely unknown before the run starts?

## Known Steps Belong in Code (The Enumeration Test)

Apply the **enumeration test** before building: can you write the step sequence down before the input arrives?
- **Yes:** Code holds the plan; the model executes work inside each step.
- **No:** The model holds the plan; code enforces limits.

Anthropic separates systems by where control flow lives:<sup>[1]</sup>
- **Workflow:** Runs models and tools along paths fixed in code.
- **Agent:** Directs its own process and decides how the task gets done.<sup>[1]</sup>

Why fixed prompt chains outperform agents on settled sequences (e.g., pull diff → check style rules → check missing test updates → summarize → post):
- **Lower cost and latency:** An agent spends its first model call rediscovering a known sequence, adding tokens, round-trip latency, and run-to-run inconsistency.
- **Reproducibility:** Identical requests follow the exact same path every run.
- **Stage isolation:** Each stage takes one input and produces one output, making failures easy to locate and replay with a test fixture.

Scoping rules:
- **Test each workload separately:** A rule-based dependency review and an exploratory debugging assistant yield opposite answers and must not share one structure.
- **Separate judgment from order:** Ambiguous judgment calls (e.g., whether a complex diff needs new tests) stay with the model; deterministic step order stays in code.

## Five Workflow Shapes, Chosen by What Remains Unknown

Choose a pattern by what is still unsettled when the run begins:<sup>[1]</sup>

| What is unsettled when the run begins | The shape that answers it | What it buys, and what it charges |
|---|---|---|
| Nothing. The order is fixed, and each step uses the previous step's output. | A chain of model calls, one per step. | Each call gets an easier job, so accuracy rises. Total latency is the sum of the steps. |
| Which known category the input belongs to. | A classifier call in front of handlers written per category. | Each handler is tuned for one case. A wrong classification sends the request down the wrong branch. |
| Nothing, and the parts do not depend on each other. | Run the parts at the same time and combine them afterwards. | Elapsed time drops toward the slowest part. You still pay for every part. |
| Nothing, except one pass is not trustworthy on its own. | Run the same job several times and reconcile the answers. | Higher confidence when outputs agree. Cost scales with the number of attempts. |
| Which subtasks the input even needs. | A coordinator call that decides the split, workers that run it, and a synthesis pass. | A breakdown that fits each input. A coordinator you now have to manage. |
| How many rounds it takes to meet a written standard. | A producer call and a critic call running in a loop. | Measurable improvement each round when criteria are explicit. Uncapped loops if you do not set a limit. |

Selecting conditions per pattern:<sup>[1]</sup>
- **Prompt chaining:** Fits tasks that split into fixed subtasks; trades higher latency for higher accuracy by giving each call less to do.
- **Routing:** Requires (1) categories that genuinely need separate handling and (2) trustworthy classification; a misrouted request is handled well by the wrong specialist, poisoning every branch.
- **Parallelisation:** Splits independent parts for speed (e.g., checking style and security at once) or repeats the same job for confidence (e.g., running three checks and voting).
- **Evaluator-optimizer:** Requires written criteria and clear gain per round (test: if human feedback would measurably improve the output, this loop likely will too); always cap iterations.
- **Orchestrator-workers:** Sits on the workflow/agent boundary—unlike the other four code-controlled patterns, the model chooses the subtask breakdown per input, introducing coordination, budget, and handoff management.

## An Agent Earns Its Cost on Path-Dependent Discovery

Choose an agent only when a later step exists *because of* an earlier finding—the path is discovered at runtime, not planned (e.g., debugging an unfamiliar system where a stack trace points to one module, which points to another). Input variability alone is a **routing** problem, not an agent problem.

Agent loop execution:<sup>[2]</sup>
1. Model receives the request, system instructions, tool schemas, and conversation history.
2. Model either answers directly or requests a tool call.
3. Code executes the tool and returns ground-truth environmental feedback (without observable feedback, an agent has nothing to adapt to).<sup>[1]</sup>
4. Loop repeats until the model returns a response with no tool calls.<sup>[2]</sup>

Four consequences of the loop:
- **Runtime path:** The model routes over built-up context instead of readable fixed branching logic.
- **Hidden decisions:** Basic operational logs miss key choices that happen inside the transcript.
- **Compounding errors:** A wrong turn at step 4 becomes the input to step 5.
- **No automatic stop:** The loop will not terminate unless code enforces a limit.

Enforcing exit conditions:
- **Never rely on the model to stop:** Pair autonomy with a maximum iteration count.<sup>[1]</sup>
- **Set SDK caps:** Enforce ceilings on tool-use round trips and spend; each returns its own error subtype so code can distinguish a finished run from one cut short.<sup>[2]</sup>
- **Log termination state:** Recording only the final message makes a turn-exhausted run look identical to a succeeded run.

Opposing anti-patterns:
- **Autonomy bought on a settled sequence:** Using an agent on known steps wastes a planning call and adds output variance without new capability.
- **Fixed checklist imposed on an investigation:** Forcing fixed step order on unfamiliar triage (e.g., always checking database latency, auth logs, then UI state) executes irrelevant steps while missing the real clue.

**Baseline rule:** Start by optimizing a single call with retrieval and worked examples; add structure only where that simpler shape demonstrably fails.<sup>[1]</sup>

## Choose Per Path, Not Per System

Production systems commonly combine workflows and agents because the **enumeration test** evaluates a single route, not an entire application:
- **Predictable route:** Keep known sequences in code (e.g., >90% of invoices in documented formats using identical extraction and validation).
- **Unpredictable route:** Invoke model-driven judgment only where the path forks unpredictably (e.g., malformed invoices needing a decision to send back, ask the submitter, or escalate based on the error).

**Whole-system pattern choice** (anti-pattern): Forcing one pattern onto an entire system causes both failures at once—agents on all traffic waste planning calls on routine inputs, while chains on all traffic break on malformed inputs. Traffic logs show what each mistake costs.

## A Coordinator Owns Budget, Validation, and Handoff Contracts

In a **manager or supervisor hierarchy**, one coordinator decomposes requests into specialist subtasks. On the managed-agent surface, each agent has its own model, system prompt, tools, connected servers, and skills in a **context-isolated thread** with its own event stream; tools, servers, and context are never shared.<sup>[3]</sup>

Three architectural properties govern execution:
- **One-level delegation:** Managed-agent delegation goes 1 level deep; adding another coordinator to a coordinator's roster fails validation.<sup>[3]</sup> The SDK exposes a **depth cap** defaulting to 3 layers below the main conversation (configurable down to none).<sup>[4]</sup>
- **Persistent threads:** Coordinators can send follow-ups to a previously called agent, which retains prior turns—enabling multi-turn review loops (e.g., re-checking a revised fix).<sup>[3]</sup>
- **Pooled spend:** A **session budget** sets one cap shared across all threads, pausing individual threads at the limit.<sup>[3]</sup> In the SDK, subagent spend counts toward the query total; once hit, the next spawn fails outright.<sup>[2]</sup>

**Delegation without governance** (accepting unvalidated worker returns) produces incompatible formats (e.g., prose vs. JSON), feeds malformed outputs into downstream stages, leaves worker contradictions unresolved, and surfaces errors directly to the user.

Enforce governance at every handoff with three controls:
- **Per-subagent budget:** Cap each worker so one subagent cannot exhaust the run.
- **Output validation:** Validate each result against an expected shape before forwarding.
- **Explicit handoff contract:** Define required contents for a completed subtask.

Why common alternatives fail:
- **Adding retries and a shared trace:** Aids recovery and debugging, but passes bad outputs downstream unchecked.
- **Letting workers see each other and negotiate:** Shifts contradiction resolution onto workers, abdicating the coordinator's role.
- **Collapsing everything into one call:** Abandons isolation and parallelism instead of governing them.

In Anthropic's research system, short, vague prompts caused subagents to misread assignments or duplicate searches. Include four items in every subtask prompt: a clear objective, expected output format, tool/source guidance, and stopping boundaries.<sup>[5]</sup> Embed effort-scaling rules in the coordinator's prompt (1 agent and a handful of tool calls for simple lookups vs. many for broad research) to avoid spawning dozens of agents on simple queries.<sup>[5]</sup>

## 15x Token Cost Paid Back by Parallel Exploration

Single agents use ~4x the tokens of chat; multi-agent systems use ~15x, multiplying both input and output tokens because every worker holds its own context.<sup>[5]</sup>

- **Benchmark payoff:** A Claude Opus 4 lead agent with Claude Sonnet 4 workers beat a single-agent Claude Opus 4 baseline by 90.2% on an internal research evaluation, driven primarily by higher token spend buying parallel computation.<sup>[5]</sup>
- **Coordination cost:** Passing context between agents costs roughly as much as acting on it.<sup>[6]</sup>

Multi-agent fan-out pays off only on independent, parallelizable work:
- **Many separate sources:** Researching across numerous independent sources.
- **Oversized material:** Material exceeding a single context window.
- **Complex toolsets:** Working across a large set of complex tools.<sup>[5]</sup>

Disqualifying cases:
- **Shared context:** Every agent requires the same context.
- **Heavy dependencies:** Domains with tight inter-step dependencies.
- **Most coding work:** Sequential builds where each step depends on the last, leaving little to parallelize.<sup>[5]</sup>

**Fan-out on a dependent chain** (e.g., splitting draft, review, and edit across parallel workers) fails as a latency fix: elapsed time stays flat while waiting on dependencies, and token spend multiplies across context windows. Every added worker also requires its own retriable-vs.-terminal error logic, backoff, and fallback handling (e.g., one unhandled rate limit stalls final compilation).

Two levers reduce the token multiplier:
- **Use tiered models:** Capable model for the coordinator, cheaper models for workers.
- **Keep worker scopes distinct:** Assign separate territory so workers return distinct findings instead of duplicating spend.<sup>[6]</sup>

## A Subagent Starts Empty: Put Everything Into the Prompt

Under **context isolation**, a non-fork subagent starts with zero parent history. Only the launch prompt string passes parent-to-child (file paths, error text, and prior decisions must be explicit in the prompt); only the child's final message returns to the parent, keeping intermediate tool calls/results isolated (e.g., reading dozens of files adds one summary to the caller).<sup>[7]</sup>

Cross-boundary inheritance rules:
- **Skills do not carry over:** Register required instruction sets directly on the worker.
- **Permission scopes do carry over:** Inherited, not reset at the boundary.
- **Project-level context files load automatically:** Shared project context loads on launch.
- **Parent state stays behind:** Parent conversation, invoked skills, and already-read files do not transfer.<sup>[8]</sup>
- Repeat standing preferences (e.g., `"always format dates as YYYY-MM-DD"`) in the delegation prompt.

Capture attribution at observation time with a **structured record** (file path, symbol, line range, evidence snippet)—downstream synthesizers cannot recover unseen file details. Failing shortcuts:
- **Concatenation offered as integration:** Passing raw transcripts forces the synthesizer to redo attribution from scratch.
- **Regular expressions over summaries:** Regex extracts only what summaries happen to mention, silently dropping omitted findings.

Explicitly block downstream stages on upstream completion so reporting never precedes source stages. Failing workarounds:
- **Generate early, prune later:** Leaves reports structured around unverified claims.
- **Tell the stage to hold off:** Asks the stage to observe state it cannot see.
- **Scan messages for completion phrases:** Guessing done-ness from prose (e.g., `"I am done"`) is unreliable.
- **Fix:** Gate downstream stages on an explicit status flag plus a **structured manifest** from the producing stage.

To fix coverage gaps (coherent output with a thin region), do not retry the same prompt or raise a fixed iteration cap—that re-samples the same blind spot. Have the coordinator name the thin region against intended scope, dispatch targeted follow-up work, and rerun synthesis. Hosted sessions formalize this as a **defined outcome** with a rubric: an independent **grader** evaluates the artifact in a separate context window (uninfluenced by implementation choices) and returns its explanation for the next round.<sup>[9]</sup>

## Memory Scope Is a Design-Time Decision

Agent loop state disappears when a run ends; **memory scope** defines at design time what survives to the next session.

- **Keeping too much in the conversation:** Re-reading full history on every turn increases call size and token cost.
- **Writing too little down:** Unrecorded state disappears when the session closes, breaking continuity.

| Scope | What is still there next session | What it costs | What it drops |
|---|---|---|---|
| Held in the conversation | Nothing. State survives turns, not restarts | No retrieval setup; token cost grows with every turn | Everything, on a new session or a clear |
| Written to external storage | Whatever was saved, readable across sessions, users, and instances | Retrieval latency, plus read and write logic to maintain | Nothing on the storage side |
| Condensed and reinjected | A summary of the earlier conversation | Less per session than replaying the full history | Any detail the summariser left out |
| Nothing kept | Nothing, by design | No overhead at all | Everything from earlier sessions |

- **Prototype trap:** Appending every message to a list works initially, then drives up cost and latency as the context window fills—choose **memory scope** at design time instead of refactoring under production deadlines.
- **Memory store (managed platform):** Mounts external documents into the session as a directory pointed to by a system prompt note.
  - Accessed via standard file tools; every change creates an immutable version (audit trail and point-in-time recovery); supports read-only access for shared reference material.<sup>[10]</sup>
- **Resumability** is separate from memory or persistence: long-running tasks (e.g., 30-minute runs through defined intermediate points) need process-independent state to reload from the last completed checkpoint instead of restarting.
  - **Longer timeouts:** Make interruptions rarer, not survivable.
  - **Duplicate parallel runs:** Double cost and still fail together on shared errors.
  - **Recommended pattern:** Pair model adaptability with deterministic retry logic and regular checkpoints so interrupted runs resume where the error hit.<sup>[5]</sup>

## Frameworks Wrap the Same Loop and Cost Visibility

- **Agent frameworks** (Strands, LangGraph, PydanticAI, Anthropic's own SDK) standardize repetitive loop plumbing:<sup>[1]</sup>
  - Calling the model
  - Defining and parsing tools
  - Chaining calls together
- **Visibility tradeoff:** Abstraction layers hide underlying prompts and responses, complicating debugging and causing bugs from false assumptions about underlying behavior.
- **Best practice:** Start directly against the model API (many patterns take only a few lines); if using a framework, understand its internals and reduce abstraction moving toward production.<sup>[1]</sup>
- **Loop ownership:**
  - **Direct Messages API:** You control every loop iteration and exit condition.
  - **SDK:** Runs the loop inside your process, handling tool execution and loop structure.
  - **Hosted agent service:** Loop and sandbox run remotely; you define the agent once as a versioned resource, send events in, and stream results out.<sup>[11]</sup>
- **Core rule:** A framework only determines who maintains the loop—not whether the task needed a loop.
- **Executable orchestration:** When coordination outgrows one conversation, move the plan into an executable script (e.g., Python) that invokes each step in order—keeping branching and intermediate results out of context windows so the conversation receives only the finished answer (**enumeration test** applied to coordination).<sup>[12]</sup>

## How Wrong Answers Are Built on This Material

Distractors name real architectures shipped in production; spot wrong answers by identifying one of four invalid assumptions:

- **Autonomy on a settled sequence:** Lets the model plan steps that are repeatable, fixed, or already run by hand, wasting a model call to decide what is already decided. Use dynamic planning only when the next step depends on earlier findings (e.g., do not let an agent invent steps for a fixed three-step invoice check).
- **Broken isolation:** Shares one conversation across agents, forwards all prior messages to every agent, or removes the coordinator, destroying delegation isolation. At handoffs, check what specific information is passed rather than whether a fact is visible somewhere.
- **Monitoring, negotiation, or cleanup instead of coordination:** Real practices aimed one step away from the actual failure:
  - **Tracing, retries, and dashboards** do not stop bad data from moving downstream.
  - **Peer-to-peer reconciliation** asks workers to settle contradictions the coordinator exists to resolve.
  - **Generating first and pruning later** leaves overall structure shaped by unsupported claims.
- **Capacity instead of structure:** Scales a parameter instead of fixing design—name the changed parameter and check if the scenario actually points to it:
  - **Larger context window** for interleaved sub-problems that already fit.
  - Higher **iteration limit** for a coverage gap (merely re-samples the same broad effort).
  - Longer **timeout** for interruptions requiring survivability, not avoidance.

Match the pattern to what the scenario does, not its industry wrapper.

| When the scenario says | The answer is usually | The trap is usually |
|---|---|---|
| The steps are repeatable, known, or already run by hand | A fixed sequence of prompts, one per step | Letting the model plan a route that is already decided, or randomising it |
| The correct path is unknown at the start and depends on what is found | Adaptive planning that updates after each discovery and carries findings forward | A fixed checklist, ignoring intermediate results, or restarting when a lead dies |
| One system holds a stable-rule workload and an open-ended one | Separate structures, split by whether the next step is known in advance | Forcing one structure onto both workloads, or stuffing everything into one giant prompt |
| Findings reach a later stage attached to the wrong file, or missing detail | Writing a structured record right where the observation was made | Concatenating transcripts, pattern-matching summaries, or asking the last stage to reconstruct it |
| A later stage runs before an earlier one has finished | Blocking it on an explicit status and manifest set by the producing stage | Guessing completion from prose, or generating first and pruning after |
| A top component interprets requests and subordinates keep their own histories and tools | A coordinator pattern with isolated context per subagent | Treating it as one shared history, a linear pipeline, or retrieval from an index |
| Workers return contradictory or malformed output that moves downstream anyway | Per-worker budgets, explicit contracts, and schema validation before handoff | Retries plus a shared trace, peer negotiation, or collapsing to a single call |
| One request interleaves several unrelated sub-problems and progress gets lost | One worker per sub-problem, with completion tracked by the coordinator | A larger context window, or asking a single agent to keep its own running tally |
| Output is coherent but one region of the material is thin | A coverage check against what should be there, plus targeted follow-up work | Repeating the broad assignment, raising the iteration count, or hiding the thin section |
| Subtasks have different success criteria and one may hand work back | A state-driven structure with explicit transitions between subtasks | A linear chain with no return path, or one giant loop holding every tool |
| A task runs for tens of minutes and has named intermediate points | Saving state at each point and reloading from the last checkpoint when resuming | A longer timeout, or a duplicate copy running in parallel |
| Cost multiplied after a fan-out and the answers barely improved | Checking whether the pieces were ever independent; a single agent may fit | Treating parallel workers as a latency fix, or adding even more of them |
| One flow has a routine majority and a small unpredictable remainder | A coded sequence for the routine path, calling the model only where it forks | Choosing one pattern for the entire system, in either direction |

**Exam rule:** Before comparing options, separate what is settled at start from what is unknown at runtime—wrong answers almost always put a decision on the wrong side of that line.

## What to Remember

- **The enumeration test:** Steps known before input arrives (**yes**) → code holds the plan, model executes each step. Unknown (**no**) → model holds the plan, code enforces turn caps, spend caps, and validation.
- **Workflows vs. agents:** Both use the same model and tools; the difference is who owns the next decision—**workflows** follow code-fixed paths, while an **agent** directs its own process and decides how to complete the task.
- **Five workflow shapes** (chosen by what is unknown upfront):
  - **Chaining:** Fixed step sequence.
  - **Routing:** Known input categories needing distinct handling.
  - **Parallelisation:** Independent tasks or repeated attempts.
  - **Orchestrator-workers:** Input-dependent subtasks.
  - **Evaluator-optimizer:** Clear criteria where another round measurably improves output.
- **Adaptive agents:** Use only when a later step depends on an earlier finding (e.g., exploring an unfamiliar system); variable input alone is a **routing** problem, not a reason for model autonomy.
- **Exit conditions:** Agent loops do not stop reliably on their own—enforce a max turn count and spend ceiling returning distinct error states instead of relying on the model to finish.
- **Coordinator role:** Owns per-worker spend limits, completion criteria, handoff contracts, and shape validation (e.g., catching `"Here is your JSON:"` prose before it breaks a parser). Tracing and retries do not stop bad downstream outputs, and direct worker-to-worker negotiation bypasses boundary enforcement.
- **Delegated subtasks:** Require an objective, output format, named tools and sources, and clear boundaries; vague instructions cause misread assignments or duplicated work.
- **Cost multiplier:** Single agent ≈ 4× a chat; multi-agent ≈ 15× (each worker spends tokens on its own context). Justified only by genuine parallel exploration (separate sources, material >1 context window, or many tools)—tightly coupled work pays fan-out cost without parallel benefit.
- **Per-worker failure handling:** Apply retries, backoff, and fallbacks per worker separately; fan-out multiplies failure points, and one stalled worker blocks synthesis indefinitely.
- **Subagent isolation:** A **subagent** starts without parent conversation history—receiving only the launching prompt and returning only its final message; permission scope carries over, while skills do not.
- **Record facts at the source:** Unrecorded facts cannot be recovered downstream—whichever stage sees a detail must write down file path, symbol, line range, and evidence snippet, and drive sequencing from an explicit producer-set status rather than parsing prose.
- **Memory scope** (decide at design time; resumability requires state outliving the process, whereas longer timeouts only make interruption rarer):
  - **In-conversation:** Ends at the session boundary.
  - **External storage:** Survives across sessions and users, adding retrieval latency.
  - **Summarisation:** Keeps only what the summariser chose to save.
  - **Stateless:** Keeps nothing by design.
- **Agent frameworks:** Wrap the same loop while hiding underlying prompts and responses; start directly against the model API, understand what abstractions do beneath, and strip extra layers for production.
- **Choose per path:** Run the **enumeration test** per route, not system-wide—use code for predictable routes and model-driven steps only at unpredictable forks; one system-wide choice triggers both failure modes (paying agent planning cost on predictable paths while lacking a clean exception branch).

## Endnotes for this chapter

1. Covers the difference between workflows (where LLMs and tools follow predefined code paths) and agents (where the model dynamically directs its own steps and tool use), with the augmented model as the basic building block. It details the five workflow patterns—prompt chaining, routing, parallelisation (including sectioning and voting), orchestrator-workers, and evaluator-optimizer—along with when to pick each one. It also recommends starting with the simplest approach by optimizing a single call with retrieval and in-context examples before adding structure, noting that agentic systems trade higher latency and cost for better task performance. Finally, it highlights using environment ground truth at each step, setting stopping conditions like a maximum iteration count, and treating frameworks carefully: while frameworks simplify model calls, tool parsing, and chaining, their extra abstraction layers hide prompts and responses, make debugging harder, and often cause errors from wrong assumptions about what runs underneath—so it is best to strip back those layers when moving to production. Anthropic, *Building Effective AI Agents* (Anthropic Engineering, accessed 2026-09-09), [https://www.anthropic.com/engineering/building-effective-agents](https://www.anthropic.com/engineering/building-effective-agents)

2. Explains the agent loop—receive a prompt, evaluate and respond, run tools, repeat until a response has no tool calls, and return the final result—and defines a turn as one round trip of tool calls and results. It covers the maximum turn and maximum budget options, which track tool-use round trips and spend and return `error_max_turns` or `error_max_budget_usd` result subtypes when hit. The budget cap also includes subagents: their spend counts toward the query total, and new subagent spawns fail once the cap is reached. Anthropic, *How the agent loop works* (Claude Code Docs, accessed 2026-09-09), [https://code.claude.com/docs/en/agent-sdk/agent-loop](https://code.claude.com/docs/en/agent-sdk/agent-loop)

3. Describes how multiagent orchestration lets a coordinator run other agents in parallel, each in its own isolated context and persistent session thread with its own conversation history. Every agent uses its own model, system prompt, tools, MCP servers, and skills—none of these are shared—and because threads persist, a coordinator can send follow-ups to a previously called agent that still remembers earlier turns. Delegation only goes one level deep (up to 20 unique agents in a roster): trying to reference an agent that has its own roster fails the create or update request with a validation error. Finally, the session budget is a single cap shared across all threads in the session, pausing threads independently as the limit is hit. Anthropic, *Multiagent orchestration* (Claude Platform Docs, accessed 2026-09-09), [https://platform.claude.com/docs/en/managed-agents/multiagent-orchestration](https://platform.claude.com/docs/en/managed-agents/multiagent-orchestration)

4. Explains that you can cap subagent depth, concurrency, and spend. By default, subagents can spawn their own subagents up to three layers below the main conversation, though this limit is configurable and setting it to one turns nesting off completely. Anthropic, *Create custom subagents* (Claude Code Docs, accessed 2026-09-09), [https://code.claude.com/docs/en/sub-agents](https://code.claude.com/docs/en/sub-agents)

5. Details how a lead agent analyzes a query, plans a strategy, and spawns subagents to explore different angles at the same time. Single agents use roughly four times as many tokens as standard chat, while multi-agent systems use roughly fifteen times as many; in an internal research eval, a multi-agent system led by Claude Opus 4 with Claude Sonnet 4 workers beat single-agent Claude Opus 4 by 90.2%, with token usage explaining most of the performance difference. This pattern pays off for heavily parallel work, information exceeding one context window, or numerous complex tools—but not when agents must share the same context, when tasks have heavy cross-agent dependencies, or for most coding tasks. Each delegated subtask needs a clear objective, output format, tool and source guidance, and explicit boundaries, since short, vague prompts led subagents to misread tasks or repeat each other's searches and leave gaps. It also covers effort-scaling rules in the lead agent's prompt and handling statefulness, compounding errors, and durable execution: because full restarts are costly, deterministic safeguards like retry logic and regular checkpoints let the system resume from where an error happened. Anthropic, *How we built our multi-agent research system* (Anthropic Engineering, accessed 2026-09-09), [https://www.anthropic.com/engineering/multi-agent-research-system](https://www.anthropic.com/engineering/multi-agent-research-system)

6. Shows that multiagent setups work well for highly parallel problems with independent parts, but struggle when subtasks depend on each other. In a vulnerability-scanning study, independent parallel agents and a coordinating swarm uncovered mostly different issues, sharing only twelve vulnerabilities in common. It also highlights a knowledge-transfer penalty: passing context between agents costs about as much as acting on that context directly. Anthropic, *Patterns and problems in multiagent systems* (Anthropic Research, accessed 2026-09-09), [https://www.anthropic.com/research/multiagent-systems](https://www.anthropic.com/research/multiagent-systems)

7. Explains that subagents are separate instances, each running in its own conversation that starts fresh unless forked. Intermediate tool calls and results stay inside the subagent, and only its final message goes back to the parent. Because the only information sent from parent to subagent is the Agent tool's prompt string, any file paths, error messages, or decisions it needs must be written directly into that prompt. Multiple subagents can run at the same time—so independent subtasks finish in the time of the slowest one—and each can have its own system prompt and restricted tool set. Anthropic, *Subagents in the SDK* (Claude Code Docs, accessed 2026-09-09), [https://code.claude.com/docs/en/agent-sdk/subagents](https://code.claude.com/docs/en/agent-sdk/subagents)

8. Notes that a non-fork subagent starts with a clean, isolated context window and cannot see the parent's conversation history, previously used skills, or already-read files. Its starting context includes only its own system prompt, the delegation message, the project context-file hierarchy, preloaded skills listed in its definition, and a git snapshot. Any standing preference from the main conversation must be repeated in the delegation prompt, and the main conversation's output style and auto memory never carry over. Anthropic, *Create custom subagents* (Claude Code Docs, accessed 2026-09-09), [https://code.claude.com/docs/en/sub-agents](https://code.claude.com/docs/en/sub-agents)

9. Covers how an outcome defines what the finished result should look like and how to judge its quality, letting the agent self-evaluate and iterate toward that goal. An automatically provisioned grader checks the artifact against a required rubric inside a separate context window—preventing the main agent's implementation choices from biasing the review—and sends back an explanation of which criteria passed or failed for the next round. Possible evaluation results are `satisfied`, `needs_revision`, `max_iterations_reached`, `failed`, and `interrupted`. Anthropic, *Define outcomes* (Claude Platform Docs, accessed 2026-09-09), [https://platform.claude.com/docs/en/managed-agents/define-outcomes](https://platform.claude.com/docs/en/managed-agents/define-outcomes)

10. Explains that sessions start with a fresh context by default and lose any built-up state once they end. A memory store fixes this by providing a workspace-scoped set of text documents mounted as a directory inside the session sandbox, which the agent reads and writes using normal file tools (with a description of each mount automatically added to its system prompt). Every update creates an immutable version for an audit trail and point-in-time recovery, and access defaults to read-write with read-only also supported. Anthropic, *Using agent memory* (Claude Platform Docs, accessed 2026-09-09), [https://platform.claude.com/docs/en/managed-agents/memory](https://platform.claude.com/docs/en/managed-agents/memory)

11. Contrasts two ways to build: prompting the model directly through the Messages API (best for custom agent loops and fine-grained control) versus using a pre-built, configurable agent runtime on managed infrastructure (best for long-running, asynchronous work). With the managed runtime, you define the agent once as a versioned resource, then your application sends events and streams results back. Anthropic, *Claude Managed Agents overview* (Claude Platform Docs, accessed 2026-09-09), [https://platform.claude.com/docs/en/managed-agents/overview](https://platform.claude.com/docs/en/managed-agents/overview)

12. Explains the difference between Claude-led orchestration and dynamic workflows. With subagents, skills, and agent teams, Claude acts as the orchestrator—deciding turn by turn what to spawn next—and every result lands in a context window. A dynamic workflow moves that control logic into a script that handles the loops, branching, and intermediate results, keeping only the final answer in the conversation's context, which makes it ideal when a task needs more agents than one conversation can coordinate. Anthropic, *Orchestrate subagents at scale with dynamic workflows* (Claude Code Docs, accessed 2026-09-09), [https://code.claude.com/docs/en/workflows](https://code.claude.com/docs/en/workflows)
