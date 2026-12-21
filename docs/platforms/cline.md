# Persona Swarm for Cline

Use the CLI or Desktop for independent worker evaluation. [Cline’s subagent guide](https://docs.cline.bot/features/subagents) limits this feature to those clients. The VS Code and JetBrains extensions can still use non-delegating operations where available.

## Install in the project

Run this command from the product project with Node.js and npx available.

```sh
npx skills add Dhanabhon/persona-swarm --skill persona-swarm -a cline
```

The [Skills CLI](https://github.com/vercel-labs/skills/blob/main/docs/agents.md) targets `.agents/skills/persona-swarm/`. For a manual installation, copy the entire `skills/persona-swarm/` directory from the release to `.cline/skills/persona-swarm/` in the product project. Preserve any existing copy. For the manual path, replace `.agents/skills/persona-swarm` with `.cline/skills/persona-swarm` in both commands below.

## Check the installation

Use Python 3.11 or later. Run setup once per project. Skip it if you already have a trusted Persona Swarm environment.

```sh
python .agents/skills/persona-swarm/scripts/setup_runtime.py --project .
```

[Activate the project environment](../installation.md), then run the local checks.

```sh
python .agents/skills/persona-swarm/scripts/doctor.py --project . --runtime cline
```

On a fresh project, expect `ok` to be true and `project_state` to be `needs_init`. The doctor leaves `native.tool` at `unknown` until the operator checks the live session. Resolve any reported issues before continuing.

## Use the skill

In [Cline’s skill menu](https://docs.cline.bot/customization/skills), enable the skill and type `/` in chat. Select the project copy.

```text
/persona-swarm init --preset landing-page
```

Fill in the participant brief in `.persona-swarm/product.md`. Keep private brand guidance in `.persona-swarm/brand.md`. With a sanitized, project-relative `screens.md`, send a second prompt.

```text
/persona-swarm quick --evidence screens.md
Use one local subagent per persona. Each must return JSON and must not delegate or change product data.
```

Check that `spawn_agent` is available in the current client. Review the complete assignment before authorizing a launch. Cline’s subagents can use their permitted tools without requesting approval for each call. Prefer inline evidence and operator-managed submission.

If the shared directory is not discovered, use Cline’s documented `.cline/skills/` location. Check for a global skill with the same name and verify which copy is active.

[Compatibility and test status](../compatibility.md) · [Troubleshooting](../troubleshooting.md)
