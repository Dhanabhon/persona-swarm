# Token admission and Adaptive Swarm

## Before spending tokens

Run the chosen command with `--preview` and the intended evidence, language, roster, bias, scenario, method and execution flags. This validates the inputs and estimates the work without saving profiles or opening a run. The operator must show the plan before starting any evaluation workers. A normal evaluation command saves a queue and returns the same information under `preflight`. The host launches workers separately.

Report eligible personas, assignment count and counts by scenario, independent reviewers, estimated tokens, budget and percentage if known, risk, limitations and lower-cost options. For adaptive plans show the initial persona wave, next possible increment, separate panel estimate and maximum. Recheck the queue after every change. Do not include plans, roster weights, review answers or earlier findings in worker context.

| Estimate | Operator action |
| --- | --- |
| Below 50,000 | Show the low estimate and proceed within budget. |
| 50,000 to 149,999 | Inform the user of moderate usage and proceed. |
| 150,000 to 300,000 inclusive | Warn about high usage and show smaller alternatives before continuing. |
| Over 300,000 | Ask once unless the user already approved the relevant amount or cap. |
| Above the explicit limit | Block. Reduce scope in a new plan or obtain an explicit budget change. |

In `evaluation`, configure increasing integers `moderate_tokens`, `high_tokens` and `very_high_tokens`. An optional positive `token_budget` limits work. A saved cap alone does not record fresh approval. Pass `--token-budget N` only for a user-authorized amount. For an already approved estimate use `--approve-estimate`. If a saved run returns `approval_required`, use `resume --run ID --approve-estimate` after approval. Approval survives pauses and cannot override a cap. Do not silently raise or drop a cap. Use `resume --run ID --token-budget N` only after explicit authorization.

Estimate each eligible worker from the current serialized UTF-8 brief and evidence files. Allow 1,100 instruction tokens, one token per three bytes rounded up and `response_tokens` per scenario (default 900). Each of the five independent adversarial reviewers receives its own estimate for instructions, evidence, all planned persona response allowances and one reply. These are conservative planning assumptions. The total excludes operator synthesis and does not predict provider billing, reasoning, retries, media tokenization, browser actions, autonomous exploration, tool overhead or remaining subscription quota. Offer fewer personas or scenarios, shorter evidence, a smaller reply allowance or a different review level. Obtain consent before changing scope.

The maximum plan must fit before the first reservation. Subsequently the remaining fixed work or released adaptive wave plus outstanding reviewers must fit after active reservations and previous charges. A provider overrun may block the next wave. A failed launch costs zero only with `--not-started`. Charge each started attempt even on failure. Use `--tokens-used N` only for a measured positive total with `submit`, `fail`, `review-submit`, `review-fail` or `collect --accept ID` for a single ID. Otherwise the scheduler charges the estimate plus any excess reply length. Never allocate a provider total to individual workers by guessing. Report unknown attempts and measured and estimated subtotals separately. Inspect `checkpoint` before resuming, retain active reservations and never repeat an accepted return.

For `experiment`, inspect both the combined exposure and every arm. A blocked experiment creates no runs. Repeat the command after resolving the block. The explicit limit covers all arms. Each receives its own estimate plus an equal share of spare budget, distributing any integer remainder in design order. Each arm retains its own cap. An overrun in another arm can block new reservations when the combined outstanding work would exceed the study cap. Inspect `other_arm_overrun` and the individual ledgers before continuing. Raising an arm's limit changes the study budget and requires explicit approval.

## Wave protocol

Use `--adaptive` only by request. The selected mode determines the authorized maximum. Use `custom --agents N --adaptive` for a smaller ceiling, up to 100. The defaults for fixed modes are unchanged. The scheduler freezes all profiles before the first start, prioritizing uncovered segment and scenario pairs, then role diversity. Preserve the frozen order. Never pass results between workers.

1. Release up to ten eligible personas. Process the wave in isolated batches limited by capacity. A retry belongs to the original wave. Resolve every active or pending job in that wave before expanding.
2. The scheduler counts distinct findings by key and location within a scenario, conflicting check outcomes, task and choice changes, experiment measures, business judgments and opposing stances on business claims. Review the first contributing task for each new signal. A new objection at an existing screen resets the quiet streak. Apply frozen equivalences before checking the streak. Recount any later mappings during synthesis.
3. A usable response covers every assigned task with evidence and a known outcome. A business task also needs a known measure or a signal. Missing, failed or unusable responses prevent saturation for that run. Cover all configured customer segments, scenarios and eligible segment–scenario pairs. Each eligible Brand task is also tracked. Do not infer coverage from cohort size.
4. Expand by `evaluation.wave_size` (default 10). Stop early only after `evaluation.quiet_waves` consecutive fully covered waves with zero new signals (default 2). Both settings accept 1–100. Reaching the limit takes precedence over early saturation. The older `saturation_window` streak remains advisory for individual responses.
5. Read `adaptive.summary`, `blocked`, `review_queue` and active IDs. No available slot does not imply saturation. A pause or budget block is resumable. For an explicitly terminated incomplete run use `finish --skip-reason` after resolving reservations and required reviews. Early saturation finalizes as partial with unsampled profiles preserved. Reopen a partial report with its explicit `--run ID`. A missing reviewer leaves adversarial work unfinished.
6. Report planned, started, completed, usable, incremental signals, cumulative coverage, token costs and reason for each wave. Disclose early stopping, minority evidence and all denominators. Adaptive selection can distort observed shares. Segment weights cannot repair missing observations or establish representativeness.

Experiment arms lock the entire eligible cohort and follow the same wave boundaries. A matched adaptive retest locks the number and identities that contributed to a completed or saturation-stopped baseline. Withhold unsupported deltas when contributors, tasks, protocols or weights differ. See [matched comparisons](regression-testing.md).

## Freeze mappings and compare counts

Configure `evaluation.aliases` in the project's YAML before preview. Each mapping is one hop at an exact locator. Reused sources, chains and loops fail validation. Use one direction per check. Never combine a statement with its negation. Keep a separate location for different steps.

```yaml
evaluation:
  aliases:
    - locator: Plans
      from_key: charge-timing
      to_key: renewal-date
```

The scheduler applies frozen aliases to findings and checks before testing novelty. It also uses the [business claim rules](business.md) for business signals. Scope includes the scenario and retains opposing results. Job prompts do not contain operators' mappings. Retests inherit the frozen configuration.

When an equivalent key first appears during evaluation, propose a matching `aliases` or `business_claims` entry in the finish review instead of editing the run. Use [review-draft](consensus-analysis.md) to check the proposal. Every retrospective source must exist. The report compares three counts for each actual wave.

- **Literal** uses submitted criteria and distinct proposition wording.
- **Live** is the scheduler's recorded count at dispatch time.
- **Reviewed** replays those same responses with frozen and late mappings combined.

The recount tests sensitivity to naming only. It uses the original tasks, including any later evidence disputes. It never rewrites release order, coverage, usage or stopping decisions. Counts include outcomes and checks as well as findings. They cannot stand for a number of distinct defects. Novel wording can extend the run when equivalence has not been established.
