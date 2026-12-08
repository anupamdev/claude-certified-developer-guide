# Chapter 10: One Server, Many Clients, Transport by Locality

**Summary**: A shared MCP server replaces duplicate per-app integrations with a single implementation running on an independent release schedule. Transport is governed by **process locality**, configuration scope determines who loads a server, and mixed-privilege callers turn the server into a **trust boundary**. Covers: what a server **exposes** and **who decides** to use each primitive; **process locality** and **transport**; **configuration scopes**; and multi-caller **privilege** boundaries.

## The Reuse Boundary

The goal of an MCP server is **reuse**, not capability. The **Model Context Protocol** moves tool definitions out of individual apps into a separate running process that clients connect to.<sup>[1]</sup>

The **reuse boundary** is where a capability shifts from app-specific code to a separately released service. Cross it when:
- More than one consumer needs the same capability.
- The interface changes independently of all consumers.

With one consumer and a stable interface, wiring the tool directly into the app is cheaper (Chapter 11).

## Three Primitives: Separated by Who Initiates Them

Choose a primitive by **who initiates it**, not what it holds:

| Primitive | Who initiates | What it holds | Reach for it when |
|---|---|---|---|
| Tool | The model, from the request and its context | An action with a schema that runs and returns a result | The operation must be chosen at runtime based on what the work needs |
| Resource | The host application, which assembles context | Read-only data addressed by a URI | Known data belongs in context right from the start of the turn |
| Prompt | A person, selecting it deliberately | A vetted instruction template, usually surfaced as a command | Exact wording works better than whatever a human would type |

- **Tools** are **model-controlled**;<sup>[2]</sup> **Resources** are **application-driven**;<sup>[3]</sup> **Prompts** are **user-controlled**.<sup>[4]</sup>
- **Wrong-primitive costs:**
  - Publishing static data (e.g., an API spec) as a tool wastes a round trip fetching data already known to be needed.
  - Publishing prompt wording as a tool leaves exact phrasing up to model discretion.

## Transport by Process Locality

The protocol defines two standard transports, chosen per deployment rather than fixed by the protocol:<sup>[5]</sup>

- **stdio**: Client launches the server as a child process over stdin/stdout (one JSON-RPC message per line). `stderr` remains free for logging; `stdout` must carry only valid JSON-RPC messages (printing debug text to stdout breaks the connection).
- **Streamable HTTP**: Server exposes a single endpoint path handling both `POST` and `GET` requests.

**Process locality** (where the server runs relative to its client) dictates transport:
- Same-machine child process → **stdio** (pipes already exist).
- Remote shared deployment for many users → **Streamable HTTP**.
- In-process → define the server in application code with no process boundary.<sup>[6]</sup>

**Locality anti-patterns:**
- Opening a listening port on every workstation gives a purely local tool an unnecessary network surface.
- Launching a subprocess per user on a shared server multiplies processes per user and forfeits a single shared deployment.

**Config rule:** An entry with `command` defaults to `stdio`; an entry with `url` requires an explicit type of `http`, `sse`, or `ws`.<sup>[7]</sup>

## Host, Client, and Server Isolation

The architecture has three parts: the **host** creates and manages **client** instances, each client talks to exactly one **server**, and the host enforces boundaries between them.<sup>[1]</sup>

- **Server constraints:** Receives only what is explicitly sent; cannot read conversation history; cannot see into another server. Never depend on unpassed context—isolation lets multiple servers combine cleanly.
- **Client ownership:** You rarely write the client—Claude Code ships with a built-in client, and the **MCP connector** reaches remote servers straight from the Messages API without a separate client process.<sup>[8]</sup>

## Configuration Scopes

Claude Code writes server definitions at three scopes, plus a fourth deployed by administrators:<sup>[9]</sup>

| Scope | Where the definition lands | Who gets the server |
|---|---|---|
| `local` | `~/.claude.json`, under this project's entry. The default | One person, one project |
| `project` | `.mcp.json` at the repository root | Everyone who clones the repository |
| `user` | `~/.claude.json`, at the top level | One person, every project |
| Managed | An administered file deployed to the machine | Everyone in the organisation, with no individual setup |

- Put shared team dependencies in version-controlled `project` scope; keep personal experiments in `local` or `user` scope.
- **Anti-pattern:** Manual setup steps in a README—cannot be reviewed like config, not versioned, not distributed automatically, and drifts across readers.
- **Four key mechanics:**
  - Scope is fixed when added; to change it, remove and re-add the entry.
  - Duplicate server names across scopes do not merge—the highest-precedence definition is used as a whole.<sup>[9]</sup>
  - Claude Code asks for approval the first time it sees a `project`-scoped server so a newly cloned repo cannot start a process without consent.<sup>[10]</sup>
  - A `project`-scoped `stdio` server runs on each teammate's machine, so every clone needs the required runtime installed.
- Never commit inline secrets—commit history retains them long after file removal (Chapter 22).

## Multi-Privilege Callers and the Trust Boundary

When callers have different privilege levels (e.g., internal teams and external contractors), the server is a **trust boundary**:

- **Authenticate and authorise at the server:** Verify caller identity instead of trusting caller-supplied fields (e.g., `user_id` is a claim, not verification). The spec strictly bans accepting any token not issued for your server—forwarding unvalidated tokens turns your server into an open proxy to downstream systems.<sup>[11]</sup>
- **Choose tool granularity deliberately:** Small, purpose-scoped tools can be authorised one at a time per caller. Thin endpoint passthroughs or catch-all tools accepting arbitrary queries (e.g., `run_sql`) prevent per-action authorisation and create a massive **blast radius**.
- **Return structured errors:** Provide actionable results the model can reason about (Chapter 9) without stack traces or connection strings, since callers may sit outside the authoring team.
- **No third-party audits:** Anthropic does not security-audit listed servers; an organisation needing a fixed, approved set must deploy one administratively.<sup>[12]</sup>

## How Wrong Answers Are Built on This Material

Four flawed assumptions turn sensible-sounding choices into exam traps:

- **Assuming one transport wins everywhere:** Reject blanket rules (`"prefer the network transport"`, `"run it locally"`, `"support both"`); match the transport to where each server runs.
- **Designing as if every caller is honest:** With differing caller permissions, never trust a self-reported `user_id`, expose a broad query tool, or leak internal details (e.g., stack traces) in errors.
- **Scoping the interface to the first consumer:** Building around one app (and extending on request) or deploying only to developer machines reintroduces tight coupling.
- **Choosing scope for convenience instead of audience:** Placing a shared server in personal config or relying on manual setup steps leaves teammates without it; use a committed config file.

| When the scenario says | The answer is usually | The trap is usually |
|---|---|---|
| Several apps need one capability and release separately | One shared server with an independent interface, hosted where all apps reach it | Per-app integration, or an interface built for the first consumer |
| A server starts as a local child process on one machine | Standard input and output | A network transport, a listening port, or running both |
| One server serves both workstations and a shared hosted app | One transport per deployment: local pipes on workstations, a network protocol for the shared host | Imposing one transport on both, or spawning a subprocess per user |
| Data is known in advance and needed at the start of the turn | A resource, addressed by URI and fetched into context | Spending a tool call to fetch data that was never in doubt |
| Every teammate needs the same server after cloning | Project scope, committed to version control | Personal scope, or setup steps in a README |
| Consumers include someone outside the team | Authenticate at the boundary, scope tools narrowly, and keep internals out of errors | Trusting the connection, or exposing a broad query tool called "flexible" |

**Scenario check:** List the consumer count, where each runs, and how privileges differ—verify your answer uses all three deployment facts.

## What to Remember

- **When a server earns its place:** Requires more than one consumer and an interface changing independently of all of them; with one consumer and a stable interface, a directly wired tool is cheaper.
- **Who initiates each primitive:** The model invokes a **tool**; the host places a **resource** (read-only data addressed by a URI) into context; a person explicitly selects a **prompt** (a vetted instruction template, usually surfaced as a command).
- **Process locality decides transport:** Child-process servers speak standard input and output (one JSON-RPC message per line); deployments shared by many users require a network protocol. Choose transport per deployment.
- **Client isolation:** The host creates one client per server and enforces strict boundaries—a server never reads conversation history and never sees into another server.
- **Configuration scope:** Only names who loads a server and is fixed when added:
  - `local`: private to you in one project.
  - `project`: lives in a committed `.mcp.json` file; reaches everyone who clones.
  - `user`: private to you across every project.
- **Shared servers as trust boundaries:** Verify caller identity at the server boundary instead of trusting a supplied identity, and scope tools to named operations (e.g., `get_invoice` instead of `run_query`)—a single arbitrary-query tool gives you nothing to authorise separately.

## Endnotes for this chapter

1. MCP uses a client-host-server architecture. The host process creates and manages client instances, enforces security policies and boundaries, and holds the full conversation history. Each client talks to one server. Servers can be local processes or remote services that expose resources, tools, and prompts independently with focused responsibilities, and they cannot read the full conversation or see into other servers. Model Context Protocol, *Architecture* (accessed 2026-09-09), [https://modelcontextprotocol.io/specification/draft/architecture](https://modelcontextprotocol.io/specification/draft/architecture)

2. MCP tools are model-controlled, which means the language model can find and run them on its own based on the context and the user's prompts. Model Context Protocol, *Tools* (accessed 2026-09-09), [https://modelcontextprotocol.io/specification/draft/server/tools](https://modelcontextprotocol.io/specification/draft/server/tools)

3. Resources let servers share context data—such as files, database schemas, or app-specific information—with each item identified by a unique URI. They are application-driven, so the host app decides how to bring that context in, whether through a UI picker, user search and filtering, or automatic inclusion. Model Context Protocol, *Resources* (accessed 2026-09-09), [https://modelcontextprotocol.io/specification/draft/server/resources](https://modelcontextprotocol.io/specification/draft/server/resources)

4. Prompts let servers expose reusable templates with structured messages and instructions. They are user-controlled—meant to be chosen directly by the user—and are usually triggered through UI actions like slash commands. Model Context Protocol, *Prompts* (accessed 2026-09-09), [https://modelcontextprotocol.io/specification/draft/server/prompts](https://modelcontextprotocol.io/specification/draft/server/prompts)

5. MCP defines two standard transports. With stdio, the client starts the server as a subprocess, and they exchange newline-delimited JSON-RPC messages over standard input and standard output (the server may write UTF-8 log strings to standard error, but must never write non-MCP output to standard output). With Streamable HTTP, the server exposes a single HTTP endpoint path that supports both POST and GET. Model Context Protocol, *Transports* (accessed 2026-09-09), [https://modelcontextprotocol.io/specification/latest/basic/transports](https://modelcontextprotocol.io/specification/latest/basic/transports)

6. For the Agent SDK, use stdio when a server's docs give you a command to run, use HTTP or SSE when they give you a URL, and use an in-process SDK MCP server (rather than a separate process) for tools written directly in your own app's code. Anthropic, *Connect to external tools with MCP* (Claude Code Docs, accessed 2026-09-09), [https://code.claude.com/docs/en/agent-sdk/mcp](https://code.claude.com/docs/en/agent-sdk/mcp)

7. A JSON entry with a `url` and no `type` causes a configuration error. Because Claude Code treats entries without a `type` as stdio servers, it skips the server and tells you to add a `type` of `http`, `sse`, or `ws`. The `type` field also accepts `streamable-http` as an alias for `http` (the name used in the MCP spec), so configs copied from server docs work as-is. Anthropic, *Connect Claude Code to tools via MCP* (Claude Code Docs, accessed 2026-09-09), [https://code.claude.com/docs/en/mcp](https://code.claude.com/docs/en/mcp)

8. The MCP connector lets you connect to remote MCP servers directly from the Messages API without needing a separate MCP client. Anthropic, *MCP connector* (Claude Platform Docs, accessed 2026-09-09), [https://platform.claude.com/docs/en/agents-and-tools/mcp-connector](https://platform.claude.com/docs/en/agents-and-tools/mcp-connector)

9. MCP servers can be configured at three scopes that decide where a server loads and whether the setup is shared: local scope (the default, stored in `~/.claude.json` under the project path and private to one project), project scope (stored in `.mcp.json` at the project root and checked into version control so the whole team shares the same servers), and user scope (stored in `~/.claude.json`, private to you, and available across all projects). Admins can also deploy enterprise servers via managed configuration. If the same server appears in multiple scopes, the highest-precedence definition wins completely—fields are never merged across scopes. Anthropic, *Connect Claude Code to tools via MCP* (Claude Code Docs, accessed 2026-09-09), [https://code.claude.com/docs/en/mcp](https://code.claude.com/docs/en/mcp)

10. A server's scope is locked in when you add it, so moving it to a different scope means removing it and re-adding it. A local stdio server is registered with a command and started as a subprocess on your machine, while an HTTP server is registered with a URL. The first time Claude Code encounters a project-scoped server, it asks for your approval so a cloned repo cannot launch processes on your machine without permission. Anthropic, *Connect to MCP servers* (Claude Code Docs, accessed 2026-09-09), [https://code.claude.com/docs/en/mcp-quickstart](https://code.claude.com/docs/en/mcp-quickstart)

11. MCP servers must reject any token that wasn't explicitly issued for that server. Passing tokens through without checking their claims (including the audience) lets someone with a stolen token use the server as a proxy to steal data, while bypassing audience-based controls like rate limiting, request validation, and traffic monitoring. Model Context Protocol, *Security Best Practices* (accessed 2026-09-09), [https://modelcontextprotocol.io/specification/draft/basic/security_best_practices](https://modelcontextprotocol.io/specification/draft/basic/security_best_practices)

12. By default, anyone running Claude Code can connect any MCP server they want. Anthropic checks connectors against listing criteria before adding them to its directory, but it does not security-audit or manage any MCP server. To control access in an organization, an admin can deploy a fixed set of approved servers via a managed config file, filter user configurations with allowlists and denylists, or disable MCP completely. Anthropic, *Control MCP server access for your organization* (Claude Code Docs, accessed 2026-09-09), [https://code.claude.com/docs/en/managed-mcp](https://code.claude.com/docs/en/managed-mcp)
