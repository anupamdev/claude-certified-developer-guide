# Chapter 7: The Window Is a Budget, and Everything Competes

**Summary**: *Finished tool results and cached prefixes stay in the context window, costing tokens and competing for attention. Budget exhaustion causes visible bloat or silent drift. Reclaim space via clearing or compaction, keep persistent constraints outside compactable history, or isolate heavy work in subagents and workflows.*

## Everything in a Request Shares One Budget

- **Window contents:** System prompt, tool definitions, all conversation messages (tool results, images, documents), and turn output including **extended thinking**.<sup>[1]</sup>
- **Prompt caching:** Reduces token cost, not window size—cached prefixes occupy the exact same space.<sup>[1]</sup>
- **Spent context:** Finished-step data resent on every later request, competing directly with new instructions.
- **Attention budget:** Context engineering manages attention, not storage—curate the smallest set of high-signal tokens rather than relying on a bigger window.<sup>[4]</sup>
- **Test vs. production gap:** Longer production tool outputs fill the same window in far fewer turns (e.g., turn 8 vs. turn 20 in tests).
- **Token counting endpoint:** Accepts the same payload as a normal request and returns the token count without running the model.<sup>[6]</sup>

## Bloat Is a Size Problem and Drift Is an Attention Problem

- **Bloat (size problem, visible in monitoring):** Requests grow, cost and latency rise, and exceeding the window triggers a `400` error.<sup>[1]</sup>
- **Drift (attention problem, silent):** Claude answers from stale details, silently ignores early rules, or picks the wrong tool for a step it handled earlier.

| The symptom | What it means | The misreading it invites |
|---|---|---|
| Every turn costs more than the last on the same task | Spent material is being resent in full | Blaming the model tier for latency |
| Tool choices are right for four turns, then wrong on the fifth | Accumulated results now outweigh the instructions | Rewriting the tool descriptions |
| Answers rely on old details nobody mentioned in ten turns | Stale specifics still carry full weight | Reading it as a retrieval or memory defect |

- **Bigger windows do not fix drift:** Doubling capacity keeps every distraction at full detail and adds room for more (Chapter 1: capacity vs. selection across a session).
- **Corpus stuffing fails:** Sending tens of thousands of documents per prompt bills input tokens for the whole corpus on every query and spreads attention across every document, even without a document limit.

## Two Levers Reclaim Room: Clearing vs. Compaction

**Context editing** deletes old material; **compaction** rewrites it into a summary.

- **Clearing tool results (context editing):**
  - Removes oldest tool interactions once a prompt passes **100,000 input tokens** (default), always keeping the **3 most recent**.<sup>[2]</sup>
  - Leaves placeholder text per cleared result so Claude knows something was removed rather than assuming the call never happened.<sup>[2]</sup>
  - Parameters: `exclude_tools` (never clear), `clear_at_least` (skip unless freeing a minimum token count), `clear_tool_inputs` (also clear call input parameters).<sup>[2]</sup>
  - Companion strategy clears old thinking blocks; runs server-side so your application keeps full history without resyncing.<sup>[2]</sup>
- **Compaction:**
  - Triggers at **150,000 input tokens** (default), and never below **50,000**.
  - Writes a summary into a `compaction` block passed back in future requests; every content block before that summary is ignored thereafter.<sup>[3]</sup>
  - Requires a separate sampling step: billed, counts toward rate limits, and uses the request's own model (no cheaper model option).<sup>[3]</sup>

| | Clearing tool results | Compaction |
|---|---|---|
| What happens to the material | Removed, with a placeholder marking the gap | Rewritten as a summary; earlier blocks then ignored |
| What survives | Whatever your parameters protect | Whatever the summariser thought to write down |
| What it costs | Cache invalidation where the clearing happens | A billed extra sampling step |
| Reach for it when | Old tool output is the bulk of the growth | The thread is long and continuity still matters |

- **Tool definitions sit outside both levers:** Because they live at the front of every request rather than in history, neither lever clears them. Documented fixes: defer tool definitions until requested, or collapse a call chain into one sandboxed script (Chapter 9; caching in Chapter 8).<sup>[5]</sup>

## Compaction Can Delete Constraints That Live Only in History

- **Silent rule loss:** Constraints stated in conversation history (e.g., `"Never edit production files"`) get re-summarised across passes and can be dropped without raising an error.
- **Remembered constraint (anti-pattern):** Repeating a lost rule in chat and telling Claude to remember it leaves the rule inside the compactable region, so later compaction can drop it again.
- **Fix via placement, not emphasis:** Keep permanent constraints outside the compactable region—in the **system prompt** or in a record reinjected by your application on each turn.
- **Threshold tuning fails:** Raising the trigger runs compaction less often on more material; lowering it runs compaction more often on less—neither controls what gets omitted.
- **Claude Code boundaries:**
  - Path-scoped rules and nested memory files load into message history when their trigger file is read and are summarised away by compaction; move always-on rules to the project-root memory file.<sup>[8]</sup>
  - Skill bodies reinject after compaction, but large ones are truncated to a cap from the end—put critical instructions at the top.<sup>[8]</sup>
- **Custom summarisation instructions:** Completely replace (never append to) the default prompt.<sup>[3]</sup> Vague prompts like `"Summarise this conversation."` drop file paths, decisions, and resolved errors.

## Isolation Keeps Heavy Material Out of the Window

- **Isolation** prevents heavy material from entering the parent window at all (unlike pruning or compaction).
- **Subagent:** Runs in a separate conversation; intermediate tool calls and results stay isolated and only the final message returns to the parent, allowing dozens of file reads without bloating the caller's window.<sup>[7]</sup>
- **Zero shared context:** Only the launch prompt string passes from parent to subagent; file paths, error text, and earlier decisions are present only if explicitly written into that prompt.<sup>[7]</sup>
- **Assumed handoff (anti-pattern):** Designing as though a later step automatically sees what an earlier one found; write findings directly into the next prompt.
- **Multi-step workflows:** Provide the same isolation without separate agents by passing each step only what its job needs.
- **Long-document review:**
  - Narrow per-section passes catch local errors.
  - Cross-section contradictions (e.g., pricing in Section 2 vs. terms in Section 8) require a focused comparison pass.
  - Running the whole document three times and voting repeats the same attention failure—agreement among humans or model passes is not detection.
- **Trade-off:** Isolation reduces visibility because the subagent's reasoning disappears when its context goes (Chapter 12: workflow vs. agent; Chapter 13: building the loop).

## Prompt Engineering vs. Context Engineering

- **Prompt engineering** shapes one exchange (unit: one request; question: *what to say*):
  - Covers instruction wording, included examples, and desired output shape.
  - Cannot fix every failing result by changing wording alone.<sup>[9]</sup>
- **Context engineering** manages window contents across an entire run (unit: whole session; question: *what should be present*):
  - Controls what enters the window, survives to the next turn, gets compacted, or is handed to a subagent so it stays out of the main window.
  - Treats the window as a finite resource with diminishing returns; every extra token draws on the same attention budget.<sup>[4]</sup>
- **Length determines the lever:**
  - Short, single-turn tasks: the two overlap; adjust the wording.
  - Long, multi-step tasks: a word-perfect prompt still degrades when competing with accumulated clutter (e.g., turn 40 competing with 39 turns of finished material); adjust what accumulates.

## How Wrong Answers Are Built on This Material

Wrong answers typically come from four flawed assumptions:

- **Adding capacity when competition is the problem.** A larger window, bigger model, or extended context only helps when material will not fit—not when clutter drowns out what matters now.
- **Adjusting timing when loss is the problem.** Raising, lowering, or scheduling a compaction threshold only changes how often summarization runs, not what the summary drops.
- **Destroying continuity to cut volume.** Restarting every few calls, truncating to the latest turn, or dropping tool calling stops context growth but wipes out task state.
- **Assuming context carries over.** A later step, separate agent, or post-compaction turn cannot see prior context unless explicitly passed along or stored outside cleared history.

| When the scenario says | The answer is usually | The trap is usually |
|---|---|---|
| Quality drops after a fixed number of tool calls despite a large-enough window | Clear spent tool output or compact history while keeping current task state | A larger window, different framework, or merging tools |
| A rule is broken only after several compactions | Move it outside compaction: system prompt or reinjected record | Raising the threshold, or telling the model to remember it |
| History is resent in full and requests grow steadily | Summarize or trim older turns, keeping what is still needed | Capping reply length, or discarding history altogether |
| A step must reason without seeing the whole prior conversation | Scope each step to only what it needs via a subagent or multi-step workflow | Handing one global prompt to every step |
| A document collection far larger than any window is suggested for every prompt | Retrieve only relevant passages per query | Setting a document-count limit, or splitting across parallel requests |
| A later step depends on something an earlier step established | Pass it explicitly in the prompt starting the step | Assuming visibility because it happened in the same run |
| Answers lean on outdated specifics from many turns ago | Compact history so main points stay and old specifics fade | Truncating to the latest turn, or resetting every turn |
| A clear prompt still drifts in a long multi-step run | Change what the window holds, not instruction wording | Rewriting or lengthening the instruction around accumulated clutter |

**Exam filter:** Ask whether an option changes (1) how much room exists, (2) how often something is discarded, or (3) what gets discarded—**drift only responds to the third**.

## What to Remember

- Context window is a single shared budget: system prompt, all messages (including tool results, images, and documents), tool definitions, and the turn's output and thinking. **Cached prefixes** still occupy window space; caching changes price, not size.
- **Spent context** is material that already did its job but keeps getting resent each turn; it costs tokens, competes for attention, and makes up most of the window in long agent runs.
- **Bloat** is a size problem that raises costs and triggers a `400` error. **Drift** happens silently as stale details, dropped rules, and worse tool choices—tool selection failing after a fixed turn count is a window problem, not a schema problem.
- A bigger window does not fix drift because it keeps every distraction at full detail.
- **Clearing** removes old tool results and leaves a placeholder (`keep`, `clear_at_least`, `exclude_tools`). **Compaction** rewrites history into a summary, ignores preceding blocks, and costs an extra billed model call.
- **Compaction** drops details by design; run-wide rules belong outside it—in the system prompt or a record reinjected each turn. Restating a rule in conversation puts it back into summarized history, and changing thresholds only alters frequency, never what a summary drops.
- **Isolation** keeps material out rather than shrinking it: subagent tool calls and results stay in its own context and only its final message returns. Separate agents share no context, so the launching prompt is the sole channel—omitted facts are missing, trading off intermediate step visibility.
- **Prompt engineering** (*what to say*, single request) and **context engineering** (*what should be present*, whole session) overlap on a single call, but only context engineering reaches the root problem on long runs.

## Endnotes for this chapter

1. Everything in a request counts toward the context window: the system prompt, every message in `messages` (including tool results, images, and documents), tool definitions, and the output Claude generates for the turn (including extended thinking). Cached prompt prefixes still occupy the context window, because prompt caching changes what you pay for those tokens rather than whether they count. If the input alone exceeds the model's context window, the API returns a `400` `invalid_request_error`. The context window acts like working memory, and accuracy and recall drop as the token count grows—a phenomenon called context rot. Anthropic, *Context windows* (Claude Platform Docs, accessed 2026-09-09), [https://platform.claude.com/docs/en/build-with-claude/context-windows](https://platform.claude.com/docs/en/build-with-claude/context-windows)

2. The `clear_tool_uses_20250919` strategy clears the oldest tool results in chronological order once conversation context passes a configured threshold, replacing each cleared result with placeholder text telling Claude it was removed. Its `trigger` defaults to 100,000 input tokens, `keep` defaults to 3 tool uses, `clear_at_least` sets a minimum number of tokens to clear each time (skipping the step if that minimum cannot be met), `exclude_tools` lists tool names whose uses and results should never be cleared, and `clear_tool_inputs` controls whether tool call parameters are cleared along with the results. The `clear_thinking_20251015` strategy manages thinking blocks the same way. Context editing runs server-side before the prompt reaches Claude, so the client app keeps the full unmodified conversation history with no syncing required. Clearing tool results invalidates cached prompt prefixes for the cleared content. Anthropic, *Context editing* (Claude Platform Docs, accessed 2026-09-09), [https://platform.claude.com/docs/en/build-with-claude/context-editing](https://platform.claude.com/docs/en/build-with-claude/context-editing)

3. Compaction automatically summarizes older context as it nears the context window limit, enabled by adding `compact_20260112` to `context_management.edits`. Its `trigger` defaults to `{"type": "input_tokens", "value": 150000}`; `input_tokens` is the only supported trigger type, and `value` must be at least 50,000 tokens. The API returns a `compaction` block containing the summary, which must be passed back on later requests—when the API receives it, it ignores all content blocks before it. Compaction requires an extra sampling step that counts toward rate limits and billing, and it uses the model specified in the request with no option to pick a different or cheaper model. Custom instructions passed via `instructions` completely replace the default prompt rather than adding to it. Anthropic, *Compaction* (Claude Platform Docs, accessed 2026-09-09), [https://platform.claude.com/docs/en/build-with-claude/compaction](https://platform.claude.com/docs/en/build-with-claude/compaction)

4. Context engineering refers to the strategies used to curate and maintain the best set of tokens during inference. Context is treated as a finite resource with diminishing returns, drawing on a limited attention budget that every extra token uses up, with the goal of finding the smallest possible set of high-signal tokens that maximize the desired outcome. Long-horizon techniques include compaction, structured note-taking in external memory, and sub-agent architectures that return condensed summaries. Anthropic, *Effective context engineering for AI agents* (Anthropic Engineering, accessed 2026-09-09), [https://www.anthropic.com/engineering/effective-context-engineering-for-ai-agents](https://www.anthropic.com/engineering/effective-context-engineering-for-ai-agents)

5. Tool definitions and accumulated `tool_result` blocks both consume the context window, and four approaches address this at different stages: tool search keeps tool definitions out of the window until Claude asks for them (trading one extra turn of latency for a large drop in baseline context usage); programmatic tool calling collapses a sequence of tool calls into a single sandboxed script so intermediate results never enter conversation history; prompt caching lowers what you pay for tokens already in context rather than reducing their count; and context editing removes old `tool_result` blocks once they have done their job. These approaches can be combined. Anthropic, *Manage tool context* (Claude Platform Docs, accessed 2026-09-09), [https://platform.claude.com/docs/en/agents-and-tools/tool-use/manage-tool-context](https://platform.claude.com/docs/en/agents-and-tools/tool-use/manage-tool-context)

6. The token counting endpoint accepts the same structured list of inputs used to create a message—including system prompts, tools, images, and PDFs—and returns the total input token count without running inference. It works on all active models and is free to use, subject to requests-per-minute rate limits. Anthropic, *Token counting* (Claude Platform Docs, accessed 2026-09-09), [https://platform.claude.com/docs/en/build-with-claude/token-counting](https://platform.claude.com/docs/en/build-with-claude/token-counting)

7. Because subagents are separate agent instances, each runs in its own conversation that starts fresh unless it is a fork. Intermediate tool calls and results stay inside the subagent and only its final message returns to the parent, allowing a research subagent to explore dozens of files without filling up the main conversation. A non-fork subagent starts with an empty context window and no parent conversation, and the only content passed from parent to subagent is the Agent tool's prompt string—so any file paths, error messages, or decisions it needs must be included directly in that prompt. Anthropic, *Subagents in the SDK* (Claude Code Docs, accessed 2026-09-09), [https://code.claude.com/docs/en/agent-sdk/subagents](https://code.claude.com/docs/en/agent-sdk/subagents)

8. When a long session compacts, Claude Code summarizes the conversation history to fit the context window, and how instructions survive depends on how they were loaded. Path-scoped rules and nested `CLAUDE.md` files load into message history when their trigger file is read, so compaction summarizes them away with everything else; a rule that must persist across compaction should have its `paths:` frontmatter removed or be moved to the project-root `CLAUDE.md`. Skill bodies are reinjected after compaction, though large skills are truncated to fit a per-skill cap that keeps the beginning of the file—so the most important instructions belong near the top of `SKILL.md`. Delegating large reads to a subagent keeps file contents in the subagent's context window instead of the caller's. Anthropic, *Explore the context window* (Claude Code Docs, accessed 2026-09-09), [https://code.claude.com/docs/en/context-window](https://code.claude.com/docs/en/context-window)

9. Prompt engineering guidance focuses on success criteria that can be controlled through prompting, and notes that not every success criterion or failing evaluation is best solved by prompt engineering. Anthropic, *Prompt engineering overview* (Claude Platform Docs, accessed 2026-09-13), [https://platform.claude.com/docs/en/build-with-claude/prompt-engineering/overview](https://platform.claude.com/docs/en/build-with-claude/prompt-engineering/overview)
