# Pocket Pages

Install only the public transcript files and project inputs into a new directory. Run these commands at the repository root with the Python environment activated.

```sh
PROJECT="$(mktemp -d)"
python install.py --project "$PROJECT" --example mobile-app
printf '%s\n' "$PROJECT"
```

Open the printed path in Codex. Use the first two prompts, then substitute the completed run ID in the retest prompt.

```text
$persona-swarm generate
$persona-swarm full --evidence A.md --language th
$persona-swarm retest --baseline 2026-12-21_001 --product-version B --evidence B.md
$persona-swarm compare
$persona-swarm report
```

**Operator check.** Keep these notes away from workers. A and B share the same entry and paid price. B explains renewal and cancellation on Plans. Verify that a documented pass can resolve this ambiguity at the same location. Backup setup appears only in A. Its destination cannot be confirmed in B. Use unverified for that earlier issue unless further evidence is supplied. A finding at Backup is a different location. Preserve differences in decisions and never claim an actual restore was performed.
