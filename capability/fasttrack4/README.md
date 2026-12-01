# Fast Track IA 4.1 — shared source-only kernel (candidate)

Factory baseline: CURRENT.yaml Master v27 / Golden Index v31 at
\`376a588608a3bbe32e01262c334e0ee9f6c5e50c\`.

## Contract

This is a non-publication planning kernel. It does not change central Master,
register or certify a Golden, perform external source verification, download
model weights, install content or dispatch jobs. App-specific validation and
release governance remain authoritative.

**Normalized adapter record** (consumers own the mapping):

\`\`\`json
{
  "id": "stable-id",
  "status": "RESEARCH_ONLY",
  "approvedForRuntime": false,
  "canonical": {"identity": "source-owned facts"},
  "sources": [{"ref": "https://example.org/primary"}],
  "rights": {"review": "not certified"},
  "sourceRevision": "verified-source-revision",
  "locales": {
    "en": "Original", "it": "Traduzione", "es": "Traducción",
    "fr": "Traduction", "de": "Übersetzung", "pt": "Tradução"
  }
}
\`\`\`

The \`approvedForRuntime\` flag MUST remain false. Never infer it from
\`REVIEWED\` or similar status. The app's existing ledger determines runtime
promotion. A source URL does not by itself prove a claim, license or rights.

\`inventory(records)\` computes one canonical-facts/evidence SHA256 and six
per-language text fingerprints. \`plan(previous,current)\` invalidates exactly
one locale on a localized edit, all six if facts, sources, rights or source
revision changed; deleted IDs become HOLD, never automatic deletion. It
preserves the prior QA/approval *as neither approved nor certified*.
\`cohorts(affected,100)\` groups by stable ID, never splits an ID.
\`stage(plan,out)\` writes immutable, unpublished versioned JSON task bundles
using atomic rename. It does **not** write to an app's \`assets\` or catalog.

\`Queue(db_path)\` is an optional durable local SQLite task queue:
transactional upsert keyed by ID/locale/stage, dedupe on source SHA256,
exclusive worker leases, explicit acknowledgements, HOLD-on-error and
recovery of expired leases. No scheduling service or auto-executing workers
are bundled; a consumer may choose an existing approved executor.
Expired/stale worker ACK cannot mutate a new revision. A different SHA cannot
silently replace an active lease.

## Verification

\`\`\`sh
python3 -m unittest discover -s capability/fasttrack4 -p test_fasttrack4_engine.py -v
python3 capability/fasttrack4/fasttrack4_engine.py --records normalized.json --out build/report.json --stage build/cohorts
\`\`\`

A report records structural QA, affected locales, reused SHA, withheld/deleted
IDs and \`automaticPublicationAllowed=false\`. Missing inputs or unsupported
schemas fail closed. The adapter may mark entire candidate HOLD for any
additional domain-specific failures.

## Consumer boundaries

- **World Days:** adapter reads canonical observance identity, recurrence,
  URLs and multilingual original/translation archives; full date/source
  verification and pack equivalence remain required.
- **Cooking Anime:** recipes are sourced from \`authoring/recipes\`; existing
  nutritional/culinary safety, ingredients, quantities, timed steps, rights,
  similarity and locale checks remain mandatory.
- **Art Drift:** only art catalog/admission (ART_ONLY), never shared
  \`packages/drift_core\` or Gallery Drift photo metadata; rights/provenance
  blockers cannot be bypassed.

The engine is a **candidate**. Copy-ready requires at least one independently
verified consumer adapter and exact-head CI. Promotion to a central Golden
requires separate governance and validation, not implied by this file.

## Next measurable improvements

Test at least one real localized edit, a factual/provenance correction and a
100-record cohort in each eligible consumer. Build benchmark JSON comparing
fresh vs reused assets, changed QA count, complete CI wall-time and cold/warm
cache hits. Model workers should be bounded and model loading persisted within
one bounded batch, but no GPU/cloud server is launched by this contract.

## Opt-in local Qwen and durable execution (no service)

New reusable modules:

- `fasttrack4_local_qwen.py` — lazy single GGUF/llama.cpp model load
  reused throughout an explicit batch (maximum 100), exact prompt/source
  fingerprint lookup, preserved local drafts and bounded inference settings.
  No model is downloaded and no inference occurs in CI; tests use fakes.
  GPU offload defaults to zero layers and requires explicit user opt-in.
- `fasttrack4_local_worker.py` — explicit user-invoked executor, backed by
  a persistent local SQLite database. Requires task key, hex SHA256, a prompt
  and evidence references; each output is a source-revision-specific,
  unpublished atomic receipt, never an app asset.
- `fasttrack4_benchmark.py` — repeatable synthetic **1000-ID / six-locales**
  microbenchmark with timestamp and peak Python memory evidence. Numbers are
  **not** predictions for Qwen, Android, Web or full end-to-end CI latency.

Example on a trusted local machine with an existing legally obtained GGUF
model and suitable optional local `llama-cpp-python` installation:

```bash
python3 capability/fasttrack4/fasttrack4_local_worker.py \
  --db /persistent/fasttrack4.sqlite3 \
  --events approved_source_events.json \
  --out /persistent/fasttrack4_drafts

# The separate execution command is explicit, never automatically scheduled:
python3 capability/fasttrack4/fasttrack4_local_worker.py \
  --db /persistent/fasttrack4.sqlite3 \
  --model /local/models/qwen.gguf \
  --out /persistent/fasttrack4_drafts --limit 100
```

GitHub-hosted CI is ephemeral: SQLite stored only on its runner is **not**
persistent between workflow runs. No claim is made of production delivery
guarantees, always-on GPU/model hosting or autonomous operation. A future
event executor requires approved durable storage/reconciliation/recovery,
security and service costs. The current isolated preview never publishes a
draft or certifies facts, food safety, rights or translations.

## Source consumer pilot pointers (separate Draft PRs)

- World Days [PR #271](https://github.com/riccardopinato/World-Days/pull/271):
  41 originator campaign sources, 246 localized source drafts; independent
  947-snapshot cache and full-asset equivalence remain required.
- Cooking Anime [PR #99](https://github.com/riccardopinato/CookingAnime/pull/99):
  162 existing recipes; the generic QA may HOLD records pending
  per-app culinary/translation reconciliation. No recipe content is rewritten.
- Art Drift [PR #136](https://github.com/riccardopinato/ArtDrift-Infinite-Art-Gallery/pull/136):
  100 Walters editorial dossiers, 600 locale slots; no image-rights
  certification or shared Drift Core changes.

These consumers pin the Core source commit in read-only CI, not a mutable
branch or the deprecated prior Factory baseline. Do not copy their source
content into Core or infer multi-app runtime certification from three
planning adapters.
