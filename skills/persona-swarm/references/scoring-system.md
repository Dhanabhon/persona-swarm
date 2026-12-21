# Evidence rubric 1

Score only the assigned job and the surface actually reviewed. A zero needs
evidence of failure. Use JSON `null` (displayed as N/A) for an inapplicable
dimension, an untested step or insufficient evidence. Record all seven keys
and justify each numeric score with a task-local evidence ID and the observed
reason. Interpolate between anchors on the 0–10 scale. A 10 applies only to
the specific tested condition.

| Dimension and key | Minimum evidence | 0 | 5 | 10 |
|---|---|---|---|---|
| First Impression · `first_impression` | Initial surface and the expected job | Entry misdirects the participant | Benefit visible, first action ambiguous | Benefit and first action immediately clear |
| Ease of Use · `ease_of_use` | Identifiable task, start and observed step or result | Core step demonstrably blocked | Completion needs a workaround | Direct completion with clear feedback |
| Value Proposition · `value_proposition` | Specific need and a documented benefit or limitation | Offer explicitly excludes the core need | Part of the need addressed, trade-off unclear | Evidence shows a relevant benefit and explains limitations |
| Brand Consistency · `brand_consistency` | Authorized promise and a matching touchpoint | Behavior directly contradicts commitment | Wording supports promise but defaults are ambiguous | Copy, defaults and tested behavior consistently deliver it |
| Pricing · `pricing` | Offer, quantity or commitment and visible price terms | Contradictory charges prevent a valid choice | Base price clear, material term ambiguous | Adequate option, total, timing and conditions verifiable |
| Privacy & Trust · `privacy_trust` | Disclosure, control, permission or observed handling at a named step | Explicit choice contradicted by observed behavior | Purpose stated, effect of declining unclear | Purpose, choice and observed consequence clear |
| Accessibility · `accessibility` | Named access need and relevant observable state or interaction | Demonstrated barrier prevents the task | Task possible with extra navigation or decoding | Tested path and feedback work with that access method |

Only Brand assesses Brand Consistency and only with a reference promise. Brand
leaves the six other dimensions null. Buyer, Customer, First-time user, Power
user, Price-sensitive, Privacy-conscious, Accessibility, Churned customer,
Decision-maker and custom customer roles may assess any other dimension
relevant to their assigned task and supported by evidence. Never infer
keyboard behavior from a screenshot, remote storage from marketing language,
or technical conformance from a simulation.

## Aggregation and decision

1. Average supported task scores within each persona and dimension. Average
   those persona means once each per dimension. For example, scores of 0 and
   10 for one persona and 9 for another yield (5 + 9) / 2 = 7.
2. Average available dimension means using equal weights unless configured.
   Divide the weighted sum by the sum of weights for measured dimensions.
   With no measured dimensions the result is null. Round only for display.
3. Report completed versus planned task pairs, evidence item count and rated
   versus eligible score cells. Missing observations stay visible. Report
   workers separately from planned personas, trials and eligible opinions.
4. Use the first applicable row below. Never infer sales, conversion,
   compliance, market demand or an unconditional release decision.

| Gate | Verdict |
|---|---|
| Confirmed P0 severity, regardless of score | NO-GO |
| Critical evidence missing, no ratings, incomplete assignments, or absent required brand or pricing rating in that focused scope | INCONCLUSIVE |
| Unresolved P0 or P1 severity or priority, or failed task with a verifiable condition | CONDITIONAL GO |
| Decision evidence complete within scope and no major blocker | GO |

State the reason, acceptance condition, evidence that would change the
recommendation, riskiest assumption and a measurable test with real people.
