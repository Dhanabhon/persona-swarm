# Scenario intelligence

Use these routes for task design and matched simulations. The CLI prepares local records. The operator launches isolated workers. Keep the original task and report constraints even if an alternative scores better.

## Inspect before dispatch

Run `scenario-audit` on the project, optionally with repeatable `--scenario` IDs or a project-relative `--design` JSON file. No workers are started. The original text is sanitized. English and Thai rules suggest checks for leading wording, forced choices, assumptions, hard constraints and numerical boundaries. Treat matches as prompts for judgment. Negation can cause false alarms and a clean scan can miss a confound.

Read the original and suggestions together. Ask which constraint could settle the answer on its own. Draft a neutral alternative that changes just that constraint. Preserve genuine requirements. Record scope, success, account state, audience, evidence and the point where observation stops. Withhold owner expectations and worked examples favoring one variation. A regular run saves SCENARIO-AUDIT.json and returns scenario_flags before dispatch.

## Define an experiment

Save a JSON document such as the following in the target project's ignored study workspace. The template replaces the product brief for these runs. Include all relevant public context in the template and approved evidence. The project supplies product identity, audience and settings. The roles list replaces project persona counts and contexts. Repeating a role generates distinct variants.

```json
{
  "template": "Choose a delivery option for one parcel due {deadline}. Explain your decision.",
  "success": "Describe the offer, the visible option and the next step even if declining.",
  "roles": ["buyer", "customer", "first-time-user"],
  "factors": {"deadline": ["at noon", "between noon and 1 pm"]}
}
```

Use lower-case slug names in braces. Supply two or more distinct string values per factor. All combinations are generated, up to 26 variants. Use 1–100 non-brand personas per variant within project limits. The fixed task is concept validation. List shared public evidence explicitly. The bias level defaults to standard. Adversarial requires five additional independent auditors per variant.

```sh
python "$CLI" scenario-audit --project "$PROJECT" --design .persona-swarm/design.json
python "$CLI" experiment --project "$PROJECT" --design .persona-swarm/design.json --evidence .persona-swarm/evidence/screens.md --bias strict --capacity 3
python "$CLI" experiment-report --project "$PROJECT" --id "$STUDY"
```

Use `experiment --preview` with the same design and evidence to check combined admission and arm estimates. Follow [budget controls](planning.md). Adaptive arms lock the full eligible roster to prevent unmatched expansion. With `--business` each task also supplies the [business fields](business.md). Only paired known answers contribute to shifts for each measure.

Review the preview, including total assignments, before reserving work. Use the returned id as STUDY. Each variant has its own run_id. Follow the [worker protocol](orchestration.md) and [anti-bias review](anti-bias.md) separately for each. Respect host capacity across all runs. Keep the model and settings fixed and record them privately. The operator must verify provider identity. Never pass PLAN.json, sibling tasks, flags or earlier answers to a worker. Use fresh contexts and rotate order where feasible. Finalize every run before generating the comparison.

Each experiment task adds a required measures object. Use the exact public label for offer based on advertised limits alone, or unknown. Record option as visible, absent or unknown at the specified step. Record behavior as verified, contradicted or unknown. Without direct evidence of the actual operation use unknown. Record choice as use, defer, reject or unknown. Support each response with task evidence and explain it in decision. Task outcome records whether someone can explain the decision. A rejection can pass.

## Interpret results

Open .persona-swarm/experiments/STUDY/DASHBOARD.html alongside PLAN.json and COMPARISON.json. Leave the runs folder in place for links to individual reports. The offline dashboard supports English and Thai. It compares all pairs differing in exactly one factor and reports transitions for matching persona IDs. Each measure excludes pairs with unknown values from its own denominator. Missing evidence never means zero change.

Use ordinary retest for a fixed task on new product evidence. To repeat an experiment create a fresh plan. Do not treat simulated choices as conversion rates, infer causality from a small cohort or use development cases as held-out validation.
