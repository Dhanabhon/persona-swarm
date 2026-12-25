# Install Persona Swarm

Install once for your user account. For each new product, go straight to [project setup](#2-prepare-the-python-environment). You can review your own work without cloning this repository or running the [optional Pocket Pages demo](https://dhanabhon.github.io/persona-swarm/?lang=en#demo). Use Python 3.11 or later with pip and venv. The Python helpers run locally. Your chosen host provides the model and any native subagents.

For [progressive disclosure](../skills/persona-swarm/references/progressive.md) in v0.7.2, use isolated workers that can receive multiple turns. Markdown and plain text need only the normal Python dependencies.

Video evidence is optional. Timed text cues work with the normal Python dependencies. For clip processing, make trusted FFmpeg and FFprobe executables available on PATH and verify them with `python "$SKILL/scripts/swarm.py" doctor --project "$PROJECT" --video`. See the [capability table](../skills/persona-swarm/references/video.md).

## 1. Choose a distribution

### Skills CLI

For Codex, use Node.js with npx from any folder. The `-g` flag selects your user account on this computer.

```sh
npx skills add Dhanabhon/persona-swarm --skill persona-swarm -g -a codex
```

If you want the skill in one project only, use this alternative in the project root.

```sh
npx skills add Dhanabhon/persona-swarm --skill persona-swarm --project -a codex
```

For a local checkout, replace `Dhanabhon/persona-swarm` with the absolute checkout path. Use `--copy` when links are unavailable. See the [client guides](compatibility.md) for target names, paths and invocation. Use the installed directory printed by the [Skills CLI](https://github.com/vercel-labs/skills) in the commands below.

Review the installed code before running it. The [CLI documentation](https://skills.sh/docs/cli) describes its telemetry. Set `DISABLE_TELEMETRY=1` to opt out. The CLI's default GitHub source follows the repository default branch. Use the release archive for a fixed version.

### Download v0.7.2 or install manually

Download [the release and checksums](https://github.com/Dhanabhon/persona-swarm/releases/tag/v0.7.2). Check the ZIP with `shasum -a 256` on macOS, `sha256sum` on Linux or `Get-FileHash -Algorithm SHA256` in PowerShell. Compare with the checksum file. Extract the complete `persona-swarm/` directory into your client's project skills folder. Check that `SKILL.md`, `requirements.txt`, `assets`, `schemas` and `scripts` are siblings. Keep one active copy.

Alternatively, from the source checkout run the following command, replacing the target and client ID. The installer preserves an existing destination. No Node.js installation is required for either manual method.

```sh
python install.py --project "/path/to/product" --runtime codex
```

## 2. Prepare the Python environment

Open a terminal in the product folder. The examples use the global Codex path. For a project-only install set the skill path to `.agents/skills/persona-swarm` for Codex or `.claude/skills/persona-swarm` for Claude Code. In Python commands, `--project .` points to the current product folder regardless of installation scope.

### macOS and Linux

```sh
SKILL="$HOME/.agents/skills/persona-swarm"
python3.11 "$SKILL/scripts/setup_runtime.py" --project .
source .persona-swarm/.venv/bin/activate
python "$SKILL/scripts/doctor.py" --project .
```

### Windows PowerShell

```powershell
$Skill = "$HOME/.agents/skills/persona-swarm"
py -3.11 "$Skill/scripts/setup_runtime.py" --project .
.\.persona-swarm\.venv\Scripts\Activate.ps1
python "$Skill/scripts/doctor.py" --project .
```

If activation is unavailable, call `.persona-swarm/.venv/bin/python` or `.\.persona-swarm\.venv\Scripts\python.exe` directly. Keep that interpreter path for agent sessions opened from an IDE.

Run setup once per product. It creates a virtual environment under `.persona-swarm`, creates a local ignore file when absent and downloads pinned direct dependencies. It refuses to replace an existing environment. If you already have a trusted virtual environment, activate it and run `python -m pip install -r "$SKILL/requirements.txt"` with the appropriate skill path instead. Verify that project ignores cover the environment and data before committing anything.

## 3. Verify the host and start

The standalone doctor also works with no dependencies installed. It reads the current environment, local skill files, preset definitions, project configuration and brief availability. It does not start workers. A missing dependency or invalid setup returns exit code 2. A healthy empty project reports `needs_init`.

Open the project in the host and ask it to run Persona Swarm doctor. The host must inspect its available tools to establish native support. A terminal-only result of `unknown` is expected. Run init, add a task and de-identified evidence, and start with quick. See [your first project](https://dhanabhon.github.io/persona-swarm/?lang=en#project) and [use cases](https://dhanabhon.github.io/persona-swarm/?lang=en#cases).

## Updates and removal

Use `npx skills update persona-swarm -g` for the global installation. For a CLI-managed project use `npx skills update persona-swarm --project`. Check the scope before removing the skill with `npx skills remove persona-swarm -g` (global) or `npx skills remove persona-swarm` (project). For a manual update, preserve the old directory separately and install a clean copy. Review any dependency changes inside your virtual environment, then run doctor again.

Removing the skill leaves the project's evidence and history in place. Follow the [data removal guide](configuration.md#user-controlled-removal) for a separate cleanup. Preserve the required run directories and any environment you intend to reuse.
