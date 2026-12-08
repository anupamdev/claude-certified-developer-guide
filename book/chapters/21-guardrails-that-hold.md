# Chapter 21: A Rule in a Prompt Is Not Enforcement

**Summary**: *A control only counts as a guardrail if it still holds after the model makes the wrong choice—verified by two questions: does it need model cooperation, and does it run before the action takes effect? Hooks, permission rules, identity scope, and OS-level isolation pass both tests. A rule written into a prompt or context file fails both.*

## Prompt Rules Lack a Point of Refusal

- **Runtime vs. model enforcement:** Claude Code enforces permission rules, not the model; prompt or context-file rules (e.g., "write only to `output/`") only shape what Claude tries to do without changing what the runtime allows.<sup>[1]</sup>
- **Competing instructions:** Prompts are weighed against other instructions at runtime, so another instruction can win silently without throwing an error.
- **Point of refusal:** A control is only advice unless a step outside the model can stop the action before execution.

## Two Questions Sort Every Control

- **Threat model baseline:** Assume the model has already made the wrong decision—Anthropic's threat model groups planted instructions and ordinary mistakes together.<sup>[4]</sup>
- **Two-question test:** Verify every control with two questions: (1) does it need the model to cooperate, and (2) does it run before the effect lands?

| Control | Needs cooperation | Runs before the effect | What it produces on a steered run |
|---|---|---|---|
| A rule in the standing instruction or context file | Yes | Not applicable | Intent, with nothing underneath to block it |
| The model asked to confirm its own proposal | Yes | Yes | A second opinion from the same model |
| A `PreToolUse` hook | No | Yes | A block, and a reason sent back to the model |
| A permission deny rule | No | Yes | A block enforced by settings |
| The scope of the identity the agent acts as | No | Yes | An operation the agent could never reach |
| OS-level sandboxing around the process | No | Yes | A hard limit that works even without a specific rule |
| A `PostToolUse` hook, or an audit record | No | No | Evidence of what already happened |

- **Non-independent controls:** Only the bottom five rows are real layers; in the top two, the guarded process does its own guarding without adding independence.
- **Explicit blockers:** `PreToolUse` hooks and permission deny rules stop actions explicitly through separate routes.
- **Hard boundaries:** Identity scope and OS-level sandboxing make dangerous actions unreachable or bounded.
- **Audit records:** `PostToolUse` hooks and audit records provide auditing evidence, not prevention.

## Real Layers Must Fail Independently

- **Three independent control points:** Effective layering places controls at (1) what reaches the model, (2) what the model produces, and (3) what a privileged action is allowed to do.
- **Screening vs. hard limits:** Screening (Chapter 20) is probabilistic—it lowers failure rates without guaranteeing a hard floor—while hard limits cap damage when screening misses; Anthropic's hardening guidance combines isolation, network restrictions, filesystem controls, and proxy validation rather than choosing between them.<sup>[4]</sup>
- **Single point of failure (anti-pattern):** Stacking a refusal instruction, a self-check reminder, and a summary prompt creates three checks read by the same model, all defeated together by one prompt injection.
- **Independence test:** If a single failure can disable two controls at once, your count of independent layers is wrong.

## Identity Scope Caps Steered Actions

- **Scope:** Restrict the agent to only the capabilities its specific task requires—a capability never granted cannot be reached, turning an unrestricted write incident into a denied call and a log line.<sup>[4]</sup>

| What you write | What it does to the capability | What can widen it |
|---|---|---|
| A rule in the prompt or the context file | Nothing at all | Any competing sentence weighed against it |
| A scoped deny rule such as one naming a command pattern | Leaves the tool present, blocks matching calls | Nothing below the scope it sits in |
| A bare tool-name deny rule | Removes the tool from context, so Claude never sees it | Nothing below the scope it sits in |
| A deny rule in managed settings | Same, organisation-wide | Nothing on the machine, command-line flags included |

- **Deny beats allow:** Deny overrides allow at every scope, so a broad deny rule with an allowlist carve-out (e.g., denying all file writes while allowing one folder) still blocks that folder; write a narrow allow rule instead.<sup>[1]</sup>
- **Trust rules:** Granting access requires accepting the **workspace trust dialog** (applies to project allow rules and additional directories), whereas deny and ask rules apply regardless because they only restrict.<sup>[1]</sup>
- **Managed settings:** Rules in **managed settings** cannot be overridden by local settings or command-line flags, and changing permission settings is itself a privileged action.<sup>[1]</sup>
- **Permission gate (not a sandbox):** Claude Code's command parser checks shell commands against permission rules and prompts for approval when a command fails to parse cleanly or matches no allow rule, without analyzing what a target path actually does.<sup>[4]</sup> (Credentials sit one layer further out in Chapter 22.)
- **Sandboxing:** OS-level isolation restricts the filesystem and network reach of shell commands even when a prompt injection bypasses model reasoning, covering paths specific rules missed.<sup>[1]</sup>

## Hook Timing Decides When You Can Stop an Action

- **Execution timing:** Building on hook precedence (Chapter 13), `PostToolUse` runs after a tool succeeds and cannot undo the action.<sup>[2]</sup><sup>[3]</sup>
- **Block + audit requires a hook pair:** Enforce policy and capture compliance records using two separate hooks—session-start checks have no action yet, and session-end sweeps run too late to stop anything:
  - **Block before execution:** Stop a pending tool call in `PreToolUse`.
  - **Record after completion:** Log the true outcome in `PostToolUse` after the call finishes.
- **Deterministic transformations (two documented hooks):**<sup>[3]</sup>
  - **Outbound tool inputs (`PreToolUse`):** Intercept and transform arguments before the tool runs.
  - **Inbound tool results (`PostToolUse`):** Intercept tool output and return a field replacing what the model reads next (e.g., standardize mismatched API date formats in `PostToolUse` instead of prompting the model to remember them).
- **Prompt-based hooks:** Intentionally put a model in the decision seat—valid for judgment calls, an anti-pattern for absolute rules.<sup>[2]</sup>
- **Permission interaction rules:**<sup>[2]</sup>
  - **Hooks run before permission modes:** `PreToolUse` runs before any permission-mode check in every mode; a deny blocks execution even in bypass mode.
  - **Hooks can only tighten permissions:** A hook returning allow cannot override a deny rule.
- **Scoping hooks without weakening them:** Scope hooks to destructive operations and sensitive access to avoid latency on harmless calls—never disable hooks during rework, run the agent less often, or move rules to the prompt.
- **Two limits on targeted hooks:**
  - **Matchers check tool names, not effects:** A matcher targets a tool name, not its side effects (e.g., rewriting a file via shell command bypasses a file-editing tool matcher), so compliance scanning uses a `Stop` hook to inspect the working tree once per turn.<sup>[2]</sup><sup>[3]</sup>
  - **Argument filters fail open:** Argument-level filters skip spawning on irrelevant calls, but they **fail open** when a command cannot be parsed; enforce hard allow/deny rules in the permission system and use argument filters only for best-effort scoping.<sup>[2]</sup>

## How Wrong Answers Are Built on This Material

Wrong options cite real production controls that fail once the model chooses the wrong action.

- **Instruction mistaken for enforcement:** System prompts, context files, refusal policies, and off-limits directory lists only reduce bad attempt frequency; they never restrict what the runtime allows.
- **Recording offered where refusal was available:** Logging, alerting, post-hoc review, and reversal run after execution—valid for evidence alone, wrong when both prevention and an audit record are required.
- **The guarded process asked to guard itself:** Self-confirmation, same-model second passes, and double-check prompts add no independence because the same steered run performs the check.
- **Enforcement traded away while appearing to tune it:** Pausing controls during rework, restricting run schedules, or replacing deterministic checks with prompts removes protection instead of targeting high-consequence actions.

| When the scenario says | The answer is usually | The trap is usually |
|---|---|---|
| Write access to production; independent controls | Scoped credentials, pre-execution deterministic check, pre-dispatch action validation | Options addressed to the guarded model |
| Rule must hold and record must exist whether or not action proceeded | Two events: refuse before call, record after | One check doing both, or session-start/session-end checks |
| Entire safety approach is one screening step or instruction | Independent layers: input, output, privileged action | Objections about transport security, billing, or forgotten instructions |
| Controls fire on every action and the run is slow | Keep on destructive operations and sensitive access; drop the rest | Suspending controls, restricting run times, or moving the rule into a prompt |
| Values must be normalised before the model reasons over them | Convert after tool returns and before result is read | Asking the model to remember formats, or repairing wording afterward |
| Restriction must survive the person it constrains | Managed settings (no local file or flag overrides) | Documented conventions, or rules in user-editable files |

- **Baseline test:** Picture an already-steered run—controls that only make bad attempts rarer belong above the floor as screening, not at the floor as enforcement.

## What to Remember

- A **guardrail** holds when the model errs: verify it needs no model cooperation (else it only reduces mistake frequency) and runs pre-execution (post-action controls only log).
- The **point of refusal** is the external step that stops an action; runtime **permission rules** enforce limits, whereas prompts and context files only shape what the model attempts.
- **Layering** requires three independently failing controls: input screening, output screening, and hard limits on privileged actions; if one failure defeats two controls, they are not separate layers.
- **Least privilege** caps worst-case damage even through unexpected paths; keep allow rules narrow because deny beats allow at every scope with no exceptions.
- A **bare tool-name deny** removes the tool from Claude's context, whereas a **scoped deny** keeps it visible and blocks matching calls; **managed settings** override all local files and CLI flags so users or agents cannot widen permissions.
- Permission rules cover explicitly listed patterns (command matching is a permission gate, not behavior analysis), while **sandboxing** uses OS-level isolation to restrict filesystem and network access for everything else.
- `PreToolUse` blocks calls before execution; `PostToolUse` runs after execution for reporting and cannot undo—a policy check plus compliance log requires separate hooks at both events.
- Hooks only tighten restrictions, never loosen them: a `PreToolUse` deny blocks calls in every permission mode (including bypass mode), and a hook returning allow cannot override a deny rule.
- Focus hooks on destructive operations and sensitive access; matchers target tool names rather than outcomes, so a shell command rewriting a file bypasses hooks matched only to file-editing tools.

## Endnotes for this chapter

1. Claude Code enforces permission rules itself rather than relying on the model. Instructions in a prompt or CLAUDE.md influence what Claude tries to do, but they never change what Claude Code allows; access is controlled through permission rules, a permission mode, or a PreToolUse hook. A deny rule blocks every matching call—even if a narrower allow rule also matches—so deny rules cannot have allowlist exceptions (the same precedence applies between ask and allow). Using a bare tool name in a deny rule removes the tool from Claude's context completely so Claude never sees it, while a scoped rule keeps the tool available and blocks only matching calls. A hook that exits with code 2 stops the tool call before permission rules are evaluated, meaning the block applies even when an allow rule would permit the call; however, hook decisions cannot bypass deny or ask rules. Permission rules follow settings precedence with managed settings at the top, so no other level—including command-line arguments—can override a managed permission rule, and a tool denied at any level cannot be allowed at another. Permissions and sandboxing work as complementary layers: permissions control which tools, files, and domains Claude Code can reach, while sandboxing enforces OS-level limits on the Bash tool's filesystem and network access so commands stay inside defined boundaries even if prompt injection compromises Claude's decisions. Finally, a project's `permissions.allow` rules and `permissions.additionalDirectories` entries grant capabilities, so they only take effect after the workspace trust dialog is accepted, whereas deny and ask rules apply regardless because they only restrict access. Anthropic, *Configure permissions* (Claude Code Docs, accessed 2026-09-10), [https://code.claude.com/docs/en/permissions](https://code.claude.com/docs/en/permissions)

2. Hooks are user-defined shell commands that run at specific points in the lifecycle, providing deterministic control so required actions always run instead of depending on the LLM to choose them. `PostToolUse` hooks cannot undo actions because the tool has already executed. `PreToolUse` hooks run before any permission-mode check across every permission mode, including `dontAsk`. A hook returning `permissionDecision: "deny"` blocks the tool even in `bypassPermissions` mode or with `--dangerously-skip-permissions`, letting you enforce policies that users cannot bypass by switching permission modes. The reverse is not true: a hook returning `"allow"` does not override deny rules from settings, so hooks can tighten restrictions but never loosen them beyond what permission rules permit. When a hook must catch every file change (such as for compliance scanning or audit logging), the recommended approach is a `Stop` hook that scans the working tree once per turn, because Claude can also create or edit files via shell commands. The `if` field filters hooks by both tool name and arguments, but it fails open—running the hook regardless of the pattern—if a Bash command cannot be parsed; because this filter is best-effort, the documentation advises using the permission system rather than a hook to enforce hard allow or deny rules. Finally, `type: "prompt"` hooks handle decisions that require judgment rather than deterministic rules by sending the prompt and hook input data to a Claude model. Anthropic, *Automate actions with hooks* (Claude Code Docs, accessed 2026-09-10), [https://code.claude.com/docs/en/hooks-guide](https://code.claude.com/docs/en/hooks-guide)

3. `PostToolUse` hooks fire after a tool has succeeded, receiving both the arguments sent to the tool and the result it returned. Because the tool has already run, this event cannot block execution. `updatedToolOutput` replaces the tool's result; for redaction or transformation, the documented interception points are `PreToolUse` for outbound tool inputs and `PostToolUse` for inbound tool results. Note that Claude Code does not trigger a `PostToolUse` hook matching `Edit|Write` when a `Bash` command or an external process outside Claude Code rewrites the same file. Anthropic, *Hooks reference* (Claude Code Docs, accessed 2026-09-10), [https://code.claude.com/docs/en/hooks](https://code.claude.com/docs/en/hooks)

4. Agents can take unintended actions because of model errors or prompt injection (instructions hidden inside the content they process). For permission checks, bash commands are parsed into an AST and matched against permission rules; commands that cannot be parsed cleanly or do not match an allow rule require explicit approval, and a small set of constructs always require approval regardless of allow rules. This mechanism acts as a permission gate rather than a sandbox—aside from built-in safety checks, it does not judge whether a command is dangerous based on its target path or effects. A security boundary separates components with different trust levels so sensitive resources can stay outside the agent's boundary. Least privilege limits the agent to only the capabilities needed for its specific task, and defense in depth in high-security environments layers multiple controls—specifically container isolation, network restrictions, filesystem controls, and request validation at a proxy. Anthropic, *Securely deploying AI agents* (Claude Code Docs, accessed 2026-09-10), [https://code.claude.com/docs/en/agent-sdk/secure-deployment](https://code.claude.com/docs/en/agent-sdk/secure-deployment)
