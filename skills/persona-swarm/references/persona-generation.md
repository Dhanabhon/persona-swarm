# Cohort design

Read the decision, target audience, product maturity, task and constraints
first. Derive context from supplied facts. Label additions as simulated
assumptions and preserve their provenance. Avoid demographic stereotypes,
invented customer biographies and requests for real personal data. Treat
separate accounts of needs as different contexts even within one role.

Choose the closest product preset and adapt the project configuration.

| Preset | Decision focus |
|---|---|
| [SaaS](../presets/saas.yaml) | Capacity, total cost, setup and repeated work |
| [Mobile app](../presets/mobile-app.yaml) | First use, permissions, return state and accessibility |
| [E-commerce](../presets/e-commerce.yaml) | Item choice, delivery cost and pre-order transparency |
| [Enterprise](../presets/enterprise.yaml) | Procurement, approval, permissions and operations |
| [Landing page](../presets/landing-page.yaml) | Offer comprehension, promise and next commitment |
| [Physical product](../presets/physical-product.yaml) | Dimensions, prerequisites and documented setup only |

Defaults are merged with the selected preset, then project configuration,
then explicit run options. Lists replace earlier lists. `comprehensive`
means `full`. In the project config, set `product.audience`, `product.task`,
`product.success`, and one `personas` entry per type with a positive `count`
and optional `context`. Preserve unrelated user settings. Make context public
to the assigned role and include the source of any supplied constraints.
For multiple reviewers vary actual circumstances, prior knowledge, timing,
constraints or decision thresholds. Inspect generated variants before use.

Use `generate --mode standard` for ten, `--mode deep` for fifty and
`--mode swarm` for one hundred. For an exact smaller or intermediate
cohort use `--mode custom --agents N`. These sizes allocate across the
project's declared roles in proportion to their counts. Without a list,
use all ten built-in roles when space permits. Full respects exact project
counts and otherwise uses `evaluation.default_agents` (30). Quick takes
one of each available core role. Check the scenario's eligible roles before
promising a worker count. The scheduler interleaves roles by ordinal.

Inspect `diversity.roles`, `unique` and `duplicates` before dispatch.
Generation rejects matching fields and context after normalizing Unicode,
case, punctuation and digits. Revise the actual constraints if blocked.
Distinct wording cannot establish statistical independence or representative
sampling. Read the profiles for meaningful differences in the decision.

| Role | Independent decision |
|---|---|
| [Buyer](../personas/buyer.md) | Buy, defer or decline |
| [Customer](../personas/customer.md) | Use, resume or leave |
| [Brand](../personas/brand.md) | Promise alignment, separate from customer opinion |
| [First-time user](../personas/first-time-user.md) | Where to begin without coaching |
| [Power user](../personas/power-user.md) | Repeat work and recover efficiently |
| [Price-sensitive](../personas/price-sensitive.md) | Affordability and payment timing |
| [Privacy-conscious](../personas/privacy-conscious.md) | Accept or decline a data exchange |
| [Accessibility](../personas/accessibility.md) | Complete the task with the specified access method |
| [Churned customer](../personas/churned-customer.md) | Return if the original obstacle is addressed |
| [Decision-maker](../personas/decision-maker.md) | Approve, limit or defer adoption |

For a custom role copy the structure of a role above into
`.persona-swarm/custom/personas/<slug>.md`. Use a new lowercase slug starting
with a letter, then letters, digits or hyphens. Supply all eight descriptive
strings, a list of distinct `variants` and a Markdown role guide. Reference
its slug in `personas`. For a custom scenario use the same pattern under
`.persona-swarm/custom/scenarios/` with `start`, `task`, `success`, `roles` and
a Markdown guide. Reference it in `scenarios`. Use explicit eligible role
slugs or `["*"]` for a universal task. Keep the observable criterion stable.

Generation assigns an ID per role and ordinal. Keep variant order stable for
the same identities. With memory enabled profile changes increment revision.
Edit the profile inputs and regenerate to revise a persona. Disabling memory
turns off the reusable profile library and automatic reuse of prior rounds.
Run snapshots still support audit, explicit reports and explicit retests.
If storage is forbidden, skip all writers and disclose that persistent IDs,
offline exports and historical comparison cannot be provided.

## Customer segments

Add these top-level keys to an initialized project's config.yaml. Use full mode for the exact roster, select concept-validation and supply the same sanitized evidence to every worker.

```yaml
personas:
  - {type: customer, count: 4}
  - {type: buyer, count: 4}
scenarios: [concept-validation]
segments:
  - id: solo
    label: Individual operators
    weight: 0.75
    source: Illustrative adoption scenario, assumed
    attributes:
      behavior:
        value: I make purchases myself while working between appointments.
  - id: team
    label: Shared accounts
    weight: 0.25
    source: Illustrative adoption scenario, assumed
    attributes:
      behavior:
        value: I hand off purchases to a colleague for review.
```

Every customer profile varies across behavior, purchasing_power, cultural_context, digital_literacy, risk_tolerance and technology_adoption. All are simulated by default. Override an attribute with a value as above. Only add a source to the attribute when an approved study actually supports that value. Cite the study and date without personal data. Verify the citation yourself. A source records attribution and cannot prove validity. Avoid inferring skills or preferences from demographics.

Assignment cycles through the configured segments in role and ordinal order, skipping Brand. Use role counts divisible by the segment count for equal representation within roles. Inspect which roles and variants co-occur with segments before attributing a difference to an audience. Each segment needs a customer slot. Without segments the default customer group is all. Existing retests retain their saved profiles.

Supply a positive share and a nonempty source on every segment or omit both on every segment. Shares must sum to one. Distinguish an assumed mix from a measured population and document sampling limitations. Keep the mix separate from evaluation.weights, which controls the scorecard.

## Reading the results

For segmented concept-validation tasks each customer supplies choice (use, defer, reject or unknown) and an evidence-backed decision. Use unknown without evidence. Experiments continue to use measures.choice. Other tasks contribute scores where supported. The worker never receives the population weight.

Each dimension uses the mean of each contributing profile's rated tasks. The unweighted value averages these profile means. Weighted values sum each segment mean times its target share. A missing segment makes the weighted estimate unavailable for that metric. Check counts even when every segment contributes. Unknown choices remain in the denominator. For example, if three of four solo and one of four team members choose use, the pooled share is 50%. Under the assumed 75/25 mix it becomes 62.5%. The 12.5 percentage point shift is entirely due to the mix. Each segment's contribution equals its change in share times its distance from the pooled value, with signs retained.

Exact duplicate base profiles block generation even with different generated traits. Review near matches before dispatch when at least seven of eight descriptive fields and five of six attribute values match after normalization. After collection, inspect pairs within a scenario whose decision, interpretation or condition shares normalized wording (at least 24 characters, character trigram Dice similarity of 0.85 or more). Shared facts can produce genuine agreement. Similar wording cannot establish copied reasoning, and paraphrases may escape detection. Keep the original voices. Known choices less frequent than the most common known choice in the scenario are highlighted, including their conditions. REPORT.json retains every flagged pair under audience.
