[excerpts of autofa-taxonomy.md; full file 16258 chars; keywords: taxonomy, attribution, earliest, harness, model]
# Taxonomy classification

`autofa classify` gives each failed rollout one failure mode from a fixed
taxonomy. An LLM judge picks the mode, and AutoFA writes the results plus an
HTML report you can open offline.

```

The home menu entry **Classify failures by taxonomy** runs the same command. It
does not start an agentic `/classify` session.


Runs and rollouts use the same filters as `autofa prepare` (`--api-run`,
`--input`, `--model`, `--benchmark`, `--task`, `--latest`, and so on).

How many rollouts:

Automatic artifact-text hydration is restricted to verifier artifacts and the
exact output artifact `model.patch`. Golden and reference patches are never
added to judge evidence.

## Judge setup

Configure judge models and endpoints under **Settings > LLM endpoints**. Keys
come from the environment or AutoFA's `.env` file.

- AutoFA's taxonomy is based on Scale AI's
  [*Model or Harness? An Interaction-Centric Taxonomy for Localizing Agent
  Failures*](https://arxiv.org/abs/2607.28802). `taxonomy_v0.json` preserves
  the paper's Appendix B taxonomy. The default `taxonomy_v1.json` refines it
  using findings from AutoFA classification reports and manual analysis.
- `--taxonomy FILE` replaces the default v1 taxonomy with a custom taxonomy.
  To propose a change to the built-in taxonomy instead, see
  [Proposing a failure mode](#proposing-a-failure-mode).
- `--judge-model MODEL` overrides the model for every active LLM pass. Without
  it, LLM passes use `judge_model`. Agentic passes always keep the separate
  Judge endpoint model.
- `--judge-param KEY=VALUE` adds a parameter to HTTP judge requests. Repeat the
  flag to add more than one. For example:
AutoFA checks the judge with one small call before downloading anything.

Agentic passes use the **Judge endpoint** harness (Claude Code or Codex)
instead of the HTTP judge.

| Agentic + agentic review | `--first-pass agentic --second-pass agentic` |

The defaults come from `taxonomy_first_pass` and `taxonomy_second_pass` in
`autofa.toml` (`llm` + `llm`). The interactive flow exposes the same six
combinations. Agentic passes require the configured Judge endpoint harness.

**Which one to use.** LLM + LLM is the budget-friendly default, including for

- **LLM** sends the evidence to the HTTP judge.
- **Agentic** starts a restricted harness session that can search the trace and
  the retained artifacts. It can read lane-qualified event parts and
  standardized resource fields, follow tool calls to their results, check cited
  those events neither confirm nor contradict the answer.
  `--agentic-max-turns N` limits investigation-tool calls that can reveal new
  evidence or taxonomy information for both harnesses (128 by default).
  Citation, review-status, and submission calls do not count.
  `--agentic-max-turns none` removes the limit. Both harnesses also have a
  10-minute session timeout.
  As a starting point, use 128 for short-to-medium traces with limited tool
### Run the complete workflow from one config

`autofa run --config taxonomy-classification.yaml` selects and caches rollouts, runs
every configured judge, and builds each report:

  cache: classification-results/evidence

taxonomy:
  # Optional HTTP-judge overrides; omitted values use autofa.toml.
  judge_base_url: https://judge.example/v1
        - name: default-judges
          # Optional override for every active LLM pass.
          # model: openai/gpt-5
          # Optional agentic harness override.
          harness: codex
          # Arbitrary KEY=VALUE settings for every LLM pass.
          params:
      report:
        output: classification-results/default.html
        # publish: reviewed-taxonomy
```

results. Relative cache, output, report, and local source paths resolve beside
the YAML. Each run accepts all six LLM/agentic pass combinations. Add judge
entries to compare models over the same cached cohort; each judge may override
`model`, `harness`, `params`, `workers`, and `output`.

### Reviewing an existing first pass
## Output files

Results go to `taxonomy_classifications.jsonl` in the selection folder
(`$AUTOFA_HOME/cohorts/<id>/`), or to `--output`. Next to it, AutoFA writes:

- `taxonomy_classifications.manifest.json`: which runs and rollouts were used,
  the taxonomy, the judge settings, and a hash of the results.
- `taxonomy_classifications.html`: the report, rebuilt after every run. It is a
  single file that works offline.

Keep one JSONL file per taxonomy and judge setup. Use a different `--output`
for each, as in the example below.

## Re-running, sharding, and caching

- `--resume` skips rollouts already classified with the same taxonomy and
  judge. `--resume-from PATH` also reuses matching results from another file or
  folder.
This picks up to four small failures from two runs, prepares the evidence once,
and classifies the same rollouts with three judges. Set up the endpoint as in
[Judge setup](#judge-setup) and swap in models your endpoint serves.

```bash
autofa classify --input SELECTION_ID \
  --cache classification-results/evidence \
  --judge-model us/azure/openai/eccn-gpt-5.6-luna \
  --output classification-results/luna.jsonl

autofa classify --input SELECTION_ID \
  --cache classification-results/evidence \
  --judge-model azure/openai/eccn-gpt-6.1-sol \
  --output classification-results/sol.jsonl

autofa classify --input SELECTION_ID \
  --cache classification-results/evidence \
  --judge-model nvidia/deepseek-ai/eccn-deepseek-v4-flash \
  --output classification-results/deepseek.jsonl
```

```bash
autofa new --config taxonomy-classification.yaml --label OWN-X
autofa continue --config taxonomy-classification.yaml \
  --group accepted --evidence complete
```

To suggest a new failure mode, or a split, merge or redefinition of an existing one, in the
built-in taxonomy, open a
[Failure-mode proposal](https://github.com/NVIDIA/AutoFA/issues/new?template=failure_mode_proposal.yml)