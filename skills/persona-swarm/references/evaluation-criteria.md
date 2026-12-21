# Task design and evidence

Define one decision, target group, product version, scope, entry state, task
and observable end condition before assigning work. For a focused mode use
its corresponding scenario unless the user specifies a compatible task.
For a full run inspect the configured matrix and the skipped pairs. Respect
role eligibility. Use a project-specific scenario where the built-in start
or end condition is unsuitable.

| Task | What to establish |
|---|---|
| [Concept validation](../scenarios/concept-validation.md) | Intended value and next action |
| [Onboarding](../scenarios/onboarding.md) | Progress to a first useful result |
| [Usability](../scenarios/usability.md) | Completion, access, errors and recovery |
| [Pricing](../scenarios/pricing.md) | Total, timing, limits, trial, renewal and exit |
| [Conversion](../scenarios/conversion.md) | Information available before commitment |
| [Retention](../scenarios/retention.md) | Evidence of value on return |
| [Brand consistency](../scenarios/brand-consistency.md) | Promise, voice, defaults and observed behavior |
| [Competitor comparison](../scenarios/competitor-comparison.md) | Comparable evidence for named alternatives |
| [A/B comparison](../scenarios/ab-testing.md) | One controlled task and order effects |

Describe what was actually inspected. A PRD establishes stated intent, a
screenshot establishes a particular visible state, and a prototype supports
only the transitions observed. A website or app interaction requires a safe
permitted path and a reproducible locator. For physical products describe
measurements, images and instructions as documentary evidence. Never claim
to have handled a product based on a manual.

Use a stable screen ID, URL without sensitive query values, section heading
or file and line as locator. Preserve exact product labels when translating
the surrounding feedback. Keep one observation distinct from the simulated
reaction and the unknowns. A possible abandonment is an interpretation,
not a measured event. Mark an unsupported outcome `unknown`. Do not convert
missing evidence into negative evidence.

For pricing, compute each supported term explicitly. A typical annual cost
is the base period charge times periods per year, plus extra units beyond
the included allowance at their own billing cadence. Check units and totals
outside the worker's response. Report any missing term and distinguish the
cost comparison from individual willingness to buy.

For risk-sensitive tasks, use already available states or a documented
walkthrough. Stop when the next observation requires a commitment, submission,
message, account mutation, a real transaction or unapproved access. Include
the last supported step and the exact evidence needed to continue.
