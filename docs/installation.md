# Install Persona Swarm

Open a terminal in the project you want to evaluate. Use Python 3.11 or later with pip and venv. On systems where `python` refers to an older version, substitute `python3.11` or `py -3.11` for setup. The Python helpers run locally. Your chosen host provides the model and any native subagents.

For [progressive disclosure](../skills/persona-swarm/references/progressive.md) in v0.7.2, use isolated workers that can receive multiple turns. Markdown and plain text need only the normal Python dependencies.

Video evidence is optional. Timed text cues work with the normal Python dependencies. For clip processing, make trusted FFmpeg and FFprobe executables available on PATH and verify them with `python "$SKILL/scripts/swarm.py" doctor --project "$PROJECT" --video`. See the [capability table](../skills/persona-swarm/references/video.md).

## 1. Choose a distribution

### Skills CLI

Use a supported Node.js installation with npx. Select the project scope and desired client when prompted. The explicit Codex command below is an alternative to the interactive command.

```sh
npx skills add Dhanabhon/persona-swarm --skill persona-swarm
```

```sh
npx skills add Dhanabhon/persona-swarm --skill persona-swarm --project -a codex
```

For a local checkout, replace `Dhanabhon/persona-swarm` with the absolute checkout path. Use `--copy` when links are unavailable. See the [client guides](compatibility.md) for target names, paths and invocation. The [Skills CLI](https://github.com/vercel-labs/skills) supports project and global installation. For a personal installation add `-g` instead of `--project` and use the actual installed directory printed by the CLI in the commands below. Keep the evidence and environment in the intended product project.

Review the installed code before running it. The [CLI documentation](https://skills.sh/docs/cli) describes its telemetry. Set `DISABLE_TELEMETRY=1` to opt out. The CLI's default GitHub source follows the repository default branch. Use the release archive for a fixed version.

### Download v0.7.2 or install manually

Download [the release and checksums](https://github.com/Dhanabhon/persona-swarm/releases/tag/v0.7.2). Check the ZIP with `shasum -a 256` on macOS, `sha256sum` on Linux or `Get-FileHash -Algorithm SHA256` in PowerShell. Compare with the checksum file. Extract the complete `persona-swarm/` directory into your client's project skills folder. Check that `SKILL.md`, `requirements.txt`, `assets`, `schemas` and `scripts` are siblings. Keep one active copy.

Alternatively, from the source checkout run the following command, replacing the target and client ID. The installer preserves an existing destination. No Node.js installation is required for either manual method.

```sh
python install.py --project "/path/to/product" --runtime codex
```

## 2. Prepare the Python environment

Return to the product project. Start with the installed skill path, typically `.agents/skills/persona-swarm`. Use `.claude/skills/persona-swarm` for Claude Code, or the actual location selected above.

### macOS and Linux

```sh
SKILL=".agents/skills/persona-swarm"
python3.11 "$SKILL/scripts/setup_runtime.py" --project .
source .persona-swarm/.venv/bin/activate
python "$SKILL/scripts/doctor.py" --project .
```

### Windows PowerShell

```powershell
$Skill = ".agents/skills/persona-swarm"
py -3.11 "$Skill/scripts/setup_runtime.py" --project .
.\.persona-swarm\.venv\Scripts\Activate.ps1
python "$Skill/scripts/doctor.py" --project .
```

If activation is unavailable, call `.persona-swarm/.venv/bin/python` or `.\.persona-swarm\.venv\Scripts\python.exe` directly. Keep that interpreter path for agent sessions opened from an IDE.

Run setup once per product. It creates a virtual environment under `.persona-swarm`, creates a local ignore file when absent and downloads pinned direct dependencies. It refuses to replace an existing environment. If you already have a trusted virtual environment, activate it and run `python -m pip install -r .agents/skills/persona-swarm/requirements.txt` with the appropriate skill path instead. Verify that project ignores cover the environment and data before committing anything.

## 3. Verify the host and start

The standalone doctor also works with no dependencies installed. It reads the current environment, local skill files, preset definitions, project configuration and brief availability. It does not start workers. A missing dependency or invalid setup returns exit code 2. A healthy empty project reports `needs_init`.

Open the project in the host and ask it to run Persona Swarm doctor. The host must inspect its available tools to establish native support. A terminal-only result of `unknown` is expected. Run init, add a public task and evidence, and start with quick. See [the walkthrough](getting-started.md) and [sample projects](../README.md#first-evaluation).

## Updates and removal

Use `npx skills list` to inspect installed skills. For a CLI-managed project use `npx skills update persona-swarm --project` or `npx skills remove persona-swarm` and verify the scope before confirming. For a manual update, preserve the old directory separately and install a clean copy. Review any dependency changes inside your virtual environment, then run doctor again.

Removing the skill leaves the project's evidence and history in place. Follow the [data removal guide](configuration.md#user-controlled-removal) for a separate cleanup. Preserve the required run directories and any environment you intend to reuse.
