# Chapter 6: Schema-Valid Is Not the Same as Correct

**Summary**: *A schema proves field presence and data types, not factual truth. A model can return well-formed, confident output that is completely wrong, and no schema validator can tell it apart from a right answer.*

Four layers belong between the model and your database:
- **Enforce the shape** during generation
- **Validate the response** when it arrives
- **Parse defensively** so unexpected inputs do not break your pipeline
- **Verify the facts** against a source outside the model

## Satisfying Every Schema Rule Still Allows Wrong Answers

Every check answers one of two questions:
- **Shape question**: Are required fields present, do types match, and are values in the allowed set?
- **Truth question**: Do the values match reality (e.g., `revenue` is a valid number `4200000` in JSON when the filing states `2400000`)?

Constrained generation, schema validation, and defensive parsing answer only the **shape question**, never the **truth question**.

**Validity read as verification** (anti-pattern): mistaking a passing schema check for verification of the underlying facts.

## Grammar-Constrained Generation vs. Prompting

Prompt rules (Chapter 5) break on untested edge cases (e.g., prepending `"Here is your JSON:"`). **Structured outputs** enforce shape at the API level by compiling a **JSON Schema** into a grammar that prevents the model from violating the schema.<sup>[1]</sup>

Two enforcement points in the same request:<sup>[1]</sup>
- `output_config.format` with `type: "json_schema"`: enforces the final response shape.
- `strict: true` on a tool definition: enforces tool names and inputs (covered in Chapter 9).

Constrained generation eliminates schema-format failures altogether, whereas hardening a parser only changes how cleanly code fails on bad output.

Grammar compilation trade-offs:
- First-call latency when compiling a new schema (keeping one schema stable is cheaper than rebuilding per tenant).
- An added system prompt describing the format on every request.
- API rejection of overly complex schemas—primarily caused by optional fields.<sup>[1]</sup>

**Prefilling the assistant turn** is the legacy approach; structured outputs are its documented replacement on Claude 4.6 and later.<sup>[2]</sup>

In the Agent SDK, outputs are validated against the schema and re-prompted on mismatch; exhausting retries stops with subtype `error_max_structured_output_retries`.<sup>[3]</sup> Watch for a quieter failure: a run can finish with subtype `success` and still have no `structured_output`.<sup>[3]</sup>

## Three Documented Exceptions to Guaranteed Schema Output

**Constrained decoding** guarantees valid generation, not valid data reaching your parser. Three documented exceptions still arrive as HTTP `200`:

| The exception | What the receiving code does |
|---|---|
| A safety refusal, `stop_reason` of `refusal`, arriving as a `200` rather than an error<sup>[4]</sup> | Branch before parsing; on some models, retry the request elsewhere<sup>[4]</sup> |
| The output limit reached, `stop_reason` of `max_tokens`, cutting the structure off mid-object<sup>[1]</sup> | Increase the token limit and retry rather than trying to salvage a fragment<sup>[1]</sup> |
| An enum in different capitalization (for example, `"High"` instead of `"high"`), completing with no error and no special `stop_reason`<sup>[1]</sup> | Compare enums case-insensitively; never define two differing only in case<sup>[1]</sup> |

Case mismatches raise no error yet match no branch in strict switch logic.

## Validate on Receipt and Route Failures

Validate responses against your full schema in-process immediately on receipt, before downstream use. Several SDKs strip constraints such as `minimum` and `maxLength` before sending the schema,<sup>[1]</sup> so your code must still enforce rules like numeric ranges on receipt (e.g., `quantity` ≥ `1`).

Every validation failure needs a defined destination:
- Retry the call.
- Send the rejected record to a queue for handling.
- Route it to a person for review.

Do not flatten distinct failure modes behind one global threshold. Define and route by three categories with concrete examples:
- **Absent optional field** (e.g., an invoice with no discount code)
- **Unreadable required field** (e.g., a blurry scan of a total)
- **Out-of-scope document** (e.g., a flyer sent to an invoice pipeline)

## Defensive Parsing Without Silent Drops

Avoid both crashing on unfamiliar data (outages) and **silent drop** (discarding non-conforming records while reporting pipeline success, hiding data loss).

**Defensive parsing** survives malformed inputs without crashing while emitting a log line, a metric, and the saved payload for every rejection to track failure rates.

| The surprise | What survives it |
|---|---|
| A field you did not expect | Ignore it, and record that it arrived. A new field is often how an upstream producer signals a change |
| A value that is missing | Keep absent, null, and empty as three separate states. Collapsing them invents information |
| A type that does not match | Convert only where the conversion is exact, and reject where it is a guess. A string that fails to become a number (like `"N/A"`) is a rejection, never a zero |

Apply the same discipline in reverse when returning tool data to the model: never swallow a failure into an empty result (like `[]`), which lets the model reason confidently on nothing. Mark the tool response as an error, and catch the SDK's typed exception classes rather than matching error text.<sup>[5]</sup>

## External Verification Over Correlated Checks

**Correlated verification** covers four shortcuts that fail to catch confident errors because truth still originates inside the model:
- **Self-reported confidence**: scores are often highest when the model is confidently wrong.
- **Self-grading**: a second model call rating the first adds no new information.
- **Majority voting (best-of-N)**: a consistent mistake wins as easily as a right answer; Anthropic documents **best-of-N** to spot inconsistent outputs as a warning sign,<sup>[6]</sup> not to prove correctness.
- **Switching to a stronger model**: lowers error rates but lets the same silent failure class slip downstream.

A check catches confident wrong answers only when grounded outside the model:
- Recompute derived values in code and compare them to the output.
- Cross-check totals and identifiers against original source records (e.g., match an extracted figure back to the filing).
- Enforce domain range and consistency rules independently of the model's response.
- Route violations to human review instead of retrying until the check passes.

Two documented techniques reduce ungrounded claims up front:
- Restrict Claude to supplied documents instead of general knowledge—and instruct it to return `'not found'` when the documents do not contain the answer—to eliminate fabricated claims.<sup>[6]</sup>
- Enable **citations** to return exact supporting passages for programmatic or human verification.<sup>[7]</sup>
- **Full context vs. retrieval:** Decide based on **corpus size, cost, and freshness**—pass the full document set in context when small and stable (especially with caching), and retrieve only relevant passages when the corpus is too large, changes rapidly, or per-query stuffing blows the budget (see Chapter 7).

Include structured **provenance** fields alongside extracted figures (source type, exact excerpt or returned value, timestamp, verification state) to answer four questions:
- What kind of source was it?
- Which exact passage or returned value does it rest on?
- When was it observed?
- Has anyone checked it?

Do not compress provenance into a summary (strips reviewer detail) or attach only the raw transcript (forces manual trail reconstruction).

When credible sources conflict:
- Do not average numbers (e.g., averaging 10% and 20% invents 15%).
- Do not arbitrarily keep the larger number.
- Do not search until something supports one side (rigs the verdict).
- Keep both figures, attribute each source, and mark the conflict.

## How Wrong Answers Are Built on This Material

Four flawed assumptions drive most wrong exam options:

- **Shape fix for a truth problem:** Schemas, stricter validators, or better prompts cannot fix output that validates yet is wrong.
- **Checking the model with the model:** Self-reported confidence, majority voting, self-grading, and larger models share the same blind spots and fail on the same hard cases.
- **Asking nicely instead of enforcing the boundary:** Requesting JSON, firmer prompts, or retrying until parsing succeeds neither enforces format nor detects ignored instructions.
- **Hiding failure instead of fixing the system:** Silently dropping bad output, treating absent as present, or deleting a disagreeing source masks symptoms without fixing anything.

| When the scenario says | The answer is usually | The trap is usually |
|---|---|---|
| Output validates, yet is wrong | Recompute or cross-check outside the model; route violations to a person | A stronger model, stricter schema, or model-filled confidence field |
| Format varies between calls for a program consumer | Constrain generation to a declared schema, then validate on receipt | A regular expression over current formatting, or a firmer prompt |
| Code crashes on unexpected field, missing value, or wrong type | Parse defensively so code survives and errors stay visible | Dropping non-conforming output silently, or leaving the crash |
| Credible sources disagree, or claim supports a decision | Carry conflict and provenance fields: source, excerpt, timestamp, verification state | Averaging, keeping the larger number, or a narrative the reviewer must reassemble |
| Extraction routes everything on one confidence threshold | Name and exemplify outcomes: absent-optional, unreadable-required, out of scope | One global cut, or retrying until every field fills |
| Response is refused, truncated, or oddly cased | Branch on `stop_reason` before parsing; compare enums case-insensitively | Treating any `200` as a successful generation |

**Litmus test:** Ask *"What would let a wrong output still pass this check?"*—if nothing outside the model is consulted, it only checks shape.

## What to Remember

- **Shape vs. truth:** Checks test **shape** (fields, types, allowed values) or **truth** (matches reality). **Schema validation**, **constrained generation**, and **defensive parsing** test only shape.
- **Structured outputs:** Compiles JSON Schema into a token grammar, making invalid formats impossible. Use `output_config.format` for final responses and `strict: true` for tool names and inputs.
- **Constrained generation:** Eliminates format failures; stricter parsers only fail louder (`"Here is your JSON:"` breaks `JSON.parse()`), and prompt requests hold on tested inputs but break on edge cases. Three trade-offs: first-call latency, an automatically added system prompt, and rejection of overly complex schemas.
- **`200` edge cases:** Refusal, `max_tokens` truncation, and enum capitalization mismatch (no error, no special `stop_reason`) return `200` without usable structured output. Check `stop_reason` before reading content and compare enums case-insensitively.
- **Validation & routing:** SDKs strip range and length constraints, so enforce them in your own validator. Route every failure explicitly (retry, reject into a queue, or human review) by named failure category—one confidence score cannot separate an optional missing field, an unreadable required field, and an out-of-scope input.
- **Defensive parsing:** Tolerate unknown fields; keep absent, `null`, and empty values distinct; reject type mismatches instead of guessing/coercing; log every rejection. A **silent drop** is worst: pipelines report success while records disappear.
- **External checks:** **Self-reported confidence**, **majority vote**, and bigger models fail in the same places as the original answer. Catching confident wrong answers requires checks grounded outside the model.
- **Verification & provenance:** Recalculate derived values, cross-check totals against source records, enforce domain range rules, and send violations to human review. Store **provenance** fields (source type, excerpt, timestamp, verification state); when credible sources disagree, keep both values and mark the conflict rather than averaging into an unstated number.

## Endnotes for this chapter

1. Structured outputs constrain Claude's responses to follow a specific schema by compiling the JSON schema into a grammar for constrained sampling, so responses that violate the schema cannot be generated. `output_config.format` with `type: "json_schema"` controls the response format, and `strict: true` guarantees schema validation on tool names and inputs; both can be used independently or together in one request. The compiled schema is temporarily cached, so the first call with a new schema pays the compilation cost. When structured outputs are active, Claude automatically receives an added system prompt explaining the expected output format. Explicit limits apply to the number of strict tools, optional parameters, and parameters using union types; exceeding them returns a `400` error reading "Schema is too complex for compilation". Because each optional parameter roughly doubles part of the grammar's state space, documented mitigations include reducing optional parameters and simplifying nested structures. Schema compliance is not guaranteed on a refusal (`stop_reason: "refusal"`) or when hitting the token limit (`stop_reason: "max_tokens"`, for which the documented response is to retry with a higher `max_tokens`). Enum and const capitalization is also not guaranteed: the response completes normally with no error and no special `stop_reason`, so you should compare enum values case-insensitively and avoid enum values that differ only in capitalization. Several SDKs transform schemas by removing constraints such as `minimum`, `maximum`, `minLength`, and `maxLength` and adding `additionalProperties: false`, meaning Claude sees a simplified schema while your code must still enforce all constraints through validation. Anthropic, *Structured outputs* (Claude Platform Docs, accessed 2026-09-09), [https://platform.claude.com/docs/en/build-with-claude/structured-outputs](https://platform.claude.com/docs/en/build-with-claude/structured-outputs)

2. Claude 4.6 and later models do not support prefilling assistant messages; a request whose last assistant message is a prefill returns a `400` `invalid_request_error`. The documented alternatives are structured outputs on models that support them, system prompt instructions, or `output_config.format`. Anthropic, *Claude API errors* (Claude Platform Docs, accessed 2026-09-09), [https://platform.claude.com/docs/en/api/errors](https://platform.claude.com/docs/en/api/errors)

3. The Agent SDK accepts an `outputFormat` or `output_format` option of `type: "json_schema"` with a JSON Schema, validates the agent's output against that schema and re-prompts on a mismatch, and returns a result subtype of `error_max_structured_output_retries` when no valid output is produced within the retry limit. A result can also end with subtype `success` and no `structured_output` value (for example, when the run finishes without the agent producing structured output), and that case should also be treated as a failure. Anthropic, *Get structured output from agents* (Claude Code Docs, accessed 2026-09-09), [https://code.claude.com/docs/en/agent-sdk/structured-outputs](https://code.claude.com/docs/en/agent-sdk/structured-outputs)

4. Every Messages API response includes a `stop_reason` field explaining why Claude stopped generating, which you should check in response handling to decide whether to use the response as-is, continue, retry, or fall back. A refusal is returned by safety classifiers as a normal HTTP `200` response with `stop_reason` of `refusal` rather than as an error, and a request refused on some models can usually be served by retrying on another Claude model. `stop_reason` values are separate from errors, which indicate failures in processing the request. Anthropic, *Stop reasons and fallback* (Claude Platform Docs, accessed 2026-09-09), [https://platform.claude.com/docs/en/build-with-claude/handling-stop-reasons](https://platform.claude.com/docs/en/build-with-claude/handling-stop-reasons)

5. The official SDKs raise typed exceptions instead of returning raw JSON. The documented guidance is to catch the SDK's typed exception classes rather than string-matching error messages, handling the most specific classes first. Anthropic, *Claude API errors* (Claude Platform Docs, accessed 2026-09-09), [https://platform.claude.com/docs/en/api/errors](https://platform.claude.com/docs/en/api/errors)

6. Documented techniques for minimizing hallucinations include best-of-N verification (running Claude on the same prompt multiple times and comparing outputs, since inconsistencies across outputs can indicate hallucinations), chain-of-thought verification, iterative refinement, and external knowledge restriction (explicitly instructing Claude to use only information from provided documents rather than its general knowledge). Anthropic, *Reduce hallucinations* (Claude Platform Docs, accessed 2026-09-09), [https://platform.claude.com/docs/en/test-and-evaluate/strengthen-guardrails/reduce-hallucinations](https://platform.claude.com/docs/en/test-and-evaluate/strengthen-guardrails/reduce-hallucinations)

7. Citations ground responses in supplied source documents and return the exact passages supporting each claim, so the sources behind a response can be tracked and verified. Anthropic, *Citations* (Claude Platform Docs, accessed 2026-09-09), [https://platform.claude.com/docs/en/build-with-claude/citations](https://platform.claude.com/docs/en/build-with-claude/citations)
