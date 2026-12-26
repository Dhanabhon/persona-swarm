# Persona Swarm

[![Latest repository tag](https://img.shields.io/github/v/tag/Dhanabhon/persona-swarm?sort=semver&label=latest%20tag&color=097161)](https://github.com/Dhanabhon/persona-swarm/releases)
[![Persona Swarm installs on skills.sh](https://skills.sh/b/dhanabhon/persona-swarm)](https://www.skills.sh/dhanabhon/persona-swarm/persona-swarm)

## TL;DR

Persona Swarm is a UX testing skill for AI agents. Give it a screenshot or transcript and ask a question like **"When would a new customer expect to be charged?"**

The default `quick` review uses up to three independent AI personas. The report shows where they disagree and what led them to each answer. Use those findings to plan your next test with real users.

[Install with npx](#install-with-npx) · [First evaluation](#first-evaluation) · [See the dashboard](#example-output) · [English guide](https://dhanabhon.github.io/persona-swarm/?lang=en) · [คู่มือภาษาไทย](https://dhanabhon.github.io/persona-swarm/?lang=th)

![AI agents reviewing the same mobile app](docs/assets/persona-swarm.jpg)

## Install with npx

Run this once in a terminal with Node.js and npx installed.

```sh
npx skills add Dhanabhon/persona-swarm --skill persona-swarm -g -a codex
```

Open a fresh Codex session in your product folder and send `$persona-swarm doctor`. You need [Python 3.11 or later](docs/installation.md#why-python) for local checks and reports. Your AI client provides the model and starts the agents.

[Other clients](docs/compatibility.md#platforms) · [Persona Swarm Manager (unsigned desktop installer)](docs/installation.md#optional-persona-swarm-manager) · [Troubleshooting](docs/troubleshooting.md)

## First evaluation

1. Send `$persona-swarm init` in Codex. In `.persona-swarm/product.md`, describe one task, such as finding the renewal date and how to cancel.
2. Remove personal details and secrets from the screen text. Save it as `.persona-swarm/evidence/screens.md` and make sure Git ignores `.persona-swarm/`.
3. Send this prompt to estimate token use without starting agents. Remove `--preview` to run the review.

```text
$persona-swarm quick --evidence .persona-swarm/evidence/screens.md --preview
```

Start with `SUMMARY.md` in `.persona-swarm/runs/<run-id>/`. Open `DASHBOARD.html` locally to see the evidence behind a score, or read `REPORT.md`. Check `BACKLOG.md` for suggested fixes and acceptance tests.

<details>
<summary>Try the fictional Pocket Pages app in a temporary project</summary>

From a local clone of this repository, run these commands in a POSIX shell. You can skip the global installation.

```sh
python3.11 -m venv .venv
. .venv/bin/activate
python -m pip install .
PROJECT="$(mktemp -d)"
python install.py --project "$PROJECT" --example mobile-app
printf '%s\n' "$PROJECT" "$VIRTUAL_ENV/bin/python"
```

Open the first path in Codex. Supply the second as the Python interpreter if needed. Send `$persona-swarm full --evidence A.md --language en`. The [demo configuration](examples/mobile-app/config.yaml) assigns one Buyer, one Customer and one Brand reviewer. [Retest with version B](examples/mobile-app/README.md).

</details>

## Example output

In [Pocket Pages](examples/mobile-app/A.md), a fictional journal app, the trial lasts seven days. What happens on day eight? The [revised screen](examples/mobile-app/B.md) says the plan renews at ฿99 a month and shows where to cancel. The pricing score rose **from 5/10 to 10/10**.

The verdict was still **inconclusive**. The three AI reviewers could read the backup instructions, but the screens didn't show how to restore a journal on a replacement phone. That needs a hands-on test.

![Pocket Pages dashboard showing the pricing evidence and a before-and-after radar chart](docs/assets/pocket-pages-dashboard.gif)

[Read the example report](docs/example-output.md) · [Interpret a retest](docs/getting-started.md#read-a-retest) · [How scoring works](docs/evaluation-methodology.md)

## Prompt guide

Replace the filenames and IDs with your own. The [walkthrough](docs/getting-started.md) covers setup, evidence and retests.

| Question | Try in Codex |
| --- | --- |
| Where might a new user get stuck? | `$persona-swarm ux --scenario onboarding --evidence A.md` |
| Can someone understand the price and still decline? | `$persona-swarm pricing --business --evidence A.md` |
| What does a reader understand before the next paragraph? | `$persona-swarm quick --evidence A.md --progressive natural` |
| When does a demo explain the first charge? | `$persona-swarm quick --video VIDEO_ID --progressive forced --step-ms 2000` |
| Did a change resolve the issue? | `$persona-swarm retest --baseline RUN_ID --evidence B.md --product-version B` |
| Can I rebuild a saved report without starting agents? | `$persona-swarm report --run RUN_ID` |

หากต้องการรายงานภาษาไทย ให้เพิ่ม `--language th` เช่น `$persona-swarm quick --evidence A.md --language th`

For a [reviewed video](skills/persona-swarm/references/video.md), prepare the clip or timed transcript first. [Progressive disclosure](skills/persona-swarm/references/progressive.md) saves each decision before showing more. In `natural` mode, participants can skip or stop. In `forced` mode, they record that preference and continue.

For [direct browser or Computer Use reviews](skills/persona-swarm/references/orchestration.md#computer-use), use an approved, isolated session. Set a stopping point before any form submission or payment. A transcript alone cannot establish clicks or elapsed time.

[Check the task wording](skills/persona-swarm/references/scenario-intelligence.md) · [Compare audiences](skills/persona-swarm/references/persona-generation.md#customer-segments) · [Test a business decision](skills/persona-swarm/references/business.md) · [Review a journey](skills/persona-swarm/references/visualization.md)

## Evaluation size

Use `standard` for 10 personas, `deep` for 50 or `swarm` for 100. To choose any number from 1 to 100, try `$persona-swarm custom --agents 24`. The `full` mode follows your [configured role counts](docs/configuration.md#cohort-planning) and defaults to 30.

Add `--bias strict` to ask for counterevidence. With `--bias adversarial`, [five additional reviewers](skills/persona-swarm/references/anti-bias.md) audit the findings without voting. Even 100 simulated reviews can't tell you how many customers will buy.

<details>
<summary>Compare token estimates for Pocket Pages</summary>

These estimates use `A.md`, English, standard bias and 900 tokens per reply. The retest uses the quick baseline and `B.md`. Your evidence and task count affect the totals.

| Mode | Eligible personas | Scenarios | Task assignments | Estimated tokens |
| --- | ---: | ---: | ---: | ---: |
| quick | 3 | 1 | 3 | 15,081 |
| standard | 10 | 1 | 10 | 50,419 |
| full | 3 | 1 | 3 | 15,081 |
| deep | 50 | 1 | 50 | 253,007 |
| swarm | 100 | 1 | 100 | 506,429 |
| custom --agents 24 | 24 | 1 | 24 | 121,219 |
| pricing | 2 | 1 | 2 | 10,329 |
| ux | 3 | 2 | 4 | 16,208 |
| brand | 1 | 1 | 1 | 4,935 |
| retest | 3 | 1 | 3 | 15,156 |

With `--adaptive`, the first ten personas in this swarm cost an estimated 50,419 tokens and the next ten 50,637. By default, the run can stop after two consecutive groups complete their tasks without finding new issues. With adversarial review, plan for 519,266 tokens for the personas and 460,725 for the reviewers.

Use `--token-budget` to cap the plan. Estimates exclude retries and some tool costs. [How budgets and early stops work](skills/persona-swarm/references/planning.md).

</details>

## Case studies

[Shor10](https://shor10.co) is Persona Swarm's official primary case study. The [public study guide](docs/case-studies/shor10/README.md) covers the method and planned experiments. Individual evaluations and internal data stay private. Publishing results requires separate approval from the product owner.

## Operator commands and migration

Your AI client starts the agents. The Python helpers manage assignments and generate reports locally. Finish open runs with the original skill before upgrading.

<details>
<summary>Python command reference</summary>

For a global Codex installation, replace `quick` with any command below to see its options.

```sh
python -BEs -X utf8 "$HOME/.agents/skills/persona-swarm/scripts/swarm.py" quick --help
```

| Purpose | Commands |
| --- | --- |
| Prepare and inspect | `doctor`, `video`, `init`, `validate-config`, `generate`, `scenario-audit` |
| Evaluate | `quick`, `standard`, `full`, `deep`, `swarm`, `custom`, `pricing`, `ux`, `brand`, `retest`, `experiment` |
| Manage assignments | `queue`, `start`, `submit`, `fail`, `dispatch`, `advance`, `reveal`, `deliver`, `collect`, `checkpoint`, `pause`, `resume` |
| Authorized isolated work | `session-open`, `probe`, `session-close` |
| Inspect claims and preview corrections offline | `review-draft` |
| Record independent auditors | `review-start`, `review-submit`, `review-fail` |
| Finalize and inspect offline | `finish`, `validate-results`, `scores`, `report`, `compare`, `experiment-report`, `journey-review`, `dashboard` |

[Orchestration](skills/persona-swarm/references/orchestration.md) · [Configuration and privacy](docs/configuration.md) · [Compatibility](docs/compatibility.md)

</details>

[Changelog](CHANGELOG.md) · [Roadmap](ROADMAP.md) · [Test results](docs/acceptance.md) · [Contributing](CONTRIBUTING.md)
