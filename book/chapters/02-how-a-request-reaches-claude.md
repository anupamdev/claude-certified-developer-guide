# Chapter 2: Four Parts to Every Call, and Three Places It Breaks

**Summary**: *Every Claude API call has four parts, and failures occur at one of three seams between them. Separating those seams determines whether to fix the request, retry with backoff, or inspect an HTTP `200` response body (such as a model refusal) rather than misapplying retries or blaming the network.*

## Four Parts of Every Call (Cannot Trust `200` Alone)

Call Claude via the **REST API** at `https://api.anthropic.com` (`POST /v1/messages`).<sup>[1]</sup> Every call contains four parts:

1. **Address:** Endpoint URL and HTTP method (`POST /v1/messages`).
2. **Headers:** Three required headers—credential (`x-api-key` or `Authorization` bearer token), `anthropic-version` date (e.g., `2023-06-01`), and `content-type: application/json`.<sup>[1]</sup>
3. **Body:** JSON payload (model, messages, max tokens, tools, etc.).
4. **Response:** HTTP status code, response headers, and JSON body.

| Part | What it carries | What a failure looks like |
|---|---|---|
| **Address** | Endpoint URL and HTTP method | A `404` on a path that looks right |
| **Headers** | API key, `anthropic-version`, content type | A `401` or `403`, failing the exact same way every time |
| **Body** | The JSON request payload | A `400`, or a `413` if the payload is over 32 MB |
| **Response** | Status code, headers, and JSON body | No HTTP error at all—until your downstream code crashes on the text |

- **Do not trust `status == 200` alone:** HTTP status only confirms the network exchange completed; always check the response body for usable output.

## Official SDKs Handle the Plumbing

Anthropic maintains official SDKs for seven languages—**Python, TypeScript, C#, Go, Java, PHP, and Ruby**—plus the **`ant` CLI** for shell scripts and interactive terminal use.<sup>[2]</sup> SDKs hit the same endpoint and model as raw HTTP (they do not make Claude smarter), automatically attach credential and `anthropic-version` headers,<sup>[1]</sup> and provide:

- **Typed exceptions:** Catch the most specific exception class first rather than matching error message text.<sup>[3]</sup>
- **Built-in retries:** Transient errors retry automatically.
- **Auto-pagination:** List endpoints return iterators that follow page cursors.<sup>[1]</sup>
- **Safety checks and sockets:** Non-streaming calls check a 10-minute ceiling before sending; sockets use **TCP keep-alive** to prevent idle drops.<sup>[3]</sup>
- **Easy debugging:** Responses expose `request-id` directly as a property instead of requiring raw header parsing.<sup>[3]</sup>

Avoid three client anti-patterns:
- **The hand-rolled client:** Custom `requests` or `fetch` wrappers force you to maintain new API headers, pagination rules, and error types manually.
- **A foreign client plus a translation shim:** OpenAI-compatible shims are not general-purpose Messages API clients<sup>[2]</sup> and add translation quirks for unscheduled provider switches.
- **Shelling out to the `ant` CLI per request:** Meant for shell and interactive use,<sup>[2]</sup> spawning `ant` per backend request loses typed exceptions and HTTP connection reuse while adding OS process startup overhead.

## Retries Default to Two Attempts (Configurable via `max_retries`)

Official SDKs apply a configurable default retry policy:
- Retry **2 times by default** using **exponential backoff**, honoring server `retry-after` headers.
- Adjust or disable (`0`) via `max_retries` (e.g., for tight latency budgets).<sup>[3]</sup>
- Retry **connection errors**, `408`, `409`, `429`, and **`500` or higher** by default.<sup>[4]</sup>

| Claim about the SDK's retries | Verdict |
|---|---|
| *"Nothing retries unless our app writes a retry loop."* | **Wrong.** A 2-retry policy is already active by default. |
| *"The SDK retries automatically and you cannot change it."* | **Wrong.** `max_retries` lets you adjust it or set it to `0`. |
| *"Connection faults retry, but `429` throttling does not."* | **Wrong.** `429` throttling is in the default retry list. |
| *"A default policy runs automatically, and a setting adjusts it."* | **Correct.** Accurate description of the SDK. |

Avoid **three common retry traps**:
1. **A retry loop wrapped around a retry loop:** A 3-attempt app loop around an SDK (2 retries = 3 tries) sends **$3 \times 3 = 9$ trips** per failing call.
2. **Outer timeouts don't reset on retries:** An outer 10-second total timeout keeps ticking across failed attempts and backoff pauses (e.g., 5s failure + 2s wait leaves 3s for the retry).<sup>[4]</sup>
3. **Not every `429` is temporary:** Rate-limit `429`s clear after waiting; a **spend cap** `429` has no `retry-after` header and fails until billing/access is restored<sup>[3]</sup>—an unbounded loop (`while True`) hangs worker threads indefinitely.

## Long-Lived and Two-Way Are Separate Traits (Only One Needs a WebSocket)

Do not choose a **WebSocket** merely for *"real time"*; evaluate two separate traits:
1. **Connection duration:** Seconds for one reply vs. minutes or hours.
2. **Unprompted push capability:** Who can push data without waiting for a request.

| Pattern | Who can push unprompted? | What it costs | When it fits |
|---|---|---|---|
| **Request & response** | Neither end | One connection setup per question | Ask one question, get one full answer |
| **Repeated polling** | Neither end | Extra request volume; data is always slightly stale | Cheap checks on data that changes slowly |
| **Held-open one-way response (SSE)** | Server only | Connection stays open until the reply finishes | Streaming Claude's tokens word-by-word while a user waits |
| **WebSocket** | Both ends | Keeping sockets alive, reconnecting, and monitoring | Long-lived sessions where both sides initiate messages |

Exam traps on transport patterns:
- **Polling relabeled as real time:** Shrinking a polling interval (e.g., 5s to 500 ms) generates 10× traffic while data stays slightly stale—reject exam options whose only fix is a shorter polling interval.
- **Treating a held-open HTTP stream as a two-way channel:** `stream: true` uses **Server-Sent Events (SSE)**, a one-way server-to-app stream;<sup>[5]</sup> sending a new user message requires a new HTTP request.
- **MCP tunnel (Anthropic's WebSocket use case):** Your internal proxy opens an **outbound-only** WebSocket to connect Claude to private MCP servers—needing zero inbound firewall ports or public exposure<sup>[6]</sup>—with an encrypted TLS handshake inside the tunnel.<sup>[7]</sup> Once connected, **both** sides initiate messages; *who opens the connection* (outbound from your network) is distinct from *who sends messages* (both Claude and your server).

## Three Failure Seams (Only the Middle One Should Be Retried)

Identify which of the **three seams** failed before acting; applying the wrong seam's fix worsens the issue:

| Seam | What failures look like | How to fix it | What makes it worse |
|---|---|---|---|
| **Integration seam** (What you sent) | `400`, `401`, `402`, `403`, `404`, `413`. Fails identically every time<sup>[3]</sup> | Fix your request body, API key, permissions, or payload size | Adding retry backoff—paying repeatedly for the same error |
| **Transport seam** (Getting it there) | Connection drops, `408`, `409`, `429`, `500`, `504`, `529`. Intermittent, clusters under load<sup>[3]</sup> | Bounded retries with exponential backoff, honoring `retry-after` | Retrying in a tighter loop, or retrying forever with no limit |
| **Output seam** (What came back) | HTTP `200`, but the text is unusable or refused | Inspect `stop_reason`, validate output/JSON, or switch models | Checking `status == 200` and assuming everything succeeded |

- **Integration seam:** Your side is wrong (`413` over the 32 MB limit fails identically on attempt #4 as on attempt #1).<sup>[3]</sup>
- **Transport seam:** The **only** seam where backoff retries help (`529` overloaded, `500` server error).<sup>[3]</sup>
- **Output seam:** HTTP error handlers miss `200` failures. A model **refusal** returns HTTP `200` with `stop_reason: "refusal"` (validate `stop_reason` and retry with another Claude model if needed, rather than treating it as a network outage),<sup>[8]</sup> and streaming error events can arrive *after* the HTTP `200` header is sent.<sup>[3]</sup>
- **Free debugging habit:** Always log `request-id` on failures—it is the only ID Anthropic Support can use to look up that exact API call.<sup>[1]</sup>

## Eleven Status Codes by Seam

Check which seam a status code belongs to before acting.<sup>[3]</sup>

**Request, credential, or account errors (7)** — do not retry (except `409`):

| Code | Error type | Meaning |
|---|---|---|
| `400` | `invalid_request_error` | Bad request format/content; also catch-all for unlisted `4xx` errors and some spend limits |
| `401` | `authentication_error` | API key missing, invalid, revoked, or expired |
| `402` | `billing_error` | Account billing or payment details need attention |
| `403` | `permission_error` | Valid API key lacks permission for this specific resource |
| `404` | `not_found_error` | URL path or resource ID does not exist |
| `409` | `conflict_error` | Concurrent edit conflict or unique value already taken |
| `413` | `request_too_large` | Payload exceeds endpoint byte limit (32 MB for Messages) |

**Load, timeout, or rate-limit errors (4)** — wait and retry:

| Code | Error type | Meaning |
|---|---|---|
| `429` | `rate_limit_error` | Rate limit, monthly spend cap, or workspace spend limit |
| `500` | `api_error` | Internal fault inside Anthropic's systems |
| `504` | `timeout_error` | Request timed out on the server while processing |
| `529` | `overloaded_error` | Service temporarily overloaded |

**Exam rules:**
1. **`400` ≠ always broken JSON:** `400` is the catch-all for unlisted `4xx` errors and org/workspace spend limits (Claude Code workspaces can return `429` instead).<sup>[3]</sup>
2. **`401`, `402`, and `403` are distinct:** Bad key (`401`), unpaid bill (`402`), or valid key lacking resource permission (`403`)—never retry any of them.
3. **`409` is the exception:** Though `4xx`, the SDK retries `409` by default<sup>[4]</sup> because a concurrent-writer conflict can clear once the other writer finishes.<sup>[3]</sup>

## How Wrong Answers Are Built on This Material

Wrong answers apply real engineering practices to the wrong seam:

- **All-or-nothing SDK claims:** Reject extremes (*"no retries, write your own"* or *"retries can't be changed"*); a default policy runs and `max_retries` adjusts it.
- **Polling as push:** Fast polling never eliminates staleness and wastes requests compared to SSE or WebSocket push.
- **HTTP `200` as valid output:** Inspect `stop_reason` and validate the body or stream error events to catch output-seam failures.
- **Over-engineered clients:** Custom HTTP wrappers, translation shims for unscheduled provider switches, and per-request CLI shell-outs add bugs or latency for zero benefit.

| Scenario | Right answer | Wrong trap |
|---|---|---|
| Both sides push continuously over a long session | Persistent two-way protocol (WebSocket) | Shrinking polling interval to simulate "real time" |
| Asked whether to code retry logic from scratch | Use SDK's built-in retry policy; tune `max_retries` | Claiming no retries exist or retries can't be adjusted |
| New integration in a supported language | Official Anthropic SDK | Custom client with raw HTTP libraries |
| Call fails identically on every try | Fix request, credential, or payload size (integration seam) | Adding exponential backoff to a permanent error |
| Intermittent failures spike under heavy traffic | Bounded retries with backoff, honoring `retry-after` | Tighter retry loops, or retrying a spend-cap `429` forever |
| HTTP `200` returned, downstream code crashed | Inspect `stop_reason`, check refusals/stream errors, validate | Treating HTTP `200` as proof response text is valid |
| `400` or `409` error in logs | Check if retrying clears it (`409` yes; spend-limit `400` no) | Assuming every `400` is malformed JSON, or never retrying `409` |
| OpenAI shim suggested "for future portability" | Official Messages SDK unless a switch is planned | Adding shim bugs and extra debugging layers prematurely |

**Exam habit:** Ask which seam broke—**what you sent**, **getting it there**, or **what came back**—before picking a fix.

## What to Remember

- **Four call parts:** **address** (`POST /v1/messages`), **headers** (credential, `anthropic-version`, `content-type`), **JSON body**, and **response** (status code + headers + body).
- **Official SDKs (7 languages):** Hit the exact same endpoint as raw HTTP while handling headers, typed exceptions (catch most specific first), pagination, 10-minute non-streaming checks, TCP keep-alive, and `request-id`.
- **Client anti-patterns:** Avoid hand-rolled HTTP clients, foreign SDK translation shims for unscheduled switches, and shelling out to the `ant` CLI per API request.
- **Default SDK retries:** Retry connection errors, `408`, `409`, `429`, and `500+` **twice by default** with exponential backoff and `retry-after` support; configure or disable via `max_retries`.
- **Retry & timeout traps:** Don't wrap your own retry loop around SDK retries (3 × 3 = 9 trips); an outer lifecycle timeout does **not** reset when the SDK retries.
- **Spend-cap `429`:** Has **no `retry-after` header** and fails until billing/access resumes; unbounded retries turn a billing cap into a full service outage.
- **Long-lived vs. two-way:** Separate traits—polling has bounded staleness; SSE (`stream: true`) is held-open **one-way** (server to client); WebSockets (like outbound MCP tunnels) let **both sides** push unprompted.
- **Debug by seam:** **Integration seam** (fix request/key/size—don't retry, except `409`), **transport seam** (bounded retries with backoff), and **output seam** (HTTP `200` with `stop_reason: "refusal"` or mid-stream error—validate and fall back).
- **Failure logging:** Always log the response `request-id` on failure so Support can trace the exact call.

## Endnotes for this chapter

1. The Claude API is a RESTful API at `https://api.anthropic.com`; all requests must include a credential header (`x-api-key` or `Authorization`), an `anthropic-version` header such as `2023-06-01`, and `content-type: application/json`, which the client SDKs send automatically. The page also documents the `request-id` response header and the auto-paginating iterators the SDKs provide. Anthropic, *API overview* (Claude Platform Docs, accessed 2026-09-09), [https://platform.claude.com/docs/en/api/overview](https://platform.claude.com/docs/en/api/overview)

2. Anthropic publishes an `ant` command-line tool for shell scripting and interactive use, client SDKs in seven languages, and framework-specific libraries which expose Claude through another framework's API surface and are not general-purpose Messages API clients. Anthropic, *CLI, SDKs, and libraries* (Claude Platform Docs, accessed 2026-09-09), [https://platform.claude.com/docs/en/cli-sdks-libraries/overview](https://platform.claude.com/docs/en/cli-sdks-libraries/overview)

3. HTTP status codes and their error types, the 32 MB request size limit, the instruction to retry a `500` with exponential backoff, the note that a spend-cap `429` carries no `retry-after` header, the default of two automatic retries with exponential backoff and a configurable maximum-retries option, typed SDK exceptions, the ten-minute validation and TCP keep-alive behaviour, the `request-id` header, and the fact that an error can occur after a streaming response has already returned a 200. Anthropic, *Claude API errors* (Claude Platform Docs, accessed 2026-09-09), [https://platform.claude.com/docs/en/api/errors](https://platform.claude.com/docs/en/api/errors)

4. The set of errors retried by default is all connection errors, `408` Request Timeout, `409` Conflict, `429` Rate Limit and `500` or above, with a default of two retries configurable through the client's maximum-retries option; a retried request does not restart a context timeout set for the request lifecycle. Anthropic, *Go SDK* (Claude Platform Docs, accessed 2026-09-09), [https://platform.claude.com/docs/en/cli-sdks-libraries/sdks/go](https://platform.claude.com/docs/en/cli-sdks-libraries/sdks/go)

5. Setting `"stream": true` on a message returns the response incrementally using server-sent events. Anthropic, *Streaming messages* (Claude Platform Docs, accessed 2026-09-09), [https://platform.claude.com/docs/en/build-with-claude/streaming](https://platform.claude.com/docs/en/build-with-claude/streaming)

6. MCP tunnels connect Claude to MCP servers running inside a private network over an outbound-only connection, removing the need to open inbound firewall ports or expose services to the public internet. Anthropic, *MCP tunnels* (Claude Platform Docs, accessed 2026-09-09), [https://platform.claude.com/docs/en/agents-and-tools/mcp-tunnels/overview](https://platform.claude.com/docs/en/agents-and-tools/mcp-tunnels/overview)

7. The inner TLS handshake between Anthropic's backend and the customer's proxy is carried inside the tunnel's plaintext WebSocket stream, and the term "outbound-only" describes the connection rather than the requests carried over it. Anthropic, *Architecture and components* (Claude Platform Docs, accessed 2026-09-09), [https://platform.claude.com/docs/en/agents-and-tools/mcp-tunnels/concepts](https://platform.claude.com/docs/en/agents-and-tools/mcp-tunnels/concepts)

8. A refusal is a successful HTTP `200` response carrying `stop_reason: "refusal"` rather than an error, and the same request can usually be sent to another Claude model to get an answer. Anthropic, *Refusals and fallback* (Claude Platform Docs, accessed 2026-09-09), [https://platform.claude.com/docs/en/build-with-claude/refusals-and-fallback](https://platform.claude.com/docs/en/build-with-claude/refusals-and-fallback)
