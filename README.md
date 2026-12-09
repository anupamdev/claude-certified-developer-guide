[![Claude Certified Developer – Foundations (CCDV-F) — What the Exam Actually Asks You to Build](./book/claude-certified-developer-guide-social-800x400.jpg)](https://github.com/vkorost/claude-certified-developer-guide/releases/latest)

# Claude Certified Developer – Foundations (CCDV-F)

### What the Exam Actually Asks You to Build

This is a practical guide for the Anthropic **CCDV-F** certification. It spans 23 concise chapters covering all **24 objectives across the eight exam domains** (updated for Exam Guide Version 1.1, effective December 7, 2026).

Inside, the guide covers:
- How requests work, where they break, and model and thinking settings
- Prompt placement, **structured output**, context limits, and cost
- Tools, **MCP servers**, agents, and **Claude Code**
- Application design, configuration, tracing, **prompt injection**, guardrails, secrets, and post-deployment

Here is the core idea behind this guide. Nearly every wrong answer on this exam is a valid approach used in the wrong place. For example, wrong options often suggest:
- Using a **Skill** when you need a server
- Using a context file when you need a **hook**
- Using a retry when an error is permanent

Knowing that a feature exists will not help you much. What matters is knowing what each feature is actually for. Instead of a feature list to memorize, this book explains the exact boundary between similar options. That helps you reason through scenarios you have never seen before.

Keep one more thing in mind before you start: **Applications and Integration (Domain 2)** is the largest domain at **20%**, covering **REST** resilience, Messages API mechanics, configuration, and application boundaries—closely followed by **Agents and Workflows (17%)**, **Prompt and Context Engineering (15%)**, and **Model Selection and Optimization (12%)**.

At the same time, **Eval, Testing, and Debugging (10%)**, **Tools and MCP (10%)**, **Claude Code (8%)**, and **Security and Safety (8%)** now carry serious weight—only a 2.5× spread from the largest domain to the smallest. You cannot treat evals or Claude Code as minor afterthoughts.

> **Tested.** I took the CCDV-F exam on 14 September 2026 and [passed](https://www.credly.com/earner/earned/badge/a7e99fb7-93cb-44c9-bc7e-176ce5e860cf). I used no other books, tutorials, or courses.

## How the chapters are built

Every chapter follows the exact same structure. You can open any chapter you have not read and find your way right away.

Each chapter uses four recurring elements:
- **Opening summary:** An italicized summary explains the decision at stake and what it costs to get it wrong.
- **Takeaway headings:** Section headings state the main takeaways directly, so skimming headings gives you a usable summary.
- **Tables:** Comparisons and parallel items appear in tables instead of dense paragraphs.
- **Named mistakes:** Common mistakes have clear names in bold, making them easier to spot in unfamiliar multiple-choice options.

Next, each chapter breaks down how wrong answers are built from that topic. That section ends with a three-column table.

Each row pairs a question clue with the answer it usually points to and the trap it hides. The rows are general cues rather than worked examples. You can apply them to a scenario in any industry, even one the book never mentions.

Finally, each chapter ends with a list of key takeaways. Every line makes sense on its own, even without rereading the chapter.

If you are short on time, start with those closing lists. Read all twenty-three of them first. Then go back into the chapters for any point you could not immediately explain on your own.

## Contents

Every chapter below links to its Markdown source. The PDF and EPUB carry the same text.

[**Preface**](./book/chapters/00-preface.md)

**Part I. What this exam is asking**

1. [What This Exam Tests That an Interview Does Not](./book/chapters/01-what-the-exam-is-actually-testing.md)

**Part II. The call, and the model behind it**

2. [Four Parts to Every Call, and Three Places It Breaks](./book/chapters/02-how-a-request-reaches-claude.md)
3. [Messages, Streaming, Batches: Who Is Waiting Decides](./book/chapters/03-the-api-surface-you-will-be-asked-about.md)
4. [A Model Choice Is Three Numbers You Were Not Given](./book/chapters/04-choosing-a-model.md)

**Part III. Getting an answer you can use**

5. [Instruction Placement Is a Trust Decision](./book/chapters/05-prompts-that-hold-their-shape.md)
6. [Schema-Valid Is Not the Same as Correct](./book/chapters/06-output-a-program-can-consume.md)
7. [The Window Is a Budget, and Everything Competes](./book/chapters/07-context-as-a-budget.md)
8. [Cost Follows What You Resend, Not What You Ask](./book/chapters/08-cost-and-tokens.md)

**Part IV. Giving Claude something to do**

9. [The Description Is the Input, Not the Documentation](./book/chapters/09-tools-claude-selects-correctly.md)
10. [One Server, Many Clients, Transport by Locality](./book/chapters/10-mcp-servers.md)
11. [Four Mechanisms, Decided by What Must Execute](./book/chapters/11-built-in-custom-skill-or-mcp.md)

**Part V. Agents, and what you stop owning**

12. [Known Steps Take a Chain; Unknown Ones an Agent](./book/chapters/12-workflow-or-agent.md)
13. [The Loop, the Harness, and What You Stop Owning](./book/chapters/13-building-the-agent.md)
14. [Permission Modes and Where the Human Gate Goes](./book/chapters/14-claude-code-as-a-configured-tool.md)

**Part VI. The application around the model**

15. [The Constraints Nobody States Decide the Design](./book/chapters/15-requirements-before-architecture.md)
16. [Boundaries, Sessions, and Where Instructions Land](./book/chapters/16-designing-the-application.md)
17. [REST, Versioning, Review: the Exam Beyond Claude](./book/chapters/17-the-engineering-around-the-model.md)
18. [An Unpinned Version Is an Untracked Change](./book/chapters/18-configuration-as-a-tracked-artifact.md)

**Part VII. Things that go wrong**

19. [A Test Says It Broke; a Trace Says Where](./book/chapters/19-evals-testing-and-tracing.md)
20. [The Attack Arrives as Content You Asked For](./book/chapters/20-untrusted-input.md)
21. [A Rule in a Prompt Is Not Enforcement](./book/chapters/21-guardrails-that-hold.md)
22. [One Credential: What It Reaches, and for How Long](./book/chapters/22-secrets-and-identity.md)

**Part VIII. After go-live**

23. [Deploy Is a Phase Boundary, Not the End](./book/chapters/23-shipping-and-what-comes-after.md)

**Back matter**: [Coverage Map](./book/chapters/95-coverage-map.md) · [Glossary](./book/chapters/96-glossary.md)

## Why the chapters are not in exam order

The published exam blueprint lists eight domains in a fixed order. This book skips that order on purpose.

The blueprint is organized like a filing system. It groups skills by category, which helps exam writers, but is a poor way to learn. It separates decisions you make at the same time and groups decisions that happen months apart.

For example, picking a request type and knowing who is waiting for the response are one decision. Yet the blueprint files them under different skills.

Instead, these chapters run in the order you actually build:
1. How a call works
2. What the model does with it
3. What you feed it
4. What tools you let it call
5. Whether it needs an agent loop at all
6. The application around it
7. Everything that can go wrong
8. What happens after launch

Reordering the material only works if nothing gets left out, so the book includes proof of full coverage. The [Coverage Map](./book/chapters/95-coverage-map.md) is generated automatically from the blueprint and the book's chapters. It fails to build if any skill is missing, covered twice, or linked to a missing chapter file.

## The eight domains

These weights come from the published CCDV-F Exam Guide (Version 1.1, effective December 7, 2026), which allocates percentages across the eight domains (70 items total: 60 scored, 10 unscored). The chapter numbers show where this book covers each domain.

- **Applications and Integration** (**20%**, Chs [2](./book/chapters/02-how-a-request-reaches-claude.md), [3](./book/chapters/03-the-api-surface-you-will-be-asked-about.md), [15](./book/chapters/15-requirements-before-architecture.md), [16](./book/chapters/16-designing-the-application.md), [17](./book/chapters/17-the-engineering-around-the-model.md), [18](./book/chapters/18-configuration-as-a-tracked-artifact.md), [23](./book/chapters/23-shipping-and-what-comes-after.md)): The largest domain on the blueprint, blending Messages API mechanics and integration resilience with real-world software engineering. Who is waiting decides the request type (streaming for a live user vs. batching in the background). System boundaries exist even if nobody drew them intentionally, and unstated constraints shape the design before you send a single request. It also covers error-class retries, Files API ingestion, versioning, review discipline, **idempotent retries**, and production configuration.
- **Agents and Workflows** (**17%**, Chs [12](./book/chapters/12-workflow-or-agent.md), [13](./book/chapters/13-building-the-agent.md), plus Chs [7](./book/chapters/07-context-as-a-budget.md), [21](./book/chapters/21-guardrails-that-hold.md)): Use a single test to settle workflow vs. agent before comparing anything else. Choose between self-hosted harnesses and managed runtimes, select among five workflow shapes, diagnose misbehaving agent traces, define what a coordinator owns at every handoff, and enforce deterministic actions with hooks.
- **Prompt and Context Engineering** (**15%**, Chs [5](./book/chapters/05-prompts-that-hold-their-shape.md), [6](./book/chapters/06-output-a-program-can-consume.md), [7](./book/chapters/07-context-as-a-budget.md)): Organize a prompt by how long each instruction applies and who wrote it. Distinguish output that matches your schema from output that is actually true, ground answers in supplied documents with citations (or return `'not found'`), decide between full context and retrieval, and clear or compact old context instead of letting long sessions drift.
- **Model Selection and Optimization** (**12%**, Chs [1](./book/chapters/01-what-the-exam-is-actually-testing.md), [4](./book/chapters/04-choosing-a-model.md), [8](./book/chapters/08-cost-and-tokens.md), plus Ch [3](./book/chapters/03-the-api-surface-you-will-be-asked-about.md)): Understand tokens, context windows, and why running the same request twice returns two different answers. Treat **model**, **thinking**, and **effort** as separate settings rather than one quality dial. Select tiers against quality, latency, and cost constraints, and optimize spend via layered prompt caching breakpoints, batch processing, and token budgets.
- **Eval, Testing, and Debugging** (**10%**, Ch [19](./book/chapters/19-evals-testing-and-tracing.md), plus Chs [2](./book/chapters/02-how-a-request-reaches-claude.md), [6](./book/chapters/06-output-a-program-can-consume.md), [17](./book/chapters/17-the-engineering-around-the-model.md)): Design calibrated LLM-as-judge evaluations, golden sets, and behavioral checks. Use traces to isolate integration-layer bugs from model-output failures (hallucination, refusal, under-acting, format drift) and see why unit tests can pass while your product breaks.
- **Tools and MCP** (**10%**, Chs [9](./book/chapters/09-tools-claude-selects-correctly.md), [10](./book/chapters/10-mcp-servers.md), [11](./book/chapters/11-built-in-custom-skill-or-mcp.md)): Write tool descriptions as model inputs with explicit boundaries, shape minimal tool responses and actionable errors, match **MCP transport** (`stdio` vs. HTTP) and auth to where the process runs, and choose cleanly among built-in tools, custom tools, Skills, and MCP servers.
- **Claude Code** (**8%**, Ch [14](./book/chapters/14-claude-code-as-a-configured-tool.md), plus Chs [11](./book/chapters/11-built-in-custom-skill-or-mcp.md), [16](./book/chapters/16-designing-the-application.md), [18](./book/chapters/18-configuration-as-a-tracked-artifact.md)): Operate Claude Code across CLI, desktop, IDE, web, and mobile surfaces; manage `CLAUDE.md` precedence, `settings.json`, permission modes, and headless `-p` mode; and package team extensions using Skills, plugins, Rules files, hooks, subagents, and slash commands.
- **Security and Safety** (**8%**, Chs [20](./book/chapters/20-untrusted-input.md), [21](./book/chapters/21-guardrails-that-hold.md), [22](./book/chapters/22-secrets-and-identity.md)): Defend against prompt injection and jailbreaks with layered controls outside user-writable channels. Enforce deterministic guardrails and least privilege via hooks so destructive actions cannot run even if the model is tricked, and protect API keys with server-side proxying, workspace scoping, rotation, and audit monitoring.

Each chapter gives clear names in bold to the mistakes behind wrong answers. Once you can name a mistake, you can spot it even in unfamiliar multiple-choice options.

## How it was made

This guide is built from Anthropic's own documentation, downloaded in August 2026. The corpus spans nearly 500 pages covering the platform, Claude Code, and the protocol specification. It also draws on the published exam guide and a few Anthropic engineering and research posts for topics the product docs do not cover.

These three sources follow a strict hierarchy:

- **Official documentation** and the **exam guide** can each back up a claim on their own.
- If the documentation and the exam guide ever disagree, the **documentation** wins.
- **Engineering and research posts** are only used when neither the documentation nor the exam guide covers a topic, which is why only a few are cited.

Here are all seven posts used:

- [**Building Effective AI Agents**](https://www.anthropic.com/engineering/building-effective-agents) — the line between workflows and agents, and the five named workflow shapes.
- [**Effective context engineering for AI agents**](https://www.anthropic.com/engineering/effective-context-engineering-for-ai-agents) — the discipline the documentation demonstrates everywhere without naming it directly.
- [**Writing effective tools for AI agents**](https://www.anthropic.com/engineering/writing-tools-for-agents) — why a tool description is read when the model chooses a tool, not as general documentation.
- [**Equipping agents for the real world with Agent Skills**](https://www.anthropic.com/engineering/equipping-agents-for-the-real-world-with-agent-skills) — what a **Skill** can and cannot package.
- [**How we built our multi-agent research system**](https://www.anthropic.com/engineering/multi-agent-research-system) — coordinator budgets, handoffs, and the token cost of parallel exploration.
- [**Patterns and problems in multiagent systems**](https://www.anthropic.com/research/multiagent-systems) — what goes wrong when multiple agents disagree.
- [**Demystifying evals for AI agents**](https://www.anthropic.com/engineering/demystifying-evals-for-ai-agents) — what a single evaluation check can and cannot observe.

Each post is cited by name and URL in the endnotes of the chapter that uses it. That way, you can read the original source yourself instead of taking the book's word for it.

Two of my own tools gathered the source material:

- [**site2vault**](https://github.com/vkorost/site2vault) copied Anthropic's documentation sites into local Obsidian vaults. This let the writing process read local files instead of repeatedly fetching web pages. It also locked the corpus to a fixed snapshot, so the book reflects one version rather than later doc changes.
- [**YTubeFetch**](https://github.com/vkorost/ytubefetch) downloaded subtitles from a few dozen YouTube recordings of people talking about this exam.

None of the claims in this book rely on those YouTube recordings. They were only used to spot topics worth covering, never as evidence.

Secondhand talk about an exam is mostly rumor, and rumors should be verified rather than repeated. Whenever a recording brought up a topic, this guide checked the official documentation to find out what actually happens.

The book itself was put together with Claude Code using the methods in [weekend-diy-book](https://github.com/vkorost/weekend-diy-book):

- Assembling each chapter under strict constraints
- Tracking repeated content with an anti-repetition registry
- Running automated checks on every chapter
- Performing multi-pass reviews and editorial edits
- Generating the final DOCX

Every claim about how a feature behaves traces back to a documentation page. The endnote includes that page's exact URL so you never have to search for it yourself.

## Download

- [**PDF**](https://github.com/vkorost/claude-certified-developer-guide/releases/latest/download/Claude-Certified-Developer-Foundations.pdf) — for offline reading and printing.
- [**EPUB**](https://github.com/vkorost/claude-certified-developer-guide/releases/latest/download/Claude-Certified-Developer-Foundations.epub) — for e-readers.

Both files are attached to the [latest release](https://github.com/vkorost/claude-certified-developer-guide/releases/latest) and always point to the current revision. Corrections are updated in place instead of under new version numbers, so these links do not go stale.

## What's in this repo

- `README.md`: this file.
- `book/chapters/`: each chapter as an individual Markdown file, along with the preface, coverage map, and glossary. Chapters with citations include endnotes with source URLs at the bottom.
- `book/Claude-Certified-Developer-Foundations-Cover.jpg`: the cover.
- [`LICENSE`](./LICENSE): CC BY-NC-SA 4.0.

The PDF and EPUB files are attached to the release rather than committed to the repo. Because both formats are already compressed, Git cannot store small diffs for them. Committing them would save a nearly full copy on every update and bloat the repository permanently.

The documentation vaults, build pipeline, and working files are not published. There is also no exam-question material here. The credential's exam guide places exam content under NDA, so nothing of that kind appears in this book, this repository, or any linked file.

## Coverage cutoff

Documentation sources were checked through September 2026, and domain weights and objectives are updated to match the **CCDV-F Exam Guide Version 1.1 (effective December 7, 2026)**. The Claude platform, Claude Code, and MCP are actively evolving, and the model lineup changes faster than any book can keep up with.

This text documents how things worked as of its writing date. Always verify time-sensitive details against current documentation before making production decisions or taking the exam.

## Scope of AI assistance

Claude Code wrote this book under my direction. The preface states this in its very first sentence instead of hiding it down here.

- **Writing pipeline:** One writer agent ran per chapter in sequence. Each agent drafted the chapter, fixed issues, and ran its own checks.
- **Verification:** The orchestrator re-ran every check independently instead of trusting the agent's self-report.
- **Editorial control:** I made all decisions about structure, ordering, framing, and which positions to take.
- **Fact-checking:** Automated checks kept all facts strictly within the source corpus.

## What's not in scope

This book is not a beginner guide or a test bank. Specifically, it does not include:

- A Claude Code tutorial or getting-started guide
- A prompt cookbook or API reference
- Practice questions, drills, or exercises for you to answer

It assumes you are a working developer who has already called an API. You should already know what a **tool call**, a **context window**, and a **retry** are.

Instead of teaching you how to use the platform, this book focuses on what the exam tests. It teaches you how to choose the right mechanism when several options all work.

If you are pursuing the architecture credentials instead, see these companion guides:

- [claude-certified-architect-professional-guide](https://github.com/vkorost/claude-certified-architect-professional-guide) covers **CCAR-P** in the same way.
- [claude-certified-architect-guide](https://github.com/vkorost/claude-certified-architect-guide) covers **CCAR-F**.

## Disclaimer

This repository is an independent, unofficial study guide. It is not produced, endorsed, sponsored, or reviewed by Anthropic.

"Claude", "Claude Code" and "Claude Certified Developer" are trademarks of Anthropic, PBC. They are used here for descriptive reference only.

## Author

I am not employed by Anthropic or any AI vendor. This book was produced independently and does not represent any company's views.

The analytical framework, named concepts, and structural argument are original to this work. All facts come from the cited public corpus.

## License

Everything here (the chapter `.md` files, this README, and the cover) is licensed under **Creative Commons Attribution-NonCommercial-ShareAlike 4.0 International (CC BY-NC-SA 4.0)**. See [`LICENSE`](./LICENSE).

Under this license:

- **Share and adapt:** You may share and adapt this material for non-commercial purposes if you give attribution.
- **No commercial use:** Commercial reuse or redistribution of the written content is not permitted. This includes republishing it as a book, a course, or any paid resource.
- **ShareAlike:** Any derivative work must carry the same license.

---

[![Claude Certified Developer Foundations cover](./book/Claude-Certified-Developer-Foundations-Cover.jpg)](https://github.com/vkorost/claude-certified-developer-guide/releases/latest/download/Claude-Certified-Developer-Foundations.pdf)
