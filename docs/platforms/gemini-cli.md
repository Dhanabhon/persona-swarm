# Persona Swarm for Gemini CLI

Check [Google’s account guidance](https://github.com/google-gemini/gemini-cli) first. Gemini Code Assist Standard and Enterprise users can follow this guide. Google moved free individual access and Google AI Pro and Ultra subscriptions to [Antigravity CLI](antigravity.md) on June 18, 2026.

## Install in the project

Run this command from the product project with Node.js and npx available.

```sh
npx skills add Dhanabhon/persona-swarm --skill persona-swarm -a gemini-cli
```

The [Skills CLI](https://github.com/vercel-labs/skills/blob/main/docs/agents.md) targets `.agents/skills/persona-swarm/`. For a manual installation, copy the entire `skills/persona-swarm/` directory from the release to `.agents/skills/persona-swarm/` in the product project. Preserve any existing copy.

## Check the installation

Use Python 3.11 or later. Run setup once per project. Skip it if you already have a trusted Persona Swarm environment.

```sh
python .agents/skills/persona-swarm/scripts/setup_runtime.py --project .
```

[Activate the project environment](../installation.md), then run the local checks.

```sh
python .agents/skills/persona-swarm/scripts/doctor.py --project . --runtime gemini-cli
```

On a fresh project, expect `ok` to be true and `project_state` to be `needs_init`. The doctor leaves `native.tool` at `unknown` until the operator checks the live session. Resolve any reported issues before continuing.

## Use the skill

In Gemini CLI, use `/skills reload` followed by `/skills list`. Confirm `persona-swarm` appears. [Gemini CLI](https://geminicli.com/docs/cli/skills/) can select a skill by description. Ask for it explicitly.

```text
Activate the persona-swarm skill and run init --preset landing-page in this project.
```

Fill in the participant brief in `.persona-swarm/product.md`. Keep private brand guidance in `.persona-swarm/brand.md`. With a sanitized, project-relative `screens.md`, send a second prompt.

```text
Use persona-swarm quick --evidence screens.md with fresh local subagents only.
Stop if separate reviewer contexts are unavailable.
```

[Gemini CLI subagents](https://geminicli.com/docs/core/subagents/) depend on the available tools and settings. Verify local delegation before counting a worker. Keep the evidence in the approved workspace and avoid remote delegation unless separately authorized.

If a different version loads, inspect the active location and any disabled entry in `/skills list`. The shared `.agents/skills/` directory takes precedence over `.gemini/skills/` at the same scope.

[Compatibility and test status](../compatibility.md) · [Troubleshooting](../troubleshooting.md)
