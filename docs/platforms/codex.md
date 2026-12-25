# Persona Swarm for OpenAI Codex

Use a local Codex session in the project that owns the evidence. The [Codex skills guide](https://developers.openai.com/codex/skills) describes how the CLI and IDE find project skills.

## Install once for your user account

Run this command from any folder with Node.js and npx available. Reuse the same installation across projects.

```sh
npx skills add Dhanabhon/persona-swarm --skill persona-swarm -g -a codex
```

The [Skills CLI](https://github.com/vercel-labs/skills/blob/main/docs/agents.md) normally uses `~/.agents/skills/persona-swarm/`. For [project-only or manual installation](../installation.md), use the installed path in the following commands, typically `.agents/skills/persona-swarm/` inside the project.

[Persona Swarm Manager](../installation.md#optional-persona-swarm-manager) is an optional desktop installer in development for v0.8.0. There is no published Manager download yet. Keep using your current installation. If testing a development build, select Codex and review its destination and Python choice before confirming. Check isolated workers in a live session even when Manager finds Codex settings.

## Check the installation

Open a new Codex session in your product folder and send this prompt.

```text
$persona-swarm doctor
```

Verify the `skill` and `python` paths. When testing the interpreter installed through Manager, also check for `manager.state` of `active`. Python handles response validation, scoring and reports. Reuse a compatible, trusted environment across projects. If the check succeeds, [start your review](#use-the-skill).

If Python or packages are missing, ask Codex to describe the required downloads and file changes and wait for permission before proceeding. For manual setup, use Python 3.11 or later in a terminal in the product folder. Run this command only when creating a separate project environment.

```sh
python -BEs -X utf8 "$HOME/.agents/skills/persona-swarm/scripts/setup_runtime.py" --project .
```

[Activate the project environment](../installation.md#2-prepare-the-python-environment), then run the local checks.

```sh
python -BEs -X utf8 "$HOME/.agents/skills/persona-swarm/scripts/doctor.py" --project . --runtime codex
```

On a fresh project, expect `ok` to be true and `project_state` to be `needs_init`. The doctor leaves `native.tool` at `unknown` until the operator checks the live session. Resolve any reported issues before continuing.

## Use the skill

Start a session in the project root. In the CLI or IDE, run `/skills` or type `$` and select `persona-swarm`. Submit this prompt in Codex.

```text
$persona-swarm init --preset landing-page
```

Fill in the participant brief in `.persona-swarm/product.md`. Keep private brand guidance in `.persona-swarm/brand.md`. With a sanitized, project-relative `screens.md`, send a second prompt.

```text
$persona-swarm quick --evidence screens.md
Use one fresh native subagent per eligible persona. Report actual worker starts.
```

[Codex subagents](https://developers.openai.com/codex/subagents/) run under the active session’s limits. Count only available worker slots. A 100-person run can take several batches. See the [native acceptance record](../acceptance.md) for the tested example.

If two copies appear, check the selected path. Codex can find skills in ancestor directories up to the repository root. Start a fresh session if discovery is stale.

[Compatibility and test status](../compatibility.md) · [Troubleshooting](../troubleshooting.md)
