# Chapter 3: Messages, Streaming, Batches: Who Is Waiting Decides

**Summary**: *The same model, prompt, and document can require different endpoints depending on who is waiting for the answer. Picking the wrong mode either pays full price for overnight work or leaves users staring at a blank screen. This chapter maps the API surface—from single messages to 40,000-item batches—to that choice.*

## Decide Who Is Waiting First

Define the **waiting party**—whose clock the request runs on (human watching a screen, service blocked on a return value, or nobody until hours later)—up front. Four choices depend on it, and deciding late forces rebuilding all four:

- Endpoint
- Error handling
- Cost model
- Interface

| Waiting party | Shape | What it buys | What it costs |
|---|---|---|---|
| A human watching output appear | A streamed message | Visible progress within a second | Event handling, and partial state to reassemble |
| A caller blocked on the return value | One ordinary message request | A single complete object to parse | The caller waits out the whole generation |
| A caller doing other work meanwhile | Many ordinary requests, issued concurrently | Throughput without a queue | Your own rate limits, hit at your own pace |
| Nobody, until a deadline hours away | A batch submission | Half the token price, higher throughput | Turnaround measured in hours, not seconds |

- **Concurrent calls vs. batches:** Both are called asynchronous, but concurrent non-blocking calls free your process while returning replies at conversational speed (hitting your own rate limits), whereas batches trade speed for half-price tokens and higher throughput (hours turnaround).

## One Message Request: Model, Cap, and Turns

- **Request body:** Requires `model`, `max_tokens` (response length ceiling), and `messages` (ordered turns of `role` + `content` array), with optional top-level `system` for standing instructions.<sup>[1]</sup>
- **Typed blocks and response:** `content` is a list of typed blocks (supporting text, images, documents, tool calls, and reasoning); responses return `id`, `role: "assistant"`, `content` block array, `stop_reason`, and `usage` (input/output token counts).<sup>[1]</sup>

```
POST /v1/messages
{
  "model":      "<model id>",
  "max_tokens": <ceiling on the response>,
  "system":     "<standing instructions, optional>",
  "messages":   [ { "role": "user", "content": [ <blocks> ] } ]
}
```

- **Stateless API:** No conversation handle or server-side session exists; multi-turn chats must track history, append the assistant reply and next user turn, and resend the full `messages` array on every call.<sup>[1]</sup>
- **Synthetic turns and prefilling:** You can inject **synthetic assistant turns** or **prefill** Claude's reply by placing partial assistant content at the end of `messages` (e.g., ending with `"{"` to force immediate JSON; see Chapter 5).<sup>[1]</sup>
- **Growing input costs:** Every resent turn counts as input tokens on subsequent calls, raising per-exchange cost as history grows even when new prompts stay the same size (context windows: Chapter 7; cost math: Chapter 8).
- **Mid-conversation `system` role (caching):** On newer models, `"role": "system"` after a user turn (never first) carries the same authority as top-level `system`, appending instructions without invalidating an existing cached prefix.<sup>[1]</sup>

## Tool Results: Pair by ID, Not Position or Prose

- **Pairing by ID:** On `stop_reason: "tool_use"`, Claude emits `tool_use` blocks (`id`, `name`, schema-matched `input`); execute them and send a user turn of `tool_result` blocks echoing `tool_use_id` (e.g., `"toolu_01"`), `content`, and `is_error` on failure.<sup>[2]</sup>
- **Three strict continuation rules:**
  - **`tool_result` blocks only:** Include no other content in that user message; extra text ends the assistant turn and can fail the request (put extra input in a separate user message afterward).<sup>[2]</sup>
  - **Same `tools` array:** Keep the identical `tools` list across the continuation.
  - **Unchanged thinking blocks:** Return any assistant thinking block verbatim with its signature intact so reasoning stays attached to the call.<sup>[3]</sup>
- **Anti-patterns:**
  - **Result written as prose:** Turning tool output into an English sentence in a regular user message discards `tool_use_id`, breaking pairing when multiple tools run at once (e.g., weather check and calendar lookup).
  - **Result filed in the assistant turn:** Placing tool output in an assistant message falsely attributes external output to Claude and leaves `tool_use` unanswered.
- *(Chapter 9 covers tool descriptions and selection; this section covers message wiring only.)*

## `stop_reason` Dictates the Next Code Action

Every successful response includes `stop_reason` to indicate whether the message finished or stopped mid-turn.<sup>[4]</sup> Group values by required next action:

| What your code must do next | Values that put you there | The move |
|---|---|---|
| Nothing. The turn is complete | `end_turn`, `stop_sequence` | Use the content. Read `stop_sequence` to see which sequence fired |
| Build a continuation and send it | `tool_use`, `pause_turn` | Return `tool_result` blocks for `tool_use`; for `pause_turn`, send the response back unchanged so the server-side loop resumes |
| Tell the reader the answer is cut short | `max_tokens`, `model_context_window_exceeded` | Mark the output incomplete, or continue generation deliberately |
| Route the request somewhere else | `refusal` | Retry on another Claude model; `stop_details` names the policy category |

- **`pause_turn` vs. `tool_use` (exam trap):** Both mean an unfinished turn with different continuations—`pause_turn` fires when a server-side platform-tool loop hits its iteration limit (resend the response unchanged to resume), whereas `tool_use` waits on your code to return `tool_result` blocks.<sup>[4]</sup>
- **`refusal`:** Arrives from a safety classifier with HTTP `200` (never an HTTP error); retry the same request on a different Claude model (`stop_details` names the policy category).<sup>[4]</sup>
- **Anti-pattern — status code read as the verdict:** Checking only HTTP `200` (see Chapter 2) lets truncated text, unresolved tool calls, and refusals pass downstream looking like short normal answers; always check `stop_reason`.

## Streaming: Changes Display Timing, Not Cost

Setting `"stream": true` delivers responses via **server-sent events** (type name + JSON payload) in a fixed state-machine order:<sup>[5]</sup>

- `message_start` (shell, empty content) -> per-block `content_block_start`, `content_block_delta` events, `content_block_stop` -> `message_delta` -> `message_stop` (`ping` keep-alives can appear anywhere).<sup>[5]</sup>

Critical streaming rules:
- **`stop_reason` arrives late:** It is `null` in `message_start` and populated only in `message_delta`; checking the opening event misses it.<sup>[4]</sup>
- **In-stream errors after HTTP `200`:** Under heavy load, `overloaded_error` arrives as an `error` event after HTTP `200` (non-streamed calls fail with `529`); reading only text deltas mistakes it for a short finished answer.<sup>[5]</sup>
- **Skip unknown event types:** Ignore unrecognized events rather than failing, as new types can be added under the versioning policy.<sup>[5]</sup>
- **Timeout avoidance (large `max_tokens`):** SDKs stream internally while returning a complete message object, which is required for large `max_tokens` requests to prevent HTTP timeouts.<sup>[5]</sup>
- **Anti-pattern — streaming adopted as a throughput fix:** Streaming reduces time-to-first-token without shrinking total generation time or token cost; collecting the full stream in a backend job (outside timeout avoidance) adds event-handling overhead for no benefit when no human is watching.

## Images and Documents: Blocks and Input Methods

Vision uses no separate endpoint: place an `image` content block in a `user` turn alongside text.

- **Input methods:** Inline `base64`, hosted `url`, or `file_id` via the **Files API**.
- **Image constraints:** Supports JPEG, PNG, GIF, and WebP; maximum 8000 by 8000 pixels.<sup>[6]</sup>
- **Multi-image & multi-turn:** Claude analyzes multiple images together for page-by-page work (label in text, e.g., `"Page 1:"`, `"Page 2:"`) and retains earlier images across turns without reattaching them.<sup>[6]</sup>
- **>20 image blocks limit:** Past 20 image blocks in one request (including earlier turns and images nested inside tool results), a stricter per-image dimension limit applies to every image; oversized blocks fail with a validation error instead of scaling down.<sup>[6]</sup>

PDFs enter as `document` blocks using the same three input methods (`base64`, `url`, `file_id`):

- **Dual billing:** Each page is rendered as an image and read as text, so it is billed both ways.<sup>[7]</sup>
- **Page count drives cost:** Token cost depends on page count, not file size.
- **Payload-wide limits:** Size and page ceilings apply across the whole request payload, not per document.<sup>[7]</sup>

**Files API:** Upload once and reuse `file_id` across requests, preventing the **base64 resent every turn** anti-pattern (e.g., resending an entire scanned contract each turn).<sup>[8]</sup> Available on the first-party API and in beta on some cloud platforms, not all.<sup>[9]</sup>

## Message Batches: Half Cost, Async Matching

The **Message Batches API** processes non-urgent work asynchronously at 50% of standard prices; most batches finish within 1 hour, and unfinished batches expire after 24 hours.<sup>[10]</sup>

```
create   POST a "requests" list; each entry is a custom_id plus a params
         object holding an ordinary Messages request
poll     the batch carries processing_status: in_progress, then ended
collect  fetch results_url; JSONL, one result object per line
match    join each line back to your work by its custom_id
```

- **Order & `custom_id` matching:** Results arrive out of order—always match by `custom_id`, never line position.<sup>[10]</sup> `custom_id` supports up to 64 characters (letters, digits, hyphens, underscores); use your own record IDs (e.g., `invoice-4821`).
- **Result types & billing:** **`succeeded`** carries the model's message and is billed normally; **`errored`**, **`canceled`**, and **`expired`** are not billed.<sup>[10]</sup>
- **Counts, retention & cancellation:** `request_counts` tracks totals per type, and one failed request never stops the batch.<sup>[10]</sup> Results remain fetchable for 29 days after creation. Canceling mid-flight moves the batch to `ended` and may return partial results for finished requests.<sup>[10]</sup>
- **Rejected Messages parameters:**
  - **`stream`:** Results arrive in a file, not a live stream.
  - **Fast mode:** Tunes synchronous latency, which does not exist here.
  - **Stateful thread parameters:** Each batch request is standalone, not part of a thread.<sup>[10]</sup>
- **Prompt caching:** Stacks with the 50% batch discount, but concurrency makes cache hits best effort rather than guaranteed—treat as a bonus, not a baseline.<sup>[10]</sup>
- **Anti-patterns:**
  - **Batch chosen for latency:** Asynchronous does not mean faster; individual answers take longer, so never batch waiting callers (the discount only matters at real volume).
  - **Synchronous loop run at batch volume:** Tens of thousands of sequential calls hit rate limits, tie up processes, and cost 2x. Batch only for high volume with no strict deadline on any single response.

## Third-Party Providers: Same Message Shape, Different Wrapper

Commercial agreements, approved security boundaries, or single-vendor cloud billing can mandate routing through Amazon Bedrock, Google Cloud, Microsoft Foundry, or Claude Platform on AWS from your very first API call.

- **Unchanged core mechanics:** Content blocks, `stop_reason`, tool use, and streaming carry across; Anthropic client libraries support these platforms directly without a translation layer (e.g., Bedrock keeps the Messages API shape on AWS-managed infrastructure inside the AWS security boundary).<sup>[11]</sup><sup>[12]</sup>
- **Wrapper changes:**
  - **Credentials and billing:** Cloud platform credentials replace Anthropic API keys; billing runs through the platform's marketplace.<sup>[13]</sup>
  - **Endpoints and model IDs:** Endpoints and model identifiers belong to the cloud platform.<sup>[13]</sup>
  - **Google Cloud differences:** Model name moves into the endpoint URL (not the body); `anthropic_version` moves into the body with a platform-specific value.<sup>[11]</sup>
  - **Feature availability:** First-party features may be in beta or missing; on Foundry, availability even differs between hosting options on the same platform.<sup>[9]</sup>
- **Architecture choices:**
  - **Right answer:** Call the mandated provider path from your first commit behind a thin wrapper isolating platform-specific details.
  - **Deferred migration (wrong):** Building direct first violates the agreement on every early request and guarantees rework.
  - **Parallel implementation (wrong):** Maintaining both paths doubles work, and running the direct path in production still breaks the contract.

## How Wrong Answers Are Built on This Material

Wrong answers usually name a real endpoint, parameter, or technique that solves the wrong problem based on four false assumptions:

- **Assuming asynchronous means fast:** Confuses non-blocking batching with lower latency; batching handles high volume without per-item deadlines, while individual answers take longer.
- **Swapping the delivery mechanism for a different lever:** Question asks *when* output arrives (streaming); traps suggest caching (cost), a larger token cap (length), a schema (structure), or a bigger model (capability).
- **Replacing structural matching with plain text:** Returns tool output as plain text (e.g., `"The weather is 72F"`), uses the wrong role, or drops the ID; breaks API matching, especially when two tool calls are open at once.
- **Deferring a business constraint because it is not technical:** Contract routing, data residency, and billing apply from the very first call, not as future refactors.

| When the scenario says | The answer is usually | The trap is usually |
|---|---|---|
| Thousands of items, no clock on any single result, and cost is named | Asynchronous batch submission, with results collected and matched afterward | A synchronous loop, or a bigger token cap offered as throughput |
| Users should see output as it is produced instead of waiting for a pause | Streaming, so partial content arrives while generation continues | Caching, a larger token cap, or a schema (each solves a different requirement) |
| A tool ran and its output has to reach the model | A `user` turn of result blocks carrying the ID of the call | Plain text in a user message, a result placed in the assistant turn, or standing instructions |
| An answer stopped short and nobody knows why | Read `stop_reason` and act on what it tells you | Treating HTTP `200` as proof the content is complete |
| A contract or compliance boundary names a cloud provider | Call the mandated path now behind one provider-specific wrapper | Building direct and migrating later, or maintaining both paths |
| The same large document is sent on every turn of a conversation | Upload once and reference it by its ID | Re-encoding and resending the raw bytes on each request |
| Results came back and the order does not match what was sent | Match each result using the ID you assigned to each request | Assuming responses arrive in submission order |

Rule of thumb: identify who is waiting before evaluating options, then check whether the option acts on **delivery**, **cost**, **shape**, or **capability**.

## What to Remember

- **Stateless Messages API**: Send full history every call (`model`, `max_tokens`, `messages` role-and-content turns); put standing instructions in top-level `system`, not a turn.
- **Typed content blocks**: Content is a list of typed blocks—text, images, documents, tool calls, reasoning—via one endpoint; responses return those blocks, `stop_reason`, and `usage`.
- **The waiting party**: Who waits (live user, blocked caller, caller doing other work, or nobody until a deadline) sets the endpoint mode before prompt design.
- **Seven `stop_reason` values**: Map to four actions: do nothing (`end_turn`, `stop_sequence`), continue (`tool_use`, `pause_turn`), treat as incomplete (`max_tokens`, `model_context_window_exceeded`), or handle policy `refusal` (HTTP `200`).
- **Tool results**: Send a `user` turn with only `tool_result` blocks echoing each `tool_use_id`; keep `tools` unchanged and echo thinking blocks verbatim.
- **Streaming events**: SSE emits `message_start`, each block's start/deltas/stop, `message_delta`, and `message_stop`; `stop_reason` starts `null` until `message_delta`, and overload errors can appear as events after HTTP `200`.
- **Images and PDFs**: Pass as inline base64, URL, or Files API `file_id`; past 20 image blocks, a tighter size limit applies to every image in the request (including re-sent ones).
- **PDF billing**: Each PDF page bills for both text and a rendered image, so page count drives cost over file size.
- **Message Batches**: 50% of standard price, mostly finish within an hour, expire at 24 hours; match out-of-order results by `custom_id` (e.g., `custom_id: "item-42"`); `errored`, `canceled`, and `expired` items are unbilled.
- **Rejected batch options**: `stream` and fast mode are rejected in batches because async file output leaves no live latency to tune.
- **Non-blocking concurrency vs. batching**: Async clients prevent process blocking at live speed; batches trade live speed for the discount and throughput.
- **Third-party providers**: Message shape stays the same while auth, endpoints, model IDs, billing, and feature availability switch to the platform; on Google Cloud, the model moves to the URL and `anthropic_version` moves to the body.

## Endnotes for this chapter

1. Covers the Messages API request structure, the stateless requirement to resend the full conversation history, synthetic assistant turns, prefilling the last assistant message, the top-level `system` field and how mid-conversation system messages are placed and cached, the response object (`content` array, `stop_reason`, and `usage`), and the three image source types. Anthropic, *Using the Messages API* (Claude Platform Docs, accessed 2026-09-09), [https://platform.claude.com/docs/en/build-with-claude/working-with-messages](https://platform.claude.com/docs/en/build-with-claude/working-with-messages)

2. Explains that a `tool_use` block includes `id`, `name`, and `input`; the follow-up is a user-role message with `tool_result` blocks (each containing the matching `tool_use_id`, optional `content`, and an optional `is_error` flag), and any additional input for Claude goes in a separate user message after the turn finishes. Anthropic, *Handle tool calls* (Claude Platform Docs, accessed 2026-09-09), [https://platform.claude.com/docs/en/agents-and-tools/tool-use/handle-tool-calls](https://platform.claude.com/docs/en/agents-and-tools/tool-use/handle-tool-calls)

3. Covers sending the assistant content array back exactly as received on the follow-up request so the thinking block (including its signature) stays unchanged next to the `tool_use` block. Anthropic, *Thinking in tool and multi-turn workflows* (Claude Platform Docs, accessed 2026-09-09), [https://platform.claude.com/docs/en/build-with-claude/thinking-tool-workflows](https://platform.claude.com/docs/en/build-with-claude/thinking-tool-workflows)

4. Covers the `stop_reason` values (`end_turn`, `max_tokens`, `stop_sequence`, `tool_use`, `pause_turn`, `refusal`, and `model_context_window_exceeded`) and how to handle each; requiring `tool_use` follow-ups to send only `tool_result` blocks with the same `tools` array; continuing a `pause_turn` by sending the response back unchanged; refusals returning HTTP `200` with a `stop_details` policy category (and retrying on another Claude model); and streaming responses where `stop_reason` starts as null in `message_start` and arrives in `message_delta`. Anthropic, *Stop reasons and fallback* (Claude Platform Docs, accessed 2026-09-09), [https://platform.claude.com/docs/en/build-with-claude/handling-stop-reasons](https://platform.claude.com/docs/en/build-with-claude/handling-stop-reasons)

5. Explains how `"stream": true` sends the response incrementally over server-sent events (`message_start`, `content_block_start`, `content_block_delta`, `content_block_stop`, `message_delta`, and `message_stop`, with `ping` events in between); errors like `overloaded_error` arriving inside the stream instead of as an HTTP `529`; handling unknown event types gracefully; and the SDK helper that streams under the hood while returning a complete `Message` (required by the SDKs for large `max_tokens` requests to prevent HTTP timeouts). Anthropic, *Streaming messages* (Claude Platform Docs, accessed 2026-09-09), [https://platform.claude.com/docs/en/build-with-claude/streaming](https://platform.claude.com/docs/en/build-with-claude/streaming)

6. Covers supplying images as `image` content blocks (using base64, url, or file_id sources), supported formats (JPEG, PNG, GIF, and WebP), the 8000 by 8000 pixel maximum size, analyzing multiple images together while keeping earlier-turn images available, and the stricter per-image size limit when a request has more than 20 image blocks (covering resent images and images inside tool results, with oversized blocks returning an `invalid_request_error`). Anthropic, *Vision* (Claude Platform Docs, accessed 2026-09-09), [https://platform.claude.com/docs/en/build-with-claude/vision](https://platform.claude.com/docs/en/build-with-claude/vision)

7. Explains how to send PDFs (by URL, as base64 in document content blocks, or via a Files API upload), how token cost combines extracted text per page with image tokens because each page is rendered as an image, and how size and page limits apply to the entire request payload rather than a single document. Anthropic, *PDF support* (Claude Platform Docs, accessed 2026-09-09), [https://platform.claude.com/docs/en/build-with-claude/pdf-support](https://platform.claude.com/docs/en/build-with-claude/pdf-support)

8. Covers the Files API create-once, use-many-times pattern: upload a file, get a `file_id`, and reference that ID in later Messages requests instead of re-uploading the file. Anthropic, *Files API* (Claude Platform Docs, accessed 2026-09-09), [https://platform.claude.com/docs/en/build-with-claude/files](https://platform.claude.com/docs/en/build-with-claude/files)

9. Lists feature availability across the Claude API, Amazon Bedrock, Claude Platform on AWS, Google Cloud, and Microsoft Foundry—including the Files API being available on the Claude API and in beta on some platforms, and differences between the Hosted on Anthropic and Hosted on Azure options on Microsoft Foundry. Anthropic, *Features overview* (Claude Platform Docs, accessed 2026-09-09), [https://platform.claude.com/docs/en/build-with-claude/overview](https://platform.claude.com/docs/en/build-with-claude/overview)

10. Covers the Message Batches API for async bulk processing at 50% off standard prices: most batches finish in under an hour with a 24-hour expiry; each item has a `custom_id` (`^[a-zA-Z0-9_-]{1,64}$`) and a `params` object; `processing_status` moves from `in_progress` to `ended`; results download from `results_url` as JSONL in arbitrary order (matched via `custom_id`); only `succeeded` results are billed while `errored`, `canceled`, and `expired` are not, and one failed request does not affect others; results stay available for 29 days and in-flight batches can be canceled; `stream`, `speed`, thread parameters, and routing hints are rejected; and prompt caching stacks with the batch discount on a best-effort basis. Anthropic, *Batch processing* (Claude Platform Docs, accessed 2026-09-09), [https://platform.claude.com/docs/en/build-with-claude/batch-processing](https://platform.claude.com/docs/en/build-with-claude/batch-processing)

11. Explains that Claude on Google Cloud's Agent Platform uses nearly the same Messages API format, with two request differences: `model` goes in the endpoint URL instead of the body, and `anthropic_version` goes in the body with a platform-specific value. Supported by Anthropic's official SDKs. Anthropic, *Claude on Google Cloud* (Claude Platform Docs, accessed 2026-09-09), [https://platform.claude.com/docs/en/build-with-claude/claude-on-vertex-ai](https://platform.claude.com/docs/en/build-with-claude/claude-on-vertex-ai)

12. Covers Claude in Amazon Bedrock, which runs on AWS-managed infrastructure inside the AWS security boundary, keeps the same Messages API shape as Anthropic's direct API, and uses AWS-native authentication. Anthropic, *Claude in Amazon Bedrock* (Claude Platform Docs, accessed 2026-09-09), [https://platform.claude.com/docs/en/build-with-claude/claude-in-amazon-bedrock](https://platform.claude.com/docs/en/build-with-claude/claude-in-amazon-bedrock)

13. Explains that Claude in Microsoft Foundry bills usage through the Azure Marketplace and tracks costs under your Azure subscription, where resources hold security and billing settings and deployments are the model instances you call via the API. Anthropic, *Claude in Microsoft Foundry* (Claude Platform Docs, accessed 2026-09-09), [https://platform.claude.com/docs/en/build-with-claude/claude-in-microsoft-foundry](https://platform.claude.com/docs/en/build-with-claude/claude-in-microsoft-foundry)
