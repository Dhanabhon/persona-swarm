# Persona Swarm for Windsurf

The Windsurf skills documentation now points to [Devin Local customizations](https://docs.windsurf.com/windsurf/cascade/skills). This guide covers a local workspace. Check which agent interface your build exposes.

## Install in the project

Run this command from the product project with Node.js and npx available.

```sh
npx skills add Dhanabhon/persona-swarm --skill persona-swarm -a windsurf
```

The [Skills CLI](https://github.com/vercel-labs/skills/blob/main/docs/agents.md) targets `.agents/skills/persona-swarm/`. For a manual installation, copy the entire `skills/persona-swarm/` directory from the release to `.agents/skills/persona-swarm/` in the product project. Preserve any existing copy.

## Check the installation

Use Python 3.11 or later. Run setup once per project. Skip it if you already have a trusted Persona Swarm environment.

```sh
python .agents/skills/persona-swarm/scripts/setup_runtime.py --project .
```

[Activate the project environment](../installation.md), then run the local checks.

```sh
python .agents/skills/persona-swarm/scripts/doctor.py --project . --runtime windsurf
```

On a fresh project, expect `ok` to be true and `project_state` to be `needs_init`. The doctor leaves `native.tool` at `unknown` until the operator checks the live session. Resolve any reported issues before continuing.

## Use the skill

Open the workspace and start a new agent conversation. In Devin Local, choose `/persona-swarm`. In an older Cascade build, ask for the skill by name and verify that the agent reads its `SKILL.md`.

```text
Use the persona-swarm skill to run init --preset landing-page.
```

Fill in the participant brief in `.persona-swarm/product.md`. Keep private brand guidance in `.persona-swarm/brand.md`. With a sanitized, project-relative `screens.md`, send a second prompt.

```text
Use persona-swarm quick --evidence screens.md in the local workspace.
If you cannot delegate to fresh independent workers, stop and explain the available options.
```

Check the actual tool list for the selected agent. Count native reviewers only after independent contexts return validated results. Without delegation you can still generate the roster and rebuild existing reports.

For a legacy project, inspect `.windsurf/skills/persona-swarm/`. Devin Local also reads `.devin/skills/` and `.agents/skills/`. Keep a single active copy and check the environment selected by the local agent.

[Compatibility and test status](../compatibility.md) · [Troubleshooting](../troubleshooting.md)
