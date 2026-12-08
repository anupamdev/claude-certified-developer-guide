# Chapter 1: What This Exam Tests That an Interview Does Not

**Summary**: *This exam tests whether you can pick the right feature for a given constraint, because wrong answers are usually real features suited to different situations. This chapter covers four foundations: why identical requests vary, how tokens drive cost and limits, what the context window vs. API parameters control, and when to use few-shot examples.*

## Identical Requests Return Different Answers

- Sending the exact same prompt twice can yield different wording, structure, or included details—this is normal, not a hidden timestamp, config change, or server version mismatch.
- **Cause:** Claude generates one token at a time via probabilistic **sampling**, not deterministic lookup; early token choices diverge the rest of the reply.
- Setting **temperature** to `0` narrows choices for greater consistency, but identical inputs can still produce different outputs on both Anthropic's API and third-party cloud providers.<sup>[1]</sup>
- Software parsers break on minor variation (e.g., code expecting pure JSON crashes if Claude prepends `"Here is your data:"` before `{`).
- **Two-part exam answer rule:** Always name both (1) the cause (**sampling**, not a bug) and (2) the engineering fix (validate output, retry on format failure, and lower temperature when consistency matters). Explaining only the cause is incomplete; treating sampling as a code bug is wrong.

## Tokens Drive Cost, Window Limits, and Reasoning

- A **token** is the smallest unit of text Claude reads or writes (a word, part of a word, character, or byte)—roughly **3.5 characters** in English (varies by language).<sup>[2]</sup>

| Token Type | What Is Counted | Why It Matters |
|---|---|---|
| **Input** | Everything sent in the request | Increases your bill and consumes context window space |
| **Output** | Everything Claude writes back | Increases your bill (at output pricing) and counts toward `max_tokens` |
| **Thinking** | Internal reasoning before answering | Increases your bill even on hidden reasoning (main reason `effort` exists) |

## Context Window Controls Size; Temperature Controls Selection

- The **context window** is the maximum text a single API call can hold (short-term working memory, not a hard drive). Accuracy and recall degrade as it fills (**context rot**).<sup>[3]</sup>
- **Temperature does not change capacity.** Changing temperature only affects next-token selection and cannot fit an oversized transcript.
- **Cross-referencing rule:** If Claude must connect a detail in Section 2 with one in Section 9, **both sections must be in the same request**; changing temperature, switching to a faster mode, or raising `max_tokens` will not solve a capacity shortfall.

| Setting | What It Changes | What It Cannot Change |
|---|---|---|
| **Temperature & sampling** | Which candidate token gets picked at each step | How much input text fits, or response cost |
| **Context window** | How much text one request can hold and cross-reference | Whether wording is varied or consistent |
| **`max_tokens`** | Maximum length of Claude's reply | How much input text fits |
| **`effort`** | How many tokens Claude spends reasoning before answering | How much input text fits |

- **Anti-pattern — capacity-versus-selection confusion:** Using a sampling setting (like temperature) to fix a size problem, or trimming input text to fix inconsistent wording.

## Thinking, Effort, and Speed Are Independent of Model Tier

| Setting | What It Gives You | Cost / Scope |
|---|---|---|
| **Model tier** | Baseline intelligence and capability (e.g., Haiku vs. Sonnet vs. Opus) | Higher cost per token and usually slower replies on larger models |
| **Thinking / adaptive thinking** | Step-by-step reasoning before answering (**adaptive thinking** lets Claude decide how much reasoning a prompt needs) | Extra output/thinking tokens the user may never read |
| **Effort** | Per-request reasoning and response depth on a single model; works on all supported models with no beta header required<sup>[4]</sup> | Lower thoroughness if turned down; trades thoroughness for lower cost and faster replies |
| **Fast mode** | Pure speed: up to **2.5× more output tokens per second** without changing intelligence or quality<sup>[5]</sup> | Premium pricing; only on supported Claude Opus models |

- **Caching trap:** Toggling thinking mode on and off across requests breaks **prompt caching**, silently losing cache hits on a shared prompt prefix.<sup>[6]</sup>

## Zero-Shot, One-Shot, and Multi-Shot Prompting

- **Zero-shot:** Task instructions with **no examples**.
- **One-shot:** Task instructions with **one worked example**.
- **Multi-shot:** Task instructions with **several worked examples**.
- Showing 2–3 input/output examples eliminates gray areas in rules like *"format dates cleanly"* or *"categorize support tickets"* (e.g., preventing inconsistent label capitalization), trading a few extra input tokens per request for higher consistency.<sup>[7]</sup>
- **Exam rule:** When a team already has a small set of labelled examples, put them directly in the prompt (uses existing data, tests in minutes, requires no new infrastructure)—over distractors like storing them in a database, fine-tuning/training a custom model, or warning users not to submit tricky inputs.
- **Anti-pattern — over-engineering past the simple fix:** Fine-tuning a custom model on a handful of examples sends the same examples through a slower, costlier process and leaves a custom deployment to maintain.

## How Wrong Answers Are Built on This Material

Exam distractors pair real Claude features with the wrong problem:

- **Generation settings for size problems:** `temperature`, `max_tokens`, and sampling control phrasing, never input capacity; reject them for prompt/document length issues.
- **Sampling variation as a bug:** Differently worded replies to identical requests are normal generation—reject defect claims, bug tickets, 100% identical-run guarantees, or *why* explanations without app validation/handling.
- **Heavy architecture over prompt examples:** Custom model training, databases, or extra services are distractors when worked prompt examples suffice (check what must be built before testing).

| What the scenario describes | Usually the right answer | Common wrong trap |
|---|---|---|
| Identical requests vary in wording | Cite sampling; add validation, retries, or lower `temperature` | Filing a bug report or blaming an unpinned code deployment |
| Document too long or sections don't connect | Capacity fix: one request, or split carrying context forward | Changing `temperature`, fast mode, or raising `max_tokens` |
| Small set of labelled input/output examples exists | Put examples in prompt (one-shot / multi-shot) | Training a custom model or keeping examples outside the prompt |
| Weak multi-step reasoning quality | Enable thinking or adjust `effort` | Jumping to the largest, most expensive model |
| Great quality, slow responses | Fast mode, lower `effort`, or streaming | Changing model tier (alters output quality) |
| Shared prompt prefix reused across calls | Keep request settings consistent for prompt caching | Toggling thinking on/off per request (breaks cache) |

**Decision rule:** Match the mechanism each option actually changes to the problem in the scenario.

## What to Remember

- **Token:** Basic unit for billing, context window limits, and thinking spend (~3.5 English characters in Claude); input, output, and thinking tokens are all billed.
- **Sampling:** Claude picks tokens probabilistically, so identical requests can vary even at **temperature** `0`—handle normal behavior with validation and retries, not bug tickets.
- **Temperature selects; the context window holds.** Sampling never fits more input; trimming input never fixes inconsistent wording.
- **Context window:** Working memory, not storage—recall drops as it fills (**context rot**); details Claude must connect belong in the same request.
- **Model**, **thinking**, and **effort** are three independent quality/reasoning knobs; **fast mode** is strictly a speed knob (higher tokens/sec, premium pricing, same capability).
- **Prompt caching:** Toggling thinking modes on and off between requests breaks caching for a shared prefix.
- **Zero-shot**, **one-shot**, and **multi-shot** prompting trade extra tokens for rule-following; putting existing labelled examples in the prompt is faster and cheaper than custom training (classic exam trap).

## Endnotes for this chapter

1. Identical inputs can produce different outputs even with temperature set to 0, on Anthropic's own inference service and on third-party providers. Anthropic, *Glossary* (Claude Platform Docs, accessed 2026-09-09), [https://platform.claude.com/docs/en/about-claude/glossary](https://platform.claude.com/docs/en/about-claude/glossary)

2. Tokens are the smallest individual units of a language model and can correspond to words, subwords, characters or bytes; for Claude a token approximately represents 3.5 English characters, varying by language. Anthropic, *Glossary* (Claude Platform Docs, accessed 2026-09-09), [https://platform.claude.com/docs/en/about-claude/glossary](https://platform.claude.com/docs/en/about-claude/glossary)

3. The context window functions as working memory rather than storage, and accuracy and recall degrade as the token count grows, a phenomenon Anthropic names context rot. Anthropic, *Context windows* (Claude Platform Docs, accessed 2026-09-09), [https://platform.claude.com/docs/en/build-with-claude/context-windows](https://platform.claude.com/docs/en/build-with-claude/context-windows)

4. The effort parameter controls how many tokens Claude spends when responding, trading response thoroughness against token efficiency on a single model, and is available on all supported models with no beta header required. Anthropic, *Effort* (Claude Platform Docs, accessed 2026-09-09), [https://platform.claude.com/docs/en/build-with-claude/effort](https://platform.claude.com/docs/en/build-with-claude/effort)

5. Fast mode delivers up to 2.5 times higher output tokens per second from supported Claude Opus models, at premium pricing. Anthropic, *Fast mode* (Claude Platform Docs, accessed 2026-09-09), [https://platform.claude.com/docs/en/build-with-claude/fast-mode](https://platform.claude.com/docs/en/build-with-claude/fast-mode)

6. Toggling thinking modes invalidates prompt caching. Anthropic, *Thinking* (Claude Platform Docs, accessed 2026-09-09), [https://platform.claude.com/docs/en/build-with-claude/thinking](https://platform.claude.com/docs/en/build-with-claude/thinking)

7. Prompting techniques including the use of worked examples are documented as a means of improving adherence to a required output shape. Anthropic, *Prompt engineering overview* (Claude Platform Docs, accessed 2026-09-09), [https://platform.claude.com/docs/en/build-with-claude/prompt-engineering/overview](https://platform.claude.com/docs/en/build-with-claude/prompt-engineering/overview)
