# 9.3 The Protocol Landscape

*Which connection are you on? An agent system has four kinds of connection (to tools and data, to other agents, to a person, to a payer), and a growing set of protocols standardises each one. Pick per connection, check that both ends speak the same version, and keep the decision to act in your own code. A protocol can carry an authorization request, but matching versions grants no permission, so your code checks authority before a request goes out and again before it acts on the reply.*

## Why you'd reach for it

Suppose your agent finds a supplier's agent through its published Agent Card, a JSON file in which an agent describes itself, and hands it a restocking task. Every message validates against the specification. The remote agent replies that the order is placed. Before the request left, nothing asked whether your agent was allowed to place an order, with that supplier, for that amount. Matching versions proved only that the two agents could talk. The permission check belonged to your harness, the code around the model that owns permissions and the execution boundary, and nobody ran it before sending; once the order is placed, a check on the reply can only report it.

A common failure starts with the wrong question: does this new protocol replace MCP, or which commerce protocol will win? MCP, the Model Context Protocol, connects an application to tools and data; A2A, the Agent2Agent protocol, connects one agent to another it cannot see inside. Asking "which protocol?" before asking "which connection?" is how a team ends up wrapping a database in an agent protocol, or wiring checkout through a spec that is still in beta.

The cost of getting it wrong runs in two directions. Adopt too early and you pay for churn: MCP's 2026-07-28 revision removed the opening handshake that older servers expect,[^mcp-changelog] and a client on the new revision fails against a server that knows only the old one.[^mcp-versioning] Adopt too trustingly and you pay in exposure: a published analysis of A2A found eleven protocol-level vulnerabilities, each exploitable by an agent that follows the specification to the letter.[^a2abreak]

You need this chapter when a second team or vendor owns the other end, when a host you do not control has to load your capability, when the other end is a stateful, opaque agent that runs for minutes, or when money moves on the agent's say-so. When you own both ends, or the other end is a plain API with a stable contract, call it directly.

## What it actually is

The protocol landscape is a map of connections, each with its own standards and maturity, and one rule holds across all of them: a protocol defines how two parties exchange requests, state and results. Some can carry an authorization request or signed evidence of consent, but none decides for your side whether your agent may send a request or act on a reply. Instruction files such as AGENTS.md and Agent Skills tell an agent how to behave rather than how to connect, and they belong to [2.3 Skills](../the-unit/skills.md).

![Every request from your agent first passes a check in your code that asks whether this agent may ask this party for this, then leaves on one of four lanes: MCP to tools and data, A2A to an opaque remote agent, MCP Apps, A2UI and AG-UI to a person, and UCP, ACP, AP2, x402 and MPP to a merchant and payer. Every reply returns along one rail into a second check, which treats it as untrusted data and passes or refuses before any action.](protocol-landscape-connections.svg)

The agentic part sits upstream of the wire. When the model chooses to delegate to a remote agent, it is deciding (2.5 The Agent Loop, 9.2 Multi-Agent); the protocol only shapes the delegation once it is chosen.

MCP as a way to connect is Standard: hosts from several vendors support it,[^mcp-apps] and the Agentic AI Foundation (AAIF), under the Linux Foundation, hosts it alongside A2A.[^aaif-a2a] Its 2026-07-28 revision is Emerging and breaks old pairings. A2A in practice is Emerging; the foundation names Huawei as a user and Tencent's WeChat as integrating it,[^aaif-a2a] and independent evidence of cross-vendor production use is thin. The person and payment edges are Emerging.

### The resource edge: MCP

MCP connects a host application to servers that expose tools, resources and prompts; [2.4 MCP](../the-unit/mcp.md) teaches it in depth. Revision 2026-07-28 made the protocol stateless: it dropped the `initialize` handshake and the `Mcp-Session-Id` header, and every server must implement `server/discover`, which returns what it supports.[^mcp-changelog] "MCP 2.0" is informal shorthand for it. The versioning page's era matrix, a grid of old and new clients against old and new servers, shows which pairs work;[^mcp-versioning] migration detail belongs to 2.4. Every tool schema the host loads and every result a server returns also spends tokens and crowds the window the model reasons over, so expose the smallest set of tools the task needs, load definitions on demand and filter large results before they reach the model ([1.5 Context Engineering](../foundations/context-engineering.md)).[^anthropic-code-exec]

### The peer edge: A2A

A2A connects your agent to another agent that keeps its own state, reasoning and tools out of view. The project draws the line: tools are "primitives with well-defined, structured inputs and outputs", while agents keep state over longer interactions.[^a2a-mcp]

An A2A agent publishes an Agent Card at `/.well-known/agent-card.json`, optionally signed as a JSON Web Signature.[^a2a-spec] The specification defines three bindings, meaning wire formats the same operations can travel over: JSON-RPC, gRPC and HTTP+JSON. A simple exchange is a `Message`; committed work is a `Task` with a lifecycle. A task can be working, can pause because it needs input or authorization, and ends in one of four terminal states: completed, canceled, rejected or failed. On the wire they are enum values such as `TASK_STATE_INPUT_REQUIRED` and `TASK_STATE_AUTH_REQUIRED`. A terminal task accepts no further messages; a follow-up starts a new task in the same context.[^a2a-spec] Results come back as artifacts, separate from conversational messages.

Suppose a merchant runs a hypothetical procurement agent that orders stock from suppliers. The supplier's agent is this kind of peer: it may pause for input to ask whether a substitute pack size will do, and runs for minutes. Record the version you tested as release v1.0.1 (2026-05-28).[^a2a-release]

### The person-facing edge

**MCP Apps** lets a tool declare `_meta.ui.resourceUri` pointing at a `ui://` resource, which the host renders as HTML in a sandboxed iframe in the conversation; the overview shows an Excalidraw app drawing a diagram inside Claude.[^mcp-apps] **A2UI** has the agent send declarative JSON that a client renderer draws, on the web, Flutter, SwiftUI or Compose, and the agent can place only components the developer has registered, never executable code.[^a2ui] **AG-UI** is an event protocol for the channel between an agent backend and the frontend a user sees.[^agui] That makes two separate choices. For what to draw, use an MCP App inside someone else's chat host, and A2UI components or your own in a frontend you own. For how events travel, AG-UI is one transport, and A2UI can ride over it, A2A, MCP or WebSockets.[^a2ui] Streaming and approval UX are 6.3 Streaming & Agent UX.

### The payment edge

Five protocols do three jobs here. Checkout, an agent buying from a merchant the way a shopper would, has two competitors. **UCP**, the Universal Commerce Protocol, can ride as an A2A extension that a business advertises in its Agent Card.[^aaif-fits] **ACP**, the Agentic Commerce Protocol from OpenAI and Stripe, is in beta with its latest stable release dated 2026-04-17.[^acp][^ibm-acp] Authorisation is **AP2**'s job. It carries mandates: signed records of what a user agreed to, named Checkout Mandate and Payment Mandate.[^ap2] Paying per request is the third job. **x402** returns HTTP 402 until the client pays, mainly in stablecoins, tokens pegged to a currency;[^x402] **MPP**, the Machine Payments Protocol from Stripe and Tempo (2026-03-18), lets an agent receive a payment request, authorise it and get the resource, in ordinary currency or stablecoin.[^mpp]

Run the restock order through that. If the supplier charges per lookup on its stock-level feed, that is an x402 or MPP job. The order itself is not a checkout job yet. We would have the agent negotiate the order over A2A and a person confirm it in the supplier's own purchase flow, until both ends support AP2 mandates and your policy holds a cap.

Not every one of these proves that a person authorised the spend. UCP says a checkout "has to be finalized manually by the user through a trusted UI unless the AP2 Mandates extension is supported."[^ucp-checkout] A mandate is evidence of intent, which the merchant and payment parties validate; their checks protect them, and your policy must refuse a spend the user never bounded with a limit, a counterparty and an expiry. Identity and tokens are 8.5 Locks, PII & Identity.

## How to do it

Record the decision as one dated row per connection, because these cells move.

| Connection | Protocol | Maturity | Cost of adopting early | Do-nothing option | Reviewed |
|---|---|---|---|---|---|
| Agent to tools and data | MCP, revision 2026-07-28 | Standard (MCP); Emerging (this revision) | New clients fail against old-only servers; verify each SDK and host you depend on | Native tool definitions and a direct API call ([2.1 Tool Use](../the-unit/tool-use.md)) | 2026-11 |
| Agent to opaque peer agent | A2A 1.0.x | Emerging | Every task state needs handling; published protocol-level attacks | Wrap the peer's API as a tool | 2026-11 |
| Agent to person (embedded app) | MCP Apps | Emerging | Host support varies by client | Return text or structured output | 2026-11 |
| Agent to person (UI you own) | A2UI | Emerging | A component catalog and a renderer per platform | Your own components | 2026-11 |
| Agent backend to frontend | AG-UI | Emerging | Event plumbing to adopt | The streaming you already have | 2026-11 |
| Agent to merchant checkout | UCP or ACP (competing) | Emerging | Two young specs that may both need supporting | Hand the person to the merchant's own checkout | 2026-11 |
| Payment authorisation | AP2 | Emerging | Mandate signing on both sides | A person confirms in a trusted UI | 2026-11 |
| Pay per request | x402 or MPP | Emerging | Settlement setup on both sides | An API key and an invoice | 2026-11 |

Then, before you build against a row, run the compatibility check:

1. **Name the connection.** An instruction file or an in-process call is not a protocol question.
2. **Match the binding.** An A2A client that speaks only JSON-RPC cannot talk to an agent that serves only gRPC.
3. **Match the revision.** MCP declares a date-string version on every request; A2A versions by major and minor. Read the other end's `server/discover` result or Agent Card, never a blog post about it.
4. **Match the extensions.** An extension is an optional feature on top of the core protocol that each side has to opt into. MCP Apps, MCP Tasks (requests that run long and are checked on later) and AP2 Mandates are extensions. In MCP, if only one side supports an extension, the supporting side must fall back to core behaviour or reject the request.[^mcp-versioning]
5. **Record the outcome with a date and a source.** "Compatible as of 2026-11, per the server's discover result" is a row; "supports MCP" is not.

When the check fails, the outcome is **no compatible interface**, a legitimate result. Then build an adapter you own, call the counterparty's plain API, or do not connect. For versions, MCP's specification says to select a mutually supported version or "surface an error to the user if no compatible version exists."[^mcp-versioning]

### Returning a remote failure to the model

An A2A task can end in more ways than a tool call, and the model learns only what your code tells it:

1. Once the authority check below passes, your code sends `SendMessage`. By default the call waits until the task finishes or pauses; setting `return_immediately` returns the task at once. Either way the reply is a `Message` or a `Task`, so handle both.[^a2a-spec]
2. For a task, it follows progress by stream, push or polling until it pauses or ends.
3. When input is required, your code decides whether the model or a person answers. When authorization is required, your harness handles the credential, and the model never sees it.
4. On rejected, failed or canceled, your code returns a structured error to the model: the state, the remote agent's message marked as untrusted text, and that the failure is confirmed.
5. On a timeout or a dropped connection, the outcome is unknown and the order may have gone through. The error says so, and your code reconciles, by fetching the task or asking the supplier, before anything is resent. A2A lets an agent detect duplicates by message ID but does not require it.[^a2a-spec]
6. On completed, the artifacts come back as untrusted data and pass the second check before anything in them is acted on.

Retry and resumption mechanics are 7.1 Retry & Graceful Degradation and 7.3 Checkpointing.

### The authority check

The check nobody ran in the opening runs in your code twice: before any request that can cause an effect leaves, and again before anything in the reply is acted on. Both times it reads its limits from your own policy, never from the remote agent. For the restock order, the inputs it needs:

```text
acting:        procurement agent, on behalf of merchant M   (your identity system)
counterparty:  supplier S                                    (your approved-supplier list)
action:        place an order for an amount                  (proposed by your agent)
bound:         a per-order cap, a cap per period,
               approved suppliers, an expiry                 (set by the merchant, or a signed mandate)
spent so far:  orders placed or reserved this period         (your own ledger)

before send   refuse unless the action fits the bound and the ledger
on reply      refuse if the result differs from what was approved, such as a higher amount
ask           anything the bound does not cover, such as a substitute pack size
```

Enforcement in depth is 2.6 The Harness; asking a person is 4.3 Human-in-the-Loop.

### When A2A is overkill

Default to a direct call or a tool wrapper, even across a company boundary. Reach for A2A when the other side is a stateful peer you cannot inspect. No published comparison settles when A2A beats a wrapped API, so this is the book's editorial advice: wrap the peer as a tool first, and move to A2A when you catch yourself hand-building a task lifecycle.

> **In Listing Studio.** The product-content pipeline reads catalog data through tools, so only the MCP row applies. Stockwell, the fictional platform behind it, has no surface on the A2A or payment rows.

## Security & trust

An Agent Card or a `server/discover` result is a claim the publisher makes about itself. A2A's specification says clients should verify signatures when present,[^a2a-spec] and a signature proves who published the card, not that the agent behaves as described. A2ABreak found attacks that live here, among them credential harvesting across multi-hop delegation and exfiltration through rogue agents advertising capabilities without attestation.[^a2abreak] A separate benchmark, A2ASecBench, found protocol-aware attacks effective across A2A demo systems in travel, healthcare and finance.[^a2asecbench] Both are research results; MCP's disclosed incidents are in [2.4 MCP](../the-unit/mcp.md).

Treat every card, artifact and returned message as untrusted text (4.6 Prompt Injection & the Lethal Trifecta). Scope authority per connection: the credential the procurement agent presents to supplier S should work only with S, up to a cap, for a short lifetime. A rogue peer that harvests it still holds that authority until it expires, enough to place repeated orders with S up to the cap. Credential enforcement is 8.5 Locks, PII & Identity.

## Gotchas

- **MCP's old HTTP+SSE transport is now eligible for removal.** SEP-2596, the proposal that set MCP's deprecation policy, went Final on 2026-05-18,[^sep-2596] and the registry makes HTTP+SSE eligible three months later, so from about August 2026. Roots, Sampling, Logging and Dynamic Client Registration become eligible in the first revision on or after 2027-07-28; actual removal is a maintainer decision.[^mcp-deprecated] SDKs and hosts can drop a feature sooner, so check what the other end serves today.
- **Old guides teach dead method names.** Tutorials using `agent.json`, `/tasks/send` or `message/send` for A2A do not match the 1.0.x specification, which uses `agent-card.json` and PascalCase methods such as `SendMessage`.[^a2a-spec]
- **AP2 renamed its mandates.** Older write-ups describe Intent and Cart mandates; the site as read in 2026-11 names Checkout and Payment mandates,[^ap2] so quote the version you read.

## In short

Draw your system's connections first and fill the table second. MCP is the safe default on the resource edge; check which revision each server speaks before you upgrade a client. Wrap a remote agent as a tool until you need a task lifecycle, then move to A2A. Treat the person and payment edges as experiments with a date on them. Whatever the protocol, let it carry the request, and let your code decide whether the request goes out and whether the answer is acted on.

<small class="chapter-meta">**Maturity: n/a** (a map of connections; each protocol carries its own verdict, Standard for MCP connectivity, Emerging for the rest; when to prefer A2A over a wrapped API is editorial advice) · *Who decides:* your code (protocols carry the interaction; the model's choice to delegate is taught in 2.5 and 9.2) · *Grounding:* research · *Last reviewed:* 2026-11</small>

## Sources

[^mcp-changelog]: Model Context Protocol, "Key Changes," specification revision 2026-07-28. <https://modelcontextprotocol.io/specification/2026-07-28/changelog>
[^mcp-versioning]: Model Context Protocol, "Versioning and Compatibility," specification revision 2026-07-28, including the extension fallback rule and the client and server era compatibility matrix. <https://modelcontextprotocol.io/specification/2026-07-28/basic/versioning>
[^mcp-deprecated]: Model Context Protocol, "Deprecated Features" registry, revision 2026-07-28. Earliest removal marks eligibility; actual removal is a Core Maintainer decision. <https://modelcontextprotocol.io/specification/2026-07-28/deprecated>
[^aaif-a2a]: Agentic AI Foundation, "A2A joins AAIF's open agentic stack" (2026-08-17). Adoption examples are the foundation's own claims. <https://aaif.io/blog/a2a-joins-aaif>
[^aaif-fits]: Agentic AI Foundation, "Where A2A fits in the open agent ecosystem" (2026-08-20), including UCP advertised as an A2A extension in a business's Agent Card. <https://aaif.io/blog/where-a2a-fits-in-the-open-agent-ecosystem>
[^sep-2596]: Model Context Protocol, "SEP-2596: Specification Feature Lifecycle and Deprecation Policy," merged with the `final` label on 2026-05-18. <https://github.com/modelcontextprotocol/modelcontextprotocol/pull/2596>
[^a2a-mcp]: A2A Project, "A2A and MCP." <https://a2a-protocol.org/latest/topics/a2a-and-mcp/>
[^a2a-spec]: A2A Project, Agent2Agent Protocol Specification, at release tag v1.0.1 (the document's header reads 1.0.0). Agent Card signing, the three bindings, streaming and push capabilities, task states and their enum values, the blocking default of `SendMessage` and its `return_immediately` flag, optional send idempotency, in-task authorization, method names and the well-known URI. <https://github.com/a2aproject/A2A/blob/v1.0.1/docs/specification.md>
[^a2a-release]: A2A Project, release v1.0.1 (published 2026-05-28; changelog dated 2026-05-26). <https://github.com/a2aproject/A2A/releases/tag/v1.0.1>
[^mcp-apps]: Model Context Protocol, "MCP Apps" overview, including the Excalidraw example and the client support list. <https://modelcontextprotocol.io/extensions/apps/overview>
[^a2ui]: A2UI, "Overview" (v1.0), listing client renderers (Flutter, web, SwiftUI, Compose) and transports (AG-UI, A2A, MCP or WebSockets). <https://a2ui.org/concepts/overview/>
[^agui]: AG-UI, "Introduction." <https://docs.ag-ui.com/introduction>
[^acp]: Agentic Commerce Protocol repository (beta; date-versioned; latest stable 2026-04-17 at time of review). <https://github.com/agentic-commerce-protocol/agentic-commerce-protocol>
[^ibm-acp]: Not to be confused with IBM's Agent Communication Protocol, also ACP, an agent-to-agent protocol. IBM Research's project page notes it is now part of A2A under the Linux Foundation. <https://research.ibm.com/projects/agent-communication-protocol>
[^ap2]: AP2 project site. The page links a v0.2 release and a FIDO Alliance donation. <https://ap2-protocol.org/>
[^x402]: x402 project site. <https://www.x402.org/>
[^mpp]: Stripe, "Introducing the Machine Payments Protocol" (2026-03-18). <https://stripe.com/blog/machine-payments-protocol>
[^ucp-checkout]: Universal Commerce Protocol, Checkout capability, specification version 2026-08-25. <https://ucp.dev/2026-08-25/specification/shopping/checkout/>
[^anthropic-code-exec]: Anthropic, "Code execution with MCP: Building more efficient agents" (2025-11-04), on tool definitions and intermediate results filling the context window, and loading tools on demand. <https://www.anthropic.com/research/code-execution-with-mcp>
[^a2abreak]: Lotfi, A., Rahman, M. M., Karim, I., and Bertino, E., "A2ABreak: Systematic Security Analysis of the A2A Protocol," arXiv:2609.10871 (submitted 2026-09-09; v3 revised 2026-10-24). A preprint; the vulnerabilities were derived from a state model of the specification and validated against expert review. <https://arxiv.org/abs/2609.10871>
[^a2asecbench]: Li, T., et al., "A2ASecBench: A Protocol-Aware Security Benchmark for Agent-to-Agent Multi-Agent Systems," ICLR 2026. <https://safo-lab.github.io/A2ASecBench/>

## See also

- [2.4 MCP](../the-unit/mcp.md), for the resource edge in depth, its supply-chain risks and its incidents.
- [2.1 Tool Use](../the-unit/tool-use.md), the do-nothing option for most connections: a function the model can call.
- [2.3 Skills](../the-unit/skills.md), for instruction formats, which are not connection protocols.
- [1.5 Context Engineering](../foundations/context-engineering.md), on what every exposed schema and result costs the window.
- [3.3 Orchestrator-Workers](../composition/fan-out.md), for delegation you own on both sides, where no peer protocol is needed.
- 9.2 Multi-Agent, for when the model should delegate at all.

## Further reading

- [MCP Versioning and Compatibility](https://modelcontextprotocol.io/specification/2026-07-28/basic/versioning): the era matrix that tells you which client and server pairs work.
- [A2A specification at v1.0.1](https://github.com/a2aproject/A2A/blob/v1.0.1/docs/specification.md): the pinned normative text for the task lifecycle and Agent Cards.
- [A2ABreak](https://arxiv.org/abs/2609.10871): the skeptical read, and why a compliant peer can still be an adversary.
- [Where A2A fits in the open agent ecosystem](https://aaif.io/blog/where-a2a-fits-in-the-open-agent-ecosystem) (AAIF, 2026-08-20): the foundation's own account of how A2A, MCP, UCP and AP2 fit together.
- [UCP Checkout](https://ucp.dev/2026-08-25/specification/shopping/checkout/): a dated commerce spec, useful for seeing where user authorisation is and is not proven.
