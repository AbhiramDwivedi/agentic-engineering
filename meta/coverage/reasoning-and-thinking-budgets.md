# Coverage map: Reasoning & Thinking Budgets (chapter 4.5)

> **Thesis:** *Reasoning models absorbed chain-of-thought prompting into a billed output-token dial that can cost accuracy and latency when turned up, so start each task low and raise effort only where your own eval sweep shows the extra thinking pays.*
>
> **Budget:** standard pattern, ~2,000-2,800 prose words. It deflates explicit CoT prompting and still has to make the effort dial, thinking across turns, and the sweep work.
>
> **Litmus (split):** how much to think, and under adaptive thinking whether to think at all, is the model deciding. Setting the effort dial, capping output tokens and N-sample voting are your code deciding. In Tree-of-Thoughts-style search the model proposes and scores branches and your code owns the search loop (3.6).
>
> No primary postmortems found.

## The mental model

"Think step by step" was a prompting trick; it is now a training outcome and an API dial. The engineer's job moves from writing the reasoning to buying it: how many output tokens, on which tasks, proven on your own cases. Thinking tokens are billed as output, count against the output cap and add latency, so the dial is a cost decision first. Visible reasoning is a summary, not a faithful record: a debugging aid, never evidence of why the model answered.

## Must-cover

Ranked. `[+]` = gap in the stub.

1. **CoT, self-consistency, ToT: which were absorbed** `[+]`
   - Wei et al. (arXiv:2201.11903), Kojima et al. (2205.11916), self-consistency (Wang et al., 2203.11171), Tree of Thoughts (Yao et al., 2305.10601).
   - Verdict: explicit CoT prompting is absorbed into reasoning models. Meincke et al. (2506.07142) find only marginal accuracy gain on reasoning models for far more time and tokens, and on non-reasoning models a small gain with less consistent answers. Sprague et al. (2409.12183): CoT helps mainly on math and symbolic tasks. Self-consistency survives as harness code (N samples plus a vote), which is 3.3 voting parallelization; contrast 3.4 (sequential critique) and 3.5 (distinct personas). ToT survives as search you build (3.6). *Skip it:* readers prepend "think step by step" and pay twice. **Established** (CoT on non-reasoning models, math and symbolic; explicit CoT on reasoning models is redundant, stated in prose); **Emerging** (ToT outside research).
2. **Why it works: test-time compute** `[+]` . OpenAI "Learning to Reason with LLMs" (Sept 2024) launched the hidden-CoT paradigm; Snell et al. (2408.03314): inference compute can beat a bigger model, by difficulty; DeepSeek-R1 (2501.12948): RL on verifiable rewards; s1 (Muennighoff et al., 2501.19393): "budget forcing" controls thinking length at inference. One paragraph. **Established.**
3. **The dial, as portable mechanics** `[+]` . Token budget versus named effort level; model-decides-whether-to-think (adaptive) versus always-on; reasoning billed as output and counted against the cap (a low cap can end with no visible text); summary returned but full thinking billed; sampling parameters restricted (Anthropic returns 400 on non-default `temperature`, `top_p`, `top_k` on current models, and on any value on every model from API version `2026-10-21`); changing effort or budget invalidates cache breakpoints, except where the provider offers per-message effort. Provider tabs carry wire shapes only: Anthropic `thinking: {type: "adaptive"}` plus `output_config.effort` (manual `budget_tokens` is legacy); OpenAI Responses `reasoning.effort`, `max_output_tokens`, `output_tokens_details.reasoning_tokens`; Google `thinking_level` (the cited page documents only the level, plus thought signatures). Effort is "a behavioral signal, not a strict token budget" and covers tool calls and text too. *Skip it:* a model upgrade silently changes spend or breaks the request. **Established** (the dial); **Emerging** (the API surface, which changed inside a year).
4. **Thinking across tool turns** `[+]` . Interleaved thinking: reasoning between tool calls inside one turn. Anthropic adaptive mode does it automatically. OpenAI and Gemini need reasoning items or thought signatures returned. Thinking blocks must come back complete and unmodified, including `redacted_thinking` (filtering on `type == "thinking"` silently drops them). Retention differs by model: newer Claude models keep prior thinking in context and bill it as input, older ones strip it, so context grows (link 5.4); Anthropic says not to prune blocks by hand and to override the default with context editing. Forced `tool_choice` is rejected in manual mode; adaptive allows it on most models, with exceptions. **Emerging** (the surface changed on all three vendors within a year).
5. **When reasoning hurts** `[+]` . Overthinking on trivial inputs (Chen et al., 2412.21187); inverse scaling in test-time compute (Gema et al., 2507.14417); CoT hurting where deliberation hurts humans (Liu et al., 2410.21333); Anthropic notes `max` effort can overthink structured output. Adversarial overthinking: OverThink (Kumar et al., 2502.02542) injects decoy tasks into retrieved context and inflates reasoning tokens 12x to 46x on text datasets; this is unbounded consumption (OWASP LLM10:2025), so cap effort and tokens on steps that read untrusted input. **Established** (the failure); **Emerging** (predicting it).
6. **CoT faithfulness** `[+]` . Turpin (2305.04388), Lanham (2307.13702), Chen at Anthropic (2505.05410): stated reasoning can omit what drove the answer. Korbak et al. (2507.11473): monitoring it is "a new and fragile opportunity." Do not show thinking as justification, audit on it alone or guardrail on it (4.4, 4.3). **Contested** (as oversight); **Established** (not faithful by default).
7. **Measure whether it helps** `[+]` . Effort sweep: same cases, same grader, each level, with the no-thinking baseline. Record quality, output and thinking tokens and cost (the companion sweep omits latency for brevity; the chapter tells readers to add p50/p95); pick the cheapest level where quality holds within error. Run repeats (4.2 owns the discipline). Starting-effort table, three or four rows, a starting point the sweep overwrites. **Established** (the practice).

## Mention-and-link

- Per-request effort routing by difficulty or step: one paragraph, 3.2 and 8.4. **Emerging.**
- Agent loop and ReAct → 2.5. Plan-and-execute, ToT as planning → 3.6. Evaluator-optimizer → 3.4.
- Prompt versioning (effort belongs in pinned config) → 4.1. Eval design → 4.2. Guardrails → 4.4. Human review → 4.3.
- Model selection and cost → 8.2, 8.4. Logging reasoning-token spend and traces → 8.1. Streaming progress → 6.3.
- Compaction and prior thinking blocks → 5.4. Whole-loop task budgets → one line, 2.6.

## Out of scope

Training reasoning models (cite R1, 8.3); SDK minutiae and per-model effort tables; benchmark leaderboards; process reward models; prompting craft for reasoning models (4.1).

## Maturity summary

- **Standard:** reasoning tokens billed and capped as output.
- **Established:** CoT on non-reasoning models; the dial as a cost decision; test-time compute; overthinking; the sweep.
- **Emerging:** ToT-style search in production; per-request routing; predicting overthinking; interleaved thinking across tools; the API surface.
- **Contested:** CoT as oversight signal. The "reasoning models truly reason" dispute (Shojaee et al., 2506.06941; Lawsen, 2506.09250) was cut from the chapter for budget and scope (Reconcile 16).

Proposed chapter verdict: **Established** (the dial and the sweep), with Emerging (thinking across tool calls) and Contested (reasoning as oversight) named in the lens line, plus a "Last reviewed" line. The stub's "largely absorbed" is right for CoT and wrong for the budget, the live decision.

## Aliases

- reasoning techniques (Gulli, *Agentic Design Patterns*, 2025, Ch. 17), chain-of-thought (Wei), zero-shot CoT (Kojima), hidden CoT.
- extended thinking, adaptive thinking, thinking budget, `budget_tokens` (Anthropic); reasoning effort (OpenAI, Anthropic `effort`); thinking level (Google); effort controls (Gulli & Nawalgaria, *Building AI Agents*, 2026, checked).
- test-time compute, inference-time scaling (Snell), budget forcing (s1).
- self-consistency (Wang), Tree of Thoughts (Yao), interleaved thinking (Anthropic).
- Wire-level only, not chapter synonyms: reasoning items, thought signatures.

## Reader-verifiable anchors

1. Claude Code's effort command: not verified against its docs, so not used in the chapter (Stage 1.6 ruling 5).
2. Read the per-provider usage field on one request: Anthropic `usage.output_tokens_details.thinking_tokens` (documented on the Extended thinking page), OpenAI `output_tokens_details.reasoning_tokens`, Google `thoughtsTokenCount`; a low OpenAI `max_output_tokens` gives `status: incomplete`.

## Incidents

None found; vendor-documented traps (cap exhausted, incomplete responses, cache invalidation) go in Gotchas.

## Named-idea candidates

- None. "The reasoning bill" ships as plain wording only (Stage 1.6 ruling 4).

## Carrier

Listing Studio, concept first. High effort where steps are multi-step and costly to get wrong: the Repricer, or the Aldsworth desk's compliance-notice check (the launch-insert part of step 7). Low or none where volume and latency rule: Merchant helpdesk intake, or step 3 (categorize). The phone case (`NV-PHONECASE-01`) shows overthinking on a trivial input. A three-level sweep shows the dial; no numbers unless run. No production claims.

## Code seam

New package `listing-studio/reasoning_budget`: an offline effort sweep over a stub model (fixed cases, grader, per-level tokens, latency, cost, cheapest passing level). It demonstrates item 7 and the bill; no live API calls.

## Sources

Vendor (fetched 2026-11-28): Anthropic Thinking and Extended thinking (platform.claude.com/docs/en/build-with-claude/thinking, .../extended-thinking), Effort; OpenAI Reasoning models (developers.openai.com/api/docs/guides/reasoning); Google Gemini thinking (aistudio.google.com/docs/thinking; ai.google.dev/gemini-api/docs/thinking 301-redirects there, so it is canonical). OpenAI, "Learning to Reason with LLMs" (Sept 2024).

Papers (arXiv metadata checked 2026-11-28; venues added in the chapter where the arXiv record states one): Wei 2201.11903; Kojima 2205.11916; Wang 2203.11171; Yao 2305.10601; Snell 2408.03314; DeepSeek-AI 2501.12948; Muennighoff 2501.19393; Turpin 2305.04388; Lanham 2307.13702; Chen Y. 2505.05410; Korbak 2507.11473; Chen X. 2412.21187; Gema 2507.14417; Liu 2410.21333; Sprague 2409.12183; Meincke, Mollick, Mollick, Shapiro 2506.07142 (abstract read); Kumar et al. 2502.02542 (abstract read); Shojaee 2506.06941; Lawsen 2506.09250 (abstract read).

> **Verify before quoting:** every per-model default, range and deprecation is volatile; re-open before shipping. Papers not marked "abstract read" were checked at metadata level only; the fact-checker must open each.

## Open questions for the author

1. Run a real effort sweep in the companion package on Listing Studio step 1 or 3, or keep it stub-only?
2. Does the starting-effort table live in-chapter or in Decision Frameworks?
3. Keep "the reasoning bill" as a named idea, marked ours, or strike it?

## Map review (Stage 1.5)

Reviewer: an independent second engine. 17 findings.

1. Thesis and budget: accepted, added (thesis reworded, not verbatim).
2. Litmus split: accepted-modified, kept as a split verdict, shortened.
3. Scope trim: accepted, one section and a catalog-gap line deleted; Gulli 2025 named only as alias source.
4. Security skip: accepted, OverThink verified (arXiv abstract: 13x/46x/12x); `redacted_thinking` verified in Anthropic docs.
5. Sampling parameters and thinking retention: accepted, both verified in Anthropic docs.
6. Seam fixes: accepted, effort routing demoted to Mention-and-link, self-consistency pointed to 3.3.
7. Model-table bloat: accepted, per-model bounds removed.
8. Maturity: accepted-modified, CoT split Established/Superseded; interleaved thinking set to Emerging.
9. 2506.07142 misattribution: accepted, abstract opened; the variability claim was about non-reasoning models.
10. Vendor facts: accepted-modified, forced `tool_choice` caveat verified and Responses API labelled; Gemini 4 error, Flash-Lite `0` and per-message `output_config` cache claim unverified, so hedged for the fact-checker.
11. Missing sources: accepted, s1 (2501.19393) and Lawsen (2506.09250) abstracts opened; OpenAI Sept 2024 post not opened, flagged.
12. Carrier names: accepted, Repricer, Merchant helpdesk, categorize and phone case confirmed in the carrier bible.
13. Anchors and open questions: accepted-modified, open questions added; Claude Code command not verified, flagged for drafting.
14. Aliases: accepted-modified, Gulli attribution and extra aliases added; `/effort` and `ultrathink` unverified.
15. Weak named idea: accepted, "Sweep, don't default" struck.
16. Venues: accepted-modified, venues deferred to draft (not verified here); URL ambiguity flagged.
17. 8.1 pointer and table cap: accepted.

## Stage 1.6 orchestrator rulings (conservative defaults; author confirms in the PR)

**Budget:** pattern chapter, up to 2,800 prose words.

1. Thesis as folded. Verdict: Established, with a "Last reviewed: 2026-11" line. Explicit CoT on reasoning models is Superseded, interleaved thinking across tools is Emerging, and CoT as an oversight signal is Contested. Each verdict gets one argued sentence.
2. Code: yes, but stub-only. The new package `listing-studio/reasoning_budget/` runs an offline effort sweep over a scripted model that picks the cheapest passing level and prints the bill. No live sweep on Listing Studio; that would be a first-hand claim, which is the author's call. Tests use stdlib and pydantic only.
3. The starting-effort table stays in this chapter, kept short and framed as "start here, then sweep". Every row needs a cited source or is stated as a default to test. It does not move to Decision Frameworks.
4. "The reasoning bill" is plain wording only. It is not bolded and not presented as a named idea. Author checklist.
5. Map items that stay unverified (the Gemini 4 thinkingBudget behaviour, per-message output_config caching, Claude Code /effort and ultrathink, the OpenAI Sept 2024 post) ship only if the fact-checker opens a primary source. Otherwise they are cut.
6. No From-production callout and no coinage. Shipped chapters are not edited. The 1.5 and 2.5 cross-references stay plain text if those chapters are unmerged.

## Reconcile log (Stage 5)

Orchestrator notes:

1. Anthropic usage reporting: fixed. `usage.output_tokens_details.thinking_tokens` verified on the Extended thinking page; the word-count heuristic is gone from the chapter and `effort_example.py`.
2. Google token budget footnote: softened. No primary source opened for a 2.5 token budget, so the footnote and map name only thinking levels and thought signatures.
3. Cross-vendor claim on Anthropic-only evidence: softened. One rule is stated as general; the other two are labelled Anthropic's guidance.
4. "Start low" versus the table's "medium": fixed. Subtitle and In short now say "start each step as low as its kind of work allows"; table rows give actions.
5. Cap fact restated about eight times: fixed. Repeats cut.
6. Aphoristic closers: fixed. Cut or replaced with the concrete result of the run.
7. Undefined terms: fixed. Adaptive thinking, `redacted_thinking`, p50/p95 and MDF are glossed on first use (plus reasoning model, grader, Prop 65, reasoning items, thought signatures).
8. SVG numbers: fixed. Bars, labels and `<desc>` match the scripted run (120/0.50, 1,920/0.50, 6,420/1.00, 15,120/0.50; medium shipped), and the panel is labelled as invented numbers.
9. Cap 5,000 versus 2,000: fixed. Default cap is 5,000 in code and prose; step 5 is the explicit experiment of dropping it to 2,000.
10. Build listing incomplete: fixed. Added the `sweep-cases` and `sweep-main` blocks, `cheapest_passing`, and anchors that include imports and clients; three new tests; pytest 142 passed.

QA and second-engine findings:

11. Forced `tool_choice` and Sonnet 5.5 thinking defaults: fixed. Verified on the Thinking page; no up-front thinking uses `between_tools`.
12. "Behavioral signal, not a strict token budget" quote: rejected as a finding. Verbatim on the Effort page.
13. Structured-output overthinking generalized to all models: softened. Attributed to Anthropic's guidance for one model at `max`.
14. `gpt-6.2-sol` rejects `none`; effort values are model-dependent: fixed in code comments and the OpenAI footnote. The model ID itself is intentional.
15. Per-message effort and caching: fixed. Verified on the Effort page; added to the cache gotcha.
16. Shojaee and Lawsen "reasoning at all" debate: cut for budget and scope; author checklist.
17. "Superseded" wording for explicit CoT in the maturity paragraph: softened to a plain statement that adaptive thinking narrows the gap.
18. Liu "implicit statistical learning" example and the Korbak "fragile because" clause: cut, not verifiable against the cited abstracts.
19. Truncated replies graded as passes: fixed. `stop_reason == "max_tokens"` returns empty text and grades as a failure (Anthropic tab).
20. LangGraph tab truncation detection: deferred. The field was not verified for the wrapper.
21. Statistical uncertainty versus the tolerance band: deferred, partly addressed by the floor-and-tolerance pick.
22. Pointer to whole-run budgets: deferred to a later chapter.
23. Tree-of-thoughts search attribution: fixed. The search loop is attributed to code.
24. Map wording on a scope trim and the `thinking_tokens` anchor: fixed in this map.

## Second-engine review (post-draft)

Independent review of the finished chapter, code and map: 17 findings. 5 accepted, 8 accepted-modified, 4 rejected.

1. LangGraph tab skips the truncation check the prose promises: accepted. The wrapper exposes `finish_reason == "length"` (Chat Completions path) or `status == "incomplete"` (Responses path) in `response_metadata`; code fix and test scheduled, tab re-synced with it.
2. The sweep mixes a taxonomy case and a compliance case: accepted-modified. Both cases become inputs to the compliance-notice step (the phone case needs none); the scripted numbers stay the same, so the trace figures and the diagram do not change. Code, callout, trace steps 1 and 4 and the "one step sees both kinds of input" sentence move together.
3. Sampling-parameter 400 understated: accepted-modified. The Thinking page says non-default values fail on current models and, from API version `2026-10-21`, any value fails on every model. Both clauses now in chapter and map.
4. Attention cost and clearing old thinking: accepted-modified. Added that retained thinking can be cleared with context editing. Rejected the advice to strip blocks by hand (Anthropic's page says not to) and the attention-degradation claim (no primary source opened).
5. Dropped seam pointers, latency, o1 launch post: accepted-modified. Plain-text pointer to 4.6 added to the overthinking-attack gotcha; map item 7 aligned to the chapter, which tells readers to add p50/p95. Pointers to 2.6, 6.3 and 8.2 and the o1 launch post cut for the word ceiling; the post was never opened (Stage 1.6 ruling 5).
6. Litmus contradictions: accepted-modified. Map litmus line now matches the chapter and diagram (the model decides how much to think; code owns the ToT search loop). Chapter and diagram unchanged; they already agreed.
7. Non-standard "Superseded" tier and unsplit verdict: accepted. Tier removed from the map; the lens line names Established, Emerging and Contested separately; the Shojaee/Lawsen entry records the cut.
8. Thesis and opening: rejected. The opening is a provocation (a famous prompt that now buys little and is billed in full); the accuracy cost is argued in the third paragraph and Gotcha 2. "As low as its kind of work allows" is deliberate (Reconcile 4). The proposed "never a safe default" overclaims.
9. Venues missing: accepted-modified. Venues added where the arXiv record states one (Kojima, Wang, Yao, Turpin, Sprague, DeepSeek-R1, Gema); preprint labels added to Meincke, Lanham, Chen Y. and Korbak. Venues for Wei, Snell, s1, Chen X., Liu and Kumar not confirmed from a primary record; left unlabelled for the fact-checker.
10. Code diet: accepted. The cases-and-grader and entry-point listings are collapsed; code bytes unchanged.
11. Aliases and daily-tool anchor: accepted-modified. "test-time compute" and "reasoning tokens" added to the alias line (author checklist); Gulli 2026 check recorded ("effort controls"). The Claude Code effort anchor stays out: unverified, and no room under the ceiling.
12. Stateless OpenAI reasoning needs `include`: rejected. The Reasoning guide says encrypted reasoning content is returned by default in stateless mode and the `include` value is legacy.
13. Stale map notes and the Gemini URL: accepted-modified. Notes resolved; the cited URL stays, since the suggested one redirects to it, and the page documents only `thinking_level`.
14. Map over budget: accepted. Per-model beta headers and Chat Completions field names trimmed.
15. Carrier naming and the baseline wording: accepted. Map names step 7's launch insert; chapter says "baseline without up-front thinking"; the category-path point is moot once the category case goes.
16. LangGraph model rebuilt per call: rejected. Building the chat model is local and cheap; not a correctness issue.
17. Part index still marks 4.5 planned: rejected for this PR. Other pages are out of scope; left for the post-merge link pass.
