# Chapter 14: Permission Modes and Where the Human Gate Goes

**Summary**: Claude Code configuration sets persistent authority inherited across future sessions. Effective setups match permission modes and human gates to blast radius and reversibility, scope settings and `CLAUDE.md` files to the right audience, isolate context with the right component, and enforce output schemas for unattended `-p` runs.

## Widened Modes Persist as Standing Grants

- **Standing grant**: Authority configured once in a file and inherited by every future session without checking current task risk.
- Permission modes, settings files, context files, and allow rules are all standing grants—committing a widened mode gives every subsequent session that same authority.

## Plan Mode Separates Context Gathering from Editing

- Claude Code executes in three phases: gather context, act, and verify.<sup>[1]</sup>
- **Plan mode** reads, searches, and explores without modifying source files; because it is an enforced permission mode (not advisory), edits stay blocked until you approve a plan.<sup>[2]</sup><sup>[3]</sup>
- Use plan mode to map flows and compare change points across multiple entry points; alternatives fail:
  - Random reading has no stopping point.
  - Chasing test failures assumes complete test coverage.
  - Single-module sessions hide cross-cutting behavior.
- Select filename-defined file sets with path patterns (e.g., `**/routes/*.ts`); content search misses files lacking the keyword.

## Six Permission Modes by Who Decides Uncovered Actions

A mode sets the session baseline by defining who decides uncovered actions:<sup>[3]</sup>

| Mode | Runs with no prompt | Who decides the rest |
|---|---|---|
| `default`, labelled Manual | Reads | A person, at a prompt |
| `acceptEdits` | Reads, file edits, common filesystem commands such as `mkdir` and `mv` | A person, at a prompt |
| `plan` | Reads, plus classifier-approved commands where auto mode is available | A person, and edits wait for an approved plan |
| `auto` | Whatever a classifier model clears | A second model, reviewing each action before it runs |
| `dontAsk` | Only pre-approved tools | Nobody: anything that would prompt is denied |
| `bypassPermissions` | Everything | Nobody, which is why it belongs in a container |

- **Deny rules** apply in every mode (even `bypassPermissions`); **Allow rules** have no effect in `bypassPermissions` since everything is already allowed unless denied.
- Writes to protected paths (`.git`, `.claude`) are never auto-approved outside `bypassPermissions`.<sup>[3]</sup>
- Widening a mode to stop prompt fatigue is an anti-pattern: match **blast radius** and close risky actions with project- or organization-level deny rules.

## Configuration Scope by Audience and Precedence

Precedence across four files plus organization deployments (highest to lowest):

1. **Managed settings**: Org-deployed; cannot be overridden below.
2. **Command-line flags**: Single-run overrides.
3. `.claude/settings.local.json`: Personal per-project exceptions.
4. `.claude/settings.json`: Committed to the repo for everyone on the project (versioned, code-reviewed, inherited on clone).
5. `~/.claude/settings.json`: Personal defaults across local projects only.

- List keys (e.g., `permissions.allow`) merge across files instead of replacing.<sup>[4]</sup>
- Put shared team settings in committed `.claude/settings.json`; avoid storing team decisions in environment variables (unreviewed, unversioned, single-machine) or treating wikis/pasted preambles as config (never loaded by Claude Code).

## `CLAUDE.md` Layers Additively Across Scopes

- `CLAUDE.md` loads at session start<sup>[5]</sup> from project (`./CLAUDE.md`, `./.claude/CLAUDE.md`), user (`~/.claude/CLAUDE.md`), and organization (managed policy) scopes.<sup>[6]</sup> Run `/init` to draft a starter file from the repo.<sup>[7]</sup>
- Discovered files combine from broadest scope to working directory without overriding.<sup>[5]</sup>
- Declare global standards once at the wide scope and keep repo files repo-specific (copying blocks across repos drifts; central pages still need manual pointers).
- Keep `CLAUDE.md` near `200` lines (large files hurt adherence); move narrower guidance to `.claude/rules/` with a `paths` glob (e.g., `db/**`) to load only on matching reads.
- `CLAUDE.md` provides context, not enforcement; unconditionally blocking actions requires a hook (chapters 13 and 21).<sup>[5]</sup>

## Five Components by Loading Time and Context Isolation

| Component | Where it lives | When it enters context |
|---|---|---|
| Rules | `.claude/rules/*.md` | Every session, or only when a `paths` glob matches a file being read |
| Skills | `.claude/skills/<name>/SKILL.md`, or under `~/.claude` | Descriptions at startup, the body when Claude judges it relevant or somebody types `/name` |
| Commands | `.claude/commands/*.md` | On invocation, by typing `/name` |
| Subagents | `.claude/agents/*.md`, or under `~/.claude` | A separate context window, on delegation |
| Agent memory | `~/.claude/projects/<project>/memory/` | The `MEMORY.md` index every session, capped at `200` lines or 25KB; topic files on demand |

- A **skill** is a directory<sup>[8]</sup> bundling instructions and support scripts (e.g., deploy checklist + validation script) while keeping its body out of context until used—unlike context files (always loaded, no script home) or libraries (for app code, not Claude Code).
- Command files still work; skills are their successor.<sup>[6]</sup>
- **Subagents** use isolated context windows and dedicated tool access, returning a summary to keep the main conversation clean.<sup>[9]</sup>
- **Agent memory** is written by Claude for itself, stays local to one machine, and shares nothing with the team.<sup>[5]</sup>

## Enforce Unattended Output Shapes with Schemas

- Pass `-p` (formerly **headless mode**<sup>[6]</sup>) to run one prompt and exit.
- `--output-format` selects plain text (default), structured JSON, or `stream-json` (newline-delimited tokens with `--verbose` and `--include-partial-messages`).
- Pair JSON output with `--json-schema` to check the schema at startup and return guaranteed fields (e.g., `file`, `line`, `message` for inline review comments) in `structured_output`.<sup>[10]</sup>
- Parsing prose instead of enforcing a contract is an **anti-pattern**: prompt wording still leaks extra text like `"Here is your JSON:"`, Markdown regexes break on formatting shifts, and cleanup passes run unconstrained generation.
- For unattended `-p` runs: pass an unattended mode like `dontAsk` (since `-p` starts in Manual mode on every plan)<sup>[3]</sup>, and pass `--bare` to skip auto-discovery of hooks, skills, commands, subagents, plugins, MCP servers, memory, and context files for clean-machine consistency.<sup>[10]</sup>

## Place Human Gates by Mistake Cost and Reversibility

Modes set the session default; gates pull specific actions out for review by cost and reversibility:

- **Easily reversible (edits inside the working directory)**: Undo with a checkpoint or diff; gating adds unnecessary friction.
- **Reversible only with another action (destructive shell commands or writes outside the working directory, e.g., deleting records or editing system files)**: Pause by default and enforce with a deny rule.
- **Irreversible actions (sending messages, deploying, or force-pushing)**: Require final human approval; agent self-review is input, not a substitute.

## How Wrong Answers Are Built on This Material

Four trap patterns cover almost every wrong exam option:

- **Convenience treated as a requirement.** Picks a mode solely to avoid interruptions without weighing risk; valid only when the scenario explicitly calls the work low-stakes and reversible.
- **Local or manual state offered as shared configuration.** Machine-local environment variables, pasted prompt preambles, wikis, or spreadsheets hold content, but none arrives with a checkout or loads automatically during a session.
- **Duplication chosen over an existing scope.** Copies or links a shared standard across repositories instead of using context layering, which already combines general and local rules across both scopes.
- **Output shape requested instead of enforced.** Stronger wording, cleverer parsing, or a second cleanup pass all leave downstream consumers relying on unguaranteed formatting.

Match your answer to what the scenario does, not the surrounding story.

| When the scenario says | The answer is usually | The trap is usually |
|---|---|---|
| Configuration must be identical for everyone working on a repository | Committed, versioned project settings file | Per-machine environment variables or a manual document |
| Standards apply everywhere, with extra rules in some repositories | General rules once at wide scope; local rules in local files | Copying into each repository or linking to a page |
| A downstream program consumes the run's output | Enforce shape at interface (`--json-schema`) and validate on receipt | Firmer instruction, Markdown regex, or cleanup pass |
| Edits keep landing at the wrong place in unfamiliar code | Map flows and compare change points before editing | More reading, test-driven iteration, or one narrow session per module |
| A team procedure carries instructions plus support scripts | Skill directory discovered and loaded on demand | Inlining into context file or shipping as a library |
| Action is hard to undo or reaches beyond the repository | Pause for a human, backed by a deny rule | Mode carried over from a previous task |
| Job runs unattended and must behave identically on every machine | Pre-approved tools, `dontAsk` mode, and a fixed output shape | Default mode assuming someone is at a prompt |

**Fresh-clone check:** Before comparing options, ask what a fresh clone on an unconfigured machine would inherit.

## What to Remember

- **Standing grant:** A permission or setting saved once in a file and inherited automatically by later sessions without re-asking (permission modes, settings files, context files, allow rules). Exam scenarios test standing grants applied to unintended work.
- **Permission modes (6):** `default` (labeled Manual; auto-approves reads only), `acceptEdits` (auto-approves edits and filesystem commands), `plan` (blocks edits until a plan is approved), `auto` (uses a classifier to review each action), `dontAsk` (runs pre-approved tools only; never waits for input), and `bypassPermissions` (isolated containers only). Deny rules apply in every mode; allow rules have no effect in `bypassPermissions`.
- **Settings precedence** (highest to lowest): managed settings > command-line flags > project-local file > committed project file > user settings (home directory). List keys such as `permissions.allow` merge across files instead of overriding.
- **Scope follows audience:** Team-wide rules belong in the committed project file (version-controlled, reviewed, present in every fresh clone), not per-machine variables or separate docs.
- **Context files:** Combine from broadest to narrowest scope without overriding. Declare cross-repository standards once at the wider scope and keep each repository's file focused on local rules (copying or linking across repos causes drift).
- **`CLAUDE.md` vs. hooks:** `CLAUDE.md` provides context, not hard enforcement—put strict prohibitions in a hook. Keep `CLAUDE.md` around `200` lines; move narrow guidance into `.claude/rules/` using a `paths` glob.
- **Component loading:** **Rules** load every session or on a matching file path; **skills** are directories bundling scripts whose main body loads on demand; **commands** run when typed; **subagents** get their own context window and tool permissions; **agent memory** is written by Claude, stored per repository, and stays local to your machine.
- **Unattended runs (`-p`):** `-p` (formerly headless mode) runs a single prompt and exits; `stream-json` streams events live; `--json-schema` enforces output shape (prompting alone gives inconsistent results) and returns validated JSON in `structured_output`. `-p` always starts in Manual mode regardless of plan; `--bare` skips discovery of hooks, skills, commands, subagents, plugins, MCP servers, memory, and context files.
- **Place human gates by reversibility:** Checkpoint/diff-reversible → no gate; reversible only via another action → pause + deny rule; irreversible → human reviewer. Treat the agent's own review as input to that decision, never the decision itself.

## Endnotes for this chapter

1. Claude works through a task in three blended phases—gathering context, taking action, and verifying results—while chaining tool calls and adjusting its approach until done. Anthropic, *How Claude Code works* (Claude Code Docs, accessed 2026-09-09), [https://code.claude.com/docs/en/how-claude-code-works](https://code.claude.com/docs/en/how-claude-code-works)

2. Covers the recommended four-phase workflow (explore in plan mode, ask for a detailed implementation plan, implement after approval, and commit) and notes that planning helps most when the approach is uncertain, the change spans multiple files, or the code is unfamiliar. Anthropic, *Best practices for Claude Code* (Claude Code Docs, accessed 2026-09-09), [https://code.claude.com/docs/en/best-practices](https://code.claude.com/docs/en/best-practices)

3. Describes the available permission modes and what each runs without prompting: `default` (labeled Manual in the CLI, extensions, and desktop app); `plan` mode blocking edits until a plan is approved; the auto-mode classifier reviewing actions before they run; `dontAsk` auto-denying any call that would prompt so the session never waits for input; and `bypassPermissions` restricted to isolated containers and VMs. Also covers deny rules blocking actions in every mode (including `bypassPermissions`, where allow rules have no effect), protected paths whose writes are never auto-approved outside `bypassPermissions`, and `default` being the starting permission mode for `-p` runs. Anthropic, *Choose a permission mode* (Claude Code Docs, accessed 2026-09-09), [https://code.claude.com/docs/en/permission-modes](https://code.claude.com/docs/en/permission-modes)

4. Details the four settings files and their scopes (a committed project file reaches teammates' clones and cloud sessions, while user and local files stay on one machine), the precedence order (managed settings, command-line arguments, project-local, shared project, and user settings), and list keys like `permissions.allow` merging across files instead of overriding. Anthropic, *Claude Code settings* (Claude Code Docs, accessed 2026-09-09), [https://code.claude.com/docs/en/settings](https://code.claude.com/docs/en/settings)

5. Explains how CLAUDE.md files load at the start of every session as context rather than enforced rules (with a `PreToolUse` hook used to hard-block actions), project locations (`./CLAUDE.md` and `./.claude/CLAUDE.md`), and how all discovered files concatenate from the filesystem root down to the working directory without overriding each other. Also covers keeping files under `200` lines to preserve context and adherence, scoping modular files in `.claude/rules/` with a `paths` glob so they load only when matching files are read, and machine-local auto memory stored per repository under `~/.claude/projects/` (loading the first `200` lines or 25KB of `MEMORY.md` at startup and reading topic files on demand). Anthropic, *How Claude remembers your project* (Claude Code Docs, accessed 2026-09-09), [https://code.claude.com/docs/en/memory](https://code.claude.com/docs/en/memory)

6. Defines the core components and features: CLAUDE.md (at project scope, user scope in `~/.claude/CLAUDE.md`, or managed policy), rules (modular files in `.claude/rules/`), commands (invoked with `/name` from `.claude/commands/`, with skills recommended instead), skills (`SKILL.md` files loaded automatically when relevant or invoked directly), subagents (running in their own context window with separate tool access and permissions), sessions (tied to a directory with transcripts under `~/.claude/projects/`), non-interactive mode (invoked with `-p`, formerly headless mode), and bare mode (starting without hooks, skills, custom commands, subagents, plugins, MCP servers, auto memory, or CLAUDE.md). Anthropic, *Glossary* (Claude Code Docs, accessed 2026-09-09), [https://code.claude.com/docs/en/glossary](https://code.claude.com/docs/en/glossary)

7. Documents how `/init` initializes a project with a generated CLAUDE.md guide. Anthropic, *Commands* (Claude Code Docs, accessed 2026-09-09), [https://code.claude.com/docs/en/commands](https://code.claude.com/docs/en/commands)

8. Describes skills as directories containing `SKILL.md` plus optional supporting files and bundled scripts, discovered in `.claude/skills/` (project) and `~/.claude/skills/` (personal), where the body loads only when used so reference material adds almost no overhead until needed. Anthropic, *Extend Claude with skills* (Claude Code Docs, accessed 2026-09-09), [https://code.claude.com/docs/en/skills](https://code.claude.com/docs/en/skills)

9. Covers how subagents keep exploration out of the main conversation to save context, restrict tool access to enforce constraints, and live in `.claude/agents/` (for a single project) or `~/.claude/agents/` (for all projects on a machine). Anthropic, *Create custom subagents* (Claude Code Docs, accessed 2026-09-09), [https://code.claude.com/docs/en/sub-agents](https://code.claude.com/docs/en/sub-agents)

10. Details non-interactive runs with `-p`: `--output-format` options (`text`, `json`, and `stream-json`, where `stream-json` emits newline-delimited JSON and pairs with `--verbose` and `--include-partial-messages` to stream tokens as they generate); combining `--output-format json` with `--json-schema` to return validated results in `structured_output` (rejecting invalid schemas at startup); and `--bare` skipping auto-discovery of hooks, skills, custom commands, subagents, plugins, MCP servers, auto memory, and CLAUDE.md so runs behave consistently across machines. Anthropic, *Run Claude Code programmatically* (Claude Code Docs, accessed 2026-09-09), [https://code.claude.com/docs/en/headless](https://code.claude.com/docs/en/headless)
