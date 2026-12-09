# Chapter 19: A Test Says It Broke; a Trace Says Where

**Summary**: Debugging LLM runs requires answering four "where" questions so fixes target the actual root cause: **error cause** (whether waiting resolves it), **failing step** (where in the execution trace it broke), **fault boundary** (integration layer vs. model output), and **metric scope** (which dataset slice an average represents). Misidentifying any of these four causes every downstream fix to miss.

## Unit Tests Miss Seam Bugs

- **Field of view**: Every check (one function, API call, workflow, or metric) only catches bugs inside its own scope.
- **Seam**: The handoff contract between two components belongs to neither component alone, so passing unit tests miss seam bugs (e.g., retrieval returning a list of records to a prompt builder expecting plain text injects formatting noise like raw list brackets or field syntax that the model ignores without throwing an error).
- **Anti-pattern**: Measuring test coverage solely by individual components leaves inter-component seams untested; test contracts directly.

## Sort Errors by Cause, Not Just Status Code

Sort every failure by one question: *could letting time pass change the outcome?*

- **Retriable errors**: Originate in the external environment (capacity, load, per-minute limits, dropped connections)—typically `429` rate limits, `529` overloads, `5xx` server errors, and timeouts.<sup>[1]</sup> Waiting only fixes **retriable errors**.
- **Non-retriable errors**: Originate in the request itself (`400`, `401`, `403`, `404`)—e.g., malformed request body, revoked key, missing credential permissions, or a non-existent resource.<sup>[1]</sup> Every retry returns the identical failure; fix or reject the request instead.
- **Documented status-code exceptions**:
  - A spend-cap `429` omits the `retry-after` header and fails until access resumes—classify it as non-retriable despite the `429` code.<sup>[1]</sup>
  - When a request exceeds the context window, Claude Code lowers `max_tokens` and sends an adjusted request rather than repeating a request guaranteed to fail identically.<sup>[2]</sup>
- **Anti-pattern**: Treating the status code as the full diagnosis; status codes are a starting clue—confirm with headers, error message, and request ID.<sup>[1]</sup>

## Misclassifying Errors and Retry Safety

- **Terminal failure treated as retriable**: Every retry fails, drains budget, delays/disguises the real error as slowness, and deepens throttling on rate limits.
- **Retriable failure treated as terminal**: Turns a transient glitch (clearing in seconds) into an immediate user-facing outage.
- **Default when unclear**: Assume a failure is terminal—it is the cheaper guess because misclassified retries disguise bugs as latency for months.
- **Retriability vs. retry safety**: **Retriability** depends on error cause; **retry safety** depends on what the first attempt already committed (distinct from retry mechanics in Chapter 2):
  - Claude Code will not re-issue a failed request if Claude already completed a tool call, avoiding duplicate execution.<sup>[2]</sup>
  - Retrying across a write boundary creates duplicate writes unless the operation is **idempotent** (e.g., using an idempotency key for payments or database inserts).
- **Routing and escalation**: Recoverability and impact determine whether a human must intervene now; a standalone severity label predicts nothing.

## Traces Pinpoint the Failing Step

Pass/fail tests confirm a failure exists; a **trace** records every run step (prompts, tool calls, intermediate outputs, timing) so you can inspect the exact failing step.

- **Agent SDK trace structure**:
  - Each loop turn is a **span**.
  - Each API call is a child span carrying model name, latency, and token counts.
  - Each tool call is a child span separating permission wait time from execution time.
  - Subagent spans nest under the parent's tool span so the full delegation chain reads as one trace.<sup>[3]</sup>
- **Two trace limitations**:
  - Telemetry is structural by default (durations, model names, tool names); logging actual read/written content is opt-in.<sup>[3]</sup>
  - Trace export fails silently: if a collector is unreachable, the agent keeps running and drops telemetry without raising an application error.<sup>[3]</sup>

## Isolate Integration Faults from Model Failures

Open the trace and inspect the raw model output before downstream code touches it:

| What the trace shows | Where the fault is | What changes |
|---|---|---|
| Returned content is what was wanted, and the system did the wrong thing with it | Below the model | The parser, the handoff, the tool wrapper, the dispatcher |
| Returned content is wrong, and the input was truncated, malformed or missing its retrieved context | Still below the model | The step that built the input |
| Returned content is wrong, and the input arrived complete and well formed | The model's output | Examples, constraint, prompt, model choice |

- **Diagnostic rule**: Only classify a bug as a **model failure** after inspecting the exact input sent (never the template meant to produce it)—e.g., if code dropped a retrieved policy, rewriting the system prompt will never fix it. Apply the same two-step check to configuration debugging: confirm the instruction reached the context window before editing how it is written.<sup>[4]</sup>
- **Preserve error identity across boundaries**: On tool results, `is_error` (Chapter 6) lets the model react to failures rather than reading them as normal data.<sup>[5]</sup> Collapsing distinct causes (invalid identifier, expired token, timeout, policy refusal) into a generic message like `"Request failed"` blinds recovery logic, which can be no more specific than the error reaching it.

## Evals Measure Whole-Run Outcomes, Not Subgroup Shifts

An **eval** has a whole-run final-output field of view: it measures whether a change improved results across a fixed test set, not where inside a run a failure occurred.

- **Task coverage before rubric tuning**:
  - Build **golden sets** starting with 20 to 50 tasks drawn from real failures, mixing regression tests and behavioral checks across both cases where behavior should occur and cases where it should not.<sup>[6]</sup>
  - Calibrate **LLM-as-judge** harnesses against expert human-labeled data and recalibrate as the system changes.<sup>[6]</sup>
  - Eliminate task-spec ambiguity so two domain experts independently reach the same verdict.<sup>[6]</sup>
- **Dataset granularity**:
  - Store category labels on every record so you can slice performance by subgroup; you cannot measure an axis absent from the data.
  - Inspect per-case results rather than relying on the mean alone—a flat average hides opposing shifts (e.g., one group rising from 60% to 90% while another drops from 90% to 60%).

## How Wrong Answers Are Built on This Material

Wrong diagnostic options apply valid engineering too early or too broadly via four faulty assumptions:

- **Applying a fix before locating the cause:** Lowering a sampling setting, swapping the model, raising a threshold, or adding a validator are real fixes, but wrong before isolating the failing step.
- **Collapsing a distinction instead of restoring it:** Using one severity for every error, one message for every backend fault, one confidence cutoff for every outcome, or an empty result for failure; the trap frames further consolidation as tidying up when the collapse is the symptom.
- **Using an aggregate when a segment was named:** Applying a global threshold, quoting one overall accuracy figure, or spreading review evenly across categories works only for a uniform population, which the scenario already ruled out.
- **Repeating the request when the request must change:** Retrying a rejection, sending duplicate requests against a rate limit, retrying without a limit, or adding a fresh credential to bypass throttling; repetition works only when waiting fixes the problem.

| When the scenario says | The answer is usually | The trap is usually |
|---|---|---|
| A status names a temporary pacing or capacity condition | Back off with a cap, and honour the wait time the service supplies | Using a fresh credential, sending a duplicated request, or dropping the failing check |
| The same request sometimes succeeds and sometimes fails | Capture full input and output on both sides, then compare | Changing a parameter, counting the frequency, or filing it as expected |
| Every component passes its tests and the flow is wrong | Exercise the handoff with real output from the producing step | Writing more component tests, or blaming the model for the result |
| One overall figure is quoted and errors cluster by category | Record the category on each item, measure per category, and sample inside the clusters | Using a global threshold, acting on the aggregate, or reviewing only low-confidence items |
| Part of a job failed and the rest succeeded | Report the failed part: what was attempted, the failure type, and any partial result | Returning empty, aborting everything, or retrying without a cap |

**Diagnostic check:** For any proposed fix, verify what data it must observe to be right and whether the scenario actually observes it.

## What to Remember

- **Field of view:** Every check has a limited **field of view**—one slice of a run (function, API call, workflow, or metric). Integration seams sit *between* components: passing unit tests prove parts work alone, not together (e.g., a model prepending `"Here is your JSON:"` breaks a strict downstream parser).
- **Retriable vs. permanent errors:** Test: *could waiting change the outcome?*
  - **Transient errors** (waiting helps): `429`, `529`, `5xx`, timeouts.
  - **Permanent errors** (fix or reject): `400`, `401`, `403`, `404`.
  - **Status codes are only hints:** A spend-cap `429` has no `retry-after` header and never clears on its own.
- **Misclassification costs and safety:**
  - **Terminal error** treated as retriable: wastes retry budget, hides the real error, and can worsen rate limits.
  - Retriable treated as terminal: breaks visibly right away so it gets fixed quickly—default to terminal when unsure.
  - *Can* retry depends on cause; *safe* to retry depends on what already happened—retrying across a write boundary creates a second write unless **idempotent**.
- **Traces vs. default telemetry:** A **trace** logs per-step prompts, tool calls, intermediate outputs, and timing (pinpointing the exact failing step and input). Default telemetry is structural only (durations, model names, tool names) and omits message or file content unless explicitly opted in.
- **Isolating integration bugs:** Inspect raw model output before downstream code touches it:
  - Right output + wrong system behavior → integration layer bug.
  - Bad output from truncated or malformed input → integration layer bug.
  - Bad output from complete, well-formed input → prompts, examples, or model choice.
- **Error identity across boundaries:** Errors crossing a boundary keep or lose identity; recovery logic is only as specific as preserved details (one generic message for an invalid identifier, expired token, timeout, and refusal discards recovery details).
- **Eval coverage:** Evals show overall change, never *where* something broke. Broad coverage beats polishing a rubric: start with 20 to 50 real-failure cases, include negative cases where behavior should not occur, and measure automated judge agreement with human labels before trusting it.
- **Per-category logging:** Averages describe only the combined batch and cannot be sliced by unlogged attributes. Record each case's category up front and inspect per-case results—a steady overall average can hide a fix in one group canceling a regression in another.

## Endnotes for this chapter

1. The Claude API returns a predictable set of HTTP error codes: `400` `invalid_request_error`, `401` `authentication_error`, `402` `billing_error`, `403` `permission_error`, `404` `not_found_error`, `409` `conflict_error`, `413` `request_too_large`, `429` `rate_limit_error`, `500` `api_error`, `504` `timeout_error`, and `529` `overloaded_error`. A `429` triggered by hitting a usage tier's spend cap carries no `retry-after` header and keeps failing until access resumes. The official SDKs automatically retry transient failures (such as connection errors, rate limits, and 5xx server errors) twice by default using exponential backoff, honouring the `retry-after` header when present, and each SDK client accepts a maximum-retries option to configure or disable this behaviour. Every API response also includes a unique `request-id` header, and the same identifier appears in the `request_id` field of error response bodies for tracking and debugging. Anthropic, *Claude API errors* (Claude Platform Docs, accessed 2026-09-09), [https://platform.claude.com/docs/en/api/errors](https://platform.claude.com/docs/en/api/errors)

2. Claude Code retries transient failures up to 10 times with exponential backoff before showing an error, covering server errors, overloaded responses, request timeouts, dropped connections, and temporary `429` throttles. When a request is rejected because the input plus `max_tokens` exceeds the context limit, re-sending it unchanged would fail the same way, so Claude Code retries with a reduced `max_tokens` instead. It does not retry TLS certificate validation failures, nor does it retry a server error, dropped connection, or stalled stream that occurs after Claude has already completed a block of text or a tool call—re-running the request could execute the same tool calls twice. Instead, it keeps what Claude completed, shows an incomplete-response notice, and continues the turn using the results of any completed tool calls. Anthropic, *Error reference* (Claude Code Docs, accessed 2026-09-09), [https://code.claude.com/docs/en/errors](https://code.claude.com/docs/en/errors)

3. With enhanced telemetry enabled, each step of the agent loop becomes a span: `claude_code.interaction` wraps a single turn from prompt to response, `claude_code.llm_request` wraps each call to the Claude API (recording model name, latency, and token counts as attributes), `claude_code.tool` wraps each tool invocation with child spans for the permission wait and the execution itself, and `claude_code.hook` wraps each hook execution. When the agent spawns a subagent, the subagent's `llm_request` and `tool` spans nest under the parent agent's `claude_code.tool` span so the full delegation chain appears as a single trace. Telemetry is structural by default, recording durations, model names, and tool names on every span, along with token counts when the underlying API request returns usage data. The actual content the agent reads and writes is omitted unless opt-in variables are set, which the documentation advises leaving unset unless your observability pipeline is approved to store that data. By default, the CLI fails silently on export errors, so if an endpoint is unreachable or rejects telemetry, the agent keeps running normally while the telemetry is dropped without surfacing an error. Anthropic, *Observability with OpenTelemetry* (Claude Code Docs, accessed 2026-09-09), [https://code.claude.com/docs/en/agent-sdk/observability](https://code.claude.com/docs/en/agent-sdk/observability)

4. The `/context` command shows everything currently occupying the context window for the session, including memory files and skills, making it the first place to check whether a `CLAUDE.md` file, rule, or skill description loaded at all. If `/context` confirms the file loaded but Claude still ignores a particular instruction, the problem is likely how the instruction is written rather than whether it loaded. Settings merge across managed, user, project, and local scopes, with command-line flags and environment variables acting as another override layer—so when a setting does not seem to take effect, another scope or environment variable is usually overriding it. Anthropic, *Debug your configuration* (Claude Code Docs, accessed 2026-09-09), [https://code.claude.com/docs/en/debug-your-config](https://code.claude.com/docs/en/debug-your-config)

5. A `tool_result` block carries an optional `is_error` field, set to true when tool execution fails, and Claude uses the returned tool result to continue generating its response to the original prompt. Anthropic, *Handle tool calls* (Claude Platform Docs, accessed 2026-09-09), [https://platform.claude.com/docs/en/agents-and-tools/tool-use/handle-tool-calls](https://platform.claude.com/docs/en/agents-and-tools/tool-use/handle-tool-calls)

6. Anthropic's guidance on building evaluations for agents recommends starting with 20 to 50 simple tasks drawn from real failures, and testing both cases where a behaviour should happen and cases where it should not. A good eval task is one where two domain experts would independently reach the same pass or fail verdict, because ambiguity in task specifications turns into noise in your metrics. Model-based rubrics should be calibrated frequently against expert human judgement, and you cannot trust a grader without reading transcripts and grades across many trials. The guidance also distinguishes between measuring whether at least one of several attempts succeeds and measuring whether all of them do. Anthropic, *Demystifying evals for AI agents* (Anthropic Engineering, accessed 2026-09-09), [https://www.anthropic.com/engineering/demystifying-evals-for-ai-agents](https://www.anthropic.com/engineering/demystifying-evals-for-ai-agents)
