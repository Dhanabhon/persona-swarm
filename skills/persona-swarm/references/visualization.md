# Reviewed journey visualization

Use only on explicit request for a completed behavioral evaluation. These offline commands launch no workers and never grant screen access. Ordinary dashboard exports remain frame-free. Store private material inside the selected project's ignored `.persona-swarm` directory. Never distribute the private HTML.

## Prepare the review

Use `CLI` for the installed path to `scripts/swarm.py`. Set `PROJECT` to the existing project and `RUN` to the exact run ID. Run the first command and save its printed JSON to a new UTF-8 file `.persona-swarm/evidence/review.json` in that project. Preserve the run ID and digest, which bind the review to the validated evaluation.

```sh
python "$CLI" journey-review --project "$PROJECT" --run "$RUN"
python "$CLI" dashboard --project "$PROJECT" --run "$RUN" --journey-review review.json
```

Run the second command only **after** approval. Use the [frame review schema](../schemas/frame-review.schema.json). Files are relative to the evidence directory. A fictional entry in `frames` looks like this. Replace the example hash and identifiers with verified values.

```json
{
  "assignment_id": "a-001", "scenario_id": "concept-validation",
  "step": 2, "evidence_id": "E2", "screen": "editor-th-top",
  "width": 390, "height": 780, "point": [128, 311], "offset_ms": 1250,
  "file": "demo/editor.redacted.png",
  "sha256": "aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"
}
```

- Get separate permission before any capture. Freeze the starting state, device and locale. Use a disposable offline context, a synthetic account if authorized and fictional inputs. Capture a viewport at one pixel per CSS pixel immediately before a click, or the observed state for any other step. Never use full-page screenshots, scaled coordinates or guessed control centers. Record actual click events in CSS pixels from the top left. Discard positions if scroll, layout or zoom changed. Record only ordered offsets measured on the same clock as the journey.
- Redact faces, names, identifiers, codes, input values, private paths and other sensitive regions irreversibly with opaque masks. Remove metadata. Check every image visually. Compute SHA-256 on the reviewed PNG bytes. Require 8-bit non-interlaced RGB or RGBA, at most 16 megapixels and 16 MiB per frame, 64 MiB of unique image bytes per report. Avoid links or junctions. The validator checks integrity and dimensions. It cannot attest to visual redaction or host honesty.
- Match direct steps by assignment, scenario, one-based index and evidence ID. Use screen IDs that distinguish layout, language, state, zoom and scroll. Omit an unapproved or missing frame entirely. Omit unknown points and offsets. Do not attach a frame to an indirect observation. Set `timing_scope` to `agent-wall` when deliberation is included, `active-input` for measured input time alone, otherwise `unknown`.
- Include optional `measured_cost` only with a verified whole-run charge, for example `{"currency":"USD","amount":"0.124","receipt_id":"cost-1"}`. Use an opaque local reference. Never attach a real billing identifier or derive an invoice from token estimates. Omission renders N/A. Reported token usage covers only metered attempts.
- After checking everything, set `approved` to true. Review is a trusted operator assertion. Keep the draft and its source material inaccessible to workers.

## Interpret and reproduce

The second command writes `JOURNEYS.html` beside the ordinary dashboard. This private file embeds reviewed pixels and the evaluation. Regenerate it with the same explicit command. Removing a source does not remove earlier exports. Retire stale copies when access changes.

Use the route picker to inspect each direct participant and scenario. Navigate using Tab, Enter, Previous and Next. Play uses fixed two-second steps. Use recorded offsets for timing. Missing frames stay in order. The funnel uses planned task assignments by scenario, then reports from all sources, direct observations and verified completions. Stop points are not conversions.

The heatmap requires the same screen ID, device, viewport and exact reviewed pixel file digest. Small changes can split otherwise similar screens. Each coordinate has a text row linking participant, scenario, step, evidence and target. Jump from a located step to the matching heatmap or select a reference in the table to inspect its step. A repeat counts as another click. The repeat metric counts subsequent clicks with the same target label within one journey, even when the view changes. Repeated labels may refer to different elements. They cannot establish frustration. Global clickers are the union of distinct persona IDs with clicks, never a sum across groups. Compare located and overall counts. Missing evidence, automation and repeated clicks preclude inferring human demand.
