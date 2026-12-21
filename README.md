![AI agents with different human avatars testing the same mobile app](docs/assets/persona-swarm.jpg)

# Persona Swarm

A multi-agent product evaluation skill that simulates diverse personas to assess usability, purchasing decisions, brand alignment, and customer experience.

[![Persona Swarm version](https://img.shields.io/github/v/tag/Dhanabhon/persona-swarm?sort=semver&label=version&color=097161)](https://github.com/Dhanabhon/persona-swarm/releases) · English and Thai reports · Python 3.11+ · MIT

## Install with npx

Run from your product project with Node.js, npx and Python 3.11+ available. Choose your client and project scope when prompted.

```sh
npx skills add Dhanabhon/persona-swarm --skill persona-swarm
```

For Codex and other clients using the shared skills directory, run the following once. For Claude Code substitute `.claude` for `.agents`. The Python helpers run locally with two direct dependencies.

```sh
python .agents/skills/persona-swarm/scripts/setup_runtime.py --project .
```

Activate with `source .persona-swarm/.venv/bin/activate` on macOS or Linux, or `.\.persona-swarm\.venv\Scripts\Activate.ps1` in Windows PowerShell. Run `python .agents/skills/persona-swarm/scripts/doctor.py --project .`. Open the product project in your agent and ask it to use Persona Swarm to initialize a review. Supply a task, a success criterion and sanitized evidence before requesting a run.

[Installation and updates](docs/installation.md) · [Compatibility and test results](docs/compatibility.md) · [Troubleshooting](docs/troubleshooting.md) · [Release downloads](https://github.com/Dhanabhon/persona-swarm/releases/tag/v0.1.0)

### Choose your client

[Codex](docs/platforms/codex.md) · [Claude Code](docs/platforms/claude-code.md) · [Gemini CLI](docs/platforms/gemini-cli.md) · [Cursor](docs/platforms/cursor.md) · [OpenCode](docs/platforms/opencode.md) · [GitHub Copilot](docs/platforms/github-copilot.md) · [Antigravity](docs/platforms/antigravity.md) · [Windsurf](docs/platforms/windsurf.md) · [Cline](docs/platforms/cline.md) · [Roo Code (legacy)](docs/platforms/roo-code.md)

Codex has completed a native run with 100 independent reviewers. Installation checks for all ten targets exercise the package and Python helpers. Independent dispatch depends on the tools and permissions in your active session.

## First evaluation

Start in this repository. These POSIX commands create a temporary product project and install the self-contained skill there. Use a Codex environment with native subagents for independent evaluations. The helpers never call a model or require an API key.

```sh
python3.11 -m venv .venv
. .venv/bin/activate
python -m pip install .
PROJECT="$(mktemp -d)"
python install.py --project "$PROJECT" --example mobile-app
printf 'Open this project in Codex: %s\nPython: %s\n' "$PROJECT" "$VIRTUAL_ENV/bin/python"
```

Open the printed project directory in Codex. Use the printed Python interpreter if the session does not inherit your environment. The demo includes sanitized briefs, two fictional screen transcripts, and one decision shared by Buyer, Customer and Brand. Send this prompt **in Codex**.

```text
$persona-swarm full --evidence A.md --language en
Use three independent native agents. Review the supplied screens only.
```

Follow the returned links to `REPORT.md` and `DASHBOARD.html`. The dashboard opens from the filesystem in a browser without a server. To reopen the latest completed report **in a terminal** with the same variables, run

```sh
python "$PROJECT/.agents/skills/persona-swarm/scripts/generate_report.py" --project "$PROJECT"
```

The helper prints the output directory and exported filenames. Codex understands the dollar-prefixed prompts. Python manages local data and waits for actual worker responses during evaluations. Running a Python evaluation command alone opens a queue.

For your own product, run `python install.py --project "/path/to/product"` with an existing directory, open that project in Codex, then ask for `$persona-swarm init`. The installer refuses to replace an existing skill. Provide safe, current evidence and a decision before evaluating. [Installation and first retest](docs/getting-started.md) explains the full workflow.

## Evaluation size

| Mode | Default personas | Example |
|---|---:|---|
| Quick | 3 | `$persona-swarm quick` |
| Standard | 10 | `$persona-swarm standard` |
| Full | 30 | `$persona-swarm full` |
| Deep | 50 | `$persona-swarm deep` |
| Swarm | 100 | `$persona-swarm swarm` |
| Custom | 1–100 | `$persona-swarm custom --agents 24` |

Full honors an existing project's explicit profile counts. For instance the mobile demo defines three reviewers. Other sized modes use explicit counts as role weights. The quick and focused commands retain their own eligibility rules. The default concurrent ceiling is six, bounded by available runtime slots. One independent worker handles each eligible profile and all its assigned tasks. Never count Brand as customer feedback.

The operator can pause, inspect, and resume a run by ID. Automatic checkpoints preserve active and completed assignments. Use an optional admission budget such as `--token-budget 250000`. Estimated charges are not a provider billing guarantee. The dashboard exposes distinct profiles, batch progress, majority and minority outcomes, opposing evidence and how often new findings appear. [Cohorts and budgeting](docs/configuration.md#cohort-planning) explains how each number is derived.

## Prompt guide

Replace sample paths and run IDs with the ones in the selected project.

| English | ไทย |
|---|---|
| `$persona-swarm doctor` Check this environment and available worker slots. | `$persona-swarm doctor` ตรวจสภาพแวดล้อมและจำนวนผู้ประเมินที่เปิดพร้อมกันได้ |
| `$persona-swarm init --preset mobile-app` Prepare my journal project. | `$persona-swarm init --preset mobile-app` ตั้งค่าแอปบันทึกของฉัน |
| `$persona-swarm generate` Prepare the configured cohort. | `$persona-swarm generate` สร้างกลุ่มผู้ประเมินตามที่ตั้งไว้ |
| `$persona-swarm quick --evidence A.md` Can I choose a plan? | `$persona-swarm quick --evidence A.md` ช่วยดูว่าฉันเลือกแผนได้ไหม |
| `$persona-swarm full --preset mobile-app --language en --evidence A.md` Review every configured task. | `$persona-swarm full --preset mobile-app --language th --evidence A.md` ประเมินทุกภารกิจตามที่ตั้งไว้ |
| `$persona-swarm standard --evidence A.md` Cover ten profiles. | `$persona-swarm standard --evidence A.md` ประเมินสิบโปรไฟล์ |
| `$persona-swarm deep --evidence A.md` Review with fifty profiles. | `$persona-swarm deep --evidence A.md` ตรวจเชิงลึกด้วยห้าสิบโปรไฟล์ |
| `$persona-swarm swarm --evidence A.md` Run the full hundred. | `$persona-swarm swarm --evidence A.md` ประเมินหนึ่งร้อยโปรไฟล์ |
| `$persona-swarm custom --agents 24 --evidence A.md` Select 24 profiles. | `$persona-swarm custom --agents 24 --evidence A.md` ใช้ผู้ประเมิน 24 คน |
| `$persona-swarm checkpoint --run ID` Check progress. | `$persona-swarm checkpoint --run ID` ตรวจความคืบหน้า |
| `$persona-swarm pause --run ID --reason "Review"` Pause new work. | `$persona-swarm pause --run ID --reason "ตรวจผล"` พักการจ่ายงาน |
| `$persona-swarm resume --run ID` Continue pending work. | `$persona-swarm resume --run ID` ทำงานที่ค้างต่อ |
| `$persona-swarm pricing --evidence offers.json` Compare one year for eight people. | `$persona-swarm pricing --evidence offers.json` เทียบค่าใช้จ่ายหนึ่งปีสำหรับแปดคน |
| `$persona-swarm ux --scenario onboarding --evidence A.md` Check first use. | `$persona-swarm ux --scenario onboarding --evidence A.md` ตรวจขั้นตอนเริ่มใช้งาน |
| `$persona-swarm brand --evidence A.md` Check our promise against visible defaults. | `$persona-swarm brand --evidence A.md` เทียบค่าเริ่มต้นกับคำสัญญาแบรนด์ |
| `$persona-swarm retest --baseline 2026-12-21_001 --evidence B.md --product-version B` Reuse the original tasks. | `$persona-swarm retest --baseline 2026-12-21_001 --evidence B.md --product-version B` ทดสอบรุ่นใหม่ด้วยโจทย์เดิม |
| `$persona-swarm compare 2026-12-21_001 2026-12-22_001` Show only supported changes. | `$persona-swarm compare 2026-12-21_001 2026-12-22_001` สรุปสิ่งที่เปลี่ยนพร้อมหลักฐาน |
| `$persona-swarm report --run 2026-12-21_001` Rebuild my exports offline. | `$persona-swarm report --run 2026-12-21_001` สร้างรายงานเดิมอีกครั้งแบบออฟไลน์ |

## Applying the results

Use a simulated decision to prioritize what to test with people. A verdict covers the evaluated tasks and supplied evidence. Agents cannot establish conversion rates, sales, compliance or actual customer demand. Brand evaluates a promise separately from customer opinion. A transcript cannot demonstrate a working restore, a completed payment or keyboard accessibility.

- [Configure a preset, privacy and retention](docs/configuration.md). Edit project YAML. The ignored local folder retains redacted run snapshots even when exports are disabled. To remove a run, select its specific folder and any dependent comparison exports for deletion after review.
- [Add roles and scenarios](docs/custom-personas.md). Create Markdown files under the target's `.persona-swarm/custom/` and reference their slugs in the configuration.
- [Understand evidence, scoring and regression](docs/evaluation-methodology.md). Inspect coverage, disagreements and retest criteria before acting on the average.
- Try the [100-person Leaflet review](examples/landing-page/README.md), [mobile journal](examples/mobile-app/README.md), [subscription offers](examples/saas/README.md) or [store experiment](examples/e-commerce/README.md).
- See [local and CI tests](CONTRIBUTING.md), the [acceptance record](docs/acceptance.md) and [changes](CHANGELOG.md).
