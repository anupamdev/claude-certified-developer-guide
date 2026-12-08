# Chapter 18: An Unpinned Version Is an Untracked Change

**Summary**: Every input shaping system output—model IDs, prompts, plugin dependencies, and configuration—must be pinned to an explicit, tracked value. Unpinned inputs create silent drift with no audit trail and no rollback target.

## Unattributable Changes

- **unattributable window**: The span between the last reproducible state and a broken state filled with unwritten changes—leaving no commit history, change order, or rollback target.
- **Silent regression sources**: A downstream parser can break (e.g., output starts prepending `"Here is your JSON:"` before the data) despite zero logged releases when changes happen via:
  - Direct edits to the system prompt on the live service.
  - Auto-updating plugins pulling new marketplace releases.
  - API calls using convenience model pointers that switch snapshots on the provider's schedule.

| What moves | How it moves with no commit behind it | What holding it still looks like |
|---|---|---|
| The model | A convenience pointer resolves to a newer snapshot | The canonical identifier, in a tracked file |
| The prompt | An edit made directly where the running system reads it | A named version, reviewed, with the previous one kept |
| A plugin | Auto-update pulls the marketplace's newest release | A declared range, resolved from a tag |
| Team configuration | The file exists on one machine and nowhere else | Committed beside the code it governs |
| The measurement | The test set stays fixed while live traffic shifts | A dated set, rebuilt from current traffic |

## Canonical Model IDs vs. Convenience Pointers

- **pinned version**: Every Claude model ID identifies a fixed snapshot whose underlying weights stay constant for the lifetime of that ID.<sup>[1]</sup>
- **canonical ID**: Starting with the 4.6 generation, model IDs omit the date; this dateless ID names one fixed snapshot never updated in place (newer versions get new IDs).
  - **Misconception / exam trap**: Do not assume a dateless ID routes to the latest or best-performing version.
- **Earlier models**: Carry a snapshot date in their ID, alongside shorter Claude API aliases that point to the most recent dated snapshot for their minor version.<sup>[1]</sup>
- **Pinning rules**:
  - Always use the canonical identifier from the documentation, never shorter aliases (which advance automatically).
  - Check current naming conventions on the model documentation page rather than relying on memory, as the format has changed once.
  - Keep the previous pinned ID available; without it, unexpected output shifts (e.g., prose breaking a strict parser) force emergency parser hotfixes instead of a clean rollback.
- **Two limits of model pinning**:
  - **Serving infrastructure still changes**: Weights stay fixed, but routing, safety classifiers, and sampling logic can update and cause minor behavioral differences—pair pinning with ongoing measurement.<sup>[1]</sup>
  - **Pinned IDs still expire**: Every model ID has a deprecation and retirement schedule;<sup>[1]</sup> partner-operated platforms set their own dates, so one model can have different lifecycle statuses by platform<sup>[2]</sup> (migration is covered in Chapter 17).
- **convenience pointer in production** (anti-pattern): Easy to type on day one, but leaves no recorded prior snapshot to roll back to when output format shifts.

## Prompt Versioning and Rollout

- **Why version prompts** (building on Chapter 17 storage/checks): A version name gives an incident timeline the exact text under investigation and gives a rollback a clear destination.
- **Promotion workflow**: Roll out new prompt versions like models—run against a portion of traffic, score against the current baseline using an evaluation set (Chapter 19) as a release gate, and promote or revert based on that score.
- **Grading methods** (define specific, measurable criteria first; each trades speed for nuance):<sup>[3]</sup>
  - **Code-based grading**: Fastest and most reliable (e.g., checking valid JSON or required fields).
  - **Model-based grading**: Flexible for nuanced checks once reliability is tested.
  - **Human grading**: Most flexible and slowest.
- **Multi-consumer risk**: Shared prompts serve consumers with distinct expectations (e.g., one expects bullet points while another parses key-value lines). Three half-measures fail to close this gap:
  - **Notifying downstream owners**: Calendar notice does not verify how a change affects downstream systems.
  - **Passing staging alone**: Exercises only cases staging covers and misses the rest.
  - **Shipping by consumer**: Gradual per-consumer rollout leaves one application running two prompt versions at once, creating a second unattributable difference.
- **unversioned prompt** (anti-pattern): Identifiable whenever a team has the current prompt text but cannot produce the previous version.

## Configuration Surfaces, Scope, and Precedence

Put each setting in the file that reaches the exact group of people who need it:

| File | What it carries | Who it reaches |
|---|---|---|
| `./CLAUDE.md` or `./.claude/CLAUDE.md` | Standing instructions for the project | Everyone who clones it, through version control |
| `CLAUDE.local.md` | Instructions for one person's own copy | One machine, kept out of commits |
| `.claude/settings.json` | Permissions, hooks, telemetry, enabled plugins | Teammates and cloud sessions, once committed |
| `.claude/settings.local.json` | One person's exceptions in one project | One machine, excluded from commits automatically |
| `.mcp.json` in the project root | Servers the project needs in order to work | Everyone who clones the project |
| `managed-settings.json` and its console equivalent | Organisation policy | Every machine the organisation deploys it to |

- **Enforced boundaries**:
  - `.claude/settings.json` reaches teammates and cloud sessions only once committed; `.claude/settings.local.json` is added to global git excludes automatically the first time Claude Code writes it.<sup>[4]</sup>
  - `./CLAUDE.md` travels via git—keep shared standards there, not personal preferences.<sup>[5]</sup>
  - **MCP server scopes**: Out of the three scopes, only `.mcp.json` in the repository root reaches others; local and user scopes both write to `~/.claude.json`.<sup>[6]</sup>
  - **Organization policy**: Goes to a system path on every machine.<sup>[7]</sup>
- **Precedence order** (highest to lowest when keys collide):
  1. Managed settings
  2. Command-line arguments
  3. Project local
  4. Shared project
  5. User settings
- **List merging**: List keys (e.g., permission arrays) merge across files—each file adds entries rather than replacing another file's entries.<sup>[4]</sup>
- **Parking a shared dependency in personal configuration** (anti-pattern): Registering a required MCP server at user scope works on one laptop but exists nowhere for the team. Avoid these flawed workarounds:
  - **Manual README setup**: Correctness depends on every teammate following steps identically.
  - **Syncing personal files**: Cross-machine copy scripts add fragile maintenance.
  - **The reverse mistake**: Committing an unrequested personal experiment to the shared project file forces it onto everyone.
- **Instruction file limit**: `CLAUDE.md` loads into the context window at the start of every session as *context*, not enforced configuration—it guides Claude but guarantees nothing.<sup>[5]</sup>

## Constrain Plugin Dependencies Instead of Tracking Latest

- **Default behavior:** Plugin dependencies track the latest available release, letting upstream updates change behavior with no warning or action.<sup>[8]</sup>
- **Declared version constraint:** Holds a dependency within a tested range until the team chooses to upgrade (exam questions often describe these mechanics without naming exact fields):
  - **Location:** Declare constraints in the `dependencies` array of `.claude-plugin/plugin.json`.
  - **Resolution:** Matches repository git tags formatted as `{plugin-name}--v{version}` (e.g., `my-plugin--v1.2.0`).
  - **Overlapping constraints:** Intersects ranges across installed plugins and selects the highest version satisfying all, keeping auto-update within the safe range.<sup>[8]</sup>
  - **Enabling plugins:** Controlled by `enabledPlugins` (keyed by plugin name and marketplace) in any settings file.<sup>[9]</sup>
- **Missing version record symptoms** (fix must create the record):
  - **No root cause:** Cannot identify where a regression originated.
  - **No stability:** Cannot hold a working version steady.
  - **No rollback:** Nothing recorded to revert to.
- **Anti-pattern — Mistaking an upgrade schedule for a version record:** Monthly upgrades to the newest release increase unattributed changes while recording nothing; waiting for author breaking-change announcements leaves your version record in someone else's hands.

## Declare Intentional Environment Differences

Development, staging, and production intentionally run different model IDs, prompt versions, and plugin sets (e.g., staging tests pre-production changes). Without a declared list, intentional differences look identical to **drift**.

- **Rule:** Maintain one tracked location using the same keys per environment so side-by-side comparison immediately separates declared differences from **drift**.
- **Fixes that backfire:**
  - **Standardizing every environment:** Eliminates needed differences and defeats staging.
  - **Unpinning versions until environments agree:** Removes a needed control and pushes behavior changes outside commit history.
  - **Moving configuration into application code:** Ties config updates to code releases despite unrelated schedules.

## Restoring Measurability Comes Before Improving Anything

In a common exam scenario, a live feature has prompts edited in place, an untouched **evaluation set** from launch, and an unpinned **model identifier**. Do not upgrade the model first: changing an unmeasured system leaves no baseline to determine whether the new model helped, hurt, or had no effect.

```
1  Pin the moving inputs      canonical model ID, plugin ranges, configuration in one tracked place
2  Give the prompts as they stand a version, whatever anyone thinks of the wording
3  Rebuild the measurement from recent production traffic rather than from the launch assumptions
4  Change one thing, and compare it against what steps 2 and 3 recorded
```

- **Trap — Rewriting prompts right away (Step 2):** Messy prompts encode accumulated behavior from undocumented edits; rewriting from scratch erases that behavior and destroys the baseline.
- **Trap — Deleting the stale evaluation set (Step 3):** Removing an outdated check without replacement leaves zero measurement; rebuild the **evaluation set** from recent production traffic rather than launch assumptions.

## How Wrong Answers Are Built on This Material

- **A routine offered instead of a record:** Proposes a human habit (setup guide, monthly upgrade schedule, promise to announce breaking changes, manual changelog) instead of a tracked value; fails if skipped and records no comparable states. *Test:* What can you look up six weeks later, and where?
- **Removing a control to silence the symptom:** Unpins versions so environments match, deletes a stale evaluation set, or drops a broken component—stopping the complaint while destroying traceability. *Test:* Does this leave fewer declared variables?
- **Communication used in place of impact assessment:** Notifies downstream owners, books a release window, stages a rollout, or defers unchecked consumers before checking what the change does. *Test:* Does this show the change's effect, or only when it ships?
- **Trying to improve the system before a baseline exists:** Upgrades the model, rewrites prompts, or adds features to an unmeasured system first. *Test:* What baseline would you compare the new result against?

| When the scenario says | The answer is usually | The trap is usually |
|---|---|---|
| Something regressed and several things moved since the last good state | Make versions explicit and pinnable so you can attribute and reverse the change | Upgrading more often, or removing the component that broke |
| Configuration a whole team depends on lives on one person's machine | Move it into the project file that travels with the repository | A documented manual setup step, or a copy in each personal file |
| A personal experiment sits beside a shared requirement in one place | Split them by reach: put the shared setting in the project and keep the experiment with the user | Merging them, or syncing personal files between machines |
| Prompts were edited in place and the evaluation set predates current traffic | Pin the inputs and capture current behavior before changing anything | Upgrading first, rewriting the prompts, or deleting the old set |
| Each environment runs a different model, prompt, and plugin set | Consolidate into tracked configuration that keeps the differences declared | Making the environments identical, or unpinning versions so they agree |
| A prompt change has several downstream consumers | Assess the effect on each consumer first, then coordinate based on what you find | Announcing the change, or treating a clean staging run as the assessment |
| A dependency changed overnight and nothing in the repository moved | A declared version range resolved from a tag | Trusting release notes to arrive before the breakage does |
| Instruction and settings files are set up for a new project | Version them with the code they govern, and review them on the same terms | Duplicating them per environment, or keeping them in a separate repository |

**Final check:** Reject any option that only asks people to be careful; if nothing is recorded, you have nothing to look up six weeks later.

## What to Remember

- **Unattributable window**: Gap between the last reproducible state and the current state holding unrecorded changes; keep it empty to trace regressions quickly.
- **Undeclared variable**: Unpinned input shaping output. Five commonly drift: model identifier, prompt text, plugin versions, team configuration, and the evaluation set as live traffic changes.
- **Claude model ID**: Points to a pinned version constant for that ID's life. From 4.6+, the dateless ID is canonical (one fixed snapshot; updates ship under a new ID). Earlier models embed a snapshot date in the full ID, while shorter API aliases auto-advance to that minor version's newest snapshot.
- **Pinning**: Fixes model weights per ID, but routing, safety classifiers, and sampling logic can still change—shifting behavioral output even with the same model ID.
- **Retirement schedule**: Each model ID has its own retirement schedule, and partner platforms set independent dates; pinning is time-bound, so lifecycle status varies by platform.
- **Previous pinned identifier**: Always keep it ready so regressions roll back simply instead of forcing an emergency hotfix.
- **Versioning prompts**: Gives incident timelines concrete pointers and rollbacks clear targets; promote prompts by baseline score, not wording quality.
- **Shared prompt**: Each consumer has distinct expectations. Test impact on every consumer (announcements, scheduled rollouts, or staging do not replace this); shipping to only some consumers leaves one application running two prompt versions at once.
- **Scope follows reach**:
  - Committed project instructions and `.claude/settings.json`: shared with teammates.
  - `CLAUDE.local.md` and `.claude/settings.local.json`: single machine only.
  - `.mcp.json` (repo root): project-required MCP servers.
  - `~/.claude.json`: user-scope servers (you only).
- **Settings precedence** (highest → lowest): managed > command line > project local > shared project > user. Single values: highest level wins (e.g., project local overrides shared project); list keys: merge across files.
- **Instruction files**: Load as context, not enforced configuration—rules like `"never run X"` in `CLAUDE.md` guide Claude without guaranteeing compliance; use a different mechanism for hard guarantees.
- **Plugin dependency**: Tracks latest release by default (upstream tags shift behavior without a repo commit); add a `plugin.json` version constraint resolved against `{plugin-name}--v{version}` tags—multiple constraints intersect to select the highest satisfying version.
- **No recorded version**: Breaks three things at once—attributing regressions, retaining the working version, and rolling back; a scheduled upgrade cadence records nothing and speeds up unattributed change.
- **Environments differ on purpose**: Consolidate settings into tracked configuration declaring each difference—never force identical environments, unpin versions to match, or hardcode config in app code (forces a full code release per change).
- **Untracked system**: Restore measurability first—pin inputs, version current prompts as-is, and rebuild the evaluation set from recent traffic; never rewrite prompts right away (discards learned behavior) or delete the stale evaluation set (leaves no baseline).

## Endnotes for this chapter

1. Every Claude model ID points to a pinned version of the model, and that underlying model never changes during the ID's lifetime. Starting with Claude 4.6, model IDs use a dateless format. That dateless ID is the canonical model ID for the release and maps to a single fixed snapshot whose weights and configuration Anthropic does not update; any updated version ships under a new model ID. Anthropic explicitly notes that treating dateless IDs as evergreen pointers to the latest or best-performing version is a common misconception. Earlier models (before 4.6) include a snapshot date in the ID and, on the Claude API, also offer shorter aliases that point to the newest dated snapshot for that minor version. Every model ID—dated or dateless—has its own deprecation and retirement schedule. While a model's weights stay fixed for a given ID, the serving infrastructure around it (such as the request router, safety classifiers, and sampling logic) can change, which occasionally causes minor differences in observable behavior even when the ID and weights stay the same. Anthropic, *Model IDs and versioning* (Claude Platform Docs, accessed 2026-09-09), [https://platform.claude.com/docs/en/about-claude/models/model-ids-and-versions](https://platform.claude.com/docs/en/about-claude/models/model-ids-and-versions)

2. Anthropic's published retirement dates apply only to Anthropic-operated platforms. Partner-operated platforms set their own retirement schedules, so a model's lifecycle status and dates can differ there. Anthropic, *Model deprecations* (Claude Platform Docs, accessed 2026-09-09), [https://platform.claude.com/docs/en/about-claude/model-deprecations](https://platform.claude.com/docs/en/about-claude/model-deprecations)

3. Success criteria should be specific and measurable, relying on quantitative metrics or well-defined qualitative scales. Each grading method involves a trade-off: code-based grading is the fastest, most reliable, and easiest to scale, though it lacks nuance for complex judgments; LLM-based grading is fast, flexible, and scalable for complex judgments as long as you test its reliability before scaling; and human grading offers the highest quality and flexibility, but is slow and expensive. Anthropic, *Define success criteria and build evaluations* (Claude Platform Docs, accessed 2026-09-09), [https://platform.claude.com/docs/en/test-and-evaluate/develop-tests](https://platform.claude.com/docs/en/test-and-evaluate/develop-tests)

4. A project's `.claude/settings.json` only reaches a teammate's clone or a cloud session if you commit it to version control. Doing so gives everyone who clones the repository the same permissions, hooks, telemetry, and plugins. By contrast, `.claude/settings.local.json` stores one person's settings for that project and is automatically added to the user's global git excludes the first time Claude Code writes it. When the same key appears in multiple places, Claude Code picks the value from the highest-priority level that defines it, in this order: managed settings, command-line arguments, project local settings, shared project settings, and user settings. List keys like `permissions.allow` are merged across files rather than one file overwriting another. Anthropic, *Claude Code settings* (Claude Code Docs, accessed 2026-09-09), [https://code.claude.com/docs/en/settings](https://code.claude.com/docs/en/settings)

5. CLAUDE.md files give Claude persistent instructions and load into the context window at the start of every session. Claude treats them as context rather than strictly enforced configuration. A project CLAUDE.md lives in either `./CLAUDE.md` or `./.claude/CLAUDE.md`, holds instructions that apply to anyone working on the project, and is shared with the team through version control, so it should carry project-level standards rather than personal preferences. A `CLAUDE.local.md` file at the project root loads alongside CLAUDE.md and works the same way, except it is for personal use and should be added to `.gitignore` so it is not committed. Anthropic, *How Claude remembers your project* (Claude Code Docs, accessed 2026-09-09), [https://code.claude.com/docs/en/memory](https://code.claude.com/docs/en/memory)

6. MCP servers can be registered at three scopes: `local` (stored in `~/.claude.json` under the current project's entry and available only to you in that project), `project` (stored in `.mcp.json` at the project root and available to everyone who clones the project), and `user` (stored under the top-level `mcpServers` key in `~/.claude.json` and available only to you across all projects). `.mcp.json` is the file most worth writing by hand because it gets checked into the repository. Anthropic, *Connect to MCP servers* (Claude Code Docs, accessed 2026-09-09), [https://code.claude.com/docs/en/mcp-quickstart](https://code.claude.com/docs/en/mcp-quickstart)

7. Organizations deploy managed settings in one of three ways: as a `managed-settings.json` file placed in the system directory for each operating system, as an MDM policy, or as server-managed settings from the claude.ai console. Anthropic, *Deploy managed settings* (Claude Code Docs, accessed 2026-09-09), [https://code.claude.com/docs/en/managed-settings](https://code.claude.com/docs/en/managed-settings)

8. By default, a plugin dependency tracks the latest available version, meaning an upstream release can change what your plugin relies on without warning. Version constraints let you pin a dependency to a tested version range until you choose to upgrade. Dependencies go in the `dependencies` array of a plugin's `.claude-plugin/plugin.json`, and Claude Code resolves version constraints against git tags on the dependency's repository (each release tagged as `{plugin-name}--v{version}`). If multiple installed plugins set constraints on the same dependency, Claude Code intersects their ranges and picks the highest version that satisfies all of them—and auto-update fetches that highest matching tag rather than the marketplace's latest version. Anthropic, *Constrain plugin dependency versions* (Claude Code Docs, accessed 2026-09-09), [https://code.claude.com/docs/en/plugin-dependencies](https://code.claude.com/docs/en/plugin-dependencies)

9. The `enabledPlugins` setting turns individual plugins on or off using `plugin-name@marketplace-name` keys, and you can set it in any settings file. Anthropic, *Claude Code settings reference* (Claude Code Docs, accessed 2026-09-09), [https://code.claude.com/docs/en/settings-reference](https://code.claude.com/docs/en/settings-reference)
