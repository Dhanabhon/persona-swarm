# Persona Swarm for OpenCode

[OpenCode](https://opencode.ai/docs/skills/) can load a project skill by its ID through the `skill` tool. The CLI installer uses the shared project location.

## Install in the project

Run this command from the product project with Node.js and npx available.

```sh
npx skills add Dhanabhon/persona-swarm --skill persona-swarm -a opencode
```

The [Skills CLI](https://github.com/vercel-labs/skills/blob/main/docs/agents.md) targets `.agents/skills/persona-swarm/`. For a manual installation, copy the entire `skills/persona-swarm/` directory from the release to `.agents/skills/persona-swarm/` in the product project. Preserve any existing copy.

## Check the installation

Use Python 3.11 or later. Run setup once per project. Skip it if you already have a trusted Persona Swarm environment.

```sh
python .agents/skills/persona-swarm/scripts/setup_runtime.py --project .
```

[Activate the project environment](../installation.md), then run the local checks.

```sh
python .agents/skills/persona-swarm/scripts/doctor.py --project . --runtime opencode
```

On a fresh project, expect `ok` to be true and `project_state` to be `needs_init`. The doctor leaves `native.tool` at `unknown` until the operator checks the live session. Resolve any reported issues before continuing.

## Use the skill

Start OpenCode from the project. In the primary agent conversation, request the skill by its exact ID.

```text
Load the skill persona-swarm and run init --preset landing-page.
```

Fill in the participant brief in `.persona-swarm/product.md`. Keep private brand guidance in `.persona-swarm/brand.md`. With a sanitized, project-relative `screens.md`, send a second prompt.

```text
Use the persona-swarm skill to run quick --evidence screens.md.
Use separate local subagents for the eligible personas. Return complete JSON per reviewer.
```

Keep orchestration in a [primary agent](https://opencode.ai/docs/agents/). Confirm that the session permits delegated tasks and that each reviewer receives only its own evidence. Use manual submission if the reviewer can only return text.

If the wrong skill loads, check for a higher-priority `.opencode/skills/persona-swarm/` copy and inspect the agent’s skill permissions. A missing delegation tool limits the session to non-native operations unless the user approves a separate simulation.

[Compatibility and test status](../compatibility.md) · [Troubleshooting](../troubleshooting.md)
