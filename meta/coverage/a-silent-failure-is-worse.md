# Coverage map: Observer (chapter 7.2)

> Research-derived spec for what 7.2 must cover to let a reader make every step of an agent run
> report itself, and where to stop. Angles run: vendor/primary docs, academic (one paper),
> failure modes (stop reasons, async), daily-tool, alias sweep, skeptical read (event noise, PII
> in sinks, model self-narration sold as observability). Skipped: OWASP, practitioner postmortems.
> Budget: Standard pattern chapter, about 2,000 to 2,800 prose words.

**Thesis.** Agent steps fail quietly (a refusal or truncation returned as HTTP 200, an empty
turn, a swallowed hook crash), so an observer that reports only exceptions leaves every UI and
dashboard lying; your code must emit fail-open, read-only events at every step boundary, empty and
degraded finishes included.

> Review and trim **Must-cover**; that sets scope. Bar: definitive but tight.

## The mental model (what the reader must leave with)

An agent run is a chain of steps your code owns, and any step can end without raising: an empty
result, a refusal returned as a normal response, a truncated answer, an exception swallowed in a
callback or a background task. The observer rule is that every step emits an event when it
starts, finishes or fails, to subscribers that cannot change the outcome. Code decides this, so
it is engineering the reader already knows, applied to a loop where the failures are quiet. Model-narrated status text is model-decided and unreliable; these events are code-decided at real step boundaries. Two
audiences read the same events: the user gets status, the operator gets telemetry. This chapter
owns the in-process event pattern; 8.1 owns what happens to events once they leave the process.

## Must-cover

Ranked. `[+]` = gap (stub only).

1. **The rule: an event on every step boundary, including the failure branch** `[+]`. Three
   lifecycle kinds (`start`, `end`, `error`); `end` carries an `outcome` of `ok`, `empty`,
   `truncated` or `refused`, and `error` carries `error`, so a quiet finish is never read as
   success. *Skip it:* a path reports nothing and the UI shows progress that is not real.
   **Standard.** (Gamma et al. 1994; the SDK lifecycle surfaces in item 4.)
2. **The observer contract: publish without being able to affect the run** `[+]`. Subscribers
   are read-only; a slow or crashing one must not break or stall the run; run and step ids ride
   every event. Async sinks lose events quietly: an unreferenced task "may get garbage collected
   at any time" (asyncio docs), buffers vanish on exit. Use bounded drop-on-full queues and flush
   on shutdown (OTel `BatchSpanProcessor`; cancellation flush is 7.3). *Skip it:* a logging bug kills a run.
   **Standard.** (Gamma et al. 1994 for the subject/observer split only, unopened.)
3. **The silent-failure catalog** `[+]`. HTTP 200 failures exist on every provider; the wire
   fields differ:
   - Anthropic: `refusal` is "a normal HTTP 200 response, not an error"; `max_tokens` truncates,
     even mid tool-use block; `end_turn` can carry empty content; `pause_turn` means a server-tool
     loop hit its limit and the turn must be continued; `model_context_window_exceeded` is to be
     treated as truncated.
   - OpenAI Responses: `incomplete_details.reason` (`max_output_tokens`, `content_filter`);
     refusals as `type: "refusal"` content items; top-level `status` (`failed`, `cancelled`) with
     an `error` object. Chat Completions via LangChain: a refusal arrives with a normal
     `finish_reason` and the text in `additional_kwargs["refusal"]`.
   - Streaming: a stream opens with HTTP 200 and can still fail: an Anthropic `error` event
     mid-stream (`overloaded_error`), OpenAI `response.failed` or `response.incomplete`, or a
     dropped connection with no final event. A step with no `end` reads as unfinished.
   - Tool turns: a `tool_use` or `tool_calls` stop has no text and is normal; a text-only
     structural check must not run on it.
   - Gemini: `finishReason` other than `STOP` (`MAX_TOKENS`, `SAFETY`, `RECITATION`,
     `MALFORMED_FUNCTION_CALL`).
   - Orchestration: a fan-out worker that returns nothing; `MaxTurnsExceeded` swallowed by a
     catch-all. An unretrieved asyncio exception logs only "Task exception was never retrieved".
   *Skip it:* success reported on an empty or partial result. **Standard** for checking stop
   reasons; the orchestration items are illustrative and uncited.
4. **Hooks as the in-process observer surface** `[+]`. Teach the shared pattern, put SDK
   specifics in provider tabs. OpenAI Agents SDK `RunHooks`/`AgentHooks`: start, end, tool, llm
   and handoff hooks, no error hook. LangGraph `stream_mode` (`updates`, `custom`, `tasks`,
   `debug`) with `get_stream_writer()`. LangChain `on_*_error`, `raise_error=False` by default.
   Google ADK error callbacks recover when they return a value (7.1). Which Claude Code hooks can
   block is 2.6's material. *Skip it:* the reader hand-rolls events the framework emits.
   **Standard**; names are volatile.
5. **Hook failure is itself a silent failure** `[+]`. Claude Code: exit 1 is a "non-blocking
   error", the action proceeds (fail-closed options are 2.6's). Claude Agent SDK: a throwing
   callback surfaces as `hook_callback_failed`; LangChain `raise_error=False`. OpenAI Agents SDK
   awaits `RunHooks` callbacks without a guard of their own, so an observer there needs its own
   `try`. Fix: observers fail open, a heartbeat or counter notices a dead
   sink, guards (2.6) fail closed. **Standard** for isolating observers; **Emerging** for how
   SDKs handle a crashing hook, since their defaults disagree.
6. **One stream, two projections** `[+]`. User view short, ordered and tied to real events;
   operator view carries ids, timestamps (durations derive from them), error classes. Never raw
   exceptions or prompts to
   the user. Rendering is 6.3; redaction is 8.5. **Established** (two SDK features, not a
   standard).
7. **Structural result check on the end event** `[+]`. The code sets `outcome` from presence and
   stop reason only; semantic verification is owned by 2.2, 3.1, 3.7 and 4.2, and the observer
   forwards their verdicts. MAST (Cemri et al., arXiv:2503.13657) documents task-verification
   failures (premature termination, no or incomplete verification, incorrect verification)
   across 1,600+ multi-agent traces; it shows the problem, not this fix. The five-value outcome
   is this example's convention. **Emerging.**
8. **Event schema minimum** `[+]`. `run_id`, `step_id`, `parent_id`, `kind`, `outcome`,
   monotonic timestamp, error class, no message text and no user data by default. Parent id
   keeps fan-out reconstructable. **Emerging**: no standard schema exists. OTel GenAI semantic conventions are in
   Development status, so alignment with 8.1's attributes is **Emerging**.

## Mention-and-link

- **Tracing, OTel, dashboards, alerting, cost telemetry** -> 8.1. 7.2 ends where events leave the
  process.
- **Streaming to the browser, SSE, progress UI** -> 6.3. 7.2 supplies events; 6.3 renders them.
- **Hooks that gate** -> 2.6. A hook that can change the outcome is harness; one that cannot is
  observer. The observer sits outside the context window (zero token cost); feeding errors back
  into context is 1.5, 2.5, 3.7 and 7.1 (12-Factor Agents, Factor 9).
- **Retry, fallback, what stops the run** -> 7.1. Observer reports; 7.1 decides.
- **Checkpoint and resume** -> 7.3. **Loop caps** -> 2.5, 3.7. **Eval of traces** -> 4.2.
- **PII, locks, identity** -> 8.5.

## Out of scope

- Vendor tracing backends, OTel exporter setup, log retention, sampling -> 8.1.
- Building a UI for the events -> 6.3. SDK-by-SDK reference tables.

## Maturity summary

- **Standard:** emit on every step boundary; check provider stop reasons; hook surfaces exist in
  every major SDK.
- **Established:** the two-projection split.
- **Emerging:** the event and outcome schema; how SDKs handle a crashing hook; OTel GenAI
  attribute alignment; per-SDK event names ("Last reviewed").
- **Contested:** none found. Skeptical read (event noise, PII in sinks, self-narration) is
  covered as gotchas, not a dispute. Lens line to write: Maturity: Standard, Who decides: your
  code, Grounding: companion repo and cited research, Last reviewed: 2026-11. The stub's
  `Grounding: production` is not supported and is dropped.

## Aliases

callbacks (LangChain `BaseCallbackHandler`), hooks (Claude Code, Claude Agent SDK, OpenAI
`RunHooks`), lifecycle events (OpenAI Agents SDK module `lifecycle`), callbacks and plugins
(Google ADK), streaming events or stream modes (LangGraph). `middleware` is not a synonym: it
intercepts execution and belongs to 2.6. The chapter's `*Also called:*` line uses a subset of
these. Gulli: no chapter of *Agentic Design Patterns* (2025) homes here. Its Exception Handling
and Recovery chapter belongs with 7.1 and 7.3, and its Evaluation and Monitoring chapter with 4.2
and 8.1; the Evaluation and Observability chapter of *Building AI Agents* (2026 draft) also
belongs with 4.2 and 8.1.

## Reader-verifiable anchors

1. Claude Code: on `PreToolUse` with default `onFailure`, a hook that exits 1 is a "non-blocking
   error" and the action proceeds; exit 2 blocks. A one-line failing hook shows it.
2. Anthropic: `refusal` is a normal HTTP 200. Reproduce on demand with `max_tokens: 1`
   (`max_tokens` stop reason) or OpenAI `incomplete_details`, as refusals are hard to trigger.

## Incidents

None found with a primary postmortem.

## Named-idea candidates (author accepts or strikes)

- **The observer rule** (already used in the catalog and nav; a restatement, not a coinage).
- **Outcome on every end** (plain wording only; no coinage).

## Code seam

Listing-studio package `observer/`: `emit()` that isolates sink exceptions, a wrapper over
stubbed steps that return a `stop_reason`, and a bounded sink. Offline tests: a raising sink does
not break the run, empty, refused and truncated outcomes, a full queue drops and counts. Provider
tabs: LangGraph, OpenAI Responses, Anthropic Messages.

## Sources

Anthropic, "Handling stop reasons" (platform.claude.com/docs/en/build-with-claude/handling-stop-reasons)
and "Streaming messages" (platform.claude.com/docs/en/build-with-claude/streaming). OpenAI Agents SDK
source, `run_internal/run_loop.py` (github.com/openai/openai-agents-python).
Claude Agent SDK, "Intercept and control agent behavior with hooks"
(code.claude.com/docs/en/agent-sdk/hooks). Claude Code hooks reference
(code.claude.com/docs/en/hooks). LangGraph streaming (docs.langchain.com/oss/python/langgraph/streaming).
OpenAI Agents SDK lifecycle reference (openai.github.io/openai-agents-python/ref/lifecycle/) and
running agents (openai.github.io/openai-agents-python/running_agents/). langchain-core
`callbacks/base.py` (github.com/langchain-ai/langchain). Python asyncio-dev and asyncio-task docs (docs.python.org/3/library/). OpenAI Responses API
reference; Gemini API `FinishReason`; Google ADK plugins (adk.dev/plugins/); OpenTelemetry trace SDK. Cemri et al., "Why Do Multi-Agent LLM Systems
Fail?", arXiv:2503.13657 (submitted 2025-03-17, v3 2025-10-26; Cemri, Pan, Yang, Agrawal, Chopra,
Tiwari, Keutzer, Parameswaran, Klein, Ramchandran, Zaharia, Gonzalez, Stoica).

> **Verify before quoting:** Gamma et al. (1994) unopened. Hook names and LangGraph stream
> modes change often; re-open at draft time. Confirm `raise_error` by test. The
> `BatchSpanProcessor` claim was not opened at Stage 1; check the OTel page.

## Map review (Stage 1.5)

Reviewer: independent second engine. Findings checked against the pages and repo files.

1. Lens line and `production` grounding: accepted, stub claim dropped, full lens line given.
2. Thesis, budget, open questions: accepted, all added.
3. Four-event vs verdict contradiction: accepted-modified, three kinds plus `outcome`, "Four events" struck.
4. SDK errors in item 4: accepted, `on_start`/`on_end`, hook blocking and `onFailure: "block"` verified on the docs; `error_handlers` moved to a 7.1 contrast.
5. Cross-provider stop reasons: accepted-modified, `incomplete_details` and Gemini `finishReason` verified; top-level `status: "incomplete"` not confirmed, so omitted.
6. Google ADK and context boundary: accepted, ADK plugin callbacks verified (error callbacks recover).
7. Async observer failures: accepted, asyncio docs verified; OTel spec cited but unopened (flagged).
8. Seam violations and table bloat: accepted, items 4, 6, 7 narrowed.
9. Verdicts and skeptical read: accepted-modified, schema and split downgraded to Established, OTel alignment Emerging.
10. Citations: accepted-modified, Gamma scoped, MAST venue added, URLs fixed, Anthropic quote trimmed.
11. Carrier and seam: accepted, nine-step graph confirmed in carrier bible; "step 3 of 5" removed; tabs aligned.
12. Alias sweep: accepted-modified, `middleware` removed; Gulli rows not added (not re-read).
13. Anchor scoping: accepted.
14. Model-narration contrast: accepted, one sentence.
15. Links, URL drift, fetch notes: accepted, 8.5 and 1.5 linked, standard URL used.

## Open questions for the author

1. Item 7 seam: is a structural-only `outcome` acceptable, with semantics left to 2.2/3.7?
2. Is `outcome=refused` on `end` (not `error`) the right call for a refusal?
3. Drop `Grounding: production` for companion repo and research, or supply a first-hand claim?

## Stage 1.6 orchestrator rulings (conservative defaults; author confirms in the PR)

**Budget:** pattern chapter, up to 2,800 prose words.

1. Thesis as folded. The verdict is Standard. The schema and hook-failure handling are Established (downgraded to Emerging by the post-draft review), and OTel GenAI alignment is Emerging with one sentence. 8.1 owns OTel in depth (plain text).
2. Grounding changes from the stub's `production` to companion repo plus research. (Author checklist.)
3. `outcome` is structural only: ok, empty, truncated, refused, error. A refusal is `outcome=refused` on the `end` event, not an error event, because a refusal is a completed step with a bad result. (Author checklist.)
4. Code: a new `listing-studio/observer/` package as the map specifies, offline, tested on stdlib, pydantic and anyio/asyncio only.
5. Unopened OTel claims (BatchSpanProcessor, GenAI status) ship only if the fact-checker opens them; otherwise cut. OpenAI top-level `status: "incomplete"` stays omitted.
6. No From-production callout, no coinage, and no edits to shipped chapters.

## Reconcile log (Stage 5)

Sources: prose critic (PC), fact checker (FC), cold reader (CR), second-engine draft review (CX).

- PC1/CX3, callout and See also made the observer control flow: fixed. The publish gate reads `outcome_of(result)` from the returned `StepResult`, never the event stream, because the bounded queue can drop events; See also for 3.1 says the same.
- PC2/FC5/CX1, LangGraph map sent Anthropic `max_tokens`/`refusal` to `end_turn`: fixed in `observer_langgraph.py` and the chapter (`NORMALISED` map covering OpenAI and Anthropic values, `model_context_window_exceeded` included); prose says to extend it per provider.
- FC4/CX1, OpenAI tab ignored `content_filter`: fixed. Filtered reads as refusal, any other incomplete reason as truncation (conservative for unknown reasons).
- CX1, Anthropic `model_context_window_exceeded` read as `ok`: fixed in `observer_example.py`; verified against Anthropic's stop-reasons page, which says to treat it as truncated.
- CX1, reverse the ruling that omits Responses `status`: rejected. Any non-null `incomplete_details` is now treated as an early stop, which covers the case without the extra field.
- CX2, `outcome_of` outside the `try` (a `None` result emitted only `start`): fixed; classification moved inside, new test `test_malformed_result_emits_error_not_just_start`. Cancellation and async callables: rejected for this chapter; the wrapper is synchronous and cancellation belongs with 7.3.
- PC3/CX16, "three events per step": fixed to two events per step.
- CX16, asyncio "one line": fixed to a logged diagnostic with its traceback.
- FC1/CX13, OTel URL moved: fixed to the semantic-conventions-genai README; Development status re-verified there.
- FC3, OpenAI link 301: fixed to developers.openai.com; `incomplete_details.reason` values and the `refusal` content item re-verified; prose now says "for example".
- FC2, NeurIPS venue unconfirmed: softened to arXiv:2503.13657 (OpenReview could not be read).
- FC8, "nine steps": kept; it is the carrier bible's canonical step table (nine rows). The bible's "to be confirmed" caveat is about the thirty-call count, which the chapter does not use.
- FC8, "a fan-out worker hands back nothing" uncited: softened to "can hand back nothing".
- CR, undefined terms: fixed by glossing fan-out, harness, middleware, batch span processor, OpenTelemetry and its semantic conventions, fail open/closed, normalised, and 12-Factor Agents' ninth factor. Claude Code hook names stay as cited names.
- CR build test, imports and consumer: fixed. The first code block now shows its imports and `logger`; a note says where `llm` and `client` come from; the chapter says it covers the emitting side and that the retry and gate code reads the outcome from the result. Companion test path named.
- CR, unlinked chapter numbers (2.6, 7.1, 7.3, 8.1, 6.3, 8.5, 3.7): rejected; those chapters are unmerged and stay plain text by convention.
- CR, "gpt-6.2-sol" looks invented: rejected; intentional model ID.
- PC4/CX12, tagline overclaims: fixed ("a step that ends badly says so even when it did not raise"); the opening's "every screen" softened to "the screens ... can show".
- PC5/CX9, token counts not in the event, and verdicts "forwarded as events of their own": fixed. Token counts dropped; a gate wrapped as its own step reports its verdict the same way.
- PC6, apparatus narration: fixed (catalog line cut; 8.1 pointer reworded).
- PC7/CX11, maturity labels narrated in prose: fixed. The paragraph argues plainly, says the schema is this example's design, and cites provider docs for stop-reason checks. Lens-line verdict unchanged (Standard, carve-outs per ruling 1).
- PC8, paragraph with six topics and an asyncio non sequitur: fixed; split, and the traps now apply to "the reader ... a thread or an asyncio task".
- PC9, comments re-teach prose: partly fixed (walkthrough and `raise` paragraph rewritten); code comments kept.
- PC10, privacy argument duplicated: fixed; the outcome paragraph now points to Gotcha 5.
- PC11, closing line repeated: fixed; In short ends on the heartbeat instruction.
- PC12, carrier step names: fixed; the scenario names step 4 write copy, step 8 brand-voice polish and step 9 publish.
- PC13, walkthrough restates code: fixed; compressed to one sentence.
- PC14, colon setup: fixed.
- CX4, `step_id` is per name, not per invocation: softened; prose says to add a per-invocation counter for retries or same-named workers. Code unchanged.
- CX5, `logger.exception` leaks the sink's message: fixed; `emit` logs the class name only, new test `test_sink_failure_logs_class_name_only`.
- CX6, `SessionStart` is not observe-only: fixed; dropped from the observe list, and the prose says the line runs through what a callback does.
- CX7, sinks still run synchronously: fixed by stating it; the draining reader is named as the reader's job, with a time-limited shutdown flush.
- CX8, provider tabs only compile-checked: rejected for now. Companion tests may import only stdlib, pydantic, mcp and anyio, so SDK response fixtures cannot run here; the core mapping is tested in `events.py`.
- CX10, SVG showed "run continues" after a raising step and numbered steps 1 to 3: fixed; labels are steps 1, 4 and 9, the error arrow reads "raises to the caller", and desc and alt text are updated.
- CX14, Windows exit-code exception and LangGraph `tasks` checkpointer prerequisite: rejected as not re-verified here; the chapter's claims stand as cited.
- CX15, alias sweep against both Gulli books unfinished: deferred to the author; aliases unchanged.
- FC6, FC7, FC9, FC10: no change needed.

## Second-engine review (post-draft)

An independent review of the finished chapter, code and map raised 13 findings. Each was checked
against the primary source (provider docs, SDK source, the paper, the companion code and tests).

1. Companion-test claim with no matching test: accepted. The test file runs no truncated step
   past a raising sink. A test that does is specified for the code pass; the chapter sentence
   stays and becomes true when it lands.
2. LangGraph tab misses OpenAI refusals and defaults unknown stops to `ok`: accepted-modified. Confirmed
   in the LangChain source (a Chat Completions refusal goes to `additional_kwargs["refusal"]`
   under a normal `finish_reason`). Code pass: read the refusal field, and treat unknown stop
   reasons as truncated in the tab and in `outcome_of`. The tab stays labelled LangGraph (house
   rule); the wiring prose says the node calls the model through LangChain.
3. Responses `status` of `failed` or `cancelled` ignored: accepted-modified. The field exists in
   the SDK types; a status check that raises (so it lands as an `error` event) goes to the code
   pass. Map item 3 updated.
4. Tool-call turns and mid-stream failures: accepted-modified. The chapter now says `outcome_of`
   is for text steps; map item 3 gains streaming failures (Anthropic `error` events, OpenAI
   `response.failed` and `response.incomplete`) and tool turns. No code change for tool turns.
5. Maturity overclaims: accepted. Schema and hook-failure handling are downgraded to Emerging in
   map and lens line; the headline stays Standard. This overrides Stage 1.6 ruling 1, noted
   there. The "ground truth" quote is about tool results feeding the agent loop, so it is
   dropped from chapter and map.
6. Map body out of sync: accepted-modified. `partial`, `tokens` and `redacted message` are
   replaced by the shipped schema; the venue is dropped (the arXiv record names none). The body
   is about 1,440 words before Sources and about 1,630 with them; the citations are kept.
7. Alias sweep: accepted-modified. Both Gulli books' chapter lists were checked: no chapter
   homes in 7.2. The chapter's alias line is now a subset of the map's; the author
   confirms.
8. Off-carrier test product and stale `(planned)`: accepted-modified. The index entry is left for the post-merge link pass; the test string goes to
   the code pass.
9. Seam drift into 2.6 and missing traps: accepted-modified. The `onFailure` detail and the
   Claude Code gating list are cut to a pointer to 2.6; a note that the OpenAI Agents SDK
   awaits hooks without a guard, so a hook error propagates, is added from its source. The drop counter gets a lock in the code pass. The
   `CancelledError` point is rejected: the wrapper is synchronous and a cancellation should
   propagate.
10. Code diet and run trace: accepted-modified. The listings are the pattern and stay; the
    companion-test sentence is backed by the new test instead of a numbered trace.
11. Thesis placement: rejected. The tagline states the thesis in the first line; the suggested
    sentence carries a coinage.
12. Anchor, durations, diagram labels: accepted. A `max_tokens: 1` reproduction line is added,
    the operator view lists timestamps, and the diagram uses the carrier's step names.
13. MAST category and `pause_turn`: accepted. The chapter names the category's three modes;
    `pause_turn` is covered by the unknown-stop rule in the code pass.
