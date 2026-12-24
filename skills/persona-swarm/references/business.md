# Business intelligence

Use `--business` for an explicit commercial question in an evaluation or matched experiment. Keep the user's decision, task and measurable success criterion separate. Use sanitized public observations and fictional examples. Never make a purchase, submit a form, create an account or change pricing. Skip Brand for commercial judgments. A Brand-only run cannot enable this option.

## Worker contract

For each eligible customer task include the [business object](../schemas/business.schema.json). Follow the supplied brief. Every measure can be `unknown`. Cite a task-local evidence ID. Use null with all measures unknown if no evidence applies. Never turn a plan label, user interface element or simulated choice into a transaction. Keep the existing task outcome and any direct journey record independent.

| Field | Interpretation |
| --- | --- |
| `comprehension` | Can the persona explain the offer as stated? |
| `usability` | How easy was the task? |
| `value` | Does the benefit justify the trade-off for this profile? |
| `intent` | Would this persona buy, defer or decline? |
| `willingness` | Would this persona accept the stated price under these conditions? |
| `stage` | Furthest supported sequential pre-submit stage in the simulated decision. Use unknown if the sequence cannot be established. |

For example, a fictional task asks a customer to find the first bill and explain the available options. A correct explanation can pass even when the customer declines. A read-only transcript alone cannot establish a completed browser journey.

```json
{
  "comprehension": "understood",
  "usability": "easy",
  "value": "insufficient",
  "intent": "decline",
  "willingness": "unwilling",
  "stage": "compare",
  "evidence_id": "E1",
  "signals": [
    {
      "topic": "objection",
      "key": "monthly-commitment",
      "subject": "Monthly subscription",
      "stance": "support",
      "confidence": "medium",
      "evidence_id": "E1",
      "reason": "E1 shows a recurring charge. I only need a short project."
    }
  ]
}
```

## Build testable hypotheses

Record one signal per topic and claim key per task. Use a specific subject and a stable key. Support and counter positions refer to the same hypothesis. Cite the evidence for each. Use an empty array when nothing is supported.

- **Competitor** — Compare named alternatives on the same job, billing period, currency, scope and supplied evidence. Include staying with the current solution. Leave missing comparisons unknown.
- **Pricing** — Use a matched [experiment](scenario-intelligence.md) varying one price, term or benefit. Separate advertised facts, comprehension and simulated intent. Compare only known paired answers.
- **Funnel** — Track offer, comparison, selection and checkout before submission. The report shows cumulative counts among known tasks. These are simulated stages, separate from observed journey events. Do not infer actual drop-off rates.
- **Feature** — Explain the unmet job and alternative workaround. A feature mention does not establish demand.
- **Objection** — Include contrary evidence, conditions and the option to decline.
- **Churn** — Describe a reason to leave or return. Without longitudinal observations, retention remains unknown.

The report counts distinct supporters and opponents among responding customers, retaining each task citation. Conflicts or fewer than two medium/high-confidence supporters give high uncertainty. Remaining hypotheses have medium uncertainty at best. Prioritize supported items, then lower uncertainty, then broader distinct support. These are research priorities. For each, use the indicated real-world test, specify the population, observation period and decision threshold in the operator's validation plan, and require consent. No projected conversions, sales or revenue.

## Operator-only evidence

Omit `transactions` from `finish` unless the operator has verified a separate, authorized and de-identified sample. Supply only an opaque `source_id`, a `window`, an `eligible` denominator, the number of distinct eligible people with an observed transaction in `observed`, and `operator_verified: true`. Never use worker votes, simulated identities or customer records. Missing observations remain null. A measured zero requires a real denominator. The validator checks structure and bounds. The operator checks provenance. Keep the private source outside the worker evidence set.

## Align opposing wording

Write `subject` as a complete proposition. Support affirms that sentence. Counter denies it. Make the subject specific enough to distinguish a plan, billing interval, condition and relevant outcome. A label such as “price” leaves the direction unclear.

The default grouping uses topic, key and proposition. Unicode NFC and whitespace normalization preserve case, punctuation, quantities and negation. Different subjects under one key remain separate with high uncertainty. Review their meaning before ranking them together. To resolve known variations, freeze `evaluation.business_claims` before starting the run.

```yaml
evaluation:
  business_claims:
    - topic: pricing
      key: fee
      subject: Plus fits the monthly budget.
      variants:
        - key: cost
          subject: Plus is within budget.
          orientation: same
        - key: fee
          subject: Plus exceeds the monthly budget.
          orientation: opposite
```

In this example, support for “exceeds” counts against “fits”. A counter to “exceeds” counts in favor of “fits”. Reverse only when the two propositions are logical opposites under the same assumptions. An amount above a budget and uncertainty about renewal timing are separate claims. Keep ambiguous labels apart until a reviewer checks the reasons.

Late mappings use the same array under `business_claims` in the [review object](consensus-analysis.md). Use only variants actually seen. Frozen and late rules cannot redefine one another. The report preserves the original key, wording and stance beside the normalized stance. One person contributes at most one vote on each side per proposition across tasks. Opposite votes by the same person in a single task fail validation. No mapping changes the person's task outcome, payment intent or willingness.
