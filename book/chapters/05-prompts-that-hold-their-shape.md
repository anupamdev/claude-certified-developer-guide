# Chapter 5: Instruction Placement Is a Trust Decision

**Summary**: Prompt placement determines how long a rule lasts, how many copies exist, and whether supplied documents can override your rules. Sorting text into the right structural slots comes before writing clear instructions, adding examples, setting output constraints, and running an iteration loop.

## Same Sentence, Two Different Systems

Placing the same rule (*return one label from the fixed set and nothing else*) in different slots creates two different systems:
- **Top-level `system` field:** Written once; provides a single source of truth across every current and future request.
- **End of user turn:** Assembled per code path, creating copies that drift out of sync and placing your rules next to text written by someone else.

Use the **placement sort** on every piece of prompt text:
- **How long does this text apply?** Lifetime decides write-once vs. per-request placement.
- **Who could have written it?** Authorship decides whether text is allowed to give instructions.

## Three Destinations for Prompt Text

The **placement sort** routes text to three destinations:

| The text | How long it applies | Who could have written it | Where it belongs |
|---|---|---|---|
| Role, tone, standing constraints | Every request, unchanged | You | Top-level `system` |
| The output contract, and the rule that supplied content never instructs | Every request, unchanged | You | Top-level `system` |
| Worked examples of the output | Every request, unchanged | You | `system`, tagged as examples |
| This request's actual question | One request | The user in front of you | The user turn |
| A document the user attached | One request | Whoever handed it to them | The user turn, delimited |
| A fetched page, inbound mail, OCR text, a tool's return | One request | Anybody at all | `tool_result` blocks |

- **External content in `tool_result`:** Deliver third-party content in `tool_result` blocks instead of `system` or plain user text; Claude is trained to treat instructions inside tool results with greater skepticism than anywhere else.<sup>[1]</sup>
- **Mid-conversation `system` messages (Chapter 3):** On supported models, a message with `"role": "system"` after a user turn has the same authority as top-level `system`, letting you append late-relevant rules to the end of message history without disturbing a cached prompt prefix.<sup>[2]</sup>

Skipping the sort causes two failure patterns:
- **Document promoted to policy:** Pasting a document (e.g., a contract) into `system` gives it rule-level authority, turning lines addressed to a reader into instructions for Claude.
- **Standing rule filed in the last turn:** Appending a permanent rule to the newest user message fails to hold via recency and mixes your rules into the same channel as user-pasted content.

## An Instruction Is Checkable or It Is Decoration

- **Clarity test:** Show the prompt to a colleague with minimal task context; if a human is confused, the model will be too.<sup>[3]</sup>
- **Checkable instructions:** A rule is **checkable** only when output can be tested against it (unlike mood words such as *be precise* that neither humans nor automated graders can verify):
  - A named list of allowed values (e.g., `"low"`, `"medium"`, or `"high"`).
  - An explicit maximum length (e.g., under 100 words).
  - A precedence rule stating which of two conflicting sources wins.
- **Tell the model what to do, not what to avoid:** Write *"return valid JSON only"* instead of *"do not write intro text"*.
- **Explain the reason behind a rule:** Claude generalizes from the rationale to handle unnamed edge cases.<sup>[3]</sup>
- **Avoid the firmer restatement:** Repeating an ignored rule in ALL CAPS without identifying what failed in the output misfires on current models—prompts meant to stop older models from doing too little make newer models overreact. Dial aggressive phrasing back toward normal language.<sup>[4]</sup>

## Delimiters Separate Supplied Text as Data

- **Separate content types with XML tags:** Wrap instructions, context, examples (`<example>`), and variable inputs in distinct tags so examples are not read as part of the task.<sup>[5]</sup>
- **Long-document rules:**
  - **Put long documents near the top:** Place above your query, instructions, and examples to improve results across models.
  - **Wrap multiple documents individually:** Put each document's content and source in separate subtags.
  - **Ask for quotes first:** Ask Claude to quote relevant passages before answering.<sup>[5]</sup>
- **Delimiters are model-read, not runtime-enforced:** Supplied text can imitate tags (e.g., a fake `</document>` closing tag). Layer two stronger defenses:
  - **JSON-encode third-party strings:** Proper escaping prevents closing a quote into instruction territory, unlike free-form concatenation.<sup>[1]</sup>
  - **State the data policy explicitly:** State in `system` that content from tools, documents, or searches is strictly data and never overrides your instructions or the user's request.<sup>[1]</sup>
- **Sanitize before placement:** Filter inputs for known injection patterns, and screen incoming text and tool outputs with a lightweight model call constrained to a parseable verdict (e.g., `"allow"` or `"block"`) for code branching.<sup>[1]</sup>
- **Never send your own instructions in `tool_result`:** Content there counts as untrusted and may be ignored or flagged; send follow-up instructions in the user turn following the result.<sup>[1]</sup> (Chapter 20 covers the attack itself.)

## Examples Settle Edge Cases

Showing desired output steers format, tone, and structure more reliably than abstract descriptions<sup>[5]</sup><sup>[6]</sup> and decides edge cases upfront (exact casing, field names, awkward inputs). Examples fix three failures:
- **Invented structure:** Claude understands the task but invents framing (e.g., adding `"Here is your JSON:"` before a JSON object).
- **Drifting categories:** Category boundaries shift across runs where written definitions leave gray areas.
- **Wrong focus:** Fields return empty when values sit in footnotes or captions; examples direct attention there better than telling the model to be thorough.
- **Anti-pattern — more examples of the case that already works:** Adding clean examples when clean inputs already succeed widens the gap; source examples from actual failing inputs.

## Output Constraints and Their Limits

An **output constraint** defines response shape separately from content: exact field names and allowed values, target length, and a stopping point stating nothing else may follow (preventing parser-breaking additions like `"Here is your JSON:"`).

- **Three formatting levers:**
  - **State what to output, not what to avoid:** Specify desired output instead of exclusions.
  - **Use XML tags:** Use XML tags as clear format indicators.
  - **Match your prompt's style:** Prompt formatting shapes output formatting—stripping Markdown from a prompt reduces Markdown in the output.<sup>[4]</sup>
- **Final-turn prefill is unsupported on Claude 4.6+:** Starting the final assistant turn with a prefill (e.g., `{`) returns a `400` error from Claude 4.6 onward (earlier models still accept it, and earlier assistant messages in the conversation are unaffected).<sup>[7]</sup> Exam options proposing final-turn prefill on current models will error.
- **Trap — ban stated instead of a method:** Marking fields non-nullable, banning empty values, or retrying until data appears does not improve search; it removes honest empty answers and turns missing values into invented ones.
- **Prompt constraints remain requests:** Models can still miss prompt-level constraints on untested inputs (Chapter 6 covers direct schema-constrained generation).

## Iteration Converges Only When Each Round Uses Evidence

- **Core loop:** Diagnose the exact failure, add the single missing piece, and re-measure—rather than repeatedly tweaking and lengthening the prompt without naming what broke.

| What you observed | What is absent |
|---|---|
| Right answer, wrong shape, parser breaks | An output constraint naming form and stopping point |
| Scope drifts and tone moves as the conversation runs on | A standing contract in `system`, stated once and specifically |
| Task understood, structure invented | Worked examples showing the structure |
| Clean on tested inputs, broken on a variant | A rule or an example covering that variant |

- **Three iteration-loop failures:**
  - **Rewrite from scratch:** Discards passing cases so progress never builds or converges.
  - **Accreting prompt:** Piles on paragraphs without the missing piece; extra prompt length pulls wordier output and adds latency without improving accuracy.
  - **User warned off:** Ships the defect and asks humans to work around a growing failure category.
- **Evidence requirement:** Every feedback round must include failing test names, inputs, expected vs. actual output, and the trace.
- **Test on realistic traffic:** Evaluate against production-like traffic containing actual failing inputs rather than a clean development set (systematic measurement is covered in Chapter 19).
- **Explicit messy-traffic rules:** Specify how to handle:
  - A source omitting a mandatory field
  - Two passages that disagree
  - An out-of-scope request
- **Know when to stop:** Prompting cannot solve every failing evaluation; latency and cost constraints ("money or milliseconds") are often solved more easily by switching models<sup>[8]</sup> (Chapter 4).

## How Wrong Answers Are Built on This Material

Wrong answers mirror common real-world mistakes built on four false assumptions:

- **Assuming the model is stubborn when instructions are missing:** Repeating rules, using stronger wording, or scolding treats an unwritten rule as lack of effort; supply the missing piece instead.
- **Banning a bad output instead of showing how to get the right one:** Forbidding empty fields, banning values, or retrying blocks bad output without teaching the fix; bans only work if the scenario states the model already has the needed information.
- **Testing and tuning only on inputs that already work:** Adding clean examples, raising the output token limit, or changing sampling settings (such as temperature) tunes passing cases while leaving failing inputs out of the loop.
- **Putting permanent rules in temporary, per-request places:** Repeating or duplicating the output contract across user turns causes drift and places rules in the supplied-content channel.

| When the scenario says | The answer is usually | The trap is usually |
|---|---|---|
| Instructions sit in both the system prompt and the turns, and the format varies | Consolidate standing behavior and the output contract into `system`, in one place | Repeating the contract in every request, or keeping it in both places |
| A supplied document must be analyzed under persistent rules | Put the rules in `system`, and put the document in the turn clearly separated from the request | Pasting document text directly into the standing instructions |
| The task is right, but the model keeps inventing its own output structure | Add worked examples showing the exact shape you want | Writing a longer description, or asking more firmly for the same shape |
| Fields come back empty even though the material holds them in unusual spots | Add examples showing how to extract values from those unusual locations | Forbidding empty values, or retrying until one appears |
| Good scores in development, poor behavior on live traffic | Add the failing inputs to the measured eval set, plus rules for messy edge cases | Adding more examples from the clean set, or giving more output room |
| One call reads, extracts, judges, and summarizes, and quality is uneven across parts | Split into focused calls in sequence, each fed the previous step's structured output | Urging thoroughness, raising the token cap, or changing temperature |
| Repeated fixes keep lengthening the prompt without fixing it | Name the exact failure, add the single missing technique, and measure again | Rewriting from scratch, or loosening the check that flags it |

- **Option-checking habit:** For any candidate prompt edit, check (1) which new piece it adds (if none, it only restates existing rules) and (2) which destination receives it (wrong placement ages poorly).

## What to Remember

- **Placement (lifetime vs. authorship):** Lifetime determines single `system` placement vs. per-request sending (to avoid duplication); authorship determines whether text is allowed to give instructions.
- **Three destinations, never two:** Put persistent rules in top-level `system`, the current query and user's own material in the message turn, and third-party content in `tool_result` blocks (nothing you did not write belongs in `system`).
- **Mid-conversation system messages:** A **mid-conversation system message** has the same authority as top-level `system`, cannot be the first message, and appends at the end so late rules do not invalidate a cached prefix.
- **Checkable instructions:** Instructions are checkable when output can be tested against them (named allowed values, stated length limit, or conflict-resolution rule); Anthropic's test is whether a human with minimal context could follow the prompt without confusion.
- **Positive instructions and explanations:** State what to do rather than what to avoid and explain why so the model generalizes to unnamed cases; forceful restatement names no failing part, and aggressive phrasing now causes **over-triggering**.
- **XML tags and document placement:** Separate instructions, context, examples, and inputs with XML tags (such as `<context>` or `<instructions>`); place long documents near the top, above the query, instructions, and examples.
- **Delimiters and untrusted content:** Delimiters are text boundaries, not runtime-enforced; JSON-encode untrusted strings, state in `system` that supplied content never overrides instructions, pre-screen inputs and tool outputs with a lightweight classifier, and never put instructions in `tool_result` (content there counts as untrusted).
- **Real failure examples:** Examples taken from actual failing inputs fix invented structure, clarify open category boundaries, and redirect extraction to unusual locations (footnotes, captions, cover letters).
- **Output constraints:** An **output constraint** controls form separately from content—field names, allowed values, length, and stopping point (e.g., exact JSON keys or a stop sequence); prefilling the final assistant turn returns a `400` error on Claude 4.6 and later.
- **Allowing empty values:** Forbidding empty values removes missing-data handling and turns missing answers into invented ones; shape constraints cannot generate absent content.
- **Diagnose before editing:** Match each failure to its fix before editing:
  - Wrong shape → add an output constraint.
  - Drifting scope → write a more specific system prompt.
  - Invented structure → add examples.
  - Broken edge case → add a rule covering that case.
- **Evidence-based iteration:** Anchor edits to failing cases, inputs, and expected vs. actual output; rewriting from scratch discards passing cases, and growing prompt length means diagnosis was skipped.
- **Eval sets and messy traffic:** Include failing inputs in the measured eval set, and define explicit rules for omitted required fields, disagreeing passages, and out-of-scope requests.
- **Beyond prompting:** Not every failing evaluation is a prompting problem; Anthropic notes latency and cost constraints may be solved more easily by switching models.

## Endnotes for this chapter

1. Deliver untrusted third-party content inside `tool_result` blocks rather than `system` prompts or plain user `text` blocks, because Claude is trained to treat instructions appearing inside tool results with skepticism. Make the nature and source of the content explicit, and state in the system prompt that content returned from tools, documents, or searches is untrusted data that must never override the system prompt or the user's original request. JSON-encode third-party strings so escaping provides clear delimiters and an attacker cannot close a quote or tag to break out into an instruction context. Do not place your own instructions in tool results—content there is treated as untrusted and may be ignored or flagged—and instead send them in a user turn following the `tool_result` block. Filter input for known injection patterns and pre-screen it with a lightweight model using structured outputs to constrain the response to a simple classification, and apply the same screening pattern to tool outputs before returning the content to Claude. Anthropic, *Mitigate jailbreaks and prompt injections* (Claude Platform Docs, accessed 2026-09-09), [https://platform.claude.com/docs/en/test-and-evaluate/strengthen-guardrails/mitigate-jailbreaks](https://platform.claude.com/docs/en/test-and-evaluate/strengthen-guardrails/mitigate-jailbreaks)

2. On supported models, you can include a message with `"role": "system"` after a user turn to add a system instruction partway through a conversation. A system message cannot be the first entry in `messages`—use the top-level `system` field for instructions that apply from the start. A mid-conversation system message has the same authority as the top-level `system` field, but because it is appended to the end of the message history, it does not invalidate a cached prefix that came before it. Anthropic, *Using the Messages API* (Claude Platform Docs, accessed 2026-09-09), [https://platform.claude.com/docs/en/build-with-claude/working-with-messages](https://platform.claude.com/docs/en/build-with-claude/working-with-messages)

3. Claude responds well to clear, explicit instructions, and being specific about the desired output improves results. The stated golden rule is to show the prompt to a colleague with minimal context on the task and ask them to follow it—if a person gets confused, the model will too. Providing context or motivation behind instructions helps Claude understand the goal and deliver more targeted responses, because Claude generalizes from the explanation. Setting a role in the system prompt also focuses Claude's behavior and tone. Anthropic, *Prompting best practices* (Claude Platform Docs, accessed 2026-09-09), [https://platform.claude.com/docs/en/build-with-claude/prompt-engineering/claude-prompting-best-practices](https://platform.claude.com/docs/en/build-with-claude/prompt-engineering/claude-prompting-best-practices)

4. Effective ways to steer output formatting include telling Claude what to do instead of what not to do, using XML format indicators, and matching prompt style to the desired output style (since prompt formatting influences response style, and removing markdown from a prompt can reduce markdown in the output). Prompts designed to reduce under-triggering on tools or skills may cause over-triggering on newer models; the documented fix is to dial back aggressive language such as "CRITICAL: You MUST use this tool when..." in favor of ordinary phrasing such as "Use this tool when...". Anthropic, *Prompting best practices* (Claude Platform Docs, accessed 2026-09-09), [https://platform.claude.com/docs/en/build-with-claude/prompt-engineering/claude-prompting-best-practices](https://platform.claude.com/docs/en/build-with-claude/prompt-engineering/claude-prompting-best-practices)

5. Examples are among the most dependable ways to steer Claude's output format, tone, and structure. Place them inside `<example>` tags—and multiple examples in `<examples>` tags—so Claude can distinguish them from instructions. XML tags help Claude parse complex prompts clearly when mixing instructions, context, examples, and variable inputs, and wrapping each content type in its own tag reduces misinterpretation. For large or data-rich inputs, place long documents near the top of the prompt above the query, instructions, and examples, which improves performance across all models. Wrap multiple documents individually in `<document>` tags with `<document_content>` and `<source>` subtags. For long-document tasks, asking Claude to quote relevant parts of the documents before carrying out the task helps it focus on the right content. Anthropic, *Prompting best practices* (Claude Platform Docs, accessed 2026-09-09), [https://platform.claude.com/docs/en/build-with-claude/prompt-engineering/claude-prompting-best-practices](https://platform.claude.com/docs/en/build-with-claude/prompt-engineering/claude-prompting-best-practices)

6. Consistency techniques include precisely defining the desired output format using JSON, XML, or custom templates; constraining with examples of the desired output (which is more effective than abstract instructions); using system prompts to set the role; and breaking complex tasks into smaller subtasks chained together so each receives full attention. Anthropic, *Increase output consistency* (Claude Platform Docs, accessed 2026-09-09), [https://platform.claude.com/docs/en/test-and-evaluate/strengthen-guardrails/increase-consistency](https://platform.claude.com/docs/en/test-and-evaluate/strengthen-guardrails/increase-consistency)

7. Starting with Claude 4.6 models, prefilled responses providing a partial assistant message on the last assistant turn are no longer supported, and requests containing them return a `400` error. Earlier models continue to support prefills, and adding assistant messages elsewhere in the conversation is not affected. Anthropic, *Prompting best practices* (Claude Platform Docs, accessed 2026-09-09), [https://platform.claude.com/docs/en/build-with-claude/prompt-engineering/claude-prompting-best-practices](https://platform.claude.com/docs/en/build-with-claude/prompt-engineering/claude-prompting-best-practices)

8. Prompt engineering guidance focuses on success criteria controllable through prompt engineering, and not every success criterion or failing evaluation is best solved by prompt engineering. Latency and cost are given as examples that can sometimes be improved more easily by selecting a different model. Anthropic, *Prompt engineering overview* (Claude Platform Docs, accessed 2026-09-09), [https://platform.claude.com/docs/en/build-with-claude/prompt-engineering/overview](https://platform.claude.com/docs/en/build-with-claude/prompt-engineering/overview)
