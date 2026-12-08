# Glossary

**Summary:** This glossary separates **recurring-pattern names** (book-coined failure modes transferable across unfamiliar exam industries) from **platform terms** (exact definitions where subtle distinctions decide right vs. wrong). Chapter references point to where each concept is explained in depth.

## Recurring-Pattern Names

- **accreting prompt** (ch. 5): Prompt grown over months by appending fix paragraphs (e.g., stacking ten extra rules) without trimming old instructions; wordy input encourages wordy output, adding latency without improving accuracy.
- **boundary clause** (ch. 9): Tool-description sentence stating excluded requests and pointing to the right tool (e.g., *"Do not use this for refund status; call `get_refund` instead."*); without it, Claude calls the wrong tool, reads the result, then calls the right tool too.
- **carried cost** (ch. 8): Cost of re-sending previously sent and paid context on a new request; prompt caching reduces it, whereas without caching, bills grow with conversation length even when new questions stay the same size.
- **copy set** (ch. 22): Every credential storage or log location plus what each copy can access; leak damage depends on **copy count** (how many exist), **reach** (what each accesses), and **lifetime** (how long each stays valid).
- **crossing rule** (ch. 16): Concrete boundary spec between components defining **allowed traffic**, **decision owner** (single deciding component), and **failure handling**; prompt-only rules are mere preferences the model usually follows.
- **dependency assumed frozen** (ch. 23): Model, API version, endpoint, or schema treated as permanent simply because it has not changed yet; causes emergency incident migrations on someone else's deadline.
- **enumeration test** (ch. 12): If all workflow steps can be listed ahead of time, runtime model selection adds cost and unpredictability without value; tests what a task leaves open, not whether simple designs are always better.
- **execution question** (ch. 11): Whether a capability must reach a live system with state and caller authentication or is just knowledge about how work gets done; eliminates two of the four candidate mechanisms upfront.
- **field of view** (ch. 19): System slice a single check observes (one function, call, flow, or metric); checks catch only in-view failures, so passing test suites can coexist with broken products.
- **four-part call** (ch. 2): Four constant parts of every Claude request—**endpoint address** (destination), **headers** (auth and version pinning), **request body** (prompt and settings), and **response** (output your code interprets, not just reads); most debuggable failures sit at the seam between two parts.
- **model-shaped dependency** (ch. 17): API dependency defined by five traits: **remote** (runs over a network), **variable** (outputs vary across runs), **metered** (per-call billing), **externally versioned** (changes on someone else's schedule), and **silent failures** (can fail while reporting success).
- **ownership ledger** (ch. 13): Two-column framework check weighing what code leaves your codebase against what inherited assumptions arrive in its place; deciding from one column alone is not a real choice.
- **placement sort** (ch. 5): Assigns prompt text location by how long it applies and who could have written it (e.g., permanent rules in system prompt; untrusted user text in user message), making placement a trust decision before a style decision.
- **point of refusal** (ch. 21): Exact sequence step refusing to proceed; controls without one only influence what Claude tries without changing what the runtime allows (mere advice).
- **reuse boundary** (ch. 10): Line where a capability stops belonging to one application and becomes a separately released multi-caller artifact, turning an internal function into a versioned contract with an upgrade schedule.
- **shape question** and **truth question** (ch. 6): Separate response checks—**shape** (code-addressable: required fields, right types, allowed values; e.g., `{"status": "paid"}` passes even when unpaid) vs. **truth** (fields match reality); constrained generation settles shape, never truth.
- **spent context** (ch. 7): Earlier finished-step data still re-sent on later requests (e.g., full raw search results kept after extracting one fact); wastes token budget and competes for model attention—both matter.
- **standing constraint** (ch. 15): Pre-existing environmental rule absent from the task description that still decides design; violations surface late (e.g., a shared cache breaking tenancy months later when one tenant receives another's decision).
- **standing grant** (ch. 14): Authority granted once in config and automatically inherited by every later session without checking task need (permission modes, settings files, context files, allow rules).
- **unattributable window** (ch. 18): Gap of unrecorded changes between the last reproducible state and current state; its width measures configuration quality because nothing inside is traceable to a specific cause afterward.
- **unstated triple** (ch. 4): Three implicit numbers (omitted from requirements docs) governing every model choice: **quality bar** (standard output must clear), **latency limit** (max acceptable wait), and **unit cost** (affordable cost per unit of work).
- **waiting party** (ch. 3): Whoever or whatever waits on the clock for completion, determining the request pattern/mechanism: **a person** (watching output appear), **a caller** (blocked on a return value), or **a background job** (nobody waiting).
- **writable channel** (ch. 20): Everything an injected instruction can reach—the assembled prompt, the model's reading of it, and the model's output; defenses rank by how far outside this channel they sit.

## Platform Terms Whose Exact Meaning Decides Exam Questions

- **Adaptive thinking:** Model decides visible reasoning with no fixed token budget; passing explicit `budget_tokens` on the newest models is unsupported (`400` error). Effort is a separate output-level setting (ch. 1, ch. 17).
- **Agent SDK:** Anthropic's prebuilt agent loop (tool-calling cycle, context handling, permissions, session management); deletes ~60 lines of custom code and installs built-in assumptions (ch. 13).
- **Batch API:** Async processing for non-urgent background work (e.g., overnight bulk classification) at a discount vs. synchronous calls; discount stacks with other pricing modifiers (ch. 3, ch. 8).
- **Context window:** Single-request working memory (not storage) holding: system prompt, tools, conversation history, retrieved material, and that turn's output. Prompt caching cuts repeated-token cost, not context space (ch. 1, ch. 7).
- **Effort:** Controls work spent producing a response; independent of model choice and thinking (three separate settings, not one quality dial) (ch. 1).
- **Fast mode:** Higher output tokens/second at premium pricing; buys speed, not capability (ch. 1).
- **Hook:** Deterministic runtime action at a defined sequence point regardless of model decisions. Hard prohibitions (e.g., blocking edits to a protected file) belong in hooks; context files alone cannot enforce an absolute ban (ch. 14, ch. 21).
- **Idempotent:** Safe to repeat without extra side effects. Non-idempotent retries across write boundaries execute duplicate writes (e.g., unique key prevents double-charging a card on payment retry), making retry policy and write design one decision (ch. 19).
- **MCP configuration scope:** Controls only who loads an MCP server (ch. 10):
  - **`local`**: Private to you in one project.
  - **`project`**: Committed `.mcp.json`; shared with everyone cloning the repo.
  - **`user`**: Private to you across all projects.
- **MCP transport:** Client-to-server connection determined by where the server runs (ch. 10, ch. 11):
  - **stdio**: Server documented with a run command.
  - **HTTP or SSE**: Server documented with a URL.
  - **In-process server**: Tools live inside application code; no transport needed.
- **Messages API:** Synchronous, stateless path with no server-side chat handle; send full conversation history every call—anything omitted does not exist in the model's view (ch. 3, ch. 16).
- **Plugin:** Versioned, installable bundle of skills, agents, hooks, and MCP servers for team sharing. Skills are namespaced by plugin name (`plugin-a:deploy`, `plugin-b:deploy`) to prevent name conflicts (ch. 11).
- **Prompt caching:** Reduced rate for repeated prompt prefixes in fixed order: `1. Tools` → `2. System` → `3. Messages`. Changing any level invalidates it and all following levels (e.g., editing a tool definition breaks system prompt and messages cache). Write cost: 5-minute duration at 1.25x input price; 1-hour at 2x (ch. 8).
- **Permission mode:** Standing setting for what Claude Code can do without asking; session resume restores it except **Plan mode** and **Bypass mode** (never restored, so resumed sessions start like new ones) (ch. 14, ch. 16).
- **`stop_reason`:** Response field stating why generation ended; surfaces silent failures because both refusals (`stop_reason: "refusal"`) and `max_tokens` truncations arrive as `200` responses (ch. 2, ch. 6).
- **`tool_use` and `tool_result`:** Two halves of a tool call—Claude returns `stop_reason: "tool_use"` with `tool_use` block(s); your code runs the tools and replies in a new user turn with `tool_result` blocks (ch. 3, ch. 9):
  - Place `tool_result` blocks first in the user turn.
  - Include one `tool_result` block per call, echoing its `tool_use_id`.
- **Prompt injection:** Instructions planted in model-read content (e.g., web page, email); weighed alongside your instructions in the prompt stream. Defend via placement and gating, not stronger instructions (ch. 20).
- **`Retry-After`:** Header stating when to retry; omitted on spend-cap `429`s, which keep failing until access is restored (retrying turns a billing problem into an outage) (ch. 2).
- **Skill:** Packaged procedure Claude loads and follows (not a callable tool); carries workflow knowledge and cannot reach live-state systems on its own (ch. 11).
- **Subagent:** Isolated context with its own model, system prompt, tools, connected servers, and skills; starts empty, inherits no parent Skills, and requires all next-stage info in its launch prompt (ch. 7, ch. 11, ch. 12).
- **Zero-shot, one-shot and few-shot:** Prompting modes by worked-example count: **Zero-shot** (task description, no examples), **One-shot** (1 worked example), **Few-shot** (multiple worked examples). Examples cost input tokens every call, making example count a cost decision (ch. 1).
