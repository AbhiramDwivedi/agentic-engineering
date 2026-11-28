# 8.6 Governance & Compliance

*The controls under the paperwork. Regulators, auditors and buyers ask overlapping questions about your system, and your code, never the model, has to hold the answers.*

## Why you'd reach for it

A customer asked Air Canada's website chatbot about a fare policy, got a wrong answer, and booked on the strength of it. When he claimed the refund the chatbot had promised, the airline argued, in effect, that the chatbot was responsible for its own words. The British Columbia Civil Resolution Tribunal disagreed and held the airline liable for negligent misrepresentation (a careless false statement that someone reasonably relied on), awarding CAD 812.02.[^1]

The award is small and settles no grand question of law. The tribunal applied ordinary negligent-misrepresentation law; the airline never said how its chatbot worked, and the ruling did not need to know. The same year the US Federal Trade Commission's Operation AI Comply, an enforcement sweep against deceptive AI claims, targeted DoNotPay, which had marketed "the world's first robot lawyer" without, the FTC alleged, testing whether its output matched a human lawyer's; the proposed settlement order carried $193,000.[^2] Both cases ran on existing law: negligence, and deceptive advertising. Consumer protection law has no AI exemption, and the AI-specific regimes arrive on top of it.

Say the system ships, then a merchant's security review, a regulator's letter or an angry shopper arrives, asking: which model wrote this, which prompt was live, who approved it, and did the person on the other end know they were talking to a machine?

Put that in a product-listing pipeline, the kind that turns a supplier feed into storefront pages. A kids' bunk bed goes live with a claim about the height of the safety rail around the top bunk, which the model wrote and nobody checked against the spec sheet. A parent complains. You need to show who let the claim through and which model and prompt produced it. A trace store that samples runs and keeps them for weeks may have lost that one.

The fix is a control plane: a small set of deterministic controls that your code runs beside the AI system, built once and reused. You map each rule that applies onto them, rather than building a compliance project per regulation.

You need it when:

- **The system acts or publishes** on behalf of the business: a listing goes live, a price changes, a customer gets an answer they will rely on.
- **A person talks to it** without necessarily knowing it is a model.
- **The use touches people's opportunities**, such as hiring, credit, or access to services, which is where the heavy regimes concentrate.
- **Someone outside will ask**: an enterprise buyer, an auditor, a regulator.

The counter-trigger: an internal prototype with no users and no actions needs an owner and an inventory entry. The AI Act exempts development before release, though other EU law, such as data protection, still applies.[^3] Building conformity machinery for it (the documentation and assessments that prove a system meets a rule) wastes the effort you will need for the system that does matter.

## What it actually is

Governance is the set of decisions an organisation can show it made about an AI system: what it is for, who may change it, what it may do, what gets recorded, and who can stop it. Compliance is the narrower act of showing that evidence to an outside party under a specific rule. The engineering core is four reusable controls, owned by your code: a classified inventory, a durable decision record, an enforceable override, and a user-facing disclosure. Regimes differ in dates, paperwork and penalties, and much of the evidence they ask for comes from those four. The rest is process: someone accepts the risk, evaluates changes before they ship, reviews on a schedule, and responds to incidents, which NIST spells out under GOVERN 1.5 and MANAGE 4.[^8]

![Your code holds four numbered controls around a model that drafts a bunk-bed listing with a rail-height claim: 1, an inventory row; 3, a publish gate where a merchandiser cuts the claim; 4, a code-rendered label; and 2, the decision record the gate writes, which the model never touches. Regimes on the right draw evidence from those controls.](governance-and-compliance-control-plane.svg)

Structurally, none of this is new. Inventories, change control, audit logs and kill switches are what regulated software teams have run for decades. The model proposes the listing, a merchandiser judges the claim, and your code enforces who may approve, records what happened, and labels the result. Two things are new. Some actors in your log are models whose behaviour can change when a vendor ships a new version, so the record has to carry the model and prompt version or it explains nothing. And in an agent loop the model chooses the next action, so the record has to be written at each step the harness executes, not once per run.

How proven is it? The component controls are established; US rules for electronic records in FDA-regulated work, for instance, require time-stamped audit trails in which "record changes shall not obscure previously recorded information".[^13] Assembling them around agents, and the AI-specific layer, is still emerging: the EU AI Act's obligations apply in phases, so its enforcement practice is still forming.[^6] Machine-readable marking of generated text has no settled method. Images have a working standard, Content Credentials (C2PA): a signed provenance record that the tool at verify.contentauthenticity.org reads from any file carrying one.[^12] Raji and colleagues argue for internal audits built into every stage of development, where earlier audits were mostly external and after deployment.[^11]

Three neighbours: [8.1 Observability](seeing-inside.md) captures traces for debugging, while the decision record must be complete, access-controlled and kept for a fixed period; [4.3 Human-in-the-Loop](../craft/human-in-the-loop.md) builds the approval gate, and governance keeps the evidence it ran; [4.4 Guardrails & Safety](../craft/guardrails-and-safety.md) blocks bad outputs, and governance records decisions about the ones that got through.

### Classify first, then map the rule

The EU AI Act (Regulation (EU) 2024/1689, amended in July 2026 by Regulation (EU) 2026/1744) sorts systems by what they are used for. A short list of practices is banned outright (Art. 5). A system is high-risk by one of two routes: it is a product, or a safety component of one, under the product-safety laws listed in Annex I (Art. 6(1)); or it serves one of the specific uses listed in Annex III, under headings such as employment, education, credit and law enforcement (Art. 6(2)). Art. 6(3) lets some Annex III systems out, never one that profiles people.[^3] No Annex III use covers product descriptions, and a listing generator is not a component of the bed it describes, so it falls outside both routes even when the copy makes safety claims. A hypothetical model that ranked applicants for the company's warehouse jobs is a listed employment use. The same team can run both.

Your role matters as much as the use. The provider develops a system and puts it on the market under its own name; the deployer uses one under its authority. Art. 25(1) turns a deployer into a provider, with the heavier duties, if it puts its own name on a high-risk system, substantially modifies one that stays high-risk, or repurposes a system that was not high-risk into a use that is.[^4]

The duties a commerce team is most likely to meet are the transparency rules in Art. 50.[^5] Providers must make systems that talk to people tell them they are dealing with AI (Art. 50(1)), and must mark synthetic output in a machine-readable way, except where the system only assists standard editing (Art. 50(2)). Deployers must disclose deep fakes (realistic generated or altered images, audio or video), with a lighter duty for evidently artistic or satirical work. They must also disclose AI-written text published to inform the public on matters of public interest, unless a person reviewed it and holds editorial responsibility (Art. 50(4)). Art. 50 has applied since 2 August 2026; providers whose systems were already on the market then have until 2 December 2026 for the Art. 50(2) marking. A chat assistant looks like the Art. 50(1) case. Product copy reads as commercial rather than public-interest text, which suggests Art. 50(4) does not reach it. If you built the listing generator yourself, though, you may be its provider, and then Art. 50(2) marking is the open question: the visible label in this chapter tells a person, and it does not mark the text for a machine. Art. 4, as amended, separately asks providers and deployers to take measures to support AI literacy among their staff; the penalty rules are in the notes.[^6]

If a system does land in high-risk, the runtime duties are ones you would recognise: automatic event logs (Art. 12(1)), human oversight "commensurate with the risks, level of autonomy and context of use", including a way to stop the system (Art. 14(3)-(4)), and deployers keeping the logs under their control for at least six months (Art. 26(6)). As amended, they apply from 2 December 2027 for Annex III uses and 2 August 2028 for Annex I products.[^7]

Outside the EU, the NIST AI Risk Management Framework (NIST AI 100-1, January 2023) offers a common vocabulary in four functions: GOVERN sets policies and roles; MAP sets the context and risks of a system; MEASURE analyses them; MANAGE treats them.[^8] Its Generative AI Profile (NIST AI 600-1, July 2024) adds generative risks, including value-chain and component integration: the risk of building on someone else's model.[^9] ISO/IEC 42001 sets the requirements for an AI management system and, unlike NIST, can be certified against.[^10] US state laws and sector rules are beyond a single page.

None of this is legal advice: which article binds you, and in what role, is for counsel, the Art. 50 readings included. The engineering question is whether, when counsel answers it, your system already produces the evidence.

## How to do it

Start with the inventory, the cheapest control and the one that drives the others: a table in the repo, one row per AI system and its vendors (the companion code has none). Beside it sit a change log (who changed the model, prompt or tools, and who approved) and an incident log. Two rows might read:

| System | Owner | Purpose | Risk class | Role | Model, prompt | Tools |
|---|---|---|---|---|---|---|
| Listing pipeline | Catalog lead | Draft product pages | Not high-risk; Art. 50 with counsel | Provider | pinned, `listing-copy@v14` | `publish_listing` |
| Warehouse screen (hypothetical) | HR lead | Rank applicants | High-risk (Annex III) | Deployer | vendor, `screen@v3` | none |

Then the decision record. Your code writes one JSON line per consequential action: a publish, a price change, an answer a customer will rely on. The model never writes it and never sees it. The companion module imports only the standard library and pydantic:

```python
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Callable, Literal, Optional

from pydantic import BaseModel
```

The contract is the record itself:

```python
class DecisionRecord(BaseModel):
    record_id: str
    at: str                       # UTC timestamp, set by the writer
    actor: str                    # who acted: an agent name or a human id
    action: str                   # what happened, e.g. "publish_listing"
    reason: str                   # why, in the actor's words
    model: str                    # model version that produced the output
    prompt_version: str           # which prompt text was live
    subject: str                  # the affected artifact, e.g. "listing:bunk-bed-0417"
    run_id: str                   # the run that produced the draft
    status: Literal["proposed", "approved", "rejected", "executed", "failed"]
    output_ref: Optional[str] = None      # hash or id of the draft decided on
    delegated_by: Optional[str] = None    # human whose rule an agent acted under
    overridden_by: Optional[str] = None   # human who changed the outcome
    corrects: Optional[str] = None        # record_id this line supersedes
    outcome_of: Optional[str] = None      # approval this executed/failed line reports on
```

`model` and `prompt_version` are the fields easiest to leave out and most missed later, because a review signed off last month says nothing about the model your vendor shipped last week. `subject` and `status` name the listing and its fate. `overridden_by` is the override made visible: an empty field means no person changed the outcome. `corrects` keeps the record append-only when something was wrong, and `outcome_of` links an outcome to its approval.

The writer:

```python
class RecordWriter:
    """Append-only: the file is opened in append mode and never rewritten."""

    def __init__(self, path: Path, now: Callable[[], datetime] | None = None):
        self.path = Path(path)
        self._now = now or (lambda: datetime.now(timezone.utc))
        self._count = sum(1 for _ in self.path.open()) if self.path.exists() else 0

    def write(self, **fields) -> DecisionRecord:
        rec = DecisionRecord(
            record_id=f"rec-{self._count + 1:06d}",
            at=self._now().isoformat(),
            **fields,
        )
        with self.path.open("a", encoding="utf-8") as f:
            f.write(rec.model_dump_json() + "\n")
        self._count += 1  # only after the line is on disk; a failure stops the action
        return rec

    def correct(self, record_id: str, **fields) -> DecisionRecord:
        # A correction is a new line; the original stays exactly as written.
        return self.write(corrects=record_id, **fields)

    def read_all(self) -> list[DecisionRecord]:
        with self.path.open(encoding="utf-8") as f:
            return [DecisionRecord(**json.loads(line)) for line in f]

    def execute(self, approval: DecisionRecord, side_effect: Callable[[], None], **fields):
        if approval.status != "approved":
            raise ValueError("only an approved record may be executed")
        try:
            side_effect()  # the approval line is already on disk
        except Exception as exc:
            self.write(**{**fields, "reason": str(exc)}, status="failed",
                       outcome_of=approval.record_id)
            raise
        return self.write(**fields, status="executed", outcome_of=approval.record_id)

    def unfinished(self) -> list[DecisionRecord]:
        # Approved, but no executed/failed line points at it: a crash in between.
        records = self.read_all() if self.path.exists() else []
        done = {r.outcome_of for r in records}
        return [r for r in records if r.status == "approved" and r.record_id not in done]
```

The clock is injected for deterministic tests. The id counts lines on disk, so reopening continues the numbering, and the count advances only after the write.

One run, for the bunk bed:

1. The listing agent drafts the copy with a rail-height claim. Your publish gate (the check before anything goes live) holds it for a person: a safety claim. Your code writes `rec-000001`: `proposed`, with the draft's `output_ref`, model and `listing-copy@v14`.
2. A merchandiser finds the rail height overstated and cuts the claim. `correct("rec-000001", ...)` appends `rec-000002`: `approved`, the merchandiser as actor and `overridden_by`, the edited draft's `output_ref`. `rec-000001` stays, byte for byte.
3. `execute(...)` publishes and appends `rec-000003`: `executed`, `outcome_of: "rec-000002"`.
4. `read_all()` answers which listing, what the model proposed, with which model and prompt, who changed it and why, and that it published.

The approval is written before the action runs, a write that fails stops the action, and `unfinished()` finds an approval that never reached an outcome.

The companion code stops at the record and the label. The gate and the override are yours to write, and both are small: the gate is the function in your publish path that holds a draft with safety claims until a named person signs off, and the override is that person's power there to change or reject it, recorded through `correct`. An unchanged approval appends a line with the merchandiser as actor and `overridden_by` empty.

The disclosure label is the last control, and it is a pure function so that code, never the model, decides what the user is told:

```python
def disclosure_label(
    *, surface: str, ai_generated: bool, human_reviewed: bool = False
) -> str:
    """Return the label to show, or "" when nothing needs disclosing."""
    if not ai_generated:
        return ""
    if surface == "chat":
        return "You are chatting with an AI assistant."
    if human_reviewed:
        return "Written with AI, reviewed by a person."
    return "Written by AI."
```

Letting the model introduce itself fails silently when a prompt edit or a long conversation drops the line; a label in the page template does not. The caller already knows `surface` and `ai_generated`: which template it renders, and whether a model wrote the text.

> **In Listing Studio.** The drafting step includes a compliance-reviewer persona, a model prompted to read the draft as a compliance officer would; it is advisory. The control is the publish gate. The pipeline lists the draft's safety claims, such as rail heights or weight limits, in `compliance.safety_claims[]`, and a non-empty list means no listing goes live without a merchandiser's sign-off and a decision record. The shopper assistant, the platform's customer-facing chat, shows the chat label on every session.

A gate keyed on an extracted list misses whatever the extraction misses. Fail closed: hold the draft when the list is absent, and add a rule your code owns, such as holding every listing in a children's category.

### From one surface to many agents

As agents multiply and choose their own steps, three things change.

The record has to name the human who delegated the authority, in `delegated_by`, as well as the agent that used it. When the repricer, an agent that adjusts prices within set rules, changes a price at 3 a.m., the record should say which person approved the rule it ran under.

Pin model and prompt versions and change them on purpose, re-evaluating before a new version goes live, since silent upstream drift voids a prior review; [4.1 Prompt Architecture & Management](../craft/prompts-are-source-code.md) covers prompts and [8.2 Which Model?](which-model.md) models.

The tools an agent may call belong in the inventory, as an approved registry, so a new MCP server is a change with an approver like any other ([2.4 MCP](../the-unit/mcp.md), [2.6 The Harness](../the-unit/the-harness.md), [8.5 Locks, PII & Identity](locks-pii-identity.md)).

## Gotchas

1. **Treating traces as the record.** Trace stores are usually tuned for debugging, sampled and expired on a schedule anyone on the team can change. A compliance record has to be complete, access-controlled and kept for a set period, at least six months for a high-risk deployer under Art. 26(6).[^7] Shared infrastructure is fine if it meets those terms; otherwise write the record separately.
2. **Calling append-only tamper-proof.** The companion writer is append-only by convention: nothing in it stops someone with file access from editing a line. For a record outsiders must trust, put it on storage with a write-once retention lock (storage that refuses edits and deletes until a set date), or chain each line to the hash of the one before and publish the latest hash where the log's writers cannot edit it, so a rewrite or a cut tail shows on checking. The companion code does neither. It also reads its line count once, at construction, so two writers on one file hand out the same id; put one writer service in front of the store, or take the id from a database sequence.
3. **Becoming a provider by accident.** The Art. 25 triggers above can move you into the provider's duties.[^4] Re-check the inventory row when the purpose changes, as well as when the code does.
4. **Building the binder instead of the controls.** A policy document, a risk register and a model card with no runtime control behind them produce paperwork that describes a system nobody can show is behaving.
5. **Letting the harness change itself unrecorded.** A system that edits its own prompts or tools needs each diff recorded with an approver; [9.7 Self-Improving Systems](../frontier/self-improving-systems.md) goes further.

## In short

Give every AI system an inventory row with an owner and a risk class. Have your code write a decision record, with the model and prompt version, on every consequential action; keep it complete whatever your traces keep, and do not call it tamper-evident until the storage makes it so. Make the override stop the action and show in the record, and render the disclosure label in code. Then hand the classification question to counsel, and map the answer onto controls you already run.

<small class="chapter-meta">**Maturity: Established (core runtime controls) · Emerging (enforcement and AI-specific standards)** · *Who decides:* your code · *Grounding:* companion repo + research · *Last reviewed:* 2026-11</small>

## Sources

[^1]: *Moffatt v. Air Canada*, 2024 BCCRT 149 (British Columbia Civil Resolution Tribunal, 14 February 2024). <https://www.canlii.org/en/bc/bccrt/doc/2024/2024bccrt149/2024bccrt149.html>. A tribunal decision, not a court judgment.
[^2]: US Federal Trade Commission, "FTC Announces Crackdown on Deceptive AI Claims and Schemes" (25 September 2024), the Operation AI Comply announcement including DoNotPay. <https://www.ftc.gov/news-events/news/press-releases/2024/09/ftc-announces-crackdown-deceptive-ai-claims-schemes>. The $193,000 figure is the proposed order as announced.
[^3]: Regulation (EU) 2024/1689 (the AI Act) as amended by Regulation (EU) 2026/1744 of 8 July 2026 (in force 27 July 2026), Arts. 2(8), 5 and 6 and Annexes I and III. <https://eur-lex.europa.eu/eli/reg/2024/1689/oj>, <https://eur-lex.europa.eu/eli/reg/2026/1744/oj>; consolidated text at the Commission's AI Act Service Desk, <https://ai-act-service-desk.ec.europa.eu/en/ai-act/article-6>. Art. 6(3): an Annex III system is not high-risk where it poses no significant risk of harm, for example when it performs only a narrow procedural task or improves a completed human activity, but one that profiles natural persons always is. Art. 6(1) needs the product to require third-party conformity assessment under Annex I, and the amended Art. 6(1a) excludes systems used solely for non-safety aspects such as user assistance or quality control. Art. 2(8) excludes research, testing and development before a system is placed on the market, which must still comply with applicable Union law; testing in real-world conditions is not excluded.
[^4]: Regulation (EU) 2024/1689 as amended, Art. 25(1)(a)-(c). <https://ai-act-service-desk.ec.europa.eu/en/ai-act/article-25>. Point (b) covers a substantial modification made "in such a way that it remains a high-risk AI system"; point (c) covers changing the intended purpose of a system not classified as high-risk so that it becomes one.
[^5]: Regulation (EU) 2024/1689 as amended, Art. 50(1), 50(2) and 50(4); Art. 4 on AI literacy; Art. 111(4) on the 2 December 2026 marking deadline for systems placed on the market before 2 August 2026; Art. 113 for the 2 August 2026 general application date. <https://ai-act-service-desk.ec.europa.eu/en/ai-act/article-50>, <https://ai-act-service-desk.ec.europa.eu/en/ai-act/article-4>, <https://ai-act-service-desk.ec.europa.eu/en/ai-act/article-113>. The amended Art. 4 states that it does not require any specific level of AI literacy of any individual.
[^6]: Regulation (EU) 2024/1689, Art. 99(1) and 99(4). <https://eur-lex.europa.eu/eli/reg/2024/1689/oj>. Member States set the penalties (Art. 99(1)). For the listed operator obligations, which include the deployer duties in Art. 26 and the transparency duties in Art. 50, Art. 99(4) allows fines of up to EUR 15,000,000 or 3% of worldwide annual turnover, whichever is higher. For SMEs, including start-ups, each fine is capped at whichever of the two is lower (Art. 99(6)), and the 2026 amendment extends that lower cap to small mid-cap enterprises for Art. 99(4) and (5) fines (Art. 99(6a)). <https://ai-act-service-desk.ec.europa.eu/en/ai-act/article-99>. Art. 4 is not on the Art. 99(4) list, so its enforcement falls to national rules under Art. 99(1). Application dates are phased (Art. 113) and were moved by Regulation (EU) 2026/1744.
[^7]: Regulation (EU) 2024/1689 as amended, Art. 12(1), Art. 14(3)-(4), Art. 26(6) and Art. 73; application dates in Art. 113(c), as amended by Regulation (EU) 2026/1744 (<https://ai-act-service-desk.ec.europa.eu/en/ai-act/article-113>). <https://artificialintelligenceact.eu/article/12/>, <https://artificialintelligenceact.eu/article/14/>, <https://artificialintelligenceact.eu/article/26/>, <https://artificialintelligenceact.eu/article/73/>. Providers of high-risk systems must also report serious incidents to the market surveillance authorities where they occur (Art. 73(1)). Providers of general-purpose AI models have a separate set of duties in Chapter V of the Act.
[^8]: NIST, *Artificial Intelligence Risk Management Framework (AI RMF 1.0)*, NIST AI 100-1 (January 2023). <https://doi.org/10.6028/NIST.AI.100-1>. GOVERN 1.5 covers ongoing monitoring and periodic review, GOVERN 1.6 the inventory of AI systems, and MANAGE 4.1-4.3 post-deployment monitoring, override, incident response and recovery.
[^9]: NIST, *Artificial Intelligence Risk Management Framework: Generative Artificial Intelligence Profile*, NIST AI 600-1 (July 2024). <https://doi.org/10.6028/NIST.AI.600-1>
[^10]: ISO/IEC 42001:2023, *Information technology: Artificial intelligence: Management system*, first edition, December 2023. <https://www.iso.org/standard/81230.html>. Quoted from the publisher's abstract; the full text is paywalled and was not read.
[^11]: Raji, I. D., et al., "Closing the AI Accountability Gap: Defining an End-to-End Framework for Internal Algorithmic Auditing" (2020). <https://arxiv.org/abs/2001.00973>
[^12]: Content Authenticity Initiative, Content Credentials verification tool (C2PA standard). <https://verify.contentauthenticity.org/>
[^13]: US Code of Federal Regulations, 21 CFR 11.10(e), controls for closed systems handling electronic records. <https://www.law.cornell.edu/cfr/text/21/11.10>

## See also

- [8.1 Observability](seeing-inside.md), for the traces the decision record must not be confused with.
- [4.3 Human-in-the-Loop](../craft/human-in-the-loop.md), for building the approval gate whose outcome the record keeps.
- [4.4 Guardrails & Safety](../craft/guardrails-and-safety.md) and [4.6 Prompt Injection & the Lethal Trifecta](../craft/prompt-injection.md), for the filters and red-teaming that sit in front of the record.
- [4.1 Prompt Architecture & Management](../craft/prompts-are-source-code.md), for the prompt versions the record points at.
- [8.2 Which Model?](which-model.md), for the model and vendor choices whose versions you pin.
- [8.4 Controlling Cost](controlling-cost.md), for spend caps, the other runtime limit an approver signs off.
- [8.5 Locks, PII & Identity](locks-pii-identity.md), for the identity and data-protection engineering this chapter leaves out.
- [9.7 Self-Improving Systems](../frontier/self-improving-systems.md), for governing a harness that changes itself.
- [The Security Posture Map](../catalogs/security-posture.md), for the security controls catalogued in one place.

## Further reading

- [Regulation (EU) 2024/1689 on EUR-Lex](https://eur-lex.europa.eu/eli/reg/2024/1689/oj): the AI Act itself, the only authoritative text; Arts. 6, 25, 26 and 50 are the ones a product team reads first.
- [NIST AI 100-1](https://doi.org/10.6028/NIST.AI.100-1): the AI RMF and its four functions, the shared vocabulary for governance conversations.
- [NIST AI 600-1](https://doi.org/10.6028/NIST.AI.600-1): the Generative AI Profile, with the risks specific to building on foundation models.
- Raji et al., ["Closing the AI Accountability Gap"](https://arxiv.org/abs/2001.00973): a strong argument for audits that run through development instead of after it.
