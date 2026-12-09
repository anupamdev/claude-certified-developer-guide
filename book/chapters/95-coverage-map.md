# Coverage Map

**Summary:** *This map lists every domain and objective on the published CCDV-F Exam Guide (Version 1.1, effective December 7, 2026), its domain weight, and the chapters that cover it. Use it to target weak areas instead of reading straight through from Chapter 1.*

*Version 1.1 publishes percentage weights per domain across **8 domains and 24 objectives** (replacing Version 1.0's 25 individually weighted skills). Review these weights before planning your study hours.*

## Domain 1: Agents and Workflows (17%)

| Objective | Description | Chapters covering it |
|---|---|---|
| **1.1** Architecture and Runtime Selection | Workflow vs. agentic architecture, orchestrator/subagent decomposition, self-hosted harness vs. managed sandboxed runtime | **Ch. 12**, **Ch. 13** |
| **1.2** Agent SDK Construction and Hooks | Claude Agent SDK definitions, custom agent loops and harnesses, deterministic hooks | **Ch. 13**, **Ch. 21** |
| **1.3** Agent Pattern Diagnosis | Diagnosing misbehaving agent traces: loop termination, subagent isolation, memory, context-window management | **Ch. 12**, **Ch. 7** |

## Domain 2: Applications and Integration (20%)

| Objective | Description | Chapters covering it |
|---|---|---|
| **2.1** Messages API Mechanics | Message structure, tool use, streaming, vision, thinking, prompt caching, structured output, stop reasons, realtime vs. batch | **Ch. 3** *(with depth in Chs. 4, 6, 8)* |
| **2.2** Application Boundary and Surface Behavior | Instruction handling across surfaces, content crossing boundaries, schema and session decisions | **Ch. 16**, **Ch. 15** |
| **2.3** Configuration and SDLC Integration | `CLAUDE.md`, `settings.json`, model/prompt versioning, plugin dependencies, CI integration, environment impact | **Ch. 18**, **Ch. 17**, **Ch. 23** |
| **2.4** Integration Resilience | Streaming/terminal-event semantics, retry and fallback logic across error classes, multi-format ingestion via Files API | **Ch. 2**, **Ch. 3** *(plus Ch. 19)* |

## Domain 3: Claude Code (8%)

| Objective | Description | Chapters covering it |
|---|---|---|
| **3.1** Claude Code Operation | CLI, desktop, IDE, web, and mobile surfaces; sessions; `CLAUDE.md` hierarchy; `settings.json`; permission modes; `-p` headless/streaming; built-in commands | **Ch. 14** *(plus sessions in Ch. 16)* |
| **3.2** Claude Code Customization and Extension | Choosing and packaging Skills, plugins, Rules files, hooks, subagents, and slash commands | **Ch. 14**, **Ch. 11** *(plus plugin pinning in Ch. 18)* |

## Domain 4: Eval, Testing, and Debugging (10%)

| Objective | Description | Chapters covering it |
|---|---|---|
| **4.1** Evaluation Design | LLM-as-judge harnesses calibrated against human-labeled data, golden sets, regression tests, behavioral checks, defensible metrics | **Ch. 19**, **Ch. 17** |
| **4.2** Failure-Mode Diagnosis | Trace analysis for hallucination, refusal, under-acting, context loss, format drift, inconsistency; integration vs. model root-cause recovery | **Ch. 19** *(plus seams in Ch. 2, truth vs. shape in Ch. 6)* |

## Domain 5: Model Selection and Optimization (12%)

| Objective | Description | Chapters covering it |
|---|---|---|
| **5.1** Generation Mechanics and Model Options | Tokens, context windows, sampling/non-determinism, adaptive thinking, and effort levels | **Ch. 1** |
| **5.2** Model Tier Selection and Release Planning | Quality, latency, and cost tradeoffs against constraints; planning for release behavior changes with regression evals | **Ch. 4** *(plus retirements in Ch. 23)* |
| **5.3** Cost Diagnosis and Optimization | Identifying dominant cost drivers; prompt caching (single, layered, rolling breakpoints), batch processing, token budgets | **Ch. 8** *(plus 50% batching in Ch. 3)* |

## Domain 6: Prompt and Context Engineering (15%)

| Objective | Description | Chapters covering it |
|---|---|---|
| **6.1** Context Management for Long-Running Sessions | Fixing bloat or drift via compaction, tool-output pruning, subagent isolation, and fresh-session criteria | **Ch. 7** *(plus session resets in Ch. 16)* |
| **6.2** Prompt Revision | Closing regression gaps via instruction clarity, system-vs-user placement, zero/one/multi-shot examples, output constraints, input sanitization | **Ch. 5** *(plus examples in Ch. 1)* |
| **6.3** Structured Output and Defensive Parsing | Strict schema validation, response validation, defensive parsing of free-text fallbacks | **Ch. 6** |
| **6.4** Grounding and Source Citation | Grounding in supplied docs, citing sources, returning `'not found'` when absent; full-context vs. retrieval by size, cost, freshness | **Ch. 6**, **Ch. 5**, **Ch. 7** |

## Domain 7: Security and Safety (8%)

| Objective | Description | Chapters covering it |
|---|---|---|
| **7.1** Prompt Injection and Jailbreak Defense | Analyzing untrusted-content exposure and selecting layered mitigations without breaking agent function | **Ch. 20** |
| **7.2** Deterministic Guardrails and Least Privilege | Guardrail layering, least privilege, and deterministic hooks that block destructive actions regardless of model choice | **Ch. 21** |
| **7.3** API Key and Credential Handling | Server-side proxying vs. client embedding, workspace vs. admin keys, environment separation, rotation, access monitoring | **Ch. 22** |

## Domain 8: Tools and MCP (10%)

| Objective | Description | Chapters covering it |
|---|---|---|
| **8.1** Tool Design and Response Shaping | Function schemas, descriptions that guide invocation, minimal/actionable results, error handling, execution side, approval gates, tool-set size | **Ch. 9** |
| **8.2** MCP Server Development and Integration | Resources, tools, prompts; transport choice (`stdio` vs. HTTP); authentication | **Ch. 10** |
| **8.3** Capability Mechanism Selection | Choosing built-in tools, custom tools, Skills, or MCP servers by execution location, ownership, and discovery | **Ch. 11** |

## Where the Weight Is

The chapters follow the order of real engineering decisions rather than the exam blueprint order, so most domains span multiple chapters.

Unlike the July 2026 (v1.0) blueprint—where Domain 2 was 33.1% and Domain 4 was 2.6%—**Version 1.1 is much more evenly balanced** (a **2.5× spread** from largest to smallest domain instead of 13×). Eval, Testing, and Debugging (**10%**) and Claude Code (**8%**) now carry substantial weight and cannot be skipped.

| Domain | v1.1 Weight | v1.0 Weight *(prior)* | Primary Chapters |
|---|---|---|---|
| 2. Applications and Integration | **20%** | 33.1% | 2, 3, 15, 16, 17, 18, 23 |
| 1. Agents and Workflows | **17%** | 14.7% | 12, 13 *(+ 7, 21)* |
| 6. Prompt and Context Engineering | **15%** | 11.0% | 5, 6, 7 *(+ 1, 16)* |
| 5. Model Selection and Optimization | **12%** | 16.8% | 1, 4, 8 *(+ 3, 23)* |
| 4. Eval, Testing, and Debugging | **10%** | 2.6% | 19 *(+ 2, 6, 17)* |
| 8. Tools and MCP | **10%** | 10.6% | 9, 10, 11 |
| 3. Claude Code | **8%** | 3.1% | 14 *(+ 11, 16, 18)* |
| 7. Security and Safety | **8%** | 8.1% | 20, 21, 22 |
| **Total** | **100%** | **100.0%** | **23 Chapters** |

## Every Chapter, in Order, With What It Covers

Use this reverse index while reading a chapter to see which v1.1 domain and objectives it maps to:

| Ch | Title | Primary Domain (Weight) | Objectives Covered |
|---|---|---|---|
| 1 | What This Exam Tests That an Interview Does Not | Domain 5 (**12%**) | **5.1** *(supports 6.2)* |
| 2 | Four Parts to Every Call, and Three Places It Breaks | Domain 2 (**20%**) | **2.4** *(supports 4.2)* |
| 3 | Messages, Streaming, Batches: Who Is Waiting Decides | Domain 2 (**20%**) | **2.1**, **2.4** *(supports 5.3)* |
| 4 | A Model Choice Is Three Numbers You Were Not Given | Domain 5 (**12%**) | **5.2** *(supports 2.1)* |
| 5 | Instruction Placement Is a Trust Decision | Domain 6 (**15%**) | **6.2**, **6.4** |
| 6 | Schema-Valid Is Not the Same as Correct | Domain 6 (**15%**) | **6.3**, **6.4** *(supports 2.1, 4.2)* |
| 7 | The Window Is a Budget, and Everything Competes | Domain 6 (**15%**) | **6.1**, **6.4** *(supports 1.3)* |
| 8 | Cost Follows What You Resend, Not What You Ask | Domain 5 (**12%**) | **5.3** *(supports 2.1)* |
| 9 | The Description Is the Input, Not the Documentation | Domain 8 (**10%**) | **8.1** |
| 10 | One Server, Many Clients, Transport by Locality | Domain 8 (**10%**) | **8.2** |
| 11 | Four Mechanisms, Decided by What Must Execute | Domain 8 (**10%**) | **8.3** *(supports 3.2)* |
| 12 | Known Steps Take a Chain; Unknown Ones an Agent | Domain 1 (**17%**) | **1.1**, **1.3** |
| 13 | The Loop, the Harness, and What You Stop Owning | Domain 1 (**17%**) | **1.1**, **1.2** |
| 14 | Permission Modes and Where the Human Gate Goes | Domain 3 (**8%**) | **3.1**, **3.2** |
| 15 | The Constraints Nobody States Decide the Design | Domain 2 (**20%**) | **2.2** |
| 16 | Boundaries, Sessions, and Where Instructions Land | Domain 2 (**20%**) | **2.2** *(supports 3.1, 6.1)* |
| 17 | REST, Versioning, Review: The Exam Beyond Claude | Domain 2 (**20%**) | **2.3** *(supports 4.1)* |
| 18 | An Unpinned Version Is an Untracked Change | Domain 2 (**20%**) | **2.3** *(supports 3.2)* |
| 19 | A Test Says It Broke; a Trace Says Where | Domain 4 (**10%**) | **4.1**, **4.2** *(supports 2.4)* |
| 20 | The Attack Arrives as Content You Asked For | Domain 7 (**8%**) | **7.1** |
| 21 | A Rule in a Prompt Is Not Enforcement | Domain 7 (**8%**) | **7.2** *(supports 1.2)* |
| 22 | One Credential: What It Reaches, and for How Long | Domain 7 (**8%**) | **7.3** |
| 23 | Deploy Is a Phase Boundary, Not the End | Domain 2 (**20%**) | **2.3** *(supports 5.2)* |

Total: **8 domains, 24 objectives, 100% domain coverage** across 23 chapters.
