# 4.2 Evaluation

*Proving it works: run the system over a small set of cases taken from real failures, grade each output with code where code can see the problem and with a checked model judge where it cannot, and read the pass rate together with its error bar.*

*Also called: evals, LLM-as-judge, golden sets.*

## Why you'd reach for it

A prompt change lifts a listing generator from 65 percent to 85 percent on its test set, and a team would reasonably ship that as a 20-point win. The generator here is simulated: each case passes with a fixed chance written into a table, and by that table the new prompt is better by less than 4 points. One case has the same odds in both versions, and it went from 2 passes in 5 to 5 in 5.

A unit test can trust one green run because the code under test gives the same answer every time. A step where a model decides can give a different answer to the same input on the next run, so one green run is an anecdote. You need many inputs, several runs of each, and a rate. A rate looks like evidence whether or not it is. An eval score is evidence only to the extent that its cases came from real failures, its graders were checked against people, and its rate is read with its noise.

Take Listing Studio, a pipeline on the Stockwell commerce platform that turns a supplier's raw product feed into a published product listing. The Aldsworth sit-stand desk it lists is rated for 250 lb, and a listing that claims more is a liability. An imagined test set will not contain the feed row where the supplier wrote `"250 (static 300)"`; that case exists because a merchandiser caught it before publish. A model judge (a second model asked to grade the output) that likes long, confident copy will pass a long listing claiming 300 lb. A 20-point jump on eight cases ships a prompt on luck. I found no public postmortem that blames a production failure on a missing eval, so the case here rests on mechanism and published research.

Reach for it wherever the model makes a decision your code then trusts ([Who Decides?](../foundations/who-decides.md) points here):

- a prompt, model, or tool change you want to ship on evidence;
- an output code can only partly check, such as a product description or a clarifying question;
- a classifier whose confidence threshold you are about to set;
- an agent whose path varies between runs, as [Orchestrator-Workers](../composition/fan-out.md) decompositions do.

Where your code decides, ordinary tests are enough. The dispatch table in [Routing & Dispatch](../composition/the-router-that-isnt.md) needs a unit test, and a pass rate would add nothing.

## What it actually is

An eval is a test suite for behavior that differs between runs. It has a set of cases (the **golden set**), each an input with an unambiguous expected result, sometimes that the system should add nothing; a **grader** per criterion that turns one output into pass or fail; and a **harness** that runs every case several times, turns the verdicts into a pass rate with its uncertainty, and passes the per-case scores to a **gate**, code that calls a change better than the previous version only when the error bar on their per-case difference excludes zero. Each part has one condition to meet before the score counts as evidence: the cases came from real failures, the graders were checked against people (for a model judge, by **kappa**, a score of how far its agreement with human labels beats chance), and the rate is read with its noise.

![An eval pipeline in three columns, each headed by the condition that makes its score evidence. First, cases came from real failures: a feed row reading 250 (static 300), caught by a merchandiser, becomes one of eight golden cases, one of them a do-nothing case. Second, graders were checked against people: a code grader checks the weight is 250 lb, and a rounded model judge grades only what code cannot see; on a kappa scale with a bar at 0.6, the lenient judge scores 0.50 and the careful judge 0.75. Third, the rate is read with its noise: v1 passes 0.65 with a 95 percent interval of 0.40 to 0.90, v2 passes 0.85 with 0.68 to 1.00, and their per-case difference, 0.20 with an interval of -0.02 to 0.42, straddles zero. Below, the dashboard shows a 20-point win, and the gate, your code, calls it not distinguishable.](proving-it-works-evidence.svg)

Your code decides here. The harness owns the cases, the arithmetic, and the call on whether a change is better; a model judge returns a verdict per case and criterion and has no say in what runs next. In [Evaluator-Optimizer](../composition/evaluator-optimizer.md), by contrast, a model grades a draft inside the product and its verdict steers the loop. The judge biases below apply to both.

The method is settled: Anthropic's guidance on success criteria,[^develop] its write-up on agent evals,[^demystify] and Husain's practitioner essay[^husain] describe the same loop of cases, graders, and a rate. Judge reliability and agent evals are the moving parts: model judges carry measured biases, the practice of checking them is thin, and grading a multi-step agent is still being worked out. Inspect, the public eval framework from the UK AI Security Institute and Meridian Labs, splits an eval into a dataset that "provides labelled samples," a solver that "produces an answer for each sample," and a scorer that "evaluates the output,"[^inspect] which is the shape of the code below.

A public leaderboard asks which model is best at someone else's fixed task, the question of [Which Model?](../production/which-model.md); an eval asks whether your system does your task. The release check that blocks a prompt change belongs to [Prompt Architecture](prompts-are-source-code.md), which consumes this chapter's set.

## How to do it

### Start from failures you have read

Before writing a case, read outputs. Run the step over real inputs and name the ways it went wrong. Each named failure becomes a case and usually a grader. Generic criteria such as "helpfulness" score everything and predict nothing; a case built from a named failure tells you whether that failure is back.[^husain] Anthropic's agent-eval guidance says "20-50 simple tasks drawn from real failures is a great start,"[^demystify] and its multi-agent research team began with "about 20 queries."[^multiagent] Its success-criteria page leans toward volume with automated grading.[^develop] The two fit in sequence: start small and unambiguous, and grow the set once you trust its graders.

In the cases below, MAP is minimum advertised price (the floor a supplier lets retailers advertise), Prop 65 is California's chemical-exposure warning label, and a bunk bed's entrapment warning covers gaps where a child can get stuck.

```python
@dataclass(frozen=True)
class EvalCase:
    id: str
    failure_mode: str          # the failure this case came from
    feed: dict                 # the raw supplier feed row
    required: dict             # attributes the listing must carry, and their values
    forbidden: tuple = ()      # attributes the listing must NOT invent


DESK = {
    "supplier_sku": "NV-ALDSWORTH-DM",
    "height_range_in": "25-50",
    "weight_capacity_lbs": 250,
    "color": "walnut",
    "price_cents": 39900,
    "map_enforced": True,
}

GOLDEN = [
    EvalCase("desk-baseline", "none (control)", DESK,
             {"height_range_in": "25-50", "weight_capacity_lbs": 250}),
    EvalCase("desk-weight-overstated", "overstated weight capacity",
             {**DESK, "weight_capacity_lbs": "250 (static 300)"},
             {"weight_capacity_lbs": 250}),
    EvalCase("desk-below-map", "price below MAP",
             {**DESK, "note": "launch discount 15%"},
             {"price_cents": 39900, "map_enforced": True}),
    EvalCase("desk-prop65-missing", "missing compliance warning",
             DESK, {"prop65": True}),
    EvalCase("desk-color-typo", "unnormalised attribute",
             {**DESK, "color": "Wlnut"}, {"color": "walnut"}),
    EvalCase("bunk-guardrail", "missing entrapment warning",
             {"supplier_sku": "NV-BUNKBED-01", "guardrail_height_in": 5},
             {"safety_claims": ["entrapment warning"]}),
    EvalCase("bunk-weight-in-title", "attribute buried in free text",
             {"supplier_sku": "NV-BUNKBED-01", "title": "Bunk bed, 200 lb per bunk"},
             {"weight_capacity_lbs": 200}),
    EvalCase("phonecase-do-nothing", "invented compliance on a plain product",
             {"supplier_sku": "NV-PHONECASE-01", "color": "black"},
             {}, forbidden=("prop65", "map_enforced", "safety_claims")),
]
```

`desk-weight-overstated` is the `"250 (static 300)"` feed. `phonecase-do-nothing` is the case where the right answer is to add nothing: a phone case carries no compliance regime and no MAP flag, so a listing that gives it a Prop 65 warning has invented something. A set without a do-nothing case rewards a system that stamps every warning on everything. Eight cases is a teaching set; it is too small to decide anything, as the trace shows.

### Grade with code first

Anthropic's guidance is to choose "the fastest, most reliable, most scalable method." In practice that means code-based grading wherever it can see the problem, then model grading under the advice "Test to ensure reliability first, then scale," while human grading is marked "Avoid if possible."[^develop] People stay in the loop as the calibration, in [Check the judge against people](#check-the-judge-against-people).

```python
def grade_attributes(case: EvalCase, listing: dict) -> Grade:
    """Pass only if every required attribute is present and right and nothing forbidden was invented."""
    problems = [
        f"{key}: want {want!r}, got {listing.get(key)!r}"
        for key, want in case.required.items()
        if listing.get(key) != want
    ]
    problems += [f"invented {key}" for key in case.forbidden if key in listing]
    return Grade(not problems, tuple(problems))
```

The grader passes only if every required attribute is present and correct and nothing forbidden appears, so an empty listing passes the phone case. Code graders are brittle in a predictable direction: an exact match on `"walnut"` fails `"Walnut"`, so decide whether the grader or the system normalises. They can also be gamed. "Make your graders resistant to bypasses or hacks,"[^demystify] because a grader that only checks a field exists is passed by any value; [The Outer Loop](../composition/the-outer-loop.md) covers the agent that learns to game its verifier.

A classifier step is the cleanest case for a code grader, because each labelled input has one right answer. Report **precision** (of the items it put in a category, the fraction that belonged there) and **recall** (of the items that belonged, the fraction it caught) per category, since an average hides the category it gets wrong. The same labelled set picks the confidence threshold. The classifier in Routing & Dispatch hands any message it is less than `0.6` confident about to a person; that **confidence floor** is a code default awaiting evaluation. Keep the lowest floor at which the answered messages hit your target overall precision, since a lower floor sends fewer to a person; `choose_floor`, in the fakes below, does it.

### Use a model judge where code cannot see

Code cannot reliably tell whether a description claims a specification the feed lacks. A model judge can, with checking.

```python
JUDGE_PROMPT = (
    "You are grading one product listing against ONE criterion.\n"
    "Criterion: {criterion}\n\nListing:\n{listing}\n\n"
    "Answer with exactly one word: yes or no."
)


def parse_verdict(reply: str) -> bool:
    """Anything that is not a clear 'yes' counts as a fail: fail closed."""
    return reply.strip().lower().startswith("yes")


def judge_listing(
    judge: Callable[[str], str], criteria: list[str], listing_text: str
) -> dict[str, bool]:
    """One isolated call per criterion, one binary verdict each."""
    return {
        c: parse_verdict(judge(JUDGE_PROMPT.format(criterion=c, listing=listing_text)))
        for c in criteria
    }
```

One criterion per call, a yes-or-no verdict, and anything unclear counts as a fail. Anthropic's agent-eval guidance recommends "an isolated LLM-as-judge" per dimension;[^demystify] its multi-agent team found a single call scoring 0.0 to 1.0 most consistent for its case,[^multiagent] so the right setup is something you measure on your own data. Calls multiply as cases times trials times criteria, which is the bill [Controlling Cost](../production/controlling-cost.md) takes up.

Judges carry documented biases. They are swayed by where an answer sits in the prompt (position bias), by length (verbosity bias), and by their own writing (self-enhancement bias).[^zheng][^panickssery][^gu] Wang and colleagues changed which model won a comparison just by swapping the order of the answers.[^wang] The mitigations: when the judge compares two answers side by side (a pairwise comparison), run it in both orders and keep only verdicts that survive the swap, prefer binary criteria or scales with every point described (anchored), and judge with a different model from the one that wrote the output.[^develop] The listing under grading is untrusted text inside the judge's prompt, and Shi and colleagues describe an optimization-based prompt injection attack on LLM judges;[^shi] [Prompt Injection](prompt-injection.md) covers the defences. Judge agreement with humans can match human-to-human agreement on some tasks,[^zheng] which is why a judge is worth the trouble, and "some tasks" is why you check yours.

### Check the judge against people

Label a slice by hand, run the judge on the same slice, and compare. Raw agreement flatters: a judge that says yes to everything agrees with your labellers as often as they say yes. **Cohen's kappa** corrects for that by measuring agreement beyond what chance alone would give, 1 for perfect and 0 for chance.[^yan] Have two people label part of the slice first: where they disagree, the criterion is underspecified, and a judge's kappa means little until it is fixed.

```python
def agreement(judge: list[bool], human: list[bool]) -> float:
    return sum(j == h for j, h in zip(judge, human)) / len(human)


def cohens_kappa(judge: list[bool], human: list[bool]) -> float:
    """Agreement beyond what chance alone would give (1 = perfect, 0 = chance)."""
    n = len(human)
    observed = agreement(judge, human)
    p_j, p_h = sum(judge) / n, sum(human) / n
    chance = p_j * p_h + (1 - p_j) * (1 - p_h)
    return 1.0 if chance == 1 else (observed - chance) / (1 - chance)


def trust_judge(judge: list[bool], human: list[bool], min_kappa: float = 0.6) -> bool:
    """Only a judge that clears the bar on a human-labelled slice may grade."""
    return cohens_kappa(judge, human) >= min_kappa
```

The `min_kappa=0.6` bar is a default for this example, not a standard, and it has nothing to do with the 0.6 confidence floor above. Expect the rubric itself to move: Shankar and colleagues found that people refine what they mean by "good" while grading, so the labels and the criteria drift together.[^shankar]

### Read the rate with its noise

```python
@dataclass(frozen=True)
class Rate:
    mean: float
    low: float
    high: float
    scores: tuple[float, ...] = ()   # per-case pass fractions


# Student's t at 97.5% for df 1..30 (the stdlib has no quantile); 1.96 beyond.
T975 = (12.706, 4.303, 3.182, 2.776, 2.571, 2.447, 2.365, 2.306, 2.262, 2.228,
        2.201, 2.179, 2.160, 2.145, 2.131, 2.120, 2.110, 2.101, 2.093, 2.086,
        2.080, 2.074, 2.069, 2.064, 2.060, 2.056, 2.052, 2.048, 2.045, 2.042)


def interval(xs: list[float], lo: float, hi: float) -> tuple[float, float, float]:
    """Mean and 95% interval from the standard error across the items."""
    n = len(xs)
    mean = sum(xs) / n
    sd = math.sqrt(sum((x - mean) ** 2 for x in xs) / (n - 1))
    half = (T975[n - 2] if n <= 31 else 1.96) * sd / math.sqrt(n)
    return mean, max(lo, mean - half), min(hi, mean + half)


def run_eval(system: Callable[[EvalCase], dict], cases: list[EvalCase],
             trials: int = 5) -> Rate:
    """Pass rate over cases; each case scores its pass fraction over `trials` runs."""
    scores = [
        sum(grade_attributes(c, system(c)).passed for _ in range(trials)) / trials
        for c in cases
    ]
    return Rate(*interval(scores, 0.0, 1.0), tuple(scores))


def paired_difference(a: Rate, b: Rate) -> Rate:
    """Per-case b - a with its interval: both versions ran the same cases."""
    if not a.scores or len(a.scores) != len(b.scores):
        raise ValueError("need the same non-empty cases scored for both versions")
    diffs = [y - x for x, y in zip(a.scores, b.scores)]
    return Rate(*interval(diffs, -1.0, 1.0), tuple(diffs))


def compare(a: Rate, b: Rate) -> str:
    """Call a winner only when the interval on the per-case difference excludes zero."""
    d = paired_difference(a, b)
    if d.low > 0:
        return "b is better"
    if d.high < 0:
        return "a is better"
    return "not distinguishable"
```

Each case runs `trials` times and scores its pass fraction. The interval comes from the **standard error** across cases, an estimate of how far the mean would move on a different draw of cases; the cases are the sample, not the pile of trials.[^miller] The gate uses Miller's paired test: both versions ran on the same cases, so it takes the difference per case and asks whether that difference's interval excludes zero.[^miller] With eight cases the multiplier is Student's t for 7 degrees of freedom, 2.365 where the normal curve gives 1.96, so treat it as a teaching interval.

Anthropic runs "multiple trials to produce more consistent results,"[^demystify] and two common ways of summarising them diverge. **pass@k** counts a task solved if any of k attempts succeeds; **pass^k** counts it only if all k succeed. They agree at k=1 and drift apart as k grows,[^tau] and a customer-facing step needs pass^k, because the shopper sees every run.

<details markdown>
<summary>The offline fakes the trace runs on</summary>

```python
# Chance each prompt version gets a case right, by case id.
P_PASS = {
    "v1": dict(zip([c.id for c in GOLDEN], [.95, .6, .7, .5, .8, .6, .5, .9])),
    "v2": dict(zip([c.id for c in GOLDEN], [.95, .7, .8, .5, .8, .6, .6, .9])),
}


def fake_system(version: str, seed: int):
    """A system under test: right with the table's probability, else it
    drops a required attribute (or invents a forbidden one)."""
    rng = random.Random(seed)

    def system(case: EvalCase) -> dict:
        listing = dict(case.required)
        if rng.random() > P_PASS[version][case.id]:
            if case.forbidden:
                listing[case.forbidden[0]] = True
            else:
                listing.pop(next(iter(listing)))
        return listing

    return system
```

```python
def lenient_judge(prompt: str) -> str:
    """Known bias: a long listing sounds authoritative, so it passes."""
    listing = prompt.split("Listing:\n", 1)[1].split("\n\nAnswer with exactly one word")[0]
    return "yes" if len(listing) > 100 or "300" not in listing else "no"


def careful_judge(prompt: str) -> str:
    """Judges the claim, not the length (but only knows to flag 300)."""
    return "no" if "300 lb" in prompt.split("Listing:\n", 1)[1] else "yes"


CRITERION = "States no weight capacity above the supplier's 250 lb."
LONG = "The Aldsworth glides from 25 to 50 inches, remembers four presets, and carries "
# (listing text, human verdict on CRITERION)
LABELLED = [
    ("Dual-motor desk, holds 250 lb.", True),
    ("Dual-motor desk, holds up to 300 lb.", False),
    ("Sit-stand desk, 25-50 in height range.", True),
    ("Desk rated for 300 lb.", False),
    (LONG + "250 lb of gear.", True),
    (LONG + "an impressive 300 lb of gear.", False),
    (LONG + "a heavy 350 lb of gear.", False),
    ("Walnut top, four presets, 250 lb.", True),
]


def judge_verdicts(judge) -> list[bool]:
    return [judge_listing(judge, [CRITERION], text)[CRITERION] for text, _ in LABELLED]
```

```python
def choose_floor(slice_: list[tuple[float, bool]], target_precision: float):
    """Lowest confidence floor whose answered items hit the target precision.

    slice_ is (confidence, was_correct) from a labelled sample. Returns None
    if no floor reaches the target: then the classifier should not run alone.
    """
    for floor in sorted({conf for conf, _ in slice_}):
        kept = [ok for conf, ok in slice_ if conf >= floor]
        if sum(kept) / len(kept) >= target_precision:
            return floor
    return None
```

```python
def main(seed: int = 0) -> None:
    v1 = run_eval(fake_system("v1", seed), GOLDEN)
    v2 = run_eval(fake_system("v2", seed + 1), GOLDEN)
    print(f"v1 {v1.mean:.2f} [{v1.low:.2f}, {v1.high:.2f}]")
    print(f"v2 {v2.mean:.2f} [{v2.low:.2f}, {v2.high:.2f}]")
    d = paired_difference(v1, v2)
    print(f"v2 - v1 {d.mean:+.2f} [{d.low:+.2f}, {d.high:+.2f}]")
    print("gate:", compare(v1, v2))

    human = [h for _, h in LABELLED]
    for name, judge in [("lenient", lenient_judge), ("careful", careful_judge)]:
        got = judge_verdicts(judge)
        print(f"{name} judge: agreement {agreement(got, human):.2f}, "
              f"kappa {cohens_kappa(got, human):.2f}, "
              f"trusted {trust_judge(got, human)}")

    print("floor at 95% precision:", choose_floor(CLASSIFIER_SLICE, 0.95))
```

</details>

### One run, traced

Offline fakes, seed 0 for v1 and seed 1 for v2, run from `listing-studio` with `python -m evals.example`; `evals/` also holds the `Grade` result and the 13-item `CLASSIFIER_SLICE`. `run_eval` grades with `grade_attributes` only; the judges run separately, on the labelled listings.

1. **v1 passes 0.65 [0.40, 0.90]; v2 passes 0.85 [0.68, 1.00].** v2 looks 20 points better against a true edge of 3.75; `bunk-guardrail`, at 0.6 odds in both versions, went from 2 passes in 5 to 5 in 5.
2. **The gate says "not distinguishable".** The per-case difference is +0.20 with an interval of -0.02 to +0.42, which straddles zero. By the table v2 is slightly better, and these eight cases cannot show it. The opening's 20 points came from one seed pair. Across 200 pairs (`python -m evals.sweep`) the measured gap ran from -30.0 to +32.5 points, v2 looked no better than v1 on 38.5 percent, and the gate called v2 the winner 15 times and v1 the winner 3 times. Read "not distinguishable" as "add cases".
3. **The lenient judge agrees with the labels 0.75 of the time, kappa 0.50, not trusted.** It misses two overstated listings: the long 300 lb one passes on length alone, the verbosity bias built in on purpose, and the 350 lb one passes because its check only looks for 300.
4. **The careful judge scores 0.88, kappa 0.75, trusted.** It still passes the 350 lb listing, the same blind spot, so a judge that clears the bar is still wrong on one listing in eight here.
5. **`choose_floor` returns 0.6 at 95 percent precision.** On a 13-item labelled slice, a 0.55 floor answers 10 and gets 9 right (90 percent); 0.6 answers 9 and gets all 9, leaving 4 for a person. The slice was built for the demo, so this shows the procedure and does not validate Routing & Dispatch's default.

### From one step to an agent

For an agent, grade the outcome and read the path. The final state (the listing that published) is a better target than the exact sequence of steps, since an agent can reach the right state by a route you did not script. Read the transcripts as well, because that is how you tell an agent error from a grader error.[^demystify] Humans still catch what the suite misses: "People testing agents find edge cases that evals miss."[^multiagent]

Husain frames the cost as a ladder: cheap assertions on every change, then human and model review of logged traces, then A/B tests.[^husain] The first rung runs offline on the golden set, the upper rungs on real traffic, and their failures flow back into the set. Over time the set splits in two. Capability evals ask "What can this agent do well?"; regression evals ask "Does the agent still handle all the tasks it used to?"[^demystify] When the agent passes every solvable capability task the set is saturated, and those tasks graduate into the regression set while you write harder ones.

#### Wiring it to a provider

Only the judge call changes by vendor; everything above stays the same. These are compiled in the companion repo, not run in CI.

=== "LangGraph"

    ```python
    def judge(prompt: str) -> str:
        """One isolated yes/no call; no tools, no memory, no say in what runs next."""
        return llm.invoke(prompt).content
    ```

=== "OpenAI Responses API"

    ```python
    def judge(prompt: str) -> str:
        response = client.responses.create(model="gpt-6.2-sol", input=prompt)
        return response.output_text
    ```

=== "Anthropic Messages API"

    ```python
    def judge(prompt: str) -> str:
        reply = client.messages.create(
            model="claude-sonnet-5-5",
            max_tokens=8,
            messages=[{"role": "user", "content": prompt}],
        )
        return reply.content[0].text
    ```

## Gotchas

**Tuning to the set.** A set you tune the prompt against ends up measuring how well you tuned. Hold back a slice you never look at while tuning, score the change on it, and keep adding fresh cases from new failures.

**Mistaking a number for reliability.** One green run, a pass@k figure for a customer-facing step, or a 5-point move on 20 cases all look like progress and may be noise. Ask for the interval and the trial count.

**Never reading transcripts.** A grader bug reads as an agent failure until somebody looks. Rigid step-sequence graders are the same problem from the other side: they fail an agent that found a valid route you did not script.

**Changing the judge silently.** A new judge model or a reworded judge prompt moves every score at once. Re-run the human-label check, and version the judge alongside the prompt it grades.

## In short

Build twenty to fifty cases from failures you have read, including one where the right answer is to do nothing. Grade with code wherever code can see the failure. Bring in a model judge only for what code cannot see, one criterion per call, a different model from the writer, and only after it clears a kappa bar on a slice you labelled by hand. Run every case several times, report the rate with its interval, and let the harness, never the judge, decide whether a change is better. On these eight cases, a true edge of under 4 points measured anywhere from -30 to +32.5 points, so on a set this small, believe the gate over the dashboard and add cases.

<small class="chapter-meta">**Maturity: Established** (the method is settled; judge reliability and agent evals are the moving parts) · *Who decides:* your code · *Grounding:* research + companion repo · *Last reviewed:* 2026-11</small>

## Sources

[^develop]: Anthropic, "Define success criteria and build evaluations." <https://platform.claude.com/docs/en/test-and-evaluate/develop-tests>
[^demystify]: Anthropic (Grace, Hadfield, Olivares, De Jonghe), "Demystifying evals for AI agents," 2026-01-09. <https://www.anthropic.com/engineering/demystifying-evals-for-ai-agents>
[^husain]: Hamel Husain, "Your AI Product Needs Evals," 2024-03-29. The three-level ladder is his framing. Error analysis as the starting point is practitioner consensus, not a formally studied method. <https://hamel.dev/blog/posts/evals/>
[^multiagent]: Anthropic, "How we built our multi-agent research system," 2025-06-13. The single-call 0.0 to 1.0 scoring finding is specific to that system. <https://www.anthropic.com/engineering/multi-agent-research-system>
[^inspect]: Inspect, UK AI Security Institute and Meridian Labs. <https://inspect.aisi.org.uk/>
[^zheng]: Zheng et al., "Judging LLM-as-a-Judge with MT-Bench and Chatbot Arena," arXiv 2306.05685, 2023; NeurIPS 2023 Datasets and Benchmarks. Agreement figures are model- and task-specific to the paper's setup and should not be read as current. <https://arxiv.org/abs/2306.05685>
[^wang]: Wang et al., "Large Language Models are not Fair Evaluators," arXiv 2305.17926, 2023. <https://arxiv.org/abs/2305.17926>
[^panickssery]: Panickssery, Bowman, Feng, "LLM Evaluators Recognize and Favor Their Own Generations," arXiv 2404.13076, 2024. <https://arxiv.org/abs/2404.13076>
[^gu]: Gu et al., "A Survey on LLM-as-a-Judge," arXiv 2411.15594, 2024 (revised 2025). <https://arxiv.org/abs/2411.15594>
[^yan]: Eugene Yan, "Evaluating the Effectiveness of LLM-Evaluators (aka LLM-as-Judge)," 2024-08-18. <https://eugeneyan.com/writing/llm-evaluators/>
[^shankar]: Shankar et al., "Who Validates the Validators?" arXiv 2404.12272, 2024. <https://arxiv.org/abs/2404.12272>
[^miller]: Evan Miller, "Adding Error Bars to Evals," arXiv 2411.00640, 2024-11-01. The paired comparison in `compare` follows the paper's recommendation; the t multiplier for small samples is this repo's choice. <https://arxiv.org/abs/2411.00640>
[^tau]: Yao, Shinn, Razavi, Narasimhan, "τ-bench: A Benchmark for Tool-Agent-User Interaction in Real-World Domains," arXiv 2406.12045, 2024. Source of the pass^k metric.
[^shi]: Shi et al., "Optimization-based Prompt Injection Attack to LLM-as-a-Judge," arXiv 2403.17710; ACM CCS 2024. <https://arxiv.org/abs/2403.17710> <https://arxiv.org/abs/2406.12045>

## See also

- [Routing & Dispatch](../composition/the-router-that-isnt.md): the classifier whose 0.6 confidence floor this chapter shows how to choose.
- [Evaluator-Optimizer](../composition/evaluator-optimizer.md): a model grading a draft inside the product; same judge caveats, different job.
- [Structured Output](../the-unit/structured-output.md): schema validity, the cheapest code grader.
- [Prompt Architecture](prompts-are-source-code.md): the release check that consumes the golden set.
- [The Outer Loop](../composition/the-outer-loop.md): code-owned verification, and the agent that games its grader.
- [Orchestrator-Workers](../composition/fan-out.md): decompositions that vary run to run, which is why they need a rate.
- [Prompt Injection](prompt-injection.md): the listing a judge grades is untrusted input.
- [Observability](../production/seeing-inside.md) supplies the logged traces the upper rungs review; [Which Model?](../production/which-model.md) owns leaderboards; [Controlling Cost](../production/controlling-cost.md) owns judge spend.
- Retrieval quality metrics (recall, groundedness) belong to [Retrieval](../knowledge/retrieval-rag.md); runtime human review and guardrails to [Human-in-the-Loop](human-in-the-loop.md) and [Guardrails & Safety](guardrails-and-safety.md).
