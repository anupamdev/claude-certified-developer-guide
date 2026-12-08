# Chapter 15: The Constraints Nobody States Decide the Design

**Summary**: Systems enforce unstated rules—such as tenant isolation or audit logging—that fail silently when ignored (e.g., caching multi-tenant authorization). A defensible design requires testable pass/fail functional behaviors plus deployment constraints gathered from owners upfront, before late discovery forces a migration.

## Standing Constraints and System Exploration

Tickets name the requested change, while the system holds unstated rules—for example, caching a slow authorization path when multiple tenants share the deployment, every access decision is audit-logged, and cache invalidation varies by code path.

- **Standing constraint**: An environmental rule predating the request, omitted from the ticket, that still shapes the design.
- Functional bugs surface on first run; breaking a **standing constraint** (e.g., serving one tenant's cached decision to another) can surface months later, defeating fast-feedback iteration.
- Ask before coding or designing:
  - What must stay true after the change?
  - What invalidates a cached entry?
  - What must the audit trail record?
  - How does the module behave when the cache is wrong?
- Separate exploration and planning from execution to avoid solving the wrong problem.<sup>[1]</sup>

## Testable Functional Requirements

Business goals (e.g., "Get invoices approved sooner" or "Stop making the compliance team read every document") state direction but cannot be tested.

- **Functional requirement**: A system behavior that can be graded pass or fail (e.g., flag documents needing review, quote the triggering clause, and keep flagged documents unapproved until a named reviewer clears them).
- **Testability check**: If no observable outcome proves a statement broken, it is a preference rather than a requirement.
- Anthropic success-criteria examples:
  - "Good performance" → "accurate sentiment classification."
  - "Safe outputs" → fewer than 0.1% of outputs across 10,000 trials flagged by the content filter.<sup>[2]</sup>
- **Requirement nobody can fail** (anti-pattern): Vague terms ("fast," "accurate," "secure") mask conflicting expectations until review time.

## Infrastructure Requirements

**Infrastructure requirements** define deployment boundaries (rules for producing output) rather than feature behavior; requesters omit them because owners treat their own constraints as obvious.

| The question | Who actually holds the answer | What a late answer costs |
|---|---|---|
| How fast, measured where the user is | Whoever owns the experience, and whoever runs the region | A model, a platform, or a topology chosen against the wrong number |
| What volume, and what the peak looks like | Operations, plus whoever keeps the historical figures | Capacity and rate limits sized only for the average |
| Processed where, stored where, under which regulation | Legal, compliance, and the data protection function | A rebuild, because some of these settings are fixed at creation |
| Acting under whose credentials, auditable how | Security, and the owner of the system being acted upon | An audit trail that cannot answer the question it exists for |

- Chapter 4 covers tradeoffs once a latency number is known; this step gathers that number first.
- **Exam trap**: Never infer correctness or tenant-isolation rules from a latency budget—performance targets and correctness rules are unrelated.

## Residency and Retention Constraints

Latency, scale, residency, and identity shape deployments differently: latency targets act as thresholds (filter, then compare passing candidates), whereas a **residency rule** eliminates non-compliant options before comparison begins.

- **Inference vs. storage locations** are independent settings:<sup>[3]</sup>
  - `inference_geo` (inference location): Travels with the request (per call or workspace default); accepts `"us"` or `"global"`; works from Claude 4.6 onward (`400` on earlier models); US inference costs 1.1 times the standard rate.
  - Workspace geo (data storage location): Does not travel with the request; fixed at creation and immutable afterward.
- **Data retention and compliance**:
  - **Zero data retention**: Arranged per organization through an account team; does not carry over to other organizations under the same account.
  - **HIPAA readiness**: Requires a signed agreement; permanent once enabled (no administrator can switch it off).
  - Requests using features outside these arrangements fail with `400` rather than degrading quietly.<sup>[4]</sup>
  - *Partner platforms*: On Amazon Bedrock and Google Cloud, the cloud provider is the data processor, so their retention documentation governs.<sup>[4]</sup>
- **Exam trap**: Never treat residency as a tradeoff against a faster region, cheaper platform, or simpler integration—non-compliant options are already disqualified.

## Written Records and Policy Boundaries

Document requirements so later reviewers—absent from discovery meetings—see that platform choices follow real constraints rather than personal familiarity.

- **Minimal record**: List required system behaviors, infrastructure constraints, and the regulation or owner behind each constraint.
- **Configuration propagation boundaries**:
  - *Permission policies*: Tightening an agent's policy applies only to sessions created afterward; already-running sessions keep their starting configuration.<sup>[5]</sup>
  - *Self-hosted workers*: Once session content reaches a self-hosted worker, the operator's policies control retention, redaction, and deletion; Anthropic has no visibility after delivery.<sup>[6]</sup>
- **When to plan (Anthropic rule of thumb)**:<sup>[1]</sup>
  - *Plan ahead*: Approach is uncertain, changes touch several files, or code is unfamiliar (e.g., multi-tenancy, audit obligations, path-dependent behavior).
  - *Skip planning*: The diff fits in one sentence.

## How Wrong Answers Are Built on This Material

Wrong answers often sound like solid engineering habits (prototyping, staged rollouts, monitoring, reuse) that fail because they assume unconfirmed constraints are already settled:

- **The unstated property assumed absent:** Assumes only explicitly stated facts apply; iterating, feature flags, or starting small are only safe when invariants are known, changes are reversible, and failures are loud and contained.
- **Discovery relocated to after the build:** Relies on monitoring, incident reviews, or canary releases to catch constraints in production—viable only when failures are cheap, quick, and obvious, not silent, rare, and severe as in multi-tenancy or audit scenarios (e.g., a cross-tenant leak going unnoticed for months until an audit or customer report).
- **A constraint inferred instead of elicited:** Guesses correctness rules from a performance target, neighboring module, or legacy code; copying structure imports hidden assumptions, causing the most damage in authorization paths (e.g., a fast latency target reveals nothing about who can see which records).
- **A hard constraint weighed as a preference:** Treats regulations, jurisdictions, or retention rules as tradeoffs against cost, latency, or effort; hard constraints filter valid candidates and never compete inside that list (e.g., a residency law disqualifies a cheaper region).

| When the scenario says | The answer is usually | The trap is usually |
|---|---|---|
| Unmentioned properties exist: multiple tenants, an audit trail, or path-dependent behavior | Elicit the invariants, invalidation rules, audit obligation, and failure modes first | Iterating, prototyping, or feature flags (only learn these from an incident) |
| Goal stated as faster, better, accurate, or seamless | Convert into concrete behaviors someone can mark pass or fail | Treating the goal as the requirement and implementing immediately |
| Regulation, jurisdiction, or retention obligation appears anywhere | Apply it as a hard filter to build valid candidates | Weighing it equally against latency or cost |
| Functional behavior fully specified; platform choice due | Gather latency, volume, residency, and identity rules, then decide | Choosing by familiarity, existing tools, or past precedent |
| Proposal to copy an approach from a neighboring system | Verify which of that system's assumptions hold here | Reusing by surface similarity without shared invariants |
| Design defensible inside the team but unclear outside it | Write the record, naming the source of every constraint | Recording the decision without the constraints that forced it |

**Diagnostic rule:** For each answer choice, identify what it assumes you already know and check whether the scenario actually settled it.

## What to Remember

- **Standing constraint:** A pre-existing environmental condition unmentioned in the brief that still shapes design—most commonly multiple tenants, audit requirements, and inconsistent behavior in existing systems.
- **Gather requirements first:** Required whenever a mistake would be silent, rare, and expensive to fix later; iteration relies on feedback, whereas tenancy or authorization bugs give no warning until major failure.
- **Functional requirement:** States what the system must do so someone can mark it pass or fail; if nothing could prove it broken, it is a preference, not a requirement.
- **Infrastructure requirements:** Define deployment operating boundaries (when output is acceptable), not system behavior; elicit them from stakeholders because specs often omit them as obvious:
  - User-facing latency
  - Peak traffic volume
  - Where data is processed and stored under a specific regulation
  - Whose credentials are used, plus required audit logs
- **Hard filters come first:** Data residency, retention, and identity rules filter which options are allowed at all; speed, cost, and team familiarity only rank surviving options and never override hard filters.
- **`inference_geo` vs. workspace geo:** Inference location (`inference_geo`, set per request or as a workspace default) is separate from data storage location (**workspace geo**), which is locked at workspace creation and cannot be changed later—discovering a residency rule late forces a full rebuild rather than a config update.
- **Performance targets do not define correctness:** A latency budget reveals nothing about correctness or access rules (e.g., which tenant can see which records); guessing one from the other is speculation.
- **Write down your requirements:** Record required behaviors, constraints, and the source of each constraint so future reviewers see a reasoned platform decision instead of a default habit.

## Endnotes for this chapter

1. Letting Claude jump straight to coding can produce code that solves the wrong problem, so plan mode separates exploration from execution. Planning helps most when the approach is uncertain, the change spans multiple files, or the codebase is unfamiliar; if you can describe the diff in a single sentence, skip the plan. Anthropic, *Best practices for Claude Code* (Claude Code Docs, accessed 2026-09-09), [https://code.claude.com/docs/en/best-practices](https://code.claude.com/docs/en/best-practices)

2. Good success criteria are specific and measurable: replace vague goals like "good performance" with "accurate sentiment classification," and replace "safe outputs" with "fewer than 0.1% of outputs across 10,000 trials flagged for toxicity by the content filter." Anthropic, *Define success criteria and build evaluations* (Claude Platform Docs, accessed 2026-09-09), [https://platform.claude.com/docs/en/test-and-evaluate/develop-tests](https://platform.claude.com/docs/en/test-and-evaluate/develop-tests)

3. Two independent settings control where data is processed and stored. The `inference_geo` parameter accepts `"us"` or `"global"` and can be passed per request or set as a workspace default; it works on Claude 4.6 and later models (returning a `400` error on earlier ones), and US inference costs 1.1 times the standard rate across all token pricing categories. Workspace geo is set when a workspace is created and cannot be changed afterward. Anthropic, *Data residency* (Claude Platform Docs, accessed 2026-09-09), [https://platform.claude.com/docs/en/manage-claude/data-residency](https://platform.claude.com/docs/en/manage-claude/data-residency)

4. Zero data retention is enabled per organization by an account team and does not automatically carry over to other organizations under the same account. HIPAA readiness requires a signed business associate agreement; once enabled, the setting is permanent and cannot be turned off by an administrator, and a request that uses a feature outside the arrangement returns a `400` error. On Amazon Bedrock and Google Cloud's Agent Platform, the cloud provider acts as the data processor, so each platform's own retention and compliance documentation applies. Anthropic, *API and data retention* (Claude Platform Docs, accessed 2026-09-09), [https://platform.claude.com/docs/en/manage-claude/api-and-data-retention](https://platform.claude.com/docs/en/manage-claude/api-and-data-retention)

5. Permission policies are set in the agent's tools configuration and can be changed later by updating the agent. Running sessions keep the toolset configuration they started with, while updates apply to sessions created afterward. Anthropic, *Permission policies* (Claude Platform Docs, accessed 2026-09-09), [https://platform.claude.com/docs/en/managed-agents/permission-policies](https://platform.claude.com/docs/en/managed-agents/permission-policies)

6. Under the shared responsibility model for self-hosted sandboxes, conversation content and tool outputs pass through the operator's worker and remain in the operator's environment. As a result, retaining, redacting, or deleting that data according to internal policies is the operator's responsibility—Anthropic has no visibility into what a worker does with session content once it has been delivered. Anthropic, *Security model* (Claude Platform Docs, accessed 2026-09-09), [https://platform.claude.com/docs/en/managed-agents/self-hosted-sandboxes-security](https://platform.claude.com/docs/en/managed-agents/self-hosted-sandboxes-security)
