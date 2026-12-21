# Persona Swarm for GitHub Copilot CLI

This guide uses a local interactive Copilot CLI session. [GitHub’s project skills guide](https://docs.github.com/en/copilot/how-tos/copilot-cli/customize-copilot/add-skills) also describes the `.github/skills/` and `.claude/skills/` locations.

## Install in the project

Run this command from the product project with Node.js and npx available.

```sh
npx skills add Dhanabhon/persona-swarm --skill persona-swarm -a github-copilot
```

The [Skills CLI](https://github.com/vercel-labs/skills/blob/main/docs/agents.md) targets `.agents/skills/persona-swarm/`. For a manual installation, copy the entire `skills/persona-swarm/` directory from the release to `.agents/skills/persona-swarm/` in the product project. Preserve any existing copy.

## Check the installation

Use Python 3.11 or later. Run setup once per project. Skip it if you already have a trusted Persona Swarm environment.

```sh
python .agents/skills/persona-swarm/scripts/setup_runtime.py --project .
```

[Activate the project environment](../installation.md), then run the local checks.

```sh
python .agents/skills/persona-swarm/scripts/doctor.py --project . --runtime github-copilot
```

On a fresh project, expect `ok` to be true and `project_state` to be `needs_init`. The doctor leaves `native.tool` at `unknown` until the operator checks the live session. Resolve any reported issues before continuing.

## Use the skill

In Copilot CLI, run `/skills reload` and `/skills get persona-swarm`. Check the displayed path. Then ask the agent to use the skill.

```text
Use the persona-swarm skill and run init --preset landing-page in the current repository.
```

Fill in the participant brief in `.persona-swarm/product.md`. Keep private brand guidance in `.persona-swarm/brand.md`. With a sanitized, project-relative `screens.md`, send a second prompt.

```text
Run persona-swarm quick --evidence screens.md using an independent subagent per eligible persona.
Report actual starts and stop if delegation is unavailable.
```

[Copilot’s delegation feature](https://docs.github.com/en/copilot/concepts/agent-capabilities/choosing-and-delegating-agent-work/delegating-and-parallelizing-work-with-agents) lets the orchestrator decide which tasks to delegate. A `/fleet` request alone cannot establish the number of reviewers. Check the worker results and ensure one isolated response per identity.

If the skill is missing, open `/skills` and check whether it is enabled. For an organization-managed account, check that Copilot CLI is available under the organization’s policy.

[Compatibility and test status](../compatibility.md) · [Troubleshooting](../troubleshooting.md)
