# Persona Swarm Manager

Optional desktop installer for the current user. [Manager v0.8.0](https://github.com/Dhanabhon/persona-swarm/releases/tag/v0.8.0) includes the v0.7.2 skill. The installers are unsigned and the Mac app is unnotarized. The existing global npx, manual and project-local routes remain available in the [installation guide](../docs/installation.md). See [evaluation](../docs/manager-evaluation.md) and [results](../docs/acceptance.md).

## What the app changes

Tauri 2 hosts a Svelte 5 and TypeScript interface built with Vite, Tailwind CSS 4 and Lucide. Rust validates the embedded archives, stages changes, invokes the skill's doctor and keeps an inventory. The frontend has no general-purpose shell or filesystem plugin. The only external links are the two guide languages and GitHub Releases. There is no background updater.

| Agent | Account directory |
| --- | --- |
| Codex | `~/.agents/skills/persona-swarm` |
| Claude Code | `~/.claude/skills/persona-swarm` |
| Cursor | `~/.cursor/skills/persona-swarm` |

Select each installation target explicitly. Local configuration files provide a hint about the agent. Empty folders and skill copies alone do not count. Confirm the active skill and Python in a fresh Codex session with `$persona-swarm doctor`. Diagnostics checks managed copies in a temporary project. Verify worker access separately in the agent.

- The Manager data directory is `PersonaSwarm` under the local application data folder. Defaults are `~/Library/Application Support` on macOS, `%LOCALAPPDATA%` on Windows and `$XDG_DATA_HOME` or `~/.local/share` on Linux. It holds `inventory.json`, a lock file, private runtimes and up to one previous copy per agent.
- Selecting **TH** or **EN** saves the Manager interface language for this account in `PersonaSwarm/language.json`. The native app writes the preference when you select it. Project settings and report languages stay unchanged. On first launch without a saved preference, Manager can use a valid `th` or `en` choice from an earlier build’s webview `localStorage`. If a save fails, a warning explains that the new choice applies only to the current session.
- Bundled Python uses a pinned [python-build-standalone](https://github.com/astral-sh/python-build-standalone) archive and hash-locked wheels. The app never runs pip. Existing Python must be a trusted absolute executable path with the [pinned dependencies](../skills/persona-swarm/requirements.txt) already installed. Select the actual virtual environment launcher when using a venv. Manager compares the selected and running Python paths before replacing the skill to catch forwarding wrappers. Omit parent traversal (`..`). A path that resolves to a Manager runtime belongs under **Bundled Python**, including a symlink or a venv with a copied launcher whose base still belongs to Manager. Selecting an executable authorizes the app to run it during diagnostics.
- The Manager writes `manager-runtime.json` next to the installed `SKILL.md`. The agent reads the record only from the trusted user installation. It invokes the selected executable with `-BEs -X utf8` to avoid bytecode writes, user-site packages and Python environment overrides. Keep the same flags for manual calls. Before diagnostics or file moves, Manager can move recognized Python cache files to `bytecode-backups` in its local data folder. Preserve other files, links and unknown cache entries for review. Product files remain in each project's ignored `.persona-swarm/` folder.
- Reinstalling keeps one backup. Restore swaps the current and previous copies. It shows each backup’s version, path and availability without launching Python. Manager rechecks the reviewed details and explicit consent for external interpreters under the installation lock. Remove deletes the selected managed skill and backup, then releases any bundled runtime no active or previous copy needs. An external interpreter remains untouched. Remove managed copies in the app before deleting the desktop app if you want to remove both.
- Existing, linked or locally modified copies are protected. Manager never migrates an existing installation automatically. Follow the [installation guide](../docs/installation.md#optional-persona-swarm-manager) before switching methods. Keep skill and data directories on the same filesystem. Reopen Manager after an interrupted operation to let it check `pending.json` for recovery. If the state is ambiguous, preserve the entire Manager data directory and skill folders, including staging files and inventory, for [manual recovery](../docs/troubleshooting.md#optional-manager). Cleanup records the expected files in `pending.json` before removal. If a file is locked or changed, Manager keeps the warning visible across tabs and retries on refresh or restart. Do not delete untracked staging directories left by older builds without reviewing the contents and ownership first. After successful recovery run Diagnostics. Test forced termination and power loss independently on disposable machines.

## Build a native preview

Use a clean checkout on the target architecture. Contributors need Python 3.11 with current patch updates, Node 22.22.3, pnpm 11.21.0, current stable Rust and the [Tauri platform prerequisites](https://v2.tauri.app/start/prerequisites/). Prepare the [test environment](../CONTRIBUTING.md#local-checks) for verification. End users of a bundled build do not need this build toolchain.

```sh
# From the repository root, in the test environment
pnpm --dir installer install --frozen-lockfile
python tools/build_runtime.py
python tools/verify_package.py --compare-modeled
pnpm --dir installer build
python installer/tests/ui_smoke.py
cd installer/src-tauri
cargo fmt --all -- --check
cargo clippy --locked --all-targets -- -D warnings
cargo test --locked
```

For a separate discovery check from `installer/src-tauri`, run `MANAGER_TEST_CODEX="$(command -v codex)" cargo test --locked codex_discovery_across_projects -- --ignored --nocapture` with a trusted local Codex CLI. This installs the staged payload into a temporary home, queries the app server's `skills/list` for two disposable projects, verifies the managed interpreter and removes the copy. No model thread or worker is created.

The builder defaults to `git archive HEAD` for the skill. To test edits, use `--skill-source` with a **reviewed, clean skill directory**. Do not point it at a product or a home directory. Rebuild after changing the skill or locks. Network access is needed for the first build. Use `--offline` with verified assets already in `build/installer-cache`. Keep the generated resources, build output and user inventory out of Git. A development app without the payload disables installation. Release builds require the staged files.

From `installer/` run `pnpm exec tauri dev` for interface development. Installation actions in the running app affect the current account. Use disposable accounts for end-to-end tests. Rust tests and the simulated UI test use temporary data.

| Native host | Preview command from `installer/` |
| --- | --- |
| macOS 13.3+ arm64 or x64 | `pnpm exec tauri build --ci --no-sign --bundles app,dmg -- --locked` |
| Windows x64 | `pnpm exec tauri build --ci --no-sign --bundles nsis -- --locked` |
| Linux x64 | `pnpm exec tauri build --ci --no-sign --bundles deb,appimage -- --locked` |

Outputs appear under `installer/src-tauri/target/release/bundle`. From the repository root run `python tools/manager_checksums.py dmg`, `nsis` or `deb,appimage` with a fresh `build/manager-preview` destination. The [GitHub Actions workflow](../.github/workflows/manager.yml) builds all four targets on pushes to `feat/persona-swarm-manager` or on manual dispatch. It stores unsigned artifacts and checksums for seven days. It has no release step.

## Apple Silicon runner capacity

On branch pushes both Mac jobs use Intel runners. The Intel job runs the host tests and scorecard comparison once. The parallel ARM job stages the pinned ARM64 interpreter and ARM64 wheels in its own tree. Rust checks the ARM target and Tauri cross-compiles the app. The workflow checks both DMGs, compares the embedded payload bytes and verifies the architecture of the executables, Python library and native extensions with `lipo`. Check the app version, `LSMinimumSystemVersion` and Mach-O load commands against macOS 13.3 for both architectures. The [Safari 16.4 target](https://webkit.org/blog/13966/webkit-features-in-safari-16-4/) still needs a real 13.3 installation test. When hosted ARM capacity is available, select `native_arm` on manual dispatch to run that job directly on Apple Silicon.

CI reuses the checked frontend build within each job. Dependency caches separate native Rust targets and pinned runtime inputs. A runtime cache hit uses offline staging with the same hashes. CI packages fresh installers for each commit and excludes bundles from the Rust cache.

For a cross-build, complete the native checks on Apple Silicon using the same revision and a clean checkout. Check the artifact's `SHA256SUMS`. Mount the DMG read-only and run `python tools/verify_mac_app.py "/path/to/Persona Swarm Manager.app" --target aarch64-apple-darwin --resources "/path/to/verification"`. Copy the three verified files from `verification/` into an empty `installer/src-tauri/resources/`. Run the package comparison and native tests above **without rebuilding the payload**. Record hosted compilation and native execution separately.

## Distribution checks

Test the downloaded artifact on a clean machine. Windows may need WebView2, Linux needs compatible desktop libraries, and installing a deb can require authorization from the OS. Verify macOS signing and notarization, Windows signing, package integrity, bundled licenses and OS compatibility before making any public download available. The unsigned v0.8.0 release leaves the signing, notarization and clean-device checks open. A checksum confirms byte equality against a trusted digest. It cannot establish publisher identity. The evaluation engine and Manager have independent versions.
