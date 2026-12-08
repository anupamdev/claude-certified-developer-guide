# Chapter 13: The Loop, the Harness, and What You Stop Owning

**Summary**: *There are three ways to build an agent loop, and choosing one is a practical trade-off. Adopting a framework removes your manual loop, tool routing, and conversation history code in exchange for its subprocess model, configuration format, and data-handling policies; misjudging this leads to rebuilding framework internals or sending regulated data through an unapproved runtime. This chapter covers both sides of that trade-off and shows how to add hooks to enforce rules.*

## Adopting the SDK Deletes Code and Installs Assumptions

Switching from a ~60-line custom loop to the **Agent SDK** removes three pieces of code from your repository:
- The ~60-line message/tool loop.
- The dispatch table mapping tool names to functions.
- The list tracking conversation history.

The SDK still runs the same loop, in the same process, against the same model<sup>[1]</sup>—only maintenance ownership changes. In exchange, your app inherits three assumptions:
- Each session maps to a running process.
- Session transcripts are saved to a local filesystem.
- Tools are declared upfront instead of manually dispatched.

Treat this trade-off as a two-column **ownership ledger** (complexity moves, never disappears):
- **Left column (removed):** loop logic, sandbox, retries, runtime.
- **Right column (inherited):** execution model, configuration format, data-handling policy, external release schedule.

## The Five-Step Loop Ends Only Without Tool Calls

In each cycle, the model receives the user prompt, system prompt, tool definitions, and conversation history, then replies with text, one or more tool call requests, or both. One full cycle is a **turn**, which finishes before handing control back to your application; the loop ends only when a reply contains no tool calls.<sup>[2]</sup>

```
repeat:
    send    system prompt + tool definitions + history + newest input
    receive the reply
    stop    if the reply requests no tools
    execute every tool the reply requested
    return  one result per request, all of them, before the next reply
    check   the turn count and the spend against their ceilings
```

Every loop implementation requires wiring four components:
- **Tool schemas:** Register each tool with a schema naming its arguments.
- **Scoped system prompt:** Limit the prompt to the task and its tools; a broad prompt causes broader, less reliable routing.
- **Complete tool responses:** Execute and answer every tool call from one reply together before requesting the next reply.
- **Exit conditions:** Define explicit stopping rules so the loop halts once work is done.

At run end, branch on the result's **subtype** (four possible states):
- Succeeded.
- Hit the turn ceiling.
- Hit the spend ceiling.
- Interrupted by an error.

Final text is present only on a successful run; reading output text without checking **subtype** breaks in production when a run hits a limit.<sup>[2]</sup> Cost and usage metrics arrive on every **subtype**, including failures, so failed runs remain billable and must be accounted for.<sup>[2]</sup>

## One Session Is One Subprocess: Shell, Directory, Transcript

The SDK is not a thin HTTP wrapper: starting a query spawns a separate CLI subprocess communicated with over standard input and output. That subprocess owns its own shell, working directory, and session transcripts written to local disk, so host memory caps concurrent subprocesses and each process keeps its own filesystem state.<sup>[3]</sup>

Key runtime behaviors:
- **Declarative tools:** Each custom tool has four parts—a name, a description (read by the model to decide whether to call it), an argument schema, and the execution function.<sup>[4]</sup> Tool exceptions do not crash the loop; the SDK catches them and sends an error result back to the model instead of alerting a human.<sup>[4]</sup>
- **Tool availability vs. permissions:** Omitting a tool from the tool list keeps it out of context so the model never attempts it; blocking matching calls via a scoped rule leaves the tool visible, allowing wasted turns trying calls that will never run (Chapter 14 covers permission modes).<sup>[4]</sup>
- **Session continuity through IDs:**
  - **Continuing:** Picks up the most recent session in the working directory.
  - **Resuming:** Returns to a specific session ID.
  - **Forking:** Copies conversation history into a new ID and branches off, leaving the original thread intact.<sup>[5]</sup>
  - *Filesystem caveat:* All three save conversation history, but none save or isolate the filesystem—file edits in a forked run affect every other run in that directory.<sup>[5]</sup>
- **Usage accounting:** Each query reports only its own total (no built-in session-level figure), so multi-call apps must sum totals manually.<sup>[6]</sup> With **subagents**, the per-call usage figure covers only the main loop; obtain whole-tree totals from the per-model breakdown.<sup>[6]</sup>

## Custom Loops Require Hard Constraints, Not Preference

Writing a custom loop directly against the **Messages API** gives full control and full responsibility for context management, parallel tool handling, retry behavior, and exit conditions. It is justified only in three cases:
- A hard constraint rules out the library.
- Your deployment environment cannot accommodate the library's assumptions.
- You need to understand the raw loop before adding abstractions.

Avoid three mistakes that rebuild what the chosen framework already owns:
- **Using the framework only for type definitions:** Adopting the SDK solely for tool shapes while hand-writing the loop and history creates two sources of truth for which history the model saw.
- **Replacing structured tool calls with plain text:** Asking the model to state intent in prose (such as `"Run search for query=billing"`) and parsing it discards the machine-readable schema and forces guessing arguments from sentences.
- **Adding an unrequested persistence layer:** Moving conversation history into a separate store without a durability requirement splits state ownership and creates permanent sync maintenance.

Once you choose a path, let that single choice own the loop, tool dispatch, and history together.

## Data Processing Rules Out Deployment Models Before Preference

**Managed Agents** flips the architecture: Anthropic runs both the agent loop and the execution sandbox. You define the agent once as a versioned resource, reference it by ID, send events in, and stream results back.<sup>[7]</sup>

- **Agent:** Model, system prompt, tools, connected servers, and skills.<sup>[7]</sup>
- **Environment:** Where sessions run.<sup>[7]</sup>
- **Session:** One running instance executing one task.<sup>[7]</sup>
- **Events:** Bidirectional messages.<sup>[7]</sup>

Managed Agent sessions are stateful, storing conversation history, sandbox state, and outputs on Anthropic's side—so neither **Zero Data Retention** nor a **HIPAA business associate agreement** currently covers them.<sup>[7]</sup> Protected health information (PHI) or a zero-retention requirement disqualifies Managed Agents outright, regardless of operational fit.

**Self-hosted sandboxes** keep the loop with Anthropic while moving tool execution onto infrastructure you control, placing filesystem, processes, and network access under local policy.<sup>[8]</sup> However, the model still sees every tool input and tool result to choose the next step—moving tool execution inside your network does *not* keep the conversation inside it.<sup>[8]</sup>

| The question the scenario is really asking | Managed, cloud sandbox | Managed, self-hosted sandbox | SDK, self-hosted |
|---|---|---|---|
| Who runs the iteration | Anthropic | Anthropic | The calling application |
| Where tool code executes | An Anthropic sandbox | A host under local control | A host under local control |
| What limits the agent's network reach | Anthropic's egress controls | Local firewall policy | Local firewall policy |
| Who hardens the image and the runtime | Anthropic | The operator | The operator |
| Whose humans are paged when it stops | Anthropic's | The operator's, for the worker | The operator's |

Self-hosting is a **shared responsibility**, leaving four operator duties:

- **Image and runtime hardening:** Container image quality and runtime hardening stay with you; Anthropic does not inspect your image.
- **Outbound network controls:** Enforce network restrictions locally, or compromised tool execution can reach arbitrary hosts.
- **Key management:** Store the environment key (which claims work and posts results back) in a secrets manager.
- **Data retention and cleanup:** Conversation content and tool outputs pass through and remain in the worker environment; retention, redaction, and deletion follow local policy.<sup>[9]</sup>

Four things remain outside the provider's reach:<sup>[9]</sup>

- Detecting whether your environment key leaked
- Verifying container image contents
- Isolating one tool execution from another inside the sandbox
- Enforcing retention on data that already reached the worker

Self-hosting the SDK requires managing two local-state risks:

- **Ephemeral local disk:** Local disk is lost on restart, scale-down, or node move, and a session store mirrors transcripts alone—add separate storage for memory files and working-directory artifacts.<sup>[3]</sup>
- **Multi-tenant isolation:** Shared-container filesystem settings and project context files can leak data across tenants; disable those settings and isolate each tenant's working and configuration directories.<sup>[3]</sup>

Two named anti-patterns account for most wrong answers:

- **Compliance deferred to a later migration:** Piloting on an easy path with plans to migrate later processes regulated data outside policy for the entire pilot.
- **Exception assumed granted:** Deploying while drafting a policy amendment is the same compliance violation with paperwork.

## Hooks Fire at Fixed Points Regardless of Model Cooperation

A **hook** is a callback executed by the runtime at fixed loop points: before a tool executes, after it returns, on prompt submission, when the agent finishes, when a subagent starts or stops, or before context compaction.<sup>[2]</sup> Hooks run in your application process outside the context window and cost zero tokens to register.<sup>[2]</sup> Unlike system prompt rules (guidance the model weighs against context), hooks are deterministic code.

For example, a pre-tool hook can refuse a call so the tool never runs; the model receives the refusal as the tool result and typically tries another approach.<sup>[10]</sup>

Four mechanics govern hooks:

- **Position determines capability:** Only a pre-action hook can stop execution; post-action hooks can log, replace results before the model reads them, or add context, but cannot undo a sent call. **Audit as prevention** is a classic exam trap—logging arrives one step too late.
- **Most restrictive decision wins:** Precedence is refusal > deferral > asking > allowing; a single refusal blocks the call regardless of any other hook's return value.<sup>[10]</sup>
- **Execution order is not guaranteed:** Matching callbacks run concurrently and finish in any order; each hook must work independently without assuming another ran first.<sup>[10]</sup>
- **Matchers filter tool names, not arguments:** Matchers inspect only the tool name (e.g., file-write or shell tool); argument checks (e.g., blocking a write to `.env`) belong inside the callback.<sup>[10]</sup> Non-blocking callbacks follow the same matching rules for logging, metrics, and notifications, but cannot refuse or alter anything once the loop advances.<sup>[10]</sup>

Managed Agents provides similar control via a **permission policy** per toolset (auto-run vs. pause for human response):

- **Built-in agent toolset:** Allows tools by default.
- **Connected server toolsets:** Ask by default, preventing newly added server tools from running without review.<sup>[11]</sup>
- **Custom tools:** Execute in your application outside permission policies; your code must enforce approval logic.<sup>[11]</sup>

Chapter 21 covers hooks as a safety mechanism. When designing the agent, identify the exact loop point and verify it precedes the action you need to control.

## How Wrong Answers Are Built on This Material

Wrong answers describe real engineering that violates the scenario's constraint or answers a slightly different question:

- **Treating a hard constraint as a tradeoff:** Weighing a data residency rule, retention commitment, or regulation against delivery speed (valid only when no hard rule exists).
- **Half-adoption disguised as caution:** Picking a framework/SDK while hand-rebuilding core parts or adding an unrequested store (e.g., saving conversation history in your own database alongside the SDK), creating dual state ownership.
- **Mistaking logging for prevention:** Proposing logs, traces, or post-run review to block an action; refusals must run pre-execution before the tool returns.
- **Inferring boundaries from where code runs:** Assuming local tool execution prevents data from reaching the provider, or assuming a managed runtime inherits existing compliance coverage—check what each component must see to operate.

| When the scenario says | The answer is usually | The trap is usually |
|---|---|---|
| A residency, retention, or regulatory rule applies and a hosted option is offered | Choose the deployment the rule permits, then lower its operating cost | Weighing the rule against speed, piloting first, or assuming you will get an exception |
| The team chose a framework and is now wiring tools | Let the framework own the loop, tool dispatch, and conversation history | Hand-writing any of those three parts, or adding an unrequested store |
| A specific action must never run | Run a check before the tool executes that can refuse it | Logging it afterward, or only forbidding it in the system prompt |
| Execution must stay inside a network boundary, while orchestration may sit outside | Move tool execution onto infrastructure you control | Assuming nothing crosses to the provider at all |
| A long-running task should not hold a local process open, and no data rule applies | Use a managed runtime that owns the session and the sandbox | Ruling it out by preference, or choosing it when regulated data is in scope |
| The run has to stop on a stated condition | Set an explicit limit that the runtime enforces and reports | Expecting the model to finish on its own when the work looks done |
| Cost must be attributed across a run that spawned subagents | Track usage across the whole agent tree, covering every model that ran | Reading only the main loop's usage figure, which stops at the first level |
| A rule must hold for tools nobody has added yet | Use a default that asks for approval instead of allowing by default | Using an allowlist that only names the tools that exist today |

Identify the scenario's hard constraint first, eliminate disqualified options, and compare only what survives.

## What to Remember

- **The ownership ledger:** Weigh what leaves your codebase against built-in assumptions. Adopting the SDK removes loop, dispatch, and history from your code, running a subprocess per session that writes transcripts to local disk.
- **The agent loop:** Pass prompt, system prompt, tool definitions, and history; return tool results until a reply requests no tools. One cycle is a **turn**, finishing without returning control to the caller.
- **Four essentials on every path:** Register schema-defined tools; scope the system prompt to the task and tools; execute and return all requested tool calls together before the next reply; set explicit exit conditions (never let the model decide when it finishes).
- **Branch on the result's subtype, never on the text:** Outcomes are success, turn limit, spend limit, or error. Final text exists only on success; cost and usage data arrive on all four.
- **Custom loops require a real constraint:** Build one only when a library cannot meet a requirement—never out of unfamiliarity—because you must maintain context management, parallel tool handling, retries, and exit conditions.
- **Half-adoption is the expensive trap:** Hand-writing loop or history alongside a framework creates two conversation sources of truth; parsing tool intent from prose (e.g., `"CALL search"`) discards machine-readable schemas.
- **Managed Agents:** Runs both loop and sandbox via versioned agents accessed by ID. Stateful server-side sessions exclude **Zero Data Retention** and **HIPAA** business associate agreements, ruling out **Managed Agents** whenever either applies.
- **A self-hosted sandbox:** Moves tool execution to local infrastructure while orchestration stays with Anthropic; the model still sees every tool input and result, and operators own image hardening, egress controls, key rotation, and retention.
- **Hooks:** Run at named loop points in your app process (outside the context window, zero tokens); matching callbacks run concurrently in no guaranteed order, the most restrictive decision wins, and matchers filter tool names (like `Bash`), not arguments.
- **Prevention only works before the action:** Pre-execution denial stops a tool call; post-execution code can describe, replace, or annotate results, never undo them. Audit trails and traces satisfy reporting requirements, never prohibition rules.

## Endnotes for this chapter

1. The Agent SDK lets you use the agent loop and context management behind Claude Code as a programmable library in Python and TypeScript. Anthropic, *Agent SDK overview* (Claude Code Docs, accessed 2026-09-09), [https://code.claude.com/docs/en/agent-sdk/overview](https://code.claude.com/docs/en/agent-sdk/overview)

2. Covers how the agent loop works: it receives a prompt along with the system prompt, tool definitions, and conversation history; evaluates and replies with text or tool calls; runs the tools and feeds results back; repeats until a response has no tool calls; and returns a final result. Defines a turn as one round trip that completes without yielding control to the caller. Documents the result subtypes (`success`, `error_max_turns`, `error_max_budget_usd`, and `error_during_execution`), noting that result text is present only on `success` while cost, usage, turn count, and the session identifier appear on every subtype. Also lists commonly used hook events and when they fire, and notes that hooks run in the application process rather than inside the agent's context window, so they consume no context. Anthropic, *How the agent loop works* (Claude Code Docs, accessed 2026-09-09), [https://code.claude.com/docs/en/agent-sdk/agent-loop](https://code.claude.com/docs/en/agent-sdk/agent-loop)

3. Explains that the SDK spawns a separate `claude` CLI subprocess over stdio. There is one subprocess per session, owning a shell, a working directory, and JSONL session transcripts on local disk, so host concurrency is bounded by memory. Notes that agent state on local disk does not survive a container restart, scale-down, or move to another node, and that a `SessionStore` adapter mirrors only transcripts, leaving memory files and other working-directory artifacts to a separate storage strategy. Covers multi-tenant isolation requirements: disable filesystem settings and auto memory, pass a per-tenant configuration directory and working directory explicitly, and set per-tenant egress rules at the proxy. Also notes that Anthropic token costs typically outweigh container infrastructure costs by an order of magnitude or more. Anthropic, *Hosting the Agent SDK* (Claude Code Docs, accessed 2026-09-09), [https://code.claude.com/docs/en/agent-sdk/hosting](https://code.claude.com/docs/en/agent-sdk/hosting)

4. Explains how a custom tool is defined by four parts—a name, a description Claude reads to decide when to call it, an input schema, and an async handler—registered on an in-process MCP server. Notes that the SDK catches uncaught handler exceptions and returns them as error results so a handler error does not stop the agent loop. Separates availability (whether a tool appears in Claude's context) from permission (whether a call is approved once attempted), noting that a scoped block rule leaves the tool visible so Claude may waste a turn trying to call it. Anthropic, *Give Claude custom tools* (Claude Code Docs, accessed 2026-09-09), [https://code.claude.com/docs/en/agent-sdk/custom-tools](https://code.claude.com/docs/en/agent-sdk/custom-tools)

5. Contrasts session operations: continue finds the most recent session in the current directory, resume takes a specific session identifier, and fork creates a new session starting with a copy of the original's history and diverges while leaving the original's identifier and history unchanged. Notes that sessions persist the conversation rather than the filesystem, so file edits made by a forked agent are real and visible to any session working in the same directory. Anthropic, *Work with sessions* (Claude Code Docs, accessed 2026-09-09), [https://code.claude.com/docs/en/agent-sdk/sessions](https://code.claude.com/docs/en/agent-sdk/sessions)

6. Explains that each `query()` call returns its own `total_cost_usd` with no session-level total provided, so an application making multiple calls must sum the totals itself. Notes that the `usage` field covers only the main agent loop and undercounts as soon as nesting occurs, so `modelUsage` or `model_usage` is needed for whole-tree token and cost accounting. Anthropic, *Track cost and usage* (Claude Code Docs, accessed 2026-09-09), [https://code.claude.com/docs/en/agent-sdk/cost-tracking](https://code.claude.com/docs/en/agent-sdk/cost-tracking)

7. Introduces Managed Agents as a pre-built, configurable agent runtime on managed infrastructure, contrasted with direct model prompting through the Messages API for custom agent loops and fine-grained control. Defines four concepts: agent (model, system prompt, tools, MCP servers, and skills), environment (an Anthropic-managed cloud sandbox or a self-hosted sandbox), session (a running agent instance performing a task), and events (messages exchanged between application and agent). Explains that you create the agent once and reference it by identifier across sessions, with results streamed over server-sent events and event history persisted server-side. Notes that Managed Agents is stateful by design—storing conversation history, sandbox state, and outputs server-side—and is therefore not currently eligible for Zero Data Retention or HIPAA Business Associate Agreement coverage. Anthropic, *Claude Managed Agents overview* (Claude Platform Docs, accessed 2026-09-09), [https://platform.claude.com/docs/en/managed-agents/overview](https://platform.claude.com/docs/en/managed-agents/overview)

8. Explains that self-hosted sandboxes keep orchestration on Anthropic's side while moving tool execution into customer-controlled infrastructure, keeping the agent's code, filesystem, and network egress inside that environment. Tool inputs and outputs still flow to Anthropic's control plane where Claude runs so the model can see results and decide the next step. Also compares cloud environments with self-hosted sandboxes across where tools run, network reach, file and repository mounting, memory stores, and lifecycle. Anthropic, *Self-hosted sandboxes* (Claude Platform Docs, accessed 2026-09-09), [https://platform.claude.com/docs/en/managed-agents/self-hosted-sandboxes](https://platform.claude.com/docs/en/managed-agents/self-hosted-sandboxes)

9. Outlines the shared responsibility model for self-hosted sandbox environments: Anthropic secures the control plane, while the customer is responsible for sandbox image quality and runtime hardening, network egress controls, environment service key storage and rotation, isolation of untrusted workloads, per-session credential handling, tool-execution blast radius, and log retention and session content. Lists the four things Anthropic states it cannot do: know that a key leaked, verify the customer's worker build, isolate individual tool executions inside the customer's sandbox, or enforce data retention once session content has reached the customer's worker. Anthropic, *Security model* (Claude Platform Docs, accessed 2026-09-09), [https://platform.claude.com/docs/en/managed-agents/self-hosted-sandboxes-security](https://platform.claude.com/docs/en/managed-agents/self-hosted-sandboxes-security)

10. Explains how hooks control agent behavior: a `PreToolUse` callback returning a deny decision stops the tool call and passes a reason to the model so it avoids retrying. Details the precedence order—deny takes priority over defer, defer over ask, and ask over allow—so any hook returning deny blocks the operation regardless of the others. Notes that all matching hooks run in parallel with non-deterministic completion order, so each must act independently, and that matchers match tool names rather than file paths or other arguments (argument-level filtering happens inside the callback). Also explains that async hook output cannot block, modify, or inject context because the agent has already moved on, making async hooks suitable only for side effects such as logging, metrics, or notifications. Anthropic, *Intercept and control agent behavior with hooks* (Claude Code Docs, accessed 2026-09-09), [https://code.claude.com/docs/en/agent-sdk/hooks](https://code.claude.com/docs/en/agent-sdk/hooks)

11. Explains permission policies, which control whether server-executed tools run automatically or wait for approval: `always_allow` executes the tool with no confirmation, while `always_ask` pauses the session until an approval or denial returns. Notes that the agent toolset defaults to `always_allow` and MCP toolsets default to `always_ask` so that newly added MCP server tools do not run without approval. Points out that custom tools are executed by the customer's own application and are therefore not governed by permission policies. Anthropic, *Permission policies* (Claude Platform Docs, accessed 2026-09-09), [https://platform.claude.com/docs/en/managed-agents/permission-policies](https://platform.claude.com/docs/en/managed-agents/permission-policies)
