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
