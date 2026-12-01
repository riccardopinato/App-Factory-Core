# Fast Track IA Massivo 3.0 — P0/P1 operational profile

Status: **implemented Core engine candidate with CI gates**. Product-admission,
semantic review, authorized generation and app import remain app-owned. This
profile does not itself edit CURRENT.yaml, Master or any Golden.

## Actual bounded limits

| Layer | Default | Absolute cap | Meaning |
| --- | ---: | ---: | --- |
| campaign | app-selected | 10,000 canonical IDs | input inventory / planning, not model invocation |
| logical batch | 500 | 1,000 IDs | deterministic sorted disjoint cohorts |
| coordinator lanes | 4 | 8 | threads operating distinct SQLite leased cohorts |
| model microbatch in durable orchestrator | 25 | 25 | actual local subprocess generation request |
| low-level generic batch-worker | historical default 100 | 100 | older direct engine API compatibility; use <=25 for large model prompts |
| low-level reusable worker lanes | 4 | 16 | generic separate local jobs if equipment permits |
| offline semantic QA lanes | 4 | 16 | CPU-only source/translation preflight; NOT meaning-level AI verification |
| semantic QA logical group | historical 100 | 1,000 IDs | batched offline QA only |
| World Days institutional donor | 50 IDs/file | 50 | independent officiality/date research gate; separate batch-file count cap in World Days |

Do not confuse the logical group with model capacity or GitHub hosted-runner
concurrency. Physical model workers should start at 1-2 simultaneous inference
slots and scale to 4 *only* after real measurement. The work queue remains
bounded by resources/costs, never a promise of 10,000 generated records.

## Portable checkpoint

\`massive_orchestrator.py run\` accepts
\`--checkpoint-in <trusted-previous.json>\` and
\`--checkpoint-out <next.json>\` in addition to its SQLite WAL state.
The JSON is an **evidence-only** portable state:
- Exact input IDs, SHA256 input/worker fingerprints and engine version must
  still match; a changed worker or source is regenerated.
- Only completed \`STAGED_PENDING_DOMAIN_QA\` and \`HOLD\` can be restored.
  \`RUNNING\` cannot be resurrected; duplicates/unknown IDs fail closed.
- Completed worker output passes the same locale/schema validation on restore.
  Bad or stale individual data is skipped, never counted as completed.
- Atomic exports are produced at the end of the run. Consumers must store
  artifacts in trustworthy workflow storage and **verify provenance** before
  reuse; a runner's ephemeral \`/tmp\` has no cross-run durability by itself.
- None of these states signifies SEMANTIC_QA_PASS or INTEGRATED_MAIN.
- Restore doesn't bypass authorization, exact-head CI or app-owned importer.

## Current consumer truth and gap

- World Days pilot covers only the 463 published dossiers at a pinned source
  SHA, **not** the complete visible catalog. The app already documents
  424/424 historical originals within scope: don't regenerate those IDs.
  Five new WHO/UNESCO sources remain research only, not automatically
  admissible to the app.
- Cooking Anime pilot covers 162 authoring source recipes and 810 offline
  language comparisons. Meaning-level and culinary QA are separate gates.
- Art Drift pilot now recognizes its existing on-disk
  \`assets/gallery/editorial_approved.json\` bundle and requires
  \`pubspec.yaml\` registration, sourceFingerprint match for each source
  record, 6 valid localized short/detail fields, and app-owned approval.
  This prevents accidentally regenerating the 100 already source-reviewed
  captions. The runner **does not claim physical/runtime acceptance**,
  image-rights certification or semantic-review-by-Core.
- Pinned read-only consumer CI never publishes app content or creates a new
  AI-generation job.

## Production adoption gate (not implied complete)

1. Benchmark real local inference on the chosen CPU/GPU, measure actual
   **accepted and integrated IDs/hour**, memory, costs, retry count, and
   source-anchored quality. Do not equate parallel threads with model tokens.
2. App-domain translators/editorial writers must work on canonical
   *unresolved* ID sets and use small physical microbatches. Reuse English/IT
   master, approved glossary and unchanged locale fingerprints.
3. Queue sources, drafts, Semantic QA and approved integration into distinct
   evidence stages; no AI text automatically becomes app catalog content.
4. App importers write only in source-owned PRs with idempotent exact-ID
   and blob checks. Run narrowed content tests plus final exact-HEAD CI.
5. High-risk historic, culinary or licensed-media claims require relevant
   source/rights evidence; offline validators cannot sign them off.
6. Gradually increase from 100 -> 250 -> 500 -> 1,000 logical IDs,
   choosing 8/16 workers only if net throughput and failure rates improve.
7. Do not perform paid calls or configure new providers without separate
   authorization. No always-on cloud or store release is implied.

This is a technical Fast Track profile, not a promise of automatic publication.

Portable HOLD restore respects `--retry-hold`: a requested retry supersedes terminal HOLD from an older trusted artifact.
