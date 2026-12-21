# Persona Swarm maintenance

Keep the distributable skill self-contained under `skills/persona-swarm`. Use English for the skill and maintain English and Thai rendering. Use Python 3.11 or later. Keep product data inside the selected project's ignored `.persona-swarm` directory. Never commit customer data, credentials or local run history.

After a change, run the local checks in CONTRIBUTING.md. Separate offline fixtures from real Codex workers. Do not treat test answers as evidence about a product or give workers previous results. Keep the evaluation read-only and use isolated contexts. Do not publish, install globally or change remotes as part of a local evaluation.
