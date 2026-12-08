# Chapter 22: One Credential: What It Reaches, and for How Long

**Summary**: *Credential leak damage depends on three measurements—how many copies exist, what each copy can reach, and how long it stays valid—and every security control targets one of them. Local access records and monitoring form a fourth control required to detect leaks that leave no error signals.*

## Single-Display Key Creation and Copy Proliferation

- Console displays a new API key's full secret once; lost keys cannot be viewed again because the platform stores no readable copy.<sup>[1]</sup>
- Every subsequent copy exists externally (e.g., shell profiles, deployment configs, chat messages, runner caches, backups), expanding exposure without an automatic inventory.

## Three Measurements That Govern Leak Damage

The **copy set** is every place a credential's value is stored plus the access each place carries. Security decisions move three measurements:

- **Count**: Number of copies and who can read each one.
- **Reach**: Actions and targets a single copy permits.
- **Life**: Duration a compromised credential keeps working.

| Practice | Which measurement it moves | What it leaves standing |
|---|---|---|
| Keeping the value out of the file that references it | Count | Reach and life of every copy that remains |
| A managed store read at runtime | Count, and it produces a read record | Reach |
| Distinct, narrowly privileged credentials per environment and per service | Reach, downward | Count, which it raises |
| An expiration chosen at creation, and scheduled rotation | Life | Count and reach |
| Access records and usage alerting | None of the three | All three |

- Focus on the right-hand column: every control leaves exposure untouched elsewhere, so a full credential review must address all three measurements plus monitoring.

## Secret Separation and Storage Hierarchy

- Store only a secret reference (e.g., `${MY_API_KEY}`) in config files, never the literal value; tracked, cloned, reviewed, or backed-up files propagate inline values across history and backups.
- **Overwrite mistaken for a removal** (anti-pattern): Editing out an inline secret leaves the old value in version history, clones, and backups; treat any inline secret as exposed and replace it.
- Proper secret storage, ordered by strength:
  - **Environment variable** (runtime-injected): Best for local, short-lived secrets—scoped to one process/run with nothing written to disk.
  - **Managed secret store**: Best when multiple services share a secret; centralizes copies into one source and logs every read.<sup>[1]</sup>
  - **Out-of-workload injection** (strongest): Keeps secrets out of the workload entirely via an external **proxy** injecting credentials on outbound requests, a vault swapping an opaque placeholder at egress, and stripping provider credentials from subprocess environments.<sup>[4]</sup><sup>[7]</sup><sup>[8]</sup>

## Issue-Time Properties and Reach Isolation

- **Shared key across environments** (anti-pattern): Sharing one key across development, staging, and production breaks isolation (one leak compromises all three) and blocks single-environment rotation; separate credentials per environment and service intentionally raise copy count to shrink per-key reach.
- A key's workspace, expiration, and selectable scopes are fixed at creation; changing any property requires issuing a new key.<sup>[1]</sup><sup>[2]</sup><sup>[3]</sup>
- **Console Admin API keys** have no selectable scopes and grant full access to every accepting endpoint, bounded only to their issuing organization (cannot manage other organizations).<sup>[3]</sup>
- Key creation is the entire authorization decision: only an organization admin can create an admin key, and users without workspace permission cannot create keys there.<sup>[1]</sup><sup>[3]</sup>

## Rotation, Expiration, and Federation

- A leaked secret cannot be un-leaked; the only repair is issuing a replacement and revoking the old key. Anthropic recommends storing keys in a secrets manager, rotating periodically, and revoking suspected compromises.<sup>[2]</sup><sup>[5]</sup>
- **Scheduled rotation** caps how long an undetected leak remains usable.
- **Rotation on suspicion** (immediate rotation) is incident response; it becomes low-cost when copy sets are small and apps look up secrets by name (e.g., `"prod/api-key"`), allowing value replacement without code changes.
- Never write a rotated key back into the same exposed file—that clears alerts while rebuilding the exact same exposure.
- Expiration is chosen at creation and runs automatically: once expired, requests fail and the key cannot be reactivated; it limits leak life but does not replace proper storage or rotation.<sup>[2]</sup>
- **Federation** eliminates static secrets by trading a trusted provider's identity token for a **short-lived access token**, making security as strong as that identity provider's configuration.<sup>[2]</sup>

## Signed Session Token Verification and Authorization

- Self-hosted sessions carry a **signed token** verifiable by your services; a valid signature proves only that Anthropic issued it for a specific session and environment and how that session was created—not which process presented it, because any code in the session can read the environment variable holding it.<sup>[6]</sup>
- Required verification checks:
  - Verify the signature against the published key set.
  - Reject any unexpected signing algorithm.
  - Verify the **audience claim** against your environment identifier.
  - Account for offline verification: verified tokens stay valid until expiry regardless of subsequent session state, with no revocation feed for early invalidation.<sup>[6]</sup>
- **Identity accepted as authorisation** (anti-pattern): Granting a verified caller all permissions that human holds elsewhere (e.g., full admin rights because an admin started the session); the token names the session creator rather than a direct human login, so derived credentials must receive only that session's needed capabilities and expire with the token.<sup>[6]</sup>

## Local Audit Records and Monitoring

- Anthropic can detect unusual usage patterns platform-side, but cannot tell whether a specific key was compromised; compromise detection requires local records.<sup>[5]</sup>
- Three local records answer distinct audit questions:
  - **Managed secret store logs**: Record who read a value to narrow the copy set after an incident.
  - **Admin API key listings**: Show every key, its expiration, and a redacted hint (never the secret) for inventory audits and pre-expiry rotation.<sup>[1]</sup><sup>[2]</sup>
  - **Session and human identity logs**: Log the session identifier beside the human identity to tie derived-credential actions to one session rather than all of a user's activity.<sup>[6]</sup>
- **Credential nobody watches** (anti-pattern): Fails quietly; unlike blocking controls (such as an expired key causing requests to fail), missing monitoring produces no error signals and looks identical to success.

## How Wrong Answers Are Built on This Material

Wrong answers usually cite real but partial or misplaced security practices. Watch for these four traps:

- **Improving one measurement while leaving others untouched:** Moving a key to plaintext build config or rotating a shared key on a schedule still leaves the **copy set** wide; partial fixes fit `"what to fix first"`, never `"which setup is strongest"`.
- **Framing a single shared credential as an advantage:** Storing and replacing one value is convenient, which is the exam flaw—one leak crosses all environments and one replacement breaks every dependent service at once.
- **Applying post-leak controls that cannot revoke:** Deleting a leaked secret in a later commit, adding network restrictions, or tightening code review neither erases copies already taken nor shortens a leaked key's lifetime.
- **Treating verified identity as authorization:** A valid token proves who is asking, not what they may access; a single task session must not inherit all of a user's standing permissions.

| When the scenario says | The answer is usually | The trap is usually |
|---|---|---|
| Credential handling review across several environments | Fix all three measurements: separate keys, narrow scopes, central storage, and scheduled + on-suspicion rotation | Claiming one practice suffices, or defending one shared key for simplicity |
| Credential inside a tracked configuration file | Treat as exposed, replace it, and leave only a reference | Overwriting in a later commit, as if version history forgets old values |
| One key serves development, staging, and production | Use distinct credentials per environment and per service | Rotating the shared key more often, or accepting crossover risk |
| Several services need a key; asked where to keep it | Use a managed secrets store, or load config outside source control at runtime | Storing keys anywhere convenient that leaves unrevocable copies |
| Request arrives with a signed session token | Verify signature, issuer, and audience; grant only what that session needs | Treating the named user's standing access as the session's access |
| Asked whether a credential has been misused | Check read logs, which session acted, and the key inventory | Assuming the platform would flag misuse automatically |

Evaluate every option by naming which measurement it improves and which it leaves untouched; the strongest answer addresses all three.

## What to Remember

- **Copy set & leak damage:** A credential's **copy set** is every place its value ends up plus each place's access. Three measurements govern leak damage: how many copies exist, how far one copy can reach, and how long it stays valid.
- **Tracked files & version history:** Overwriting a committed secret updates only the current version, leaving the old value in every earlier clone. Treat any hardcoded credential as exposed and replace it.
- **References, env vars, & secrets managers:** Config files must hold only secret references (variable name or secret ID), never values. Use an **environment variable** when one process needs a secret for a single run; use a **secrets manager** for multi-service access or an audit trail (centralizes storage and logs every read).
- **Per-environment & per-service isolation:** Use distinct credentials per environment and per service. Shared keys bridge intentionally separated boundaries and cause simultaneous outages everywhere when replaced.
- **Rotation & expiration:** **Rotation** is the only fix for exposure because a leaked value never becomes secret again. Rotate on a schedule to cap undetected leaks, rotate immediately on suspected exposure, and never write the replacement back into the leaked file; expiration limits usable lifetime but replaces neither safe storage nor rotation.
- **Immutable API keys & Admin keys:** An API key's workspace, expiration, and scopes lock at creation and can only be changed by issuing a new key, so approval must happen at issue time. Console **Admin API keys** have no selectable scopes and grant full access to every accepting endpoint, making issuance the entire authorization decision.
- **Workload Identity Federation:** Eliminates long-lived static secrets (rather than shortening lifetimes) by trading a short-lived identity token from a trusted provider for a short-lived access token—nothing static to create, distribute, or rotate, though security still depends on identity provider configuration.
- **Authentication vs. authorization:** Verifying identity is **authentication**, not **authorization**. A signed session token proves who created the session, not which process on the machine sent the request; verify signature, issuer, and audience, then limit derived credentials to that session's task with a lifetime no longer than the token's expiration.
- **Observability & audit evidence:** Usage is only observable where recorded. Platforms can detect unusual usage patterns but cannot know if a key was compromised; read logs, key inventories, and session identifiers provide concrete evidence.

## Endnotes for this chapter

1. The Claude Console shows a new API key's full value only once when you create it. You cannot view a lost key again, so you have to create a replacement. At creation time, you can scope a key to a workspace and set an expiration, and Anthropic recommends storing it in a secrets manager. The Admin API provides endpoints to manage an organization's API keys programmatically. These endpoints require a separate Admin API key and never return a key's full secret value—only a partially redacted hint. Anthropic, *Get your Claude API key* (Claude Platform Docs, accessed 2026-09-10), [https://platform.claude.com/docs/en/get-api-key](https://platform.claude.com/docs/en/get-api-key)

2. API keys are static secrets sent on every request, so Anthropic advises storing them in a secrets manager, rotating them periodically, and revoking any key you suspect has leaked. You pick an expiration when creating a key—a preset, a custom duration, or Never—and you cannot change it afterward. Once a key expires, requests fail with a `401` authentication error, and expired keys cannot be reactivated. The Admin API includes each key's `expires_at` timestamp so you can audit and rotate keys before they expire. Expiration limits how long a leaked credential works, though it does not replace good secret hygiene. Workload Identity Federation lets a workload trade a short-lived identity token from a trusted identity provider for a short-lived Claude API access token, removing any static key string to mint, distribute, or rotate. While federation reduces the blast radius of a leak, it does not guarantee end-to-end security on its own—the trust chain is only as strong as your identity provider's setup, and a long-lived secret one step upstream can still weaken it. Anthropic, *Authentication* (Claude Platform Docs, accessed 2026-09-10), [https://platform.claude.com/docs/en/manage-claude/authentication](https://platform.claude.com/docs/en/manage-claude/authentication)

3. Only organization members with the admin role can create Admin API keys. Claude Console Admin API keys do not have selectable scopes—every Admin API key has full access to all endpoints that accept Admin API keys, though a key created in one organization cannot manage a different organization. Where scopes are selectable, they are locked in at creation, so adding a scope later requires creating a new key. As with standard keys, the full secret is shown only once and should be stored in a secrets manager. Anthropic, *Create an Admin API key* (Claude Platform Docs, accessed 2026-09-10), [https://platform.claude.com/docs/en/manage-claude/admin-api-keys](https://platform.claude.com/docs/en/manage-claude/admin-api-keys)

4. A security boundary separates components with different trust levels, allowing you to keep sensitive resources like credentials outside the agent's boundary. Anthropic recommends running a proxy outside that boundary to inject credentials into outgoing requests. That way, the agent never sees the real credentials, and secrets stay in one secure location instead of being distributed to every agent. Anthropic, *Securely deploying AI agents* (Claude Code Docs, accessed 2026-09-10), [https://code.claude.com/docs/en/agent-sdk/secure-deployment](https://code.claude.com/docs/en/agent-sdk/secure-deployment)

5. Store the environment service key in a secrets manager rather than in environment files or sandbox images, and rotate it immediately if you suspect exposure. Each key is scoped to one environment's work queue, so setting up a separate workspace and environment for each trust boundary limits a key to a single user's sessions instead of a shared pool. While Anthropic can detect unusual usage patterns, it cannot know whether a customer's key was compromised, so the customer must revoke and replace a suspected leak. Because revocation is checked on every request, it takes effect on the worker's very next call. Anthropic, *Security model* (Claude Platform Docs, accessed 2026-09-10), [https://platform.claude.com/docs/en/managed-agents/self-hosted-sandboxes-security](https://platform.claude.com/docs/en/managed-agents/self-hosted-sandboxes-security)

6. A valid session token proves that Anthropic issued it for a specific session in a specific environment and shows how the session was created. By design, it does not prove which process on the runner host is presenting it, because the token lives in an environment variable that any code Claude runs, or any tool or MCP server the session starts, can read and send. Services must verify the signature against Anthropic's published key set, reject tokens with an unexpected algorithm header, and check the audience claim against their own environment ID to block tokens issued to another organization's environment. Because verification happens offline and Anthropic does not publish a revocation feed for session tokens, a verified token stays valid until it expires regardless of what happens to the session afterward. Any credentials derived from the token should be limited to what that single coding session needs (not everything the user who created it can access), expire at or before the token's expiration, and be audited by logging the session ID and token ID alongside the user identity. Anthropic, *Verify session identity in self-hosted environments* (Claude Code Docs, accessed 2026-09-10), [https://code.claude.com/docs/en/self-hosted-environments-identity](https://code.claude.com/docs/en/self-hosted-environments-identity)

7. Environment-variable vault credentials are keyed by variable name and placed inside the sandbox as an opaque placeholder. When the agent makes an outbound request, the real secret is swapped in for the placeholder at egress, so the agent never sees the actual value. Anthropic, *Authenticate with vaults* (Claude Platform Docs, accessed 2026-09-10), [https://platform.claude.com/docs/en/managed-agents/vaults](https://platform.claude.com/docs/en/managed-agents/vaults)

8. `CLAUDE_CODE_SUBPROCESS_ENV_SCRUB` strips Anthropic and cloud provider credentials from subprocess environments—including the Bash tool, hooks, and MCP stdio servers. The parent Claude process keeps those credentials for its own API calls while child processes cannot read them, reducing the risk of prompt injection leaking secrets through shell expansion. Anthropic, *Environment variables* (Claude Code Docs, accessed 2026-09-10), [https://code.claude.com/docs/en/env-vars](https://code.claude.com/docs/en/env-vars)
