# Chapter 11: Four Mechanisms, Decided by What Must Execute

**Summary**: *Choosing among the four capability mechanisms depends on job requirements rather than a fixed ranking—any rule starting with "always prefer X" is wrong. Two questions settle nearly every case: whether the work must reach a live system, and how many consumers use it. This chapter covers both decision gates, each mechanism's tradeoffs, and the loading rules that determine whether a package runs on another machine.*

## Four Capability Mechanisms

Four mechanisms can add a capability; fit depends on two properties of the capability itself rather than a fixed ranking:
- **Built-in tool:** An Anthropic-shipped tool.
- **Custom tool:** A tool defined inside your application.
- **Skill:** A reusable package of procedural instructions.
- **Protocol server:** A standalone server shared across multiple teams or applications.

## The Execution Question Comes First

Ask the **execution question** first: must the capability reach a system that holds live state and authenticates callers, or is it purely knowledge about how work gets done?

- **Knowledge only → Use a Skill:** Covers section orders, templates, house conventions, review checklists, and details people forget, with no external calls. A **Skill** is a directory containing `SKILL.md` (**YAML frontmatter** plus instruction body) alongside any templates and scripts the procedure needs.<sup>[1]</sup>
- **Live access → Needs execution:** Covers mutable state (e.g., a current balance), caller-restricted records, and database writes.

Avoid two opposite mistakes:
- **Skill for live access:** Fails because prose cannot make requests, and written descriptions drift out of sync with real endpoints unnoticed.
- **Protocol server for static instructions:** Adds a network hop without adding capability.

**Bundled scripts nuance:** A Skill can bundle executable scripts that the runtime runs<sup>[1]</sup>, but this does not grant external system access. Through the API, a Skill runs inside the sandboxed **code execution container** with no network access and no runtime package installation<sup>[1]</sup>—bundled scripts are for deterministic local work (e.g., formatting a CSV, checking section headers), not production system access.

## Built-in Tools: Server vs. Client Execution

Check existing built-in tools before writing custom definitions. Built-ins split by where code executes:
- **Server tools:** Web search, web fetch, code execution, and tool search run on Anthropic's infrastructure; both call and result arrive in the response, with no handler executed in your application.<sup>[2]</sup>
- **Client-executed built-ins:** Bash and the text editor provide schemas Anthropic publishes and trains Claude on, while your application executes the operation and returns the result.<sup>[2]</sup>

**Ownership tradeoff:** Chapter 9 places validation, approval gates, and audit records at tool dispatch; for server-executed tools, no dispatch happens on a machine you control. Built-ins fit generic capabilities without strict governance and are wrong whenever a human must answer for what ran.

**Anti-pattern:** Wrapping a built-in tool inside one application to make it shareable fails because other teams can reach neither the wrapper nor why it was written.

## Consumer Count: Custom Tool vs. Protocol Server

Once execution is required (and no built-in fits), count the consumers:

- **One application → Custom tool:** Use for a focused operation with a known input contract. In the Agent SDK, a **custom tool** has four parts: name, description, input schema, and handler. The server carrying a custom tool runs inside your application rather than as its own process<sup>[3]</sup>—no separate deployment, transport decision, or second component to version.
- **Several applications on independent release schedules → Protocol server:** Covered in Chapter 10. You pay its operational overhead regardless of reuse: a process to deploy, a transport to pick, and an interface held steady while callers evolve.

Avoid two consumer-count traps:
- **Protocol server for a single consumer:** Pays full deployment, transport, and interface-stability overhead with zero reuse.
- **Avoiding a protocol server across multiple teams:**
  - *Copying into each application* causes divergence; underlying changes must happen across every repository.
  - *A shared library* shifts the same cost: every consumer must still integrate and upgrade before a fix reaches anyone.

| What the capability needs | Who needs it | What fits | What you are signing up for |
|---|---|---|---|
| Nothing executed; procedure, templates, conventions | Anyone whose task matches its description | A Skill | Writing a description precise enough to load, and keeping the body portable |
| Generic execution Anthropic already runs | Whoever is on the request | A built-in tool | Governance you do not own, on work you do not see run |
| A private operation with a known input contract | One application | A custom tool | Nothing shared; a second consumer means doing this again |
| Live, authenticated access with its own release cycle | Several applications, several teams | A protocol server | A deployment, a transport, and an interface that outlives its first caller |

**Exam rule:** Read the rightmost column as the price list. Wrong answers are typically valid choices picked from the wrong row; use the scenario's execution and consumer-count clues to identify the right row.

## Skill Progressive Disclosure

Skills avoid always-on context bloat via **progressive disclosure**:
- **Startup:** A Skill's name and description sit in the system prompt at ~100 tokens each.
- **Match:** The `SKILL.md` body loads into context only when a request matches that description, staying under 5,000 tokens.
- **References:** Bundled reference files cost nothing until Claude reads them.
- **Scripts:** Bundled scripts contribute only their output rather than their source code.<sup>[1]</sup>

Because the agent never has to read an entire Skill to use part of it, total Skill material is effectively unbounded.<sup>[4]</sup> By contrast, an always-on procedure in a project instruction file or system prompt is paid for on every request, including unrelated ones; Claude Code documents the same contrast—a Skill body loads only when used, so long reference material costs almost nothing until needed.<sup>[5]</sup>

**Critical field (`description`):** Functions as the matching criterion, not just documentation—it must state both *what* the Skill does and *when* to reach for it.<sup>[1]</sup>
- Works: `"Prepares month-end finance reconciliation reports using the standard checklist"`
- Fails: `"Finance helper"`

A vague description fails silently across every runtime equally: it simply never loads, looking identical to a Skill that was never installed.

## Skill Discovery Across Runtimes

The same `SKILL.md` file runs in the terminal, API, and SDK, but each runtime discovers it differently and enforces different execution boundaries:

- **Claude Code:** Uses filesystem files—personal Skills in `~/.claude/skills/` and project Skills in `.claude/skills/`—with precedence enterprise > personal > project.<sup>[5]</sup>
- **SDK:** Reads the same filesystem locations via setting sources and takes a `skills` option specifying which Skills a session may invoke.<sup>[6]</sup>
- **API:** Requires uploading the custom Skill to the workspace and referencing its ID alongside the code execution tool; pin a version in production so updates cannot silently alter deployed behavior.<sup>[7]</sup>

Custom Skills are portable as files but do not auto-sync between surfaces—a Skill used on all three must be managed on all three.<sup>[1]</sup>

Packages also fail under the **author's-machine assumption**: installation only copies files, whereas execution resolves referenced paths (e.g., `/Users/alex/scripts/check.sh`), local CLI tools, and environment variables:

| What the author's machine supplied | Why the install still succeeded | What the package should have carried |
|---|---|---|
| An absolute path into a home directory | A path is plain text until something resolves it | A path relative to the Skill, written with forward slashes |
| A tool or command available in the local shell | Nothing in the package declares a shell dependency | Steps confined to what the runtime guarantees, or the dependency stated |
| An environment variable set months ago | The variable is read at the step that needs it, not at install | Required packages and variables named in the body |

Two additional portability constraints apply:
- **Full tool names:** Reference protocol tools with their server prefix included, or lookup fails when multiple servers are connected.<sup>[8]</sup>
- **Subagent isolation:** Subagents start clean and inherit no parent Skills; list every required Skill explicitly on the subagent.

A **plugin** bundles Skills, agents, hooks, and protocol servers into one versioned, installable unit for team distribution.<sup>[9]</sup> It is distribution machinery—not an execution mechanism—so any local guardrail omitted from the bundle will not reach consumers.

## How Wrong Answers Are Built on This Material

Wrong answers typically describe real production patterns that violate the scenario's constraints via four flawed assumptions:

- **Universal preference stated as a rule:** Crowning one mechanism regardless of requirements (e.g., "Prefer a Skill for anything procedural", "Standardize on servers", or claiming an option is "always cheaper" without weighing trade-offs).
- **Instructions offered where execution is required:** Substituting API docs, written query procedures, or a Skill for a live call; non-executing packages cannot reach external systems, and written instructions drift out of sync silently.
- **Shared infrastructure for one consumer, or separate copies for many:** Deploying a dedicated server for one private function, or duplicating implementations across four teams (even a shared code library tightly couples consumers who must all integrate and upgrade it).
- **Recurring cost accepted for an occasional need:** Loading long procedures on every request (wasting context window space) or using a nightly data copy instead of live access (sacrificing data freshness).

| When the scenario says | The answer is usually | The trap is usually |
|---|---|---|
| A documented internal procedure with templates, conventions, and a checklist, and nothing to call | A Skill, loaded when a request matches its description | A schema, which names and validates fields but carries no conventions |
| Several applications on different teams need one live system, released independently | One protocol server that each application connects to | Repeating the same integration per application, or documenting the endpoints |
| One application, one narrow operation, and an input contract that is already known | A custom tool defined where that application lives | Server overhead paid for reuse that never happens |
| The capability is generic and Anthropic already runs it | The built-in tool, used as-is | A private reimplementation, or a wrapper nobody else can reach |
| A capability must be usable independently by teams that do not share a codebase | One maintained artifact that many consumers invoke | Copying it per team, or shipping a library every consumer must upgrade |
| The procedure must stay out of unrelated requests | On-demand loading, paying only for the description | Always-on instructions, paid for on every request |
| A packaged workflow installs everywhere and runs only for its author | Removing environment assumptions from the package | Treating a clean install as proof that the package works |

Before comparing options, answer two questions using only the scenario's wording—any option requiring a different answer is a trap:
- What has to execute?
- How many consumers were named?

## What to Remember

- **Capability decides fit:** Match the capability to the requirement rather than ranking mechanisms; "always cheaper" or universal-winner claims ignore scenario trade-offs.
- **Execution sorts first:** Distinguish live, authenticated system calls from procedural knowledge; procedures with templates, conventions, and checklists belong in a **Skill**.
- **Consumer count sorts second:** One application with a known input contract takes an in-app **custom tool**; multiple applications on independent release cycles take a **protocol server** (which incurs shared infrastructure overhead whether reuse happens or not).
- **Built-in tools** split by execution location: **server tools** run on Anthropic's infrastructure with no application handler, whereas `bash` and the text editor use Anthropic's schemas but execute locally—trading away dispatch governance.
- **Skills load in stages:** `name` and `description` always load (~100 tokens each), the body loads only on a description match (<5,000 tokens), and bundled files/scripts cost nothing until read or run—keeping long procedures out of always-on instructions.
- The **description** is the matching criterion, not documentation: it states what the Skill does and when to use it; vague descriptions never load in any runtime.
- One `SKILL.md` works across surfaces, but **discovery** differs: Claude Code and the SDK use filesystem directories, while the API uses an uploaded workspace Skill (pin versions in production); custom Skills do not auto-sync between surfaces.
- Clean installation does not prove execution: hardcoded absolute paths, local commands, and pre-set environment variables (**author's-machine assumption**) break portability, and subagents inherit no parent Skills.
- A **plugin** packages Skills, agents, hooks, and servers into one versioned, installable unit to distribute a chosen design; any guardrail omitted from the bundle reaches nobody.

## Endnotes for this chapter

1. Skills are reusable, filesystem-based resources that load on demand rather than requiring guidance to be repeated across conversations; each Skill is a directory containing a `SKILL.md` file whose YAML frontmatter requires `name` and `description`, with the description stating both what the Skill does and when Claude should use it, because it is what Claude matches a request against; content loads in levels, with metadata always loaded at startup at roughly 100 tokens per Skill, the `SKILL.md` body loaded when the Skill is triggered at under 5k tokens, and bundled resources consuming nothing until accessed, where reference files load when read and scripts run through bash with only their output entering context; Skills may bundle instructions, executable scripts and reference resources; custom Skills in Claude Code are filesystem-based, placed in `~/.claude/skills/` or `.claude/skills/`; Skills on the API run in a sandboxed container with no network access and no runtime package installation; and custom Skills do not sync across surfaces, so they are managed and uploaded separately for each surface. Anthropic, *Agent Skills* (Claude Platform Docs, accessed 2026-09-09), [https://platform.claude.com/docs/en/agents-and-tools/agent-skills/overview](https://platform.claude.com/docs/en/agents-and-tools/agent-skills/overview)

2. Tools differ primarily by where the code executes: client tools, including user-defined tools and tools with Anthropic-defined schemas such as `bash` and `text_editor`, run in your application, which executes the operation and returns a `tool_result`; server tools such as `web_search`, `web_fetch`, `code_execution` and `tool_search` run on Anthropic's infrastructure, with results visible directly and no handler code in the application. For tools with Anthropic-defined schemas, Anthropic publishes the schema and trains Claude on it while the application still executes each call. Anthropic, *Tool use with Claude* (Claude Platform Docs, accessed 2026-09-09), [https://platform.claude.com/docs/en/agents-and-tools/tool-use/overview](https://platform.claude.com/docs/en/agents-and-tools/tool-use/overview)

3. A custom tool is defined by four parts, a unique name, a description Claude reads to decide when to call it, an input schema, and an async handler that receives the validated arguments and returns result content; tools are registered on an SDK MCP server that runs in-process inside the application rather than as a separate process. Anthropic, *Give Claude custom tools* (Claude Code Docs, accessed 2026-09-09), [https://code.claude.com/docs/en/agent-sdk/custom-tools](https://code.claude.com/docs/en/agent-sdk/custom-tools)

4. Skills are presented as composable resources that complement Model Context Protocol servers by teaching agents workflows involving external tools, and because an agent with a filesystem and code execution does not need to read the entirety of a Skill into its context window for a given task, the amount of context that can be bundled into a Skill is effectively unbounded. Anthropic, *Equipping agents for the real world with Agent Skills* (Anthropic Engineering, accessed 2026-09-09), [https://www.anthropic.com/engineering/equipping-agents-for-the-real-world-with-agent-skills](https://www.anthropic.com/engineering/equipping-agents-for-the-real-world-with-agent-skills)

5. Unlike CLAUDE.md content, a skill's body loads only when it is used, so long reference material costs almost nothing until it is needed; where a skill is stored determines who can use it, and when skills share a name Claude Code resolves the conflict by source, with enterprise overriding personal and personal overriding project. Anthropic, *Extend Claude with skills* (Claude Code Docs, accessed 2026-09-09), [https://code.claude.com/docs/en/skills](https://code.claude.com/docs/en/skills)

6. In the Agent SDK, skills are filesystem artifacts created as `SKILL.md` files in their own directories, loaded from the filesystem locations governed by the setting sources, discovered at startup as metadata with full content loaded when Claude invokes the skill, invoked either by the model autonomously or by the user directly, and scoped through a `skills` option accepting a list of names, all, or none. Anthropic, *Extend agents with skills* (Claude Code Docs, accessed 2026-09-09), [https://code.claude.com/docs/en/agent-sdk/skills](https://code.claude.com/docs/en/agent-sdk/skills)

7. Skills integrate with the Messages API through the code execution tool, with the Skill referenced by `skill_id` and `version` in the `container` parameter; custom Skills are uploaded through the Skills API and shared workspace-wide; a new version is a complete snapshot rather than a delta; and the documented production guidance is to pin a specific version so that Skill updates never change deployed behaviour. Anthropic, *Using Agent Skills with the API* (Claude Platform Docs, accessed 2026-09-09), [https://platform.claude.com/docs/en/build-with-claude/skills-guide](https://platform.claude.com/docs/en/build-with-claude/skills-guide)

8. Skill authoring guidance: use forward slashes in file paths rather than backslashes; do not assume packages are available, and state the required installation explicitly; and always use fully qualified tool names in the form `ServerName:tool_name` when a Skill uses MCP tools, because without the server prefix Claude may fail to locate the tool, especially when multiple MCP servers are available. Anthropic, *Skill authoring best practices* (Claude Platform Docs, accessed 2026-09-09), [https://platform.claude.com/docs/en/agents-and-tools/agent-skills/best-practices](https://platform.claude.com/docs/en/agents-and-tools/agent-skills/best-practices)

9. Plugins extend Claude Code with skills, agents, hooks and MCP servers bundled into a single installable unit, and plugin skills are always namespaced with the plugin's name to prevent conflicts when several plugins ship a skill of the same name. Anthropic, *Create plugins* (Claude Code Docs, accessed 2026-09-09), [https://code.claude.com/docs/en/plugins](https://code.claude.com/docs/en/plugins)
