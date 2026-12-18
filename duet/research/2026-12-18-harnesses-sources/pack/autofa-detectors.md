[excerpts of autofa-detectors.md; full file 51676 chars; keywords: detect(, abstain, coverage, preflight, Preflight, grader, detector]
# Detectors and reusable helpers

[Back to README](../README.md) · [Metrics and feedback](metrics.md) · [Saved libraries](library.md)

[Concepts](#concepts) · [What you get](#what-you-get) · [Detector contract](#detector-contract) · [Repairing a judged detector](#repairing-a-judged-detector)

## Concepts
|---------|------------|
| **Failure mode** | A recurring *why* the model fails — a behavioral pattern (e.g. “retries the same failing command instead of diagnosing the error”). Named with a punchy **description** and explained by a **mechanism** narrative. Not code. |
| **Detector** | Reusable Python code, `detect(item) → bool` (regex and/or LLM), that flags rollouts showing one failure mode, plus its metadata (`description`, `mechanism`, `function_mechanism`, scores). `submit_function` stores it in `library.json`. AutoFA scores detectors (precision, recall, `ppv@π₀`, `behavior_purity`) so you know which ones to keep, rewrite, or drop. The durable catalog is a library of detectors. |
| **Helper** | An ordinary reusable function, with an independent catalog and no detector scores. It can return parsed values, passages, or predicates for consuming helpers and detectors. |

## What you get

1. **Discovery** — sample traces, hypothesize failure mechanisms, write detectors
2. **Feedback** — each detector is scored immediately (keep / rewrite / drop)
3. **Judgment** — an independent Claude Code or Codex session checks whether labels match the claimed mechanism (`behavior_purity`)
4. **A durable catalog** — saved under `~/.autofa/library/…` so work survives across runs

Detectors inspect model content and recorded execution evidence, including tool results
and execution metadata. External task targets remain excluded. They can reuse other
detectors and ordinary unscored helpers; exported libraries carry their exact dependency
revisions so they also run outside the original session.

Detector `re` matching uses the `regex` engine with a default 0.1-second timeout.
Timed module functions and compiled-pattern methods keep the GIL by default so
other Python evaluation threads do not consume their process-CPU timeout while
normalize text, extract passages, or return predicates. They have no failure claim,
association score, judge, or promotion threshold. Import a standalone catalog with
`library_load(path=".../helpers.json")` to reuse it in another run. Only consuming detectors
are evaluated.

to save it, and `test_helper` to inspect outputs on example arguments or dataset
item IDs. `retain_as_helper` can preserve useful deterministic code from an active
or archived detector, independently of whether that detector was promoted. Helpers
can call other helpers. Helpers are deterministic functions with
bounded JSON results and optional input/output contracts; LLM decisions belong in
the consuming detector.

For example, submit a helper whose source uses
`autofa.trace.regex_passages(item, "reasoning_text", pattern)`, then submit a detector
with `uses_helpers={"candidates": "helper_name_or_revision"}`:

```python
def detect(item, llm_client=None):
    candidates = helpers.call("candidates", item)
    if candidates["status"] != "ok" or not candidates["complete"]:
        library.abstain("required evidence is unavailable or incomplete")
    if not candidates["value"]:
        return False
    evidence = helpers.render_passages(candidates, max_chars=12000)
    if not evidence["complete"]:
        library.abstain("candidate evidence exceeds the verifier budget")
    if llm_client is None or not getattr(llm_client, "available", True):
        library.abstain("LLM endpoint is unavailable")
    reply = llm_client.classify_options(
        evidence["text"], "Does the quoted evidence show the specific target behavior?",
    )
    if reply == "insufficient_evidence":
        library.abstain("verifier could not decide")
    return reply == "yes"
```
Passage results include original field offsets, field hashes, matched text,
surrounding context, and explicit completeness. Abstentions are reported separately
from negative predictions, with coverage and conservative recall/FPR bounds.
`depends_on=["parent_name"]` with `library.fire("parent_name", item)` composes scored
detectors. Updating or deprecating a helper does not change existing consumers:
resubmit a detector to adopt the new revision, which invalidates its previous
execution and claim-review fingerprints.

## Detector contract

Agent trajectories are explored in execution order. Start with `get_trajectory`,
context previews expose offsets, total lengths and explicit pagination/truncation.
Check surrounding tool results and later corrections before claiming an unresolved
failure. Detectors can use `autofa.trace.steps(item)` for ordered content, stable
`step_id`, optional API `source_event`, and `paired_step_index` / `result_step_indices`.
Combined text fields remain available for existing detectors and simple searches.

Use `get_trace_record(item_id)` to start with resource coverage, then select sections
such as `events`, `rollout`, `attempts`, `artifacts`, `tool_definitions`, `provenance`
or `relations`. Select a source event by `section="events", lane="", event_idx=259`;
(also `relations` or `prompt_summaries`). It reuses exported data or fetches and caches only
the requested resource. Repeat `fetch_missing=True` when paging supplemental results.
These results do not alter the dataset or detector inputs; ordinary reads remain offline.

`record` also retains exported `prompt_messages`, optional `prompt_summaries`,
In Python, `autofa.trace.record(item)` returns the full execution structure.
`events(item, lane=None)` includes all retained lanes; `metadata`, `attempts`,
`artifacts`, `tool_definitions`, `provenance`, `relations` and `coverage` provide typed
resource views. `Step.metadata` and `Step.parts` retain the source record alongside
the conversation view. These helpers have no text window. Resource availability
and coverage depend on the input; an empty unavailable resource
does not establish that no such event happened.

fields as versioned references to the unchanged `execution` records. The normalized
step messages, observations, reasoning, tool names, and arguments remain inline for
detectors that read raw JSON. Use `autofa.trace.steps` for full step records;
the shared parser resolves their references without truncation. Imports reuse the
checked bulk download.
Each distinct source event remains present, including auxiliary lanes and unique
metadata. Whole-trace verdicts still require reading the complete compact evidence;
reading a derived conversation view alone does not establish complete coverage.
Judge checkpoints require matching evidence-policy fingerprints. Invalidating a
checkpoint does not rewrite saved reports or scores.
30-second mono waveform/spectrogram window with signal measurements. After speech setup,
`transcribe_artifact(start_seconds=0, end_seconds=30)` produces timestamped local
speech estimates; detectors use `trace.artifact_transcript` with the same window.
Original bytes, decoded samples, model assets and cached transcripts retain hashes.
Transcripts can be wrong. Signal plots and speech recognition do not establish
leave unsupported acoustic claims unknown.

Detectors use the same cache and readers:

```python
from autofa import trace

def detect(item, llm_client=None):
    if llm_client is None or not getattr(llm_client, "available", True):
        library.abstain("LLM endpoint is unavailable")
    document = trace.artifact(item, 0)  # Select a recorded artifact_idx from trace.artifacts.
    image = trace.artifact_image(item, 0, page=1)
    if (document["status"] != "available" or not document["complete"]
            or image["status"] != "available"):
        library.abstain("required artifact evidence is unavailable")
    text = "\n".join(segment["text"] for segment in document["segments"])
    if not text.strip() or len(text) > 100_000:
        library.abstain("artifact text is unavailable or exceeds this detector's budget")
    verdict = llm_client.classify_options(
        text, "Does the chart contradict the accompanying values?",
    )
    if verdict == "insufficient_evidence":
        library.abstain("the chart or its values cannot be assessed")
    return verdict == "yes"
```

Use a vision-capable detector model for `images`; image failures do not silently
retry without images. `llm_classify(artifact_images=[{"item_id": id,
"artifact_idx": idx, "page": 1}], ...)` prototypes the same input. Text windows
still apply, so select the relevant full segments and pages deliberately.
Judge sessions have artifact-specific readers, image views and citations tied to
exact source/transform hashes and locators. Saved detector results and judge reviews
revalidate the artifact evidence they actually used. Existing normalized caches need
reimporting with this adapter to acquire the trusted artifact source descriptor;
with the same `name` until it is null, joining `reference` strings in order; check
that `reference_sha256` stays the same. These are the contracts of the Python helpers used
in detector code, separate from the MCP tools used to explore dataset items.
The reference includes defaults and evidence limits: `evidence_text` and
`text_window` default to 16,000 characters, including when `focus="full"`.
Unicode character range. Evidence headers identify the local step, source viewer
event/part and lane, and the passage's line and character positions within that
step. Original detector-field coordinates remain separately labeled.
"Open viewer event" links to the corresponding EvalRDL viewer location, including
the event's lane. Missing event mappings are explicitly labeled as whole-rollout
links. The bundled local viewer can highlight passage text, including beyond collapsed
previews. Reports retain exact detector-field character offsets; ambiguous source
matches keep their event link without highlighting a different occurrence.
Source-only cloud reports use the saved event/part links without
embedding full traces. When localisation records need coordinate mapping,
AutoFA reads the affected examples to verify and map their coordinates;
it does not re-execute detectors or change the library.

Source adapters retain API part offsets. Event links require source provenance;
IDs from display positions. Stale or unmappable evidence retains its excerpt and
rollout link without claiming an exact event. Combined fields are collapsed in
the report but retain their original detector semantics.

Detector execution preserves complete available text, including derived reasoning,
actions, observations, and final messages. Smoke tests
sample rows without applying display truncation. Explicit LLM prompt windows and
the trajectory uses its own character window rather than being replaced by derived text.

To inspect the same fields detectors receive, use
`get_field_meta(item_id, field, view="detector")` and
`read_field_chunk(item_id, field, view="detector", offset=0)`. These return
provenance and stored/selected lengths. The default `view="stored"` reads the
canonical stored row; continuation hints preserve the chosen view.

Inputs and traces share a structural parser across imports, detectors, MCP tools,
and reports. It accepts native objects and JSON-encoded containers (up to eight
encoding layers), ATIF/steps envelopes, Chat Completions and Responses messages,
treated as JSON. Unsupported structures and unavailable media remain explicit.

Detectors receive `input_messages`, `input_tools`, `input_text`, and `input_parse`
(origin and limitations). `autofa.trace` provides matching helpers, parsed
`tool_calls(item)` arguments and call IDs, `Step.observation_data`, and
`model_calls(item, offset=0, limit=1)` for recorded request/response context.
Calls made through a grader's model reference, such as an arena judge's verdict,
are excluded from items ([datasets](datasets.md)).
Original Parquet columns remain available; parsed tool arguments retain their raw
`.venv/bin/python tools/validate_input_parsing.py --run RUN_ID --output /tmp/input-audit`
(repeat `--run` for more runs). It checks source text and tool arguments against
the API, then checks detector, judge snapshot, and MCP views. Audit outputs stay in
the selected output directory.

shell, file editing, or browsing tools. Each session receives a complete small input or an index of full content
fields, with paginated read/search tools for larger inputs. No character cap is
applied to the evidence archive or detector source. Known external outcome metadata
is excluded and those exclusions are recorded; model messages and tool arguments
are preserved. Missing content in the original input cannot be recovered by judging.
`behavior_judge_model = "claude-sonnet-5-5"`,
`behavior_judge_thinking = "adaptive"`, and `behavior_judge_effort = "medium"`.
These settings apply to claim compilation, the compiler's coverage audit, each
initial review, and each independent confirmation. Discovery has its own `model`,
`thinking`, `effort`, and `thinking_budget_tokens`; improvement assessment keeps
order. This reduces elapsed time without reducing the number of model calls; shared
rate limits and slow examples can limit the speedup. `llm_eval_workers` controls LLM
detector evaluations separately.

The judge limit applies to each batch, so simultaneous runs or batches multiply the
change an already running batch.

Failure localisation is collected when a detector positively labels an item, including
flagged examples that passed the external grader. `library.json` stores each detector's
`failure_localisations` keyed by item ID. Click a detector's bucket or example in the
HTML dashboard to see highlighted passages with surrounding words and their source field,
character offsets, and line/column coordinates. Clicking an individual example opens only
that item for the selected detector; clicking a bucket lists its examples. Context is