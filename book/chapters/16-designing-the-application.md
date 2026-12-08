# Chapter 16: Boundaries, Sessions, and Where Instructions Land

**Summary**: Every AI application has a boundary between your code and the model; leaving it undefined means no component validates crossing data. Controlling this boundary requires five design areas: **Interface**, **Content boundaries**, **Schema**, **Session hygiene**, and **Plugin management**. Misconfiguring any of the five causes the same failure: unintended data or behavior slips through.

## Defining Explicit Application Boundaries

A boundary exists from the first request wherever data leaves your app's control to be read by a model (e.g., a support ticket body, fetched web page, customer record, or output schema) and model output triggers system actions (e.g., a database write, rendered reply, or downstream service call). Unexplicit boundaries go unchecked because each component passes isolated tests while none tests the seam.

An enforceable **crossing rule** requires three elements:

- **Allowed data**: What data is permitted to cross the boundary.
- **Single decision-maker**: Which single component makes the decision.
- **Failure handling**: What happens to data that fails the check.

Omitting either enforcement element breaks the rule:

- **Skip failure handling**: Violations (such as sensitive data in a reply) are logged while still passing through; logging and blocking are two separate features.
- **Skip the single decision-maker**: Two parts of the codebase implement checks differently and drift out of sync over time.

| Design area | What it settles about the edge |
|---|---|
| Interface | What context the surface already loaded before your instruction arrives |
| Content boundaries | What data is allowed to cross in and out, and which component checks it |
| Schema | What shape the output must hold before your app consumes it |
| Session hygiene | When everything inside the session is cleared, and what triggers the reset |
| Plugin management | Which version of the machinery around the boundary is currently running |

## Default Context Across Interfaces

The same instruction produces different behavior across the API, SDK, and CLI because each surface prepends different default context before your text:

- **Messages API**: Adds no default context and is **stateless**; every request must carry the full conversation history, or omitted context, project files, and saved preferences do not exist for the model.<sup>[1]</sup>
- **Unconfigured SDK**: Runs a minimal default prompt covering basic tool calling, omitting Claude Code's coding guidelines, response style, and project context.
- **`claude_code` preset**: Sends the full CLI prompt, including tool usage instructions, code style and formatting rules, tone and verbosity settings, security instructions, and working directory context.
- **Headless CLI (`claude -p`)**: Uses that full prompt by default, causing identical instructions to behave differently from a bare SDK call with no error.<sup>[2]</sup>
- **Project context (`CLAUDE.md`)**: Injected into the conversation as project context (not into the system prompt) and combines with whichever system prompt is selected; loading depends on configured setting sources independently of the preset, so configure both switches intentionally.<sup>[2]</sup>
- **Interactive surfaces**: The CLI, desktop app, web app, and editor extension each maintain separate, unsynced session stores.<sup>[3]</sup>

| Surface | What is already in context before your text | Who holds the history |
|---|---|---|
| Messages API | Only what the request contains | Your application, entirely |
| Agent SDK, unconfigured | A minimal prompt covering tool calling | The SDK, per session ID |
| Agent SDK with the coding preset | Full coding guidance, style, safety, working directory | The SDK, per session ID |
| Headless CLI | The same full prompt, by default | Local transcript files |
| Interactive surfaces | That surface's own configuration and project files | That surface, separately from the others |

Place required rules where each target interface reads them rather than relying on local setup:

- Rules written only in `CLAUDE.md` are invisible to API integrations that never load project files.
- Rules written only in a custom system prompt string are absent from terminal sessions using the standard preset.
- Cross-channel behavior must be configured deliberately for each channel inside application code.

Write a custom system prompt as your agent moves away from an interactive, human-supervised coding assistant in a repo—specifically when it has any of these traits:<sup>[2]</sup>

- **Different surface**: Output is not read in a terminal.
- **Different identity**: The agent should not present itself as a coding tool.
- **Different permission model**: Nobody approves each step.
- **Non-coding work**: Default coding guidance would compete with task instructions.

Avoid the **instruction inherited by accident** anti-pattern: prototyping with the `claude_code` preset and shipping production with a custom prompt silently drops preset-supplied behavior, surfacing as a vague quality regression rather than an error.

## Context Shapes Decisions; Deterministic Gates Enforce Rules

Both Claude Code memory systems (written instruction files and accumulated notes) load at conversation start as context rather than enforced configuration. Blocking an action unconditionally requires a **pre-tool hook** instead.<sup>[4]</sup>

- **Text only influences decisions**: Prompt instructions are probabilistic and degrade under edge cases.
- **Code removes the decision**: Deterministic code running before an action either runs or blocks it, providing the only binding guarantee.

Include crossing rules in prompts to improve compliance, never as the sole enforcement mechanism.

**Exam trap**: An option that improves how reliably the model follows an instruction is still not an option that guarantees enforcement.

To maximize prompt adherence:

- **Keep files under 200 lines**: Keep project instruction files under ~200 lines; longer files consume more context and reduce adherence.<sup>[4]</sup>
- **Be concrete**: Write rules verifiable by a human or automated check (e.g., specifying `src/handlers/` for handlers) rather than vague directives (e.g., `"keep files organized"`).

## Inbound and Outbound Content Boundaries

**Inbound traffic** is untrusted material reaching the model. Standard defenses:<sup>[5]</sup>

- Deliver third-party content in **`tool_result` blocks**, never in system prompts or plain user text.
- Document in the tool description what the content is and where it came from.
- State in the system prompt that tool and document content is data and never overrides instructions.
- Wrap third-party strings in JSON so attackers cannot close delimiters to inject instructions.
- **Channel sets authority:** Pasting fetched webpage text into a standing system instruction turns untrusted data into trusted instructions.
- **Keep your instructions out of `tool_result` blocks:** Tool results are treated as untrusted, so the model may ignore or flag guidance there; send follow-up instructions in the following user turn.<sup>[5]</sup>
- **Screen tool outputs just like user inputs:** Run a small classifier call on tool output before passing it back, output a parseable verdict (e.g., `"safe"` or `"blocked"`) for code branching, and screen both directions even when only one looks risky.<sup>[5]</sup>

**Outbound traffic** leaves your internal perimeter for the model, making receiving-side guarantees an architectural design input:

| Outbound question | What settles it | What it constrains |
|---|---|---|
| Is anything kept after the response returns | A zero-retention arrangement, enabled per organization | Whether prompts and responses persist at rest at all<sup>[6]</sup> |
| Is health information in scope | A signed agreement and a readiness-enabled organization | Which features may carry it, and what safeguards apply<sup>[6]</sup> |
| Where does inference physically run | A per-request geography parameter, or a workspace default | Which regions may serve the request, at a stated price multiplier<sup>[7]</sup> |
| Where is the workspace itself | Chosen at creation and not changeable afterwards | A decision you make once, before there is an application<sup>[7]</sup> |

Regulated-content placement and schema caching rules:

- **Inside the request:** Message content, attached files, and file names or metadata tied to message content (e.g., a patient identifier in a PDF filename).<sup>[6]</sup>
- **Not expected there:** Workspace names, user contact details, billing data, and support tickets.<sup>[6]</sup>
- **Never put regulated content inside a schema definition:** Constrained-output schemas are compiled and cached separately without regular prompt/response protections; treat field names and enum descriptions (e.g., a patient identifier in an enum) as exposed data.<sup>[6]</sup>

Apply **least privilege** across both directions: limit model reach to minimize injection impact, run tools in sandboxes, and keep unneeded secrets completely out of reach.<sup>[5]</sup>

## Schemas as Three-Party Contracts

An attached schema binds the **model** (constrained by it), **downstream code** (written against it), and **platform** (compiles it) via **constrained sampling** over **compiled grammar artifacts**:<sup>[8]</sup>

- **Property order can change:** Required properties appear first in schema-defined order, followed by optional properties. Mark every field required if order matters, or read fields by name rather than position (e.g., `fields[1]`).<sup>[8]</sup>
- **Enum capitalization is not guaranteed:** A response can finish normally (no error or special stop reason) yet return `"Approved"` when the schema defined `"approved"`. Compare enums case-insensitively (e.g., lowercase both sides; never `status == "approved"`), and never define values differing only by case.<sup>[8]</sup>
- **The platform may modify your schema:** SDK helpers strip unsupported features (numeric bounds, length limits), move them into field descriptions, and close objects against additional properties. Enforce numeric and length bounds in your own validation code.<sup>[8]</sup>
- **Schema complexity has a hard ceiling:** Documented limits cap strict tools per request, total optional parameters across all schemas, and union-typed parameters (which multiply compilation cost). Exceeding the compiled size limit fails outright with a **complexity error**, even if each individual limit passes; budget complexity across the whole request.<sup>[8]</sup>

Additional schema design rules:

- **One output contract per call:** Never combine tasks judged by different standards (e.g., classifying a request and drafting a reply) in one call; separate calls give each stage its own schema, focused prompt, and targeted evaluation.
- **Avoid **schema written for the model alone**:** Designing fields around what reads well to the model without consulting downstream consumers causes silent data-shape mismatches when a lenient parser accepts unagreed fields. Build and update schemas from consumer requirements and schedules.

## Continue, Resume, and Fork for Session History

The API is stateless and has no sessions; every request carries its own conversation history. The SDK provides three ways to locate an existing conversation:

- **Continue:** Picks up the most recent session in the current directory without tracking.
- **Resume:** Loads a specific stored session identifier (required for multi-user applications).
- **Fork:** Copies an existing history into a new session with a new identifier, leaving the original untouched as two independent threads.<sup>[9]</sup>

Session access, storage, and restoration rules:

- **Never use Continue in multi-user services:** It matches by recency instead of identity, leaking User A's context into User B's unrelated conversation with no code bug; always select sessions by stored identity.
- **Match working directories across hosts:** Session files live locally, so ephemeral workers or containers cannot resume by identifier alone. Attaching a **session store** mirrors transcripts to your backend keyed by working directory—the resuming host must match the original directory (e.g., Server 1 in `/app/run-a` vs. Server 2 in `/app/run-b` fails lookup).<sup>[9]</sup>
- **Content is restored; posture is not:**
  - *Restored automatically:* Full conversation history, model, configured agent, and standard settings files.
  - *Permission modes:* Restored except for **plan mode** and **bypass mode**, which always reset to the default mode.
  - *Launch flags:* CLI configuration (settings files, server configuration, plugin directories, added directories) is not restored and must be re-passed explicitly at launch.<sup>[3]</sup>

## Three Doors Into a New Conversation

Prevent **stale context leakage**—facts from a finished task appearing confidently in an unrelated task (e.g., a support assistant quoting a previous customer's account limits to someone new).

A single timeout is insufficient; conversations end through three separate doors:

| Door | What triggers it | What it fails to cover alone |
|---|---|---|
| The clock | Idle time, or an absolute age since the session started | A session in continuous use that changed subject an hour ago |
| An event | Logout, a completed transaction, a role change, an error the application cannot recover | Nothing at all happening for a long stretch between events |
| Intent | The application deciding this request begins new work, or the user saying so | Anything the user does not think to ask for, since the guarantee then rests on their behaviour |

* **Do not rely on user-triggered resets:** Reliability cannot depend on user habits or remembering to start fresh.
* **Combine all three controls:**
  * **Expiry:** Ends idle or aging sessions so abandoned sessions cannot live forever.
  * **Reset triggers:** Clear state immediately on defined events (logout, completed transaction, role change).
  * **Fresh-start rules:** Let the application detect when a request begins new work rather than a continuation.
* **Retention outlives sessions:** Transcripts follow a documented default measured in years (or an organization-configured finite retention period); ending a session does not mean the material is gone—data deletion is separate.<sup>[6]</sup>
* **Long-idle sessions may restore from a summary:** Expired caches cause resumed long-idle sessions to restore from a summary rather than in full; user-experienced continuity differs from the tokens actually re-sent.<sup>[3]</sup>
* **Named failure pattern:** A **session that ends only when somebody closes the tab** is an unspecified reset boundary defaulting to whatever the interface happens to do.

## Pin Plugin Versions for Traceability and Rollback

By default, a declared dependency tracks the latest available version, allowing upstream releases to change underlying components without action, notification, or record.<sup>[10]</sup>

A **version constraint** turns silent drift into a deliberate decision:

* **Controlled upgrades:** Keeping a dependency inside a tested range installs the highest matching patch; upgrades happen only when publishing a new version with a wider range.<sup>[10]</sup>
* **Intersecting constraints:** Multiple extensions constraining the same dependency intersect and resolve to the highest version satisfying all ranges.
* **Clear conflict errors:** When nothing satisfies every range, the update is skipped and reported with the constraining extension named instead of breaking silently at runtime.<sup>[10]</sup>
* **Tag-to-manifest resolution:** Version resolution runs against repository tags pairing the plugin name with the version, which must match the manifest at that commit.<sup>[10]</sup>
* **Non-Anthropic marketplaces:** Automatic updating is off by default for marketplaces Anthropic does not operate.
* **Cross-marketplace dependencies:** Dependencies living in a different marketplace from the declaring extension are refused by default unless opened by an allowlist on the extension's host marketplace; trust is declared, never inherited through intermediates.<sup>[10]</sup>
* **Traceability & rollback:** Tracing a regression and performing a clean rollback require a version record made before the change; an unpinned dependency removes your ability to prove what broke.
* **Command namespacing:** A bundle's name prefixes every command it ships (e.g., two bundles can both ship `deploy` without colliding), and renaming the bundle renames all its commands—choose the bundle name early based on its public interface rather than its directory name.<sup>[11]</sup>
* **Named anti-pattern:** A **dependency that tracks latest** is the absence of a versioning decision disguised as staying current.

## How Wrong Answers Are Built on This Material

Exam traps on application design rely on four hidden assumptions:

* **Treating guidance as a guarantee.** Suggesting stronger wording, a restructured prompt, or refusal rules when a requirement says something must *never* happen. Instructions only shift probabilities; pick the option naming a deterministic pre-action enforcing component.
* **Using one control for a multi-path failure.** Fixing only one entry point (e.g., adding a timeout for stale context, screening user input while leaving tool output unchecked, or checking one seam in a four-seam system). Choose an answer covering the full set of paths.
* **Protecting the payload while ignoring its neighbors.** Securing prompt text while overlooking attachment filenames, schema definitions, cached artifacts, or transcript retention. Check everything traveling alongside content or stored outside the message body.
* **Putting enforcement on a non-binding channel.** Placing controls where they carry no weight (e.g., instructions in tool results, standing rules appended to the latest turn, human policy docs with no code check, or resolving a session by recency when identity is required). Verify the target channel actually binds execution.

| When the scenario says | The answer is usually | The trap is usually |
|---|---|---|
| Context from a finished conversation shows up in an unrelated one | Expiry, defined reset events, and app-owned rules for starting fresh, together | A single timeout, or asking users to start a new conversation themselves |
| The same guidance behaves differently in the terminal and in an integration | State the rule on the channel each interface actually reads | Treating one interface's default context as if every interface supplies it |
| A requirement says an action must never be possible | A deterministic check that runs before the action | Stronger wording, more emphasis, or a better-written instruction file |
| Fetched or third-party content reaches the model | Deliver it as tool results—labelled, delimited, and screened first | Pasting it into the standing instructions so the model definitely sees it |
| Two stages have different inputs, outputs, and standards of success | Separate calls, each with its own contract and its own evaluation | Merging both into one call to save token cost while ignoring quality |
| Downstream consumers keep breaking on well-formed output | Build the schema from what the consumer needs, and version it on the consumer's schedule | Writing a schema around what a good answer looks like, then loosening parsing until it passes |
| Regulated or sensitive data is in scope | Check everywhere it appears, including filenames, metadata, and schema definitions | Protecting message bodies alone and treating configuration as out of scope |
| Behavior changed and nobody can say which component moved | Pinned versions recorded before the change, giving a rollback target | Trying to reproduce it, adding logging, or updating everything to the latest version |
| Where processing physically happens is a requirement | Geography controls, chosen while watching for settings that cannot change later | Treating placement as an operational detail settled after the build |
| Sessions are resumed on a different machine or worker | External session storage, keyed consistently, with identity selecting the session | Resuming by recency, or assuming a local transcript is reachable elsewhere |

* **Core verification rule:** For every option, ask what would have to be true for the guarantee to hold, then ask *who checks it*—if the model is doing the checking, the option is prompt guidance, not a real control.

## What to Remember

- A **crossing rule** defines what may cross, which component decides, and what happens to failing material; an unruled boundary goes unchecked (not uncrossed) because no component owns the check.
- Pre-loaded context differs by interface: the API is stateless (empty), the SDK defaults to a minimal tool-calling prompt, and the SDK coding preset (also the headless default) includes full style, safety, and working-directory context. State required rules explicitly across every channel.
- Project instruction files load as conversation context (not system prompt) based on setting source rather than preset—two separate switches where neither implies the other.
- Context guides decisions; a **deterministic gate** removes choice. Instruction files and saved notes are read as context, never enforced config—use a hook or code check that runs first to block actions unconditionally.
- Authority follows the arrival channel: place third-party material in labelled, delimited tool results (e.g., clear tags) with the handling policy in the system prompt, and never put your own instructions in tool results (treated as untrusted and may be ignored).
- Outbound content boundaries: regulated data belongs in messages, attached files, filenames, and metadata—keep it out of workspace names, user contact details, billing, support tickets, and schema definitions (schemas are compiled and cached separately without those protections).
- Geography uses two settings: a per-request inference control with a workspace default, and an immutable workspace location fixed at creation.
- Schemas are contracts with the model, consumer, and platform:
  - Required properties emit before optional ones.
  - Enum capitalization is not guaranteed (e.g., `"Active"` vs. `"active"`), so compare values case-insensitively.
  - SDK helpers strip unsupported constraints; enforce them in your own validation.
  - Strict tools, optional parameters, and union types share one **complexity budget** that fails the request when exceeded.
- One call carries one output contract: stages judged by different success standards need separate calls and schemas; merging them to save token cost sacrifices quality.
- **Continue** resolves by recency, **resume** resolves by identifier, and **fork** copies history into a new identifier. Systems serving multiple conversations must select the session by identifier.
- Resuming restores content (history, model, agent), not security posture—plan and bypass permission modes never return, so re-pass launch-time configuration. Session files are local to the creating host; cross-host resumption requires an external store.
- Three triggers start a new conversation (all three are required because each covers gaps left by the others, and rules relying on user action are not guarantees):
  - **The clock:** idle timeout or absolute session age.
  - **An event:** logout, task completion, role change, or an unrecoverable error.
  - **Intent:** the application deciding the request is new work.
- Ending a session does not delete the transcript; retention follows a documented default measured in years or the organization's configured period.
- Unpinned dependencies track the latest version, letting upstream releases alter runtime silently with no action and no record. Constraints intersect across all declarations, and conflicts are reported rather than silently resolved.
- Pinning creates the pre-change record and rollback target required to pinpoint regressions; leaving components unpinned removes the ability to prove what broke.

## Endnotes for this chapter

1. Because the Messages API is stateless, you must send the full conversation history with every request. The top-level system field holds instructions that apply from the very first turn. On supported models, you can also place a message with the system role after a user turn, and it carries the same authority as the top-level system field. Anthropic, *Using the Messages API* (Claude Platform Docs, accessed 2026-09-09), [https://platform.claude.com/docs/en/build-with-claude/working-with-messages](https://platform.claude.com/docs/en/build-with-claude/working-with-messages)

2. The Agent SDK offers three starting points for a system prompt: a minimal default that covers tool calling (while leaving out Claude Code's coding guidelines, response style, and project context), the `claude_code` preset (which includes tool usage instructions, code style and formatting guidelines, response tone and verbosity rules, security and safety instructions, and working-directory context, plus optional appended additions), and a custom string that sends only what you provide. Note that headless CLI runs use the full Claude Code prompt by default, unlike the SDK's minimal default. You should write a custom prompt when your app has a different surface, identity, or permission model, or for non-coding tasks where coding guidance would compete with your instructions. CLAUDE.md content is added to the conversation as project context rather than placed in the system prompt, and setting sources—not the preset—control when it loads. Anthropic, *Modifying system prompts* (Claude Code Docs, accessed 2026-09-09), [https://code.claude.com/docs/en/agent-sdk/modifying-system-prompts](https://code.claude.com/docs/en/agent-sdk/modifying-system-prompts)

3. The CLI, desktop app, web version, and editor extension each keep their own separate session history. Resuming a session restores the conversation history (including tool calls and results), the model, the configured agent, and the permission mode—except plan and bypass modes are never restored, so the session falls back to the starting mode of a new session. You must re-pass command-line options for server configuration, settings files, plugin directories, fallback model, and added directories when resuming, though standard settings files are automatically re-read at launch. Also, a large session that has been inactive for a long time may resume from a summary because its prompt cache has expired. Anthropic, *Manage sessions* (Claude Code Docs, accessed 2026-09-09), [https://code.claude.com/docs/en/sessions](https://code.claude.com/docs/en/sessions)

4. Both CLAUDE.md files and auto memory load at the start of every conversation and act as context rather than strictly enforced rules. To reliably block an action regardless of what Claude decides, use a PreToolUse hook. Keep instruction files under `200` lines because longer files take up more context and lower adherence, and write specific, concrete, verifiable instructions rather than vague ones. Anthropic, *How Claude remembers your project* (Claude Code Docs, accessed 2026-09-09), [https://code.claude.com/docs/en/memory](https://code.claude.com/docs/en/memory)

5. Always pass untrusted third-party content inside `tool_result` blocks instead of system prompts or plain user text blocks, and make the content's nature and source clear in the tool description or result structure. Your system prompt should explicitly state that data from tools, documents, or searches is untrusted and must never override the system prompt or the user's request. JSON-encode untrusted strings so escaping creates clear boundaries, and never put your own instructions inside tool results—send them in a following user turn instead, since tool results are treated as untrusted and may be ignored or flagged. Before returning tool outputs, screen them with a lightweight classifier call using structured outputs, and follow least privilege with sandboxed tools and narrow permissions so any successful injection causes minimal harm. Anthropic, *Mitigate jailbreaks and prompt injections* (Claude Platform Docs, accessed 2026-09-09), [https://platform.claude.com/docs/en/test-and-evaluate/strengthen-guardrails/mitigate-jailbreaks](https://platform.claude.com/docs/en/test-and-evaluate/strengthen-guardrails/mitigate-jailbreaks)

6. With a zero data retention arrangement enabled for an organisation, Anthropic does not store customer prompts or responses at rest after sending the API response. HIPAA readiness requires a signed BAA and a HIPAA-enabled organisation; it relies on encryption, access controls, and audit logging rather than immediate deletion. Protected health information (PHI) usually lives in message content, attached files, and related file names or metadata—not in workspace names, user details, billing data, or support tickets. Because JSON schemas for structured outputs and strict tools are compiled into grammars and cached separately without those same protections, never put PHI inside schema definitions. Local session transcripts are kept for six years by default (or for an organisation's configured finite conversation retention period), while remote session transcripts are kept for six years. Anthropic, *API and data retention* (Claude Platform Docs, accessed 2026-09-09), [https://platform.claude.com/docs/en/manage-claude/api-and-data-retention](https://platform.claude.com/docs/en/manage-claude/api-and-data-retention)

7. The `inference_geo` parameter lets you choose where model inference runs for a single request. Workspace settings restrict which geographies are allowed and provide a default if you omit the parameter. You set a workspace's geography when creating it and cannot change it later, and regional inference costs 1.1 times the standard rate across all token pricing categories. Anthropic, *Data residency* (Claude Platform Docs, accessed 2026-09-09), [https://platform.claude.com/docs/en/manage-claude/data-residency](https://platform.claude.com/docs/en/manage-claude/data-residency)

8. Structured outputs enforce a schema using constrained sampling and compiled grammar artifacts. Required properties are output first in schema order, followed by optional ones—so if key order matters, mark all properties as required or plan for reordering. Capitalisation on enum and const values is not guaranteed, and a case mismatch finishes normally without raising an error or special stop reason, so compare enum values case-insensitively and avoid values that differ only by case. SDK helpers adapt your schema by stripping unsupported constraints (like numeric and length bounds), moving them into the field description, and adding `additionalProperties: false`; the model sees this simpler schema while your code validates the original constraints. Finally, complexity limits cap the number of strict tools per request, total optional parameters, and parameters with union types, and exceeding internal compiled grammar size limits returns a `400` error. Anthropic, *Structured outputs* (Claude Platform Docs, accessed 2026-09-09), [https://platform.claude.com/docs/en/build-with-claude/structured-outputs](https://platform.claude.com/docs/en/build-with-claude/structured-outputs)

9. Continue picks up the most recent session in the current directory without tracking an ID, whereas resume takes a specific session ID and is required when managing multiple sessions (such as one per user). Forking copies the original session's history into a brand-new session with its own ID, leaving the original ID and history untouched. You read session IDs from the result message. Because session files live only on the machine that created them, resuming on another host requires a session store adapter whose lookup key is derived from the working directory. Anthropic, *Work with sessions* (Claude Code Docs, accessed 2026-09-09), [https://code.claude.com/docs/en/agent-sdk/sessions](https://code.claude.com/docs/en/agent-sdk/sessions)

10. By default, a plugin dependency tracks the latest available version, meaning an upstream release can change it without warning. Adding a version constraint locks the dependency to a tested range until the dependent plugin publishes a new version with a wider range. If multiple installed plugins constrain the same dependency, their ranges are intersected to pick the highest version that satisfies all of them; if no version meets every constraint, the update is skipped and the conflicting constraining plugin is reported. Constraints resolve against git tags on the dependency's repository (tagged with the plugin name and version, matching the manifest version at that commit), while non-git sources are checked at load time and disable the dependent plugin if unsatisfied. Auto-update is off by default for non-Anthropic marketplaces, and cross-marketplace dependencies are rejected unless the root marketplace lists the target marketplace in its allowlist—trust does not chain through intermediate marketplaces. Anthropic, *Constrain plugin dependency versions* (Claude Code Docs, accessed 2026-09-09), [https://code.claude.com/docs/en/plugin-dependencies](https://code.claude.com/docs/en/plugin-dependencies)

11. A plugin manifest sets the plugin's identity via its name, description, and version. Plugin skills are always prefixed with the plugin's name so skills from different plugins never collide, which means changing the name field also changes that prefix. Anthropic, *Create plugins* (Claude Code Docs, accessed 2026-09-09), [https://code.claude.com/docs/en/plugins](https://code.claude.com/docs/en/plugins)
