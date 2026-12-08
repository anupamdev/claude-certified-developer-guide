# Chapter 9: The Description Is the Input, Not the Documentation

**Summary**: On every request, Claude selects tools from the names, descriptions, and schemas compiled into the system prompt, so descriptions must state explicit scope boundaries rather than passive developer notes. This chapter covers the five-stage tool exchange, tool descriptions and schemas, dispatch-time validation, actionable errors, and the double cost of oversized tool sets.

## Tool Selection and Boundary Clauses

- When a request is ambiguous (e.g., `"Pull up everything on Hartley."`) and two tools both match—such as `search_customers` (takes name or account number; returns profile records) and `search_orders` (takes customer or order identifier; returns line items and delivery state)—Claude cannot pause to ask a follow-up question and emits a tool call immediately.
- A wrong pick runs an unwanted query whose results still look like a real answer.
- On every request, the API builds tool names, descriptions, and schemas into the system prompt.<sup>[1]</sup> The **tool definition** is the exact selection input the model reads, not passive documentation.
- **Boundary clause rule:** Every description needs a **boundary clause** stating which requests the tool does *not* serve and which tool serves them instead (e.g., `search_customers`: `"Do not use this for order history or delivery status; use search_orders instead."`).

## The Five-Stage Tool Exchange

- Claude never executes tools directly; it emits a structured request, your code runs the operation, and you return the result.<sup>[1]</sup>
- Always treat every `tool_use` block as a proposal from a non-deterministic caller, never guaranteed-valid input.

| Stage | Who acts | What you owe | The failure it produces |
|---|---|---|---|
| Definitions sent with the request | You | Names, descriptions, and schemas on every call | Wrong tool picked, or context spent on unused tools |
| `stop_reason: "tool_use"` returns with `tool_use` blocks (`id`, `name`, `input`)<sup>[3]</sup> | Claude | Nothing yet | |
| Proposal is checked | You | Schema checking, plus an approval gate when irreversible | Malformed call sent to a remote service |
| Operation runs | You | Bounded retries for temporary failures | One timeout ends the whole run |
| Outcome goes back | You | One `tool_result` per call, echoing `tool_use_id`, placed first in the immediately following user turn<sup>[3]</sup><sup>[4]</sup> | Validation error, or result attached to the wrong call |

- **Server-executed tools** collapse the middle three stages: Anthropic runs them internally and returns resolved `server_tool_use` blocks, so you owe no `tool_result`. If a loop hits its iteration cap, it returns **`pause_turn`**, and you resend the conversation to continue.<sup>[1]</sup>
- **Control trade-off:** Validation, approval gates, and audit records require infrastructure you own (Chapter 12 covers the full loop).

## Writing Tool Descriptions and `tool_choice`

- Describe a tool as if explaining it to someone joining your team;<sup>[10]</sup> Claude guesses any omitted detail from surface clues like the tool name.

| Left out | What Claude is unsure about | What it does instead |
|---|---|---|
| What comes back | Whether this tool answers the request | Calls it, reads the result, then calls the other tool too |
| Which identifiers are accepted | Whether it has the right key kind | Passes whatever identifier it has, even the wrong kind (e.g., email instead of account ID) |
| Where the tool stops | Whether a neighboring tool fits better | Matches request wording against the tool name |

- **Target 3–4 sentences** per description with four parts (avoid burying trigger conditions in long prose where they get drowned out):
  - **What it does:** the operation performed.
  - **When to use it:** the intent or situation served.
  - **What it returns:** the data or fields sent back.
  - **The boundary clause:** which requests it does *not* handle and which tool handles them instead.
- **Use namespacing:** Group related tools under a shared prefix by service or resource (e.g., `customers_search`, `orders_search`). Even prefix vs. suffix choice shifts tool-use evaluation scores.<sup>[10]</sup>
- **Avoid history references:** Never reference earlier conversation turns in a boundary clause; once history is trimmed, those turns vanish and the rule fails silently.
- **Anti-pattern (name-only trimming):** Descriptions are billed on every request, but a name alone cannot tell Claude *when* a tool applies. Moving guidance to a separate file removes it from the model's view; moving it to the system prompt bills the same tokens without keeping guidance next to the tool.
- **Enforce mandatory steps with `tool_choice`:** Prompt instructions stay advisory and cause intermittent misses. `tool_choice` accepts four modes:<sup>[2]</sup>
  - `auto`: Claude decides whether to call a tool.
  - `any`: Forces at least one tool call.
  - `tool`: Forces a specific named tool (name it in `tool_choice` on the first request to enforce a required first step).
  - `none`: Disables tool calls.
- Under `any` or `tool`, the API prefills the assistant message so no natural-language text appears before the call.<sup>[2]</sup>

## Schema Design, `required`, and Strict Mode

- Descriptions govern which tool Claude picks; schemas govern the arguments sent inside it.
- **`required` array pitfalls:**
  - **Marking every field required:** Forces Claude to invent values (e.g., `"N/A"`) when no real source exists.
  - **Marking too few fields required:** Calls arrive missing key parameters, forcing your function to invent defaults.
  - **The rule:** Mark a field required only when the operation is meaningless without it.
- **Constrain remaining fields:**
  - **Use enums:** Fixed choices prevent Claude from guessing from prose.
  - **Name formats on the parameter:** Stating expected formats (e.g., `YYYY-MM-DD`) in parameter descriptions prevents shape mistakes better than system prompt instructions.
  - **Provide `input_examples`:** Attach valid sample inputs directly to the tool definition for nested or format-sensitive inputs. The API validates every example against your schema and fails invalid ones with a `400` error.<sup>[2]</sup>
- **Use `strict: true`** when malformed arguments would break downstream code: it constrains token generation to schema-valid output (e.g., guaranteeing an integer arrives as an integer rather than `"42"`).<sup>[5]</sup> It supports a subset of JSON Schema; a `pattern` using a backreference, lookaround, or word boundary fails to compile.<sup>[4]</sup>

## Dispatch Validation and Approval Gates

- Validate arguments against the schema at dispatch—between a non-deterministic caller and an irreversible external write—and handle validation failures as a normal path rather than crashing.
- **Avoid three shortcuts that forfeit dispatch protection:**
  - **Loosening the schema until nothing fails:** Turns local checks into remote failures at the external service.
  - **Logging the problem and running anyway:** Forwards known-invalid inputs regardless.
  - **Retrying the exact same request unchanged:** Repeats a non-deterministic step with no retry limit.
- **Approval gate:** Place human review at dispatch for irreversible actions, plans about to execute, and results outside expected bounds. The Agent SDK models this as a callback that pauses execution with three options:<sup>[9]</sup>
  - **Allow:** Run the proposed tool call.
  - **Allow with modified input:** Edit the arguments, then run it.
  - **Deny with a message:** Block the call and give Claude an actionable constraint to route around (silent denials leave the model guessing).
- **Mechanical trap:** Never match on serialized argument strings—Unicode and slash escaping (`/` vs `\/`) differ across model versions. Parse the JSON first and compare parsed values.<sup>[4]</sup>

## Returning Actionable Tool Errors

| What you return | What Claude now believes | What follows |
|---|---|---|
| Plausible placeholder record | Placeholder is a real fact | Fake data flows downstream without warning |
| Empty success | Lookup ran and matched nothing | Someone is falsely told no records exist |
| Nothing, with tool quietly disabled | It still has that capability | Tries to work around a gap it cannot name or report |
| `is_error` set, with a short statement of what failed<sup>[3]</sup> | A failure, clearly described | Retries, routes around it, or reports the limitation |

- Return actionable errors instead of bare error codes or tracebacks<sup>[10]</sup> (e.g., `"Invalid date; use YYYY-MM-DD"` instead of `"Error 400"`).
- Handle temporary issues like timeouts inside tool code using backoff and a bounded retry count so retries do not clutter the conversation.
- Never turn a failure into a fake success: a visible error stops a bad step immediately, while an invented value pushes the workflow in the wrong direction.

## Overlapping Tool Sets Charge Twice Per Request

Catalog growth degrades selection accuracy—fastest when overlapping descriptions make two tools look identical:

- **Lower accuracy:** Selection accuracy degrades above 30 to 50 tools loaded at once.<sup>[8]</sup>
- **Higher token cost:** 50 tool definitions consume 10,000 to 20,000 tokens.<sup>[8]</sup> Definitions and the API's tool-use system prompt are billed on every request, even when no tool is called.<sup>[6]</sup>

Keep tool sets lean with three rules:

- **Consolidate one resource:** Group operations on a single resource under an `action` parameter (e.g., `manage_issue` with `action` set to `"create"`, `"update"`, or `"close"`) to shrink the list without hiding features.<sup>[2]</sup> Avoid the **catch-all dispatcher** anti-pattern: merging unrelated operations into one generic tool with a free-text argument strips per-operation schemas and leaves the same choice with fewer guardrails.
- **Scope tools per task:** Expose only tools the current task needs to cut tokens and candidate confusion. Avoid the opposite anti-pattern of creating separate tools for minor variations.
- **Load on demand:** **Tool search** keeps full definitions out of context until Claude looks them up (Chapter 10 covers large-catalog servers).<sup>[7]</sup><sup>[8]</sup> Use it above ~20 mostly idle tools (tradeoff: one extra round trip on first lookup); below ~10 tools, send all definitions up front.<sup>[7]</sup><sup>[8]</sup>

## How Wrong Answers Are Built on This Material

Wrong exam options often apply valid techniques (sharper prompts, lower temperature, fewer tools, routers) to the wrong mechanism. Four traps turn them wrong:

- **Advice instead of enforcement:** Prompt instructions only nudge behavior; schemas, `strict`, and `tool_choice` enforce rules.
- **False success instead of failure:** Returning placeholder data, empty results, or silently dropping a tool hides a stoppable error and corrupts downstream steps.
- **Moving the choice instead of removing it:** Merging distinct tools into one generic tool, keyword routing, or moving descriptions into the system prompt preserves ambiguity with less structure.
- **Wrong-mechanism tuning:** Lowering temperature cannot fix a missing parameter; reordering `tools` does not prioritize earlier items.

Match the fix to the mechanism, never the domain story:

| When the scenario says | The answer is usually | The trap is usually |
|---|---|---|
| Two tools get confused, and their descriptions are short or autogenerated | Rewrite each description to state when to use it and its boundary against the other tool | Merging them, routing around them, or telling the model to be more careful |
| Required parameters go missing from calls | Tighten the schema using the `required` array, enums, and per-parameter formats | Changing a sampling setting or adding an instruction in the prompt |
| Arguments arrive that the schema never declared | Validate arguments at dispatch as a known error path | Relaxing the schema, or logging the issue and dispatching anyway |
| A tool times out intermittently and the run dies | Use bounded retries inside the tool, then return a structured error | Returning a fake record, returning an empty success, or removing the tool |
| Definitions dominate context and most go unused per task | Narrow which tools are exposed per task, or load them on demand | Treating the tool list as fixed, or moving definitions elsewhere |
| A specific step must happen before anything else | Force that tool on the first request | Writing a firmer instruction or checking the model's text output afterward |
| Selection got worse when tools were added | Fix overlapping descriptions by consolidating tools and clarifying boundaries | Silently capping the tool count, or treating list order as a priority ranking |

Identify which stage actually reads the changed setting—wrong answers fix the wrong stage:

- **Selection time:** Tool description
- **Generation time:** Tool schema
- **Dispatch time:** Your dispatch code
- **Turn after:** Tool result

## What to Remember

- **Tool calls are proposals:** A **tool call** comes from a non-deterministic caller, not trusted input. Claude emits `tool_use`; your code executes it and returns one `tool_result` per call first in the immediately following user turn, echoing `tool_use_id`.
- **Descriptions drive selection:** Read at selection time. State what the tool does, when to use it, what it returns, and a **boundary clause** naming excluded requests and their correct tool; keep to 3–4 sentences so triggers are not buried in a second paragraph.
- **Separate defects, separate fixes:** Wrong tool selection is fixed in the description; missing arguments are fixed in the schema. One fix never covers both.
- **Strict schemas prevent guessing:** Mark fields `required` only when the operation is meaningless without them (too many forces invented values; too few causes incomplete calls). Use enums, formats, and `input_examples` to prevent guessing, and set `strict: true` to constrain sampling (e.g., integers arrive as integers) across a JSON Schema subset excluding complex regex patterns.
- **Validate at dispatch:** Dispatch is the last point to control arguments. Loosening the schema makes a remote service your first validator; logging and dispatching anyway forwards a caught fault.
- **Approve risky actions at dispatch:** Require approval before irreversible writes, before plan execution, and when results fall outside expected bounds. Denial with a reason lets Claude adapt; silence does not.
- **Return honest errors:** Set `is_error` with a brief failure reason; recovery is never more specific than the error message. Returning placeholder records, empty success, or silently removing a tool asserts something untrue.
- **Retry inside the tool:** Handle transient failures inside the tool with backoff and bounded attempts. Asking Claude to retry unchanged repeats a non-deterministic step with no new input.
- **Every toolset has a double cost:** Overlapping descriptions cause ambiguity, and all definitions are billed per request. 50 tools use 10,000–20,000 tokens; selection accuracy degrades above 30–50 loaded tools.
- **Keep catalogs lean per task:** Consolidate one resource's operations under `action`—never unrelated contracts into a catch-all tool with free-text arguments and no per-operation schema. Expose only task-needed tools: load on demand above ~20 tools; send all up front below ~10.
- **`tool_choice` options:** Accepts `auto`, `any`, `tool`, and `none`. `any` forces any tool call and `tool` forces a named tool; both prefill the assistant turn.

## Endnotes for this chapter

1. Tool use is a contract in which the model emits a structured request and the application or Anthropic's servers execute it; tools differ by where code runs, with client-executed tools requiring the application to drive a loop keyed on `stop_reason`, and server-executed tools running their own internal loop that returns `pause_turn` when it reaches its iteration limit, with `server_tool_use` blocks requiring no `tool_result`. Anthropic, *How tool use works* (Claude Platform Docs, accessed 2026-09-09), [https://platform.claude.com/docs/en/agents-and-tools/tool-use/how-tool-use-works](https://platform.claude.com/docs/en/agents-and-tools/tool-use/how-tool-use-works)

2. A user-defined tool definition carries a `name`, a detailed plaintext `description` of what the tool does, when it should be used and how it behaves, and an `input_schema`; the API constructs a system prompt from the tool definitions and configuration; guidance covers namespacing tools with common prefixes and grouping related operations under a single tool with an `action` parameter to reduce selection ambiguity; `input_examples` supplies schema-validated example inputs, with invalid examples returning a `400` error; and `tool_choice` accepts `auto`, `any`, `tool` and `none`, where `any` and `tool` cause the API to prefill the assistant message so no natural-language response precedes the `tool_use` blocks. Anthropic, *Define tools* (Claude Platform Docs, accessed 2026-09-09), [https://platform.claude.com/docs/en/agents-and-tools/tool-use/define-tools](https://platform.claude.com/docs/en/agents-and-tools/tool-use/define-tools)

3. A `tool_use` block carries an `id`, a `name` and an `input` object conforming to the tool's `input_schema`; the continuation is a user-role message of `tool_result` blocks, each carrying the `tool_use_id` of the call it answers, optional `content`, and an optional `is_error` flag set when the tool execution resulted in an error. Anthropic, *Handle tool calls* (Claude Platform Docs, accessed 2026-09-09), [https://platform.claude.com/docs/en/agents-and-tools/tool-use/handle-tool-calls](https://platform.claude.com/docs/en/agents-and-tools/tool-use/handle-tool-calls)

4. Symptom-to-fix guidance: the wrong tool being called is attributed to description ambiguity and repaired by differentiating tools by when to use them rather than only by what they do; parameters outside a schema are repaired with `strict: true` or `input_examples`; a `pattern` in a strict tool's schema that uses a backreference, a lookaround, a word boundary or a large range cannot compile; every `tool_use` block requires a `tool_result` and those blocks must precede any text in the user message; and string comparison on serialised tool inputs fails across model versions because escaping differs, so inputs must be parsed rather than matched as raw strings. Anthropic, *Troubleshooting tool use* (Claude Platform Docs, accessed 2026-09-09), [https://platform.claude.com/docs/en/agents-and-tools/tool-use/troubleshooting-tool-use](https://platform.claude.com/docs/en/agents-and-tools/tool-use/troubleshooting-tool-use)

5. Setting `strict: true` on a tool definition constrains the model's token sampling to schema-valid outputs, guaranteeing that tool inputs match the JSON Schema; without it Claude may return incompatible types such as a string in place of an integer, or omit required fields. The supported JSON Schema subset is documented separately. Anthropic, *Strict tool use* (Claude Platform Docs, accessed 2026-09-09), [https://platform.claude.com/docs/en/agents-and-tools/tool-use/strict-tool-use](https://platform.claude.com/docs/en/agents-and-tools/tool-use/strict-tool-use)

6. The additional tokens attributable to tool use come from the `tools` parameter itself, which carries tool names, descriptions and schemas, from `tool_use` content blocks, and from `tool_result` content blocks; the API also automatically includes a tool-use system prompt whose token count varies by model and by the `tool_choice` setting, and these counts add to the normal input and output tokens for the request. Anthropic, *Tool use with Claude* (Claude Platform Docs, accessed 2026-09-09), [https://platform.claude.com/docs/en/agents-and-tools/tool-use/overview](https://platform.claude.com/docs/en/agents-and-tools/tool-use/overview)

7. Tool definitions and accumulated `tool_result` blocks consume the context window; tool search keeps tool definitions out of context until Claude asks for them, which fits large toolsets of roughly twenty or more tools where most are not needed every turn, trading a small amount of latency for a large reduction in baseline context usage. Anthropic, *Manage tool context* (Claude Platform Docs, accessed 2026-09-09), [https://platform.claude.com/docs/en/agents-and-tools/tool-use/manage-tool-context](https://platform.claude.com/docs/en/agents-and-tools/tool-use/manage-tool-context)

8. Tool definitions can consume large portions of the context window, with fifty tools using ten to twenty thousand tokens, and tool selection accuracy degrades with more than thirty to fifty tools loaded at once; tool search adds one extra round trip the first time Claude discovers a tool, and with fewer than about ten tools loading everything up front is typically faster. Anthropic, *Scale to many tools with tool search* (Claude Code Docs, accessed 2026-09-09), [https://code.claude.com/docs/en/agent-sdk/tool-search](https://code.claude.com/docs/en/agent-sdk/tool-search)

9. A `canUseTool` callback fires when Claude wants to use a tool that nothing earlier in the permission flow has approved, and execution stays paused until the callback returns; responses include allowing the tool to run as requested, allowing it with modified input, and denying it with a message that Claude sees and may use to adjust its approach. Anthropic, *Handle approvals and user input* (Claude Code Docs, accessed 2026-09-09), [https://code.claude.com/docs/en/agent-sdk/user-input](https://code.claude.com/docs/en/agent-sdk/user-input)

10. Guidance on describing a tool as you would describe it to a new colleague, on namespacing related tools under common prefixes by service or resource with measurable effects on tool-use evaluations, on returning specific and actionable error messages rather than opaque codes or tracebacks, and on consolidating functionality into fewer high-impact tools rather than wrapping every API endpoint. Anthropic, *Writing effective tools for AI agents* (Anthropic Engineering, accessed 2026-09-09), [https://www.anthropic.com/engineering/writing-tools-for-agents](https://www.anthropic.com/engineering/writing-tools-for-agents)
