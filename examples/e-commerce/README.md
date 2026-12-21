# Paper Counter shipping disclosure

Prepare a separate project from the activated repository environment.

```sh
PROJECT="$(mktemp -d)"
python install.py --project "$PROJECT" --example e-commerce
printf '%s\n' "$PROJECT"
```

Open the printed project in Codex. Use `$persona-swarm full --evidence A.md`, followed by `$persona-swarm retest --baseline 2026-12-21_001 --product-version B --evidence B.md` with your actual run ID. Use a fresh worker for each arm, keep previous decisions hidden and stop before confirmation.

**Operator check.** The delivered cost in both transcripts is THB 260 + THB 50 = THB 310, above the THB 300 budget. In A the delivery charge appears before adding the item. In B it first appears in Cart. The screen sequence is observable. Abandonment is a hypothesis. Neither transcript demonstrates a real customer action. No order should be placed.
