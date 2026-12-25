# Persona Swarm for OpenAI Codex

Use a local Codex session in the project that owns the evidence. The [Codex skills guide](https://developers.openai.com/codex/skills) describes how the CLI and IDE find project skills.

## Install once for your user account

Run this command from any folder with Node.js and npx available. Reuse the same installation across projects.

```sh
npx skills add Dhanabhon/persona-swarm --skill persona-swarm -g -a codex
```

The [Skills CLI](https://github.com/vercel-labs/skills/blob/main/docs/agents.md) normally uses `~/.agents/skills/persona-swarm/`. For [project-only or manual installation](../installation.md), use the installed path in the following commands, typically `.agents/skills/persona-swarm/` inside the project.

## Check the installation

Open a terminal in the product folder. Use Python 3.11 or later. Run setup once per project. Skip it if you already have a trusted Persona Swarm environment.

```sh
python "$HOME/.agents/skills/persona-swarm/scripts/setup_runtime.py" --project .
```

[Activate the project environment](../installation.md), then run the local checks.

```sh
python "$HOME/.agents/skills/persona-swarm/scripts/doctor.py" --project . --runtime codex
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
