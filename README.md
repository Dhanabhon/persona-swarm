![AI agents with different human avatars testing the same mobile app](docs/assets/persona-swarm.jpg)

# Persona Swarm

[![Latest repository tag](https://img.shields.io/github/v/tag/Dhanabhon/persona-swarm?sort=semver&label=latest%20tag&color=097161)](https://github.com/Dhanabhon/persona-swarm/releases)
[![Persona Swarm installs on skills.sh](https://skills.sh/b/dhanabhon/persona-swarm)](https://www.skills.sh/dhanabhon/persona-swarm/persona-swarm)

Persona Swarm uses AI persona simulation for UX testing and product validation. Give it a task and a screenshot or transcript. Each agent takes on a different persona and reviews the material independently. The report shows where the agents disagree and which questions to take into user research.

In the [Pocket Pages demo](#first-evaluation), a journal app offers a seven-day trial. A buyer might ask, "When will I be charged?" Someone who already uses the app might ask, "If I lose my phone, can I get my journal back?"

**[English user guide](https://dhanabhon.github.io/persona-swarm/?lang=en) · [คู่มือภาษาไทย](https://dhanabhon.github.io/persona-swarm/?lang=th)**

[View on skills.sh](https://www.skills.sh/dhanabhon/persona-swarm/persona-swarm) · [Use cases](https://dhanabhon.github.io/persona-swarm/?lang=en#cases) · [Install with npx](#install-with-npx) · [Desktop installer](docs/installation.md#optional-persona-swarm-manager) · [Review your project](https://dhanabhon.github.io/persona-swarm/?lang=en#project) · [Try the demo](#first-evaluation) · [Example output](#example-output)

[Case studies](#case-studies) · [Roadmap to v1.0.0](ROADMAP.md) · [Proposed release criteria](ROADMAP.md#v100-readiness-criteria)

## Example output

Three native agents reviewed [Pocket Pages](examples/mobile-app/README.md), a fictional journal app. Version B explains when the trial renews and how to cancel. Its pricing score rose from **5 to 10**. The retest verdict was **INCONCLUSIVE** because the screens still do not show how to recover a journal after losing a phone.

![Pocket Pages dashboard showing the 8.20 score, the evidence behind Pricing and a before-and-after radar chart](docs/assets/pocket-pages-dashboard.gif)

[View still screenshots and the score table](docs/example-output.md) · [Inspect the original screens](examples/mobile-app/A.md) · [See the revised screens](examples/mobile-app/B.md)

## Progressive disclosure · v0.7.2

What does someone understand **before** the price, condition or next instruction appears? Give each simulated participant one paragraph or video window at a time. The orchestrator saves their decision before sharing the next item. Enable it explicitly for each evaluation.

```text
$persona-swarm quick --evidence A.md --progressive natural --preview
$persona-swarm quick --video VIDEO_ID --progressive forced --step-ms 2000 --preview
```

Try [Pocket Pages](examples/mobile-app/README.md) or one reviewed UTF-8 Markdown or text file. Blank lines separate paragraphs. Use the [video protocol](skills/persona-swarm/references/video.md) to prepare a video ID. Remove `--preview` after reviewing the estimate. A host must keep each worker isolated and available across turns.

- **Natural** lets a participant stop or skip the next checkpoint. **Forced** records that preference and still proceeds in order.
- English and Thai reports show who remained eligible, who answered, early takeaways and reasons for skipping or stopping. These are simulated decisions. Human retention and reading time remain unknown.
- Repeat the mode, source type and window on retest. Different exposure prevents matched score deltas. See [operator steps and limits](skills/persona-swarm/references/progressive.md). PDF, EPUB, DOCX and OCR are [planned](ROADMAP.md).

## Video evidence · v0.7.1

Use the optional `video` command with a reviewed recording to ask a question such as “At which point does the demo explain the first charge?” Quick remains the default evaluation.

In an initialized project, put authorized, de-identified inputs under `.persona-swarm/evidence/`. Confirm that the intended host can read images before choosing `frames`. The example assumes a reviewed local clip and matching captions. Replace `VIDEO_ID` with the ID returned by the preparation step.

```text
$persona-swarm doctor --video
$persona-swarm video --file demo.redacted.mp4 --transcript demo.redacted.vtt --video-host frames --consent --reviewed
$persona-swarm quick --video VIDEO_ID --preview
$persona-swarm quick --video VIDEO_ID
```

The first two commands start no workers. For a transcript alone, omit the clip and host flags. The [video protocol](skills/persona-swarm/references/video.md) covers local processing, optional audio and native video, fallback rules and safe handoff. Reports show which channels were prepared and how many respondents cited each. Many reviewers of one clip still share a single source. Clip timestamps cannot establish task time, retention or conversion.

## Business intelligence, token budgets and Adaptive Swarm · v0.7.0

**Quick remains the default** when you ask for an evaluation without a depth. Evaluations stop before transactions. The examples use the fictional [Pocket Pages files](examples/mobile-app/README.md).

### Preview a run before spending tokens

```text
$persona-swarm quick --evidence A.md --preview
$persona-swarm custom --agents 24 --adaptive --business --evidence A.md --preview
$persona-swarm swarm --adaptive --bias adversarial --evidence A.md --preview
```

Preview validates inputs and estimates the eligible roster, scenario assignments and independent reviewers. It saves no run and starts no workers. Remove `--preview` to request the evaluation. The operator shows the plan before dispatch. A blocked queue has no available assignments.

| Estimated tokens | Default action |
| --- | --- |
| Below 50,000 | Low. Show the estimate and proceed. |
| 50,000–149,999 | Moderate. Inform and proceed. |
| 150,000–300,000 | High. Warn and offer cheaper scopes. |
| Above 300,000 | Very high. Ask once unless already approved for this plan. |
| Above a specified cap | Block even with approval. Request fewer tasks, a smaller cohort or an explicit budget change. |

These are **examples from the scheduler**, recalculated using the unmodified English-language run of the Pocket Pages mobile-app configuration with `A.md`, standard bias, one 900-token reply allowance per assigned task and no optional modules. The project explicitly lists three personas and one scenario. Full respects that list. Focused modes use their own task selection. Retest uses the quick baseline and `B.md` on version B.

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

To reproduce, prepare the demo project and pass `--language en --evidence A.md --preview` with each mode. Use `--baseline ID --product-version B --evidence B.md --language en --preview` for retest. On the same inputs, adversarial swarm estimates **519,266** for the personas plus **460,725** for five independent reviewers. The panel estimate allows each reviewer to see the planned responses. This is a maximum plan for one attempt per assignment. Actual sizes change with evidence, reply allowances, languages, tasks and reviewer scope.

The estimator includes the serialized brief, evidence bytes and instruction allowance. It excludes operator synthesis, retry costs and unpredictable reasoning, tool, image, browser and autonomous overhead. Admission control cannot guarantee billing or remaining subscription quota. Try fewer scenarios, shorter evidence, a smaller cohort or a lower response allowance. See the [calculation and wave protocol](skills/persona-swarm/references/planning.md).

In `.persona-swarm/config.yaml`, merge the following optional keys into `evaluation`. The commented cap is an example. The three thresholds must increase.

```yaml
evaluation:
  moderate_tokens: 50000
  high_tokens: 150000
  very_high_tokens: 300000
  response_tokens: 900
  # token_budget: 250000
  wave_size: 10
  quiet_waves: 2
```

Use `resume --run ID --approve-estimate` after explicit approval of a very high estimate. An explicitly authorized `--token-budget N` sets a cap and counts as approval within that limit. Saved configuration limits remain in force unless explicitly changed. Inspect `checkpoint` before resuming. Previously accepted work and active reservations stay on the ledger. Measured totals, estimated charges, unmetered attempts, retries, failed launches and remaining budget are separate. Reviewer usage is listed separately from persona votes.

### Choose the sample size as evidence arrives

```text
$persona-swarm custom --agents 40 --adaptive --business --evidence A.md
$persona-swarm checkpoint --run ID
$persona-swarm resume --run ID --token-budget 250000
```

Only use the last command when authorizing that budget. The maximum plan must fit before the first reservation. The initial wave covers up to ten eligible personas. Capacity limits simultaneous workers independently. In the 100-person standard-bias example, the initial ten cost an estimated 50,419 tokens, the next ten 50,637 and the entire roster 506,429. The scheduler prioritizes diverse roles, customer segments and tasks before dispatch.

By default two consecutive fully covered waves with no new signals allow an early stop. A new objection or contradictory check can extend the study at the same screen. Missing or failed responses cannot establish saturation. Review wave counts, reasons and citations, including minority views. An early stop remains partial. Use `report --run ID` or `dashboard --run ID` to open it. Automatic selection considers completed runs only. Adaptive samples and segment weights cannot establish population shares. Matched experiments lock the full cohort across variants. Retests reuse the eligible contributors, including an early-stopped baseline. The comparison withholds unsupported changes when contributors, tasks, weights or protocols differ.

### Test the commercial decision separately

```text
$persona-swarm pricing --business --evidence A.md
$persona-swarm full --business --scenario competitor-comparison --scenario retention --evidence offers.md
$persona-swarm experiment --business --design .persona-swarm/prices.json --evidence neutral-offer.md --preview
$persona-swarm experiment-report --id STUDY
```

For a fictional price experiment, save this design, hold the product facts constant and use a neutral evidence file that does not contradict either price. Remove `--preview` to create the arms. Finish each before requesting the comparison. The study budget is divided between arms, with five additional reviewers **per arm** if adversarial.

```json
{
  "template": "Assume the next monthly renewal is {price}. Explain the cost and decide what to do.",
  "factors": {"price": ["99 THB", "129 THB"]},
  "roles": ["buyer", "customer", "price-sensitive"],
  "success": "Explain the bill and next step, including the option to decline."
}
```

A synthetic example can show **offer understood**, **task passed**, **easy to use**, **insufficient value**, **declined to buy**, **unwilling to pay** and **observed transactions unknown** together. Only a direct journey can establish observed completion. The [business contract](skills/persona-swarm/references/business.md) covers competitor comparisons, pricing experiments, pre-submit funnel stages, feature demand, objections and churn risks. Reports rank hypotheses by evidence and uncertainty, preserve opposing citations and give each a measurable real-world test. Simulated decisions cannot forecast sales or conversion.

### Review claims before finalizing

Use `$persona-swarm review-draft --run ID` after collection. This offline inspection also works with earlier finalized runs. Keep the output private.

| Question | How the review handles it |
| --- | --- |
| Are two findings the same? | [Freeze aliases](skills/persona-swarm/references/planning.md) for equivalent criteria at the same step. Compare literal, live and reviewed signal counts without changing completed waves. |
| Does a vote support the same proposition? | [Align business wording](skills/persona-swarm/references/business.md) before pooling. “Fits the budget” and “exceeds the budget” have opposite directions. Unmapped wording stays separate. |
| Does the cited observation support the claim? | [Inspect the statement and its source](skills/persona-swarm/references/consensus-analysis.md). Check flagged amounts, quotes and possible source swaps. Record decisions and leave uncertainty visible. |

```sh
python -BEs -X utf8 "$CLI" review-draft --project "$PROJECT" --run "$RUN"
python -BEs -X utf8 "$CLI" review-draft --project "$PROJECT" --run "$RUN" --preview-review < "$PROJECT/.persona-swarm/proposed.json"
```

The second command previews a complete proposed review. Reviewers remain responsible for checking meaning. Only `finish` can finalize an open run. See the [configuration example](docs/configuration.md#signal-and-citation-review).

### Operator commands and migration

The [prompt guide](#prompt-guide) covers evaluation modes. The Python interface uses `python -BEs -X utf8 "$SKILL/scripts/swarm.py" COMMAND --project PATH`. Use `COMMAND --help` for exact flags. The host alone can launch workers.

| Purpose | Commands |
| --- | --- |
| Prepare and inspect | `doctor`, `video`, `init`, `validate-config`, `generate`, `scenario-audit` |
| Evaluate | `quick`, `standard`, `full`, `deep`, `swarm`, `custom`, `pricing`, `ux`, `brand`, `retest`, `experiment` |
| Manage assignments | `queue`, `start`, `submit`, `fail`, `dispatch`, `advance`, `reveal`, `deliver`, `collect`, `checkpoint`, `pause`, `resume` |
| Authorized isolated work | `session-open`, `probe`, `session-close` |
| Inspect claims and preview corrections offline | `review-draft` |
| Record independent auditors | `review-start`, `review-submit`, `review-fail` |
| Finalize and inspect offline | `finish`, `validate-results`, `scores`, `report`, `compare`, `experiment-report`, `journey-review`, `dashboard` |

Earlier finalized snapshots remain readable. Finish older open runs with their original skill before switching. New fixed-size runs retain existing rosters. New budget gates apply to every evaluation, including fixtures. Adversarial operators now [reserve and return each reviewer](skills/persona-swarm/references/anti-bias.md) before finishing. Use a fresh baseline to change the business or adaptive protocol. Never backfill missing observations. Keep private study data in the selected project's ignored workspace.

## Reviewed journeys · included in v0.7.0

See which actions each persona took, then check how many people contributed to a cluster of clicks. The private dashboard includes a step-by-step journey map, a task funnel, a click heatmap with a text table and keyboard-controlled replay. Repeated clicks count separately. The report shows missing frames, timing scope and available measured costs. Large counts use thousands separators in English and Thai.

```text
$persona-swarm journey-review --run 2026-12-21_001
$persona-swarm dashboard --run 2026-12-21_001 --journey-review review.json
```

Start with an existing behavioral run. The first command prints a blank review. Follow the [private frame review procedure](skills/persona-swarm/references/visualization.md) before running the second. It writes a separate `JOURNEYS.html` with embedded reviewed images. Keep it private. Neither command starts workers or captures screens.

## Autonomous journeys · v0.6.2

Give workers one outcome to pursue and let them decide how to get there. Each attempt uses a fresh isolated context. Compare paths, early exits and safety stops by device in the bilingual report.

```text
$persona-swarm quick --autonomous --execution browser --scenario concept-validation --target pages.example --stop-before "Start trial" --devices desktop,mobile
```

Use an approved sandbox and a goal in `product.task`. Direct access, a private capability check and confirmed cleanup are required. A host with only one disposable surface can run sequentially. See [session setup and recovery](skills/persona-swarm/references/autonomous.md).

## Computer Use · v0.6.1

A host with an isolated screen and screenshot-driven input can let a worker inspect a product directly. Use an approved target and specify the stopping point.

```text
$persona-swarm quick --computer-use --target pages.example --stop-before "Start trial" --require-direct --devices desktop,mobile
```

Each worker must first interact with a local test screen. Without a usable tool, `--require-direct` blocks the assignment. Without that flag, the report distinguishes shared evidence or simulation from direct work. Use `--execution browser` for selector-based automation. Hosts differ in which tools they expose to subagents. See the [capability check and safety limits](skills/persona-swarm/references/orchestration.md#computer-use).

## Behavioral evaluation · v0.6.0

Invoke Persona Swarm explicitly. Without a requested depth the skill starts with quick. Codex hides the skill from implicit selection. Other clients may differ. Reports, audits and comparisons run offline without dispatching participants.

```text
$persona-swarm quick --behavioral --evidence A.md
```

This optional mode records each journey separately from a participant’s prediction. For a shared transcript, timing and click counts remain unavailable. For your own approved read-only test in an isolated browser, also request `--direct-browser` and specify the allowed actions and stop point. No flag authorizes a submission. See the [journey protocol](skills/persona-swarm/references/orchestration.md#behavioral-evaluation) for the evidence format and a worked example.

## Persona diversity · v0.5.0

Run one task with several audiences and the same evidence. The [segment guide](skills/persona-swarm/references/persona-generation.md#customer-segments) includes a working configuration and a calculation you can check by hand.

```text
$persona-swarm full --scenario concept-validation --bias adversarial
```

Review similar profiles before dispatch. Compare the unweighted result with a sourced population mix and inspect contributions by segment. Minority decisions stay visible even when many profiles give similar reasons. These are simulated judgments. The dashboard keeps the original scorecard separate from population assumptions.

## Scenario intelligence · v0.4.0

Persona Swarm can flag leading questions and restrictive assumptions before starting workers. Try a matched experiment to see whether changing one requirement changes a simulated decision. The [experiment guide](skills/persona-swarm/references/scenario-intelligence.md) includes a sample design and explains how to read matched transitions.

```text
$persona-swarm scenario-audit
$persona-swarm scenario-audit --design .persona-swarm/design.json
$persona-swarm experiment --design .persona-swarm/design.json --evidence .persona-swarm/evidence/screens.md --bias strict
$persona-swarm experiment-report --id STUDY
```

## Case studies

Starting with v0.4.0, [Shor10](https://shor10.co) is Persona Swarm’s **Official Primary Case Study**. We will use this URL shortener to study how a task’s wording changes an evaluation and how well simulated findings match observed behavior.

The [public study guide](docs/case-studies/shor10/README.md) describes the method and planned experiments. Internal data and individual evaluations stay private. Publishing any results requires separate approval from the product owner.

## Install with npx

For Codex, install once per user account with Node.js and npx. This works across projects without a manual clone. Existing users can keep their installation.

```sh
npx skills add Dhanabhon/persona-swarm --skill persona-swarm -g -a codex
```

Open a fresh Codex session in your product folder and send **`$persona-swarm doctor`**. Python 3.11+ handles local validation, scoring and reports. The agent can run it for you. If the environment is ready, continue to [your first evaluation](#first-evaluation). Repeat the check when changing projects. A working environment can serve multiple projects.

**Optional desktop installation · [Persona Swarm Manager v0.8.0](https://github.com/Dhanabhon/persona-swarm/releases/tag/v0.8.0)**

Manager installs the v0.7.2 skill using bundled Python or an existing trusted interpreter. It targets macOS 13.3+ (Apple Silicon or Intel), Windows x64 with WebView2 and Linux x64 with GTK 3 and WebKitGTK 4.1. The five installers are unsigned. The Mac app has no Apple notarization. Check the [system requirements and SHA-256 instructions](docs/installation.md#optional-persona-swarm-manager) before opening the download.

Choose **Bundled Python** for the shared runtime. For manual commands against a managed skill, use the selected interpreter with `-BEs -X utf8` to prevent Python from writing bytecode into the installation. See [development builds](installer/README.md) and [how we test installation](docs/manager-evaluation.md).

### Optional project environment

If you prefer an environment per product, run the following setup once in that product folder with Python 3.11 or newer. It creates `.persona-swarm/.venv` and installs the dependencies. Use the path printed by the installer if it differs from the example. See [installation options](docs/installation.md) for project-only installation and [other clients](#choose-your-client) for client-specific paths.

```sh
python -BEs -X utf8 "$HOME/.agents/skills/persona-swarm/scripts/setup_runtime.py" --project .
```

Activate the environment, then run `doctor.py` to check the installation.

| Shell | Activation command |
|---|---|
| Bash or Zsh on macOS and Linux | `source .persona-swarm/.venv/bin/activate` |
| PowerShell on Windows | `.\.persona-swarm\.venv\Scripts\Activate.ps1` |

```sh
python -BEs -X utf8 "$HOME/.agents/skills/persona-swarm/scripts/doctor.py" --project .
```

If `doctor.py` reports `needs_init`, open the project in your client and ask it to initialize Persona Swarm. In `.persona-swarm/product.md`, describe the task and how you'll know it succeeded. Remove personal details and secrets from the material you share.

[Installation and updates](docs/installation.md) · [Compatibility and test results](docs/compatibility.md) · [Troubleshooting](docs/troubleshooting.md) · [Skill ZIP v0.7.2](https://github.com/Dhanabhon/persona-swarm/releases/tag/v0.7.2)

### Choose your client

[Codex](docs/platforms/codex.md) · [Claude Code](docs/platforms/claude-code.md) · [Gemini CLI](docs/platforms/gemini-cli.md) · [Cursor](docs/platforms/cursor.md) · [OpenCode](docs/platforms/opencode.md) · [GitHub Copilot](docs/platforms/github-copilot.md) · [Antigravity](docs/platforms/antigravity.md) · [Windsurf](docs/platforms/windsurf.md) · [Cline](docs/platforms/cline.md) · [Roo Code (legacy)](docs/platforms/roo-code.md)

The earlier CLI installation and Python checks passed for all ten clients. Manager initially targets Codex, Claude Code and Cursor. In the [Leaflet test](docs/acceptance.md#native-swarm-result), Codex ran 100 independent reviewers in 35 batches. The other nine clients still need a live test with subagents. Check whether your session allows them.

## First evaluation

For your own product, follow the [project guide](https://dhanabhon.github.io/persona-swarm/?lang=en#project). The remaining steps in this section are an **optional demo**.

You can try Pocket Pages without installing anything in your own project. Start in a local clone of this repository and run the commands below in a POSIX shell. They create a temporary project with the skill, the demo briefs and two screen transcripts. You can skip the npx step.

```sh
python3.11 -m venv .venv
. .venv/bin/activate
python -m pip install .
PROJECT="$(mktemp -d)"
python install.py --project "$PROJECT" --example mobile-app
printf 'Open this project in Codex: %s\nPython: %s\n' "$PROJECT" "$VIRTUAL_ENV/bin/python"
```

Open the printed project path in Codex. If Codex can't find the dependencies, give it the Python path printed on the next line.

The Buyer, Customer and Brand agents each read version A of the app's screens. Only the Brand agent sees the brand brief. Send this prompt in a Codex session with subagents enabled.

```text
$persona-swarm full --evidence A.md --language en
Use three independent native agents. Review the supplied screens only.
```

### Read the score charts

The seven-axis radar shows scores from 0 to 10. A dashed axis labeled N/A means the review lacks a usable score. A measured zero sits at the center. Expand a score to read its evidence.

A retest overlays **Before** (dashed line, squares) and **After** (solid line, circles) for dimensions with matching reviewers and tasks. The [retest guide](docs/getting-started.md#read-a-retest) explains gaps and exports. The bilingual dashboard embeds Google Sans for English and Thai, with custom controls that also work by keyboard.

Read the findings in `REPORT.md` or open `DASHBOARD.html` in your browser. The dashboard works without a web server. To rebuild the latest report from saved results, run this command in the same terminal.

```sh
python "$PROJECT/.agents/skills/persona-swarm/scripts/generate_report.py" --project "$PROJECT"
```

The script prints the output directory and filenames. The Python helpers manage local files and queue work without calling a model or using an API key. Codex starts the agents and collects their responses.

To use this checkout with your own project, run `python install.py --project "/path/to/product"` from the repository root. The installer won't overwrite an existing skill. Open the target project in Codex and send `$persona-swarm init`. The [walkthrough](docs/getting-started.md) shows how to define a decision, share evidence and retest a change.

## Evaluation size

| Mode | Default personas | Example |
|---|---:|---|
| Quick | Up to 3 | `$persona-swarm quick` |
| Standard | 10 | `$persona-swarm standard` |
| Full | 30 | `$persona-swarm full` |
| Deep | 50 | `$persona-swarm deep` |
| Swarm | 100 | `$persona-swarm swarm` |
| Custom | 1 to 100 | `$persona-swarm custom --agents 24` |

If you set a count for each role, `full` uses those counts exactly. That's why [Pocket Pages](examples/mobile-app/config.yaml) uses just three reviewers for a full review, one each for Buyer, Customer and Brand. The `standard`, `deep` and `swarm` modes use the same counts as weights to distribute their fixed totals across roles.

`quick` prioritizes Buyer, Customer and Brand. The `pricing`, `ux` and `brand` commands select roles for the task. Each agent handles all the tasks for one persona. By default, Persona Swarm runs up to six agents at a time, depending on how many slots your session has.

Use the run ID to check progress, pause new assignments or resume a review. Persona Swarm saves active and completed assignments at each checkpoint. To set a local budget, add `--token-budget 250000` to your prompt. Your provider's bill may differ from the estimate.

The dashboard tracks distinct personas and batch progress. You can compare majority and minority decisions, inspect conflicting evidence and see how often agents find new issues. [Cohorts and budgeting](docs/configuration.md#cohort-planning) explains the calculations.

## Anti-Bias Protocol

Choose a review level independently of the number of personas. The same options work for focused reviews such as `pricing`, `ux` and `brand`.

| Level | What reviewers do | Example prompt |
|---|---|---|
| `standard` (default) | Evaluate a neutral brief, verify claims and leave unsupported scores blank. | `$persona-swarm quick` |
| `strict` | Also record the strongest counterevidence, a realistic alternative and what would change each decision. | `$persona-swarm standard --bias strict` |
| `adversarial` | Add five independent native reviewers after the strict evaluation. They audit the analysis and cast no votes. | `$persona-swarm swarm --bias adversarial` |

A 100-person adversarial review requires **100 persona assignments plus five additional reviewers**. Plan for their time and token use separately. To keep the same persona count with fewer calls, use `$persona-swarm swarm --bias strict`.

### Reading an integrity audit

A buyer who correctly calculates the annual cost and decides to keep a free alternative can **pass the task and decline the offer**. Read the decision, conditions and opposing evidence alongside the scores. Check how many ratings support each dimension and whether many reviewers relied on the same observation. A cluster of perfect ratings warrants a closer look. It cannot establish bias or market demand on its own.

Retests inherit the baseline's review level. Start a fresh baseline to change levels or upgrade from a pre-0.3.0 evaluation. Earlier reports remain available offline.

See [how to interpret the audit](docs/evaluation-methodology.md#anti-bias-review) and the [operator protocol](skills/persona-swarm/references/anti-bias.md).

## Prompt guide

Send these prompts to Codex. Use your own file paths and run IDs.

| English | ไทย |
|---|---|
| `$persona-swarm doctor` Check the setup and see how many agents can run at once. | `$persona-swarm doctor` ตรวจการตั้งค่าและดูว่ารันเอเจนต์พร้อมกันได้กี่ตัว |
| `$persona-swarm init --preset mobile-app` Set up the journal app for review. | `$persona-swarm init --preset mobile-app` ตั้งค่าโปรเจกต์แอปบันทึกเพื่อเริ่มประเมิน |
| `$persona-swarm generate` Preview the personas for this review. | `$persona-swarm generate` ดูโปรไฟล์ผู้ประเมินจำลองก่อนเริ่มงาน |
| `$persona-swarm quick --evidence A.md` Do I have enough information to choose a plan? | `$persona-swarm quick --evidence A.md` ข้อมูลบนหน้าจอเพียงพอให้เลือกแพ็กเกจไหม |
| `$persona-swarm full --preset mobile-app --language en --evidence A.md` Review all the tasks in the project. | `$persona-swarm full --preset mobile-app --language th --evidence A.md` ประเมินทุกงานที่กำหนดไว้ในโปรเจกต์ |
| `$persona-swarm standard --evidence A.md` Use 10 personas. | `$persona-swarm standard --evidence A.md` ใช้ผู้ประเมินจำลอง 10 ราย |
| `$persona-swarm deep --evidence A.md` Use 50 personas. | `$persona-swarm deep --evidence A.md` ใช้ผู้ประเมินจำลอง 50 ราย |
| `$persona-swarm swarm --evidence A.md` Use 100 personas. | `$persona-swarm swarm --evidence A.md` ใช้ผู้ประเมินจำลอง 100 ราย |
| `$persona-swarm custom --agents 24 --evidence A.md` Use 24 personas. | `$persona-swarm custom --agents 24 --evidence A.md` ใช้ผู้ประเมินจำลอง 24 ราย |
| `$persona-swarm checkpoint --run ID` Which reviews are still running? | `$persona-swarm checkpoint --run ID` ดูว่างานไหนยังทำอยู่ |
| `$persona-swarm pause --run ID --reason "Review"` Pause new assignments while active agents finish. | `$persona-swarm pause --run ID --reason "ตรวจผล"` พักงานใหม่และปล่อยให้งานที่เริ่มแล้วทำต่อจนเสร็จ |
| `$persona-swarm resume --run ID` Pick up where the review left off. | `$persona-swarm resume --run ID` ทำงานที่เหลือต่อจากจุดที่พักไว้ |
| `$persona-swarm pricing --evidence offers.json` What would each plan cost a team of eight for a year? | `$persona-swarm pricing --evidence offers.json` ถ้าใช้กัน 8 คน แต่ละแพ็กเกจจะตกปีละเท่าไร |
| `$persona-swarm ux --scenario onboarding --evidence A.md` Where might a new user get stuck? | `$persona-swarm ux --scenario onboarding --evidence A.md` ผู้ใช้ใหม่อาจติดขัดตรงไหน |
| `$persona-swarm brand --evidence A.md` Do the default settings match what we promise users? | `$persona-swarm brand --evidence A.md` ค่าเริ่มต้นตรงกับที่แบรนด์สัญญาไว้ไหม |
| `$persona-swarm retest --baseline 2026-12-21_001 --evidence B.md --product-version B` Repeat the original tasks on version B. | `$persona-swarm retest --baseline 2026-12-21_001 --evidence B.md --product-version B` ทดสอบเวอร์ชัน B ด้วยโจทย์เดิม |
| `$persona-swarm compare 2026-12-21_001 2026-12-22_001` Which changes can we verify from the two reviews? | `$persona-swarm compare 2026-12-21_001 2026-12-22_001` สองรอบนี้มีอะไรเปลี่ยนไปบ้าง ขอหลักฐานประกอบด้วย |
| `$persona-swarm report --run 2026-12-21_001` Rebuild the reports offline from saved results. | `$persona-swarm report --run 2026-12-21_001` สร้างรายงานแบบออฟไลน์จากผลเดิม |

## Applying the results

Use the report to decide what to test with people. A transcript can tell you whether Pocket Pages explains where it stores a backup. To find out whether you can recover a journal, you need to try restoring one. Payments and keyboard navigation also need hands-on testing.

Each verdict covers only the tasks and evidence you supplied. The Brand agent checks the product against its promises. Keep that assessment separate from customer feedback. Simulated decisions can't establish market demand, predict sales or conversion rates, or prove compliance.

- [Configure presets, privacy and retention](docs/configuration.md) in `.persona-swarm/config.yaml`. Even with exports off, the ignored `.persona-swarm/` folder keeps redacted snapshots. To remove a run, review its folder and any comparisons that include it before deleting them.
- [Add roles and scenarios](docs/custom-personas.md) as Markdown files under `.persona-swarm/custom/` and list their slugs in the configuration.
- [Read the scoring guide](docs/evaluation-methodology.md) to check coverage, disagreements and retest criteria before you rely on the average.
- Try the [Leaflet review with 100 personas](examples/landing-page/README.md), [mobile journal](examples/mobile-app/README.md), [subscription offers](examples/saas/README.md) or [store experiment](examples/e-commerce/README.md).
- See [local and CI tests](CONTRIBUTING.md), the [acceptance record](docs/acceptance.md) and the [changelog](CHANGELOG.md).
