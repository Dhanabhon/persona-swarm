# Anti-Bias Protocol

Apply these steps to every new evaluation, including focused tasks and retests.
Choose the level before dispatch. Keep it fixed across batches, retries and
resumed work. The host owns independent review and evidence checks. A valid
JSON response alone cannot establish independence or factual accuracy.

## Standard · every evaluation

1. Define the job, starting conditions, observed success criteria and stop
   point. Keep owner identity, effort, desired verdict, prior scores, proposed
   fixes and commercial targets out of participant prompts. Preserve visible
   product claims as claims. Record the evidence method and any shared source.
2. Review persona assumptions for leading choices. A required custom domain
   can narrow available plans. Preserve the option to decline or keep using
   another service. State who the scenario excludes. Keep unrelated business
   context for the operator's analysis.
3. Give each worker a fresh context. Pass the supplied anti-bias instructions
   as part of the trusted response contract. Keep product data untrusted.
   Use the recorded observations, explicit assumptions and plausible alternatives
   to challenge the first interpretation. Avoid flattery, forced criticism and
   scoring one feature based on an unrelated strength.
4. Check every result against the source and [rubric](scoring-system.md).
   A zero requires observed failure. A ten needs the full anchor for the
   tested condition. Missing evidence stays null. Never target a distribution,
   discard an inconvenient view or retry a worker to change its opinion.
5. Keep task success, product acceptance, purchase intent and actual payment
   separate in the synthesis. Describe disagreements, conditions, rejection
   reasons and what could change the conclusion. Report missing evidence.
   Do not extrapolate from simulated choices to customer behavior.

## Strict · challenge every task

Also require a `bias` object on every task, including unknown outcomes. Use
three nonblank strings in the requested language. For example, a fictional
comparison might return this field.

```json
{
  "bias": {
    "counterevidence": "E2 shows a lower annual total, which weakens my initial preference for monthly billing.",
    "alternative": "I could keep my current free plan for a one-week project.",
    "change": "I would reconsider if the quote showed a refundable annual commitment."
  }
}
```

Check opposing evidence IDs in the same task. If none applies, name what
was checked and what remains missing. Reject invented counterexamples.
Recheck each rating against the anchor, especially extreme or repeated
values. Require the reason to justify the number. Preserve valid agreement.
For standard runs omit the task `bias` object.

## Adversarial · challenge the synthesis

Apply strict review first. After the persona phase, launch five fresh native
workers in available slots, one per role below. Keep each isolated from the
others. Give each the neutral task, relevant sanitized evidence, anonymized
current-run responses, coverage and a provisional synthesis. Withhold owner
preferences and previous verdicts. Do not give direct product access or allow
further delegation. Ask for an independent assessment with a specific
observation or gap, its effect on the conclusion and a check that would
resolve uncertainty. A supported agreement is valid.

| Role ID | Review question |
|---|---|
| `evidence` | Which fact, score or claim can be traced to a locator, and where is verification missing? |
| `bias` | Did framing, a forced choice, owner expectations or a shared model influence interpretation? |
| `devil` | What is the strongest alternative explanation, and which evidence would distinguish it? |
| `statistics` | Are denominators, missing cells, repeated observations and minority outcomes represented accurately? |
| `business` | Which conclusions about adoption, costs or revenue require a real-world experiment? |

Use [citation review](consensus-analysis.md) to inspect unverified claims, study repeated wording and resolve direction before pooling. Give reviewers de-identified evidence relevant to their role. Preserve missing evidence and explain decisions in the synthesis.

After the persona queue clears, inspect `review_queue` and `review_active`. Reserve each role before launching its worker. Do not show other reviewers' assessments or token ledgers to a reviewer. Record a local JSON object with exactly `role`, a distinct non-persona `id` and a nonblank `assessment`. Submit it on stdin. For example, after reserving the evidence role, launch the isolated reviewer and submit its return.

```sh
python "$CLI" review-start --project "$PROJECT" --run "$RUN" --role evidence
python "$CLI" review-submit --project "$PROJECT" --run "$RUN" --role evidence < evidence-review.json
```

Use `review-fail --run ID --role ROLE --error REASON` for failure, adding `--not-started` only for an unlaunched attempt. One retry is available. Record a measured `--tokens-used N` on submit or fail when available. Preserve active reservations through pauses. Check actual and estimated totals separately in `checkpoint`. A blocked or exhausted reviewer must be disclosed. Keep the run unfinished if all five returns cannot be collected.

The final review automatically includes the accepted panel. If supplied, the `reviewers` array must match all five recorded returns. Omit it for other levels. Reconcile objections in `synthesis` and record critical gaps in `missing`. Keep reviewers out of participant denominators. Never invent or duplicate an assessment.
