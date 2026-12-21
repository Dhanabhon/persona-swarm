# Contributing

## Local checks

Use a clean checkout and Python 3.11 or later. Prepare the test environment once. The browser dependency stays inside the local environment.

```sh
python3.11 -m venv .venv
. .venv/bin/activate
export PLAYWRIGHT_BROWSERS_PATH="$PWD/.venv/browsers"
export PYTHONUTF8=1
python -m pip install -e '.[test]'
python -m playwright install --only-shell chromium
```

Run the following commands from the repository root. The same five gates run in [the validation workflow](.github/workflows/validate.yml). All checks after dependency installation use local data. The browser test uses Chromium in offline mode and can also use installed Chrome when the Playwright executable is absent.

```sh
python -m ruff check .
python -m ruff format --check .
python -m pytest -q tests/test_schemas.py tests/test_cohorts.py tests/test_runtime.py
python -m pytest -q tests/test_scoring.py tests/test_insights.py
python -m pytest -q tests/test_pipeline.py tests/test_reports.py tests/test_examples.py tests/test_insight_reports.py tests/test_scheduler.py tests/test_portability.py
```

Use `python -m pytest -q` to run all tests together. Test cases live outside the distributable skill. Keep records in tests synthetic, label fixture runs, and never add user reports, external services or real credentials. A fixture exercises scheduling and data processing only.

## Distribution checks

The offline workflow runs on Ubuntu, macOS and Windows. In PowerShell use `$env:PYTHONUTF8 = "1"` and `$env:PLAYWRIGHT_BROWSERS_PATH = "$PWD/.venv/browsers"`. Windows link tests need permission to create symbolic links.

For a separate installer check, run `python tools/check_install.py` from a trusted checkout with Node.js, npx and the test environment. It obtains the pinned Skills CLI, disables telemetry for these disposable local tests, installs separately for ten client IDs, compares the files, and runs doctor, init and generate. Use `--runtime codex --setup` for a fresh dependency installation or `--github` to compare the public default branch against this checkout. These distribution checks can use the network and never start model sessions.

## Native smoke test

1. Follow the [mobile example](examples/mobile-app/README.md) in an isolated directory. Verify that Codex discovers `persona-swarm` with the display name Persona Swarm. If available, run the Skill Creator validator with `python "$HOME/.codex/skills/.system/skill-creator/scripts/quick_validate.py" "$PROJECT/.agents/skills/persona-swarm"`.
2. Request independent Buyer, Customer and Brand agents. Give each only the assigned brief and one version's evidence. Keep operator checks and earlier answers out of worker context. Record the number actually started. Without a working native runtime label this check NOT VERIFIED.
3. Check individual evidence, the user-facing report and dashboard, and the comparison for the second version. Verify that `validate_results.py` accepts the run and regenerating exports leaves the internal JSON unchanged. Repeat the focused routes in [the acceptance record](docs/acceptance.md) when their behavior changes.

## Change boundaries

Edit the source in `skills/persona-swarm/`. Keep Markdown guidance, YAML data, JSON Schema, Python checks, and templates consistent. Add a negative test for a new validation rule. Preserve role independence, meaningful N/A values, local file boundaries and reproducibility. Deliberately version incompatible changes to input contracts, scoring or report snapshots. Keep both report languages readable.
