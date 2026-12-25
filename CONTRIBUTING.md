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

Run these checks from the repository root. The commands below split the tests into groups so you can rerun one group at a time. All checks after dependency installation use local data. The browser tests run offline in Chromium and can use installed Chrome if the Playwright executable is missing.

```sh
python -m ruff check .
python -m ruff format --check .
python -m pytest -q tests/test_schemas.py tests/test_cohorts.py tests/test_runtime.py
python -m pytest -q tests/test_scoring.py tests/test_insights.py tests/test_planning07.py tests/test_business07.py tests/test_review07.py
python -m pytest -q tests/test_behavior.py tests/test_control.py tests/test_sessions.py tests/test_visuals.py tests/test_video071.py tests/test_progressive072.py
python -m pytest -q tests/test_pipeline.py tests/test_reports.py tests/test_examples.py tests/test_insight_reports.py tests/test_scheduler.py tests/test_portability.py
```

Use `python -m pytest -q` to run all tests together. The [validation workflow](.github/workflows/validate.yml) runs both Ruff checks and uses `python -m pytest -q -n 4 --dist=load --maxschedchunk=1 --ci-order --durations=10` to schedule expensive cases early on four workers per OS. The flag changes order only. All three operating systems run every test. Compare queue and step durations separately when measuring CI.

Pushes and pull requests use `macos-26-intel` to avoid delays in the ARM64 queue. To test on Apple silicon, select **Run workflow** and choose `macos-26` or `macos-15`.

Test cases live outside the distributable skill. Keep records in tests synthetic, label fixture runs, and never add user reports, external services or real credentials. A fixture exercises scheduling and data processing only.

The validation workflow checks both media executables on each runner and installs missing tools before testing. On Intel macOS runners, the workflow verifies SHA-256 hashes before unpacking the pinned FFmpeg and FFprobe binaries in the temporary runner directory. They are used only with synthetic test inputs and stay outside the distributed Skill. For the full local video suite, make `ffmpeg` and `ffprobe` available on PATH, including the lavfi test sources and MPEG-4, VP9 and PCM encoders. Run `python -m pytest -q -rs tests/test_video071.py` and check for skipped media cases. These cases build short local test cards and a silent track. Transcript, privacy, reporting and missing-tool checks run without those binaries.

For progressive changes, run `python -m pytest -q -rs tests/test_progressive072.py` with FFmpeg including the AAC encoder. Exercise text and video checkpoints in isolated sessions, verify the terminal gate and test regeneration without the source. Use Pocket Pages only for the native smoke test.

## Distribution checks

For the optional v0.8.0 preview, follow [Manager development](installer/README.md) and the [native test matrix](docs/manager-evaluation.md). The ordinary Python suite uses only synthetic archives for its packaging tests. Run the native tests again after staging the real payload.

The offline workflow runs on Ubuntu, macOS and Windows. In PowerShell use `$env:PYTHONUTF8 = "1"` and `$env:PLAYWRIGHT_BROWSERS_PATH = "$PWD/.venv/browsers"`. Windows link tests need permission to create symbolic links.

For a separate installer check, run `python tools/check_install.py` from a trusted checkout with Node.js, npx and the test environment. It obtains the pinned Skills CLI, disables telemetry for these disposable local tests, installs separately for ten client IDs, compares the files, and runs doctor, init and generate. Use `--runtime codex --setup` for a fresh dependency installation or `--github` to compare the public default branch against this checkout. These distribution checks can use the network and never start model sessions.

## Native smoke test

1. Follow the [mobile example](examples/mobile-app/README.md) in an isolated directory. Verify that Codex discovers `persona-swarm` with the display name Persona Swarm. If available, run the Skill Creator validator with `python "$HOME/.codex/skills/.system/skill-creator/scripts/quick_validate.py" "$PROJECT/.agents/skills/persona-swarm"`.
2. Request independent Buyer, Customer and Brand agents. Give each only the assigned brief and one version's evidence. Keep operator checks and earlier answers out of worker context. Record the number actually started. Without a working native runtime label this check NOT VERIFIED.
3. Check individual evidence, the user-facing report and dashboard, and the comparison for the second version. Verify that `validate_results.py` accepts the run and regenerating exports leaves the internal JSON unchanged. Repeat the focused routes in [the acceptance record](docs/acceptance.md) when their behavior changes.

## Change boundaries

Edit the source in `skills/persona-swarm/`. Keep Markdown guidance, YAML data, JSON Schema, Python checks, and templates consistent. Add a negative test for a new validation rule. Preserve role independence, meaningful N/A values, local file boundaries and reproducibility. Deliberately version incompatible changes to input contracts, scoring or report snapshots. Keep both report languages readable.
