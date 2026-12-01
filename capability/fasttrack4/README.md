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
Expired/stale worker ACK cannot mutate a new revision. A different source/prompt SHA can supersede an active lease without losing the new intent;
the old worker acknowledgement is rejected using a monotonic attempt token.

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


## Fast Track IA 4.2 — optimized incremental engine (same Draft PR)

**Only central Core code is changed**. No consumer applications, generated app
assets, releases or other repositories are modified by this implementation.

New modules:
- fasttrack4_incremental.py: durable normalized-record index in SQLite,
  exact source/locale SHA256 retained between runs, complete source revision
  and per-item CAS, explicit atomic locale, facts, upsert, remove and global
  policy events. Source deletions are held as tombstones; no runtime deletion.
- Persistent edges facts/locale/policy -> qa -> artifact. Only descendants
  are invalidated. Provenance or identity changes fan out across six locales.
- Content-addressed QA and compiler caches. Missing/tampered bytes,
  nondeterministic outputs and version conflicts fail closed. All outputs
  remain in the configured isolated CAS directory, not application assets.
- fasttrack4_parallel.py: optional 2–4 worker execution of independent pure
  QA and compile callbacks. SQLite and content-addressed writes remain
  serialized; each task has an optimistic source-revision witness.
- fasttrack4_delta_cli.py: explicit offline commands init, apply, compile,
  status and verify. The built-in example QA is structural-only. Nothing
  auto-certifies source truth, rights, translations or domain safety.
- fasttrack4_delta_benchmark.py: independent comparison of event-based
  change detection and full rehashing, plus one source-only artifact built per
  delta. CI benchmarks 100, 1,000 and 10,000 rows in parallel jobs.

### Example (isolated local directories)

    python3 capability/fasttrack4/fasttrack4_delta_cli.py \
      --db /persistent/fasttrack42/index.sqlite \
      --cache /persistent/fasttrack42/cas \
      init --records normalized_full_catalog.json --source-revision source-commit-01

    # Feed JSON: {"eventId":"batch-02","expectedRevision":1,
    #   "sourceRevision":"source-commit-02","changes":[{"op":"locale",
    #   "id":"my-id","locale":"it","expectedLocaleSha256":"OLD_64_HEX_SHA",
    #   "value":"New localized copy"}]}

    python3 capability/fasttrack4/fasttrack4_delta_cli.py \
      --db /persistent/fasttrack42/index.sqlite \
      --cache /persistent/fasttrack42/cas \
      apply --events trusted_authoritative_events.json

    python3 capability/fasttrack4/fasttrack4_delta_cli.py \
      --db /persistent/fasttrack42/index.sqlite \
      --cache /persistent/fasttrack42/cas \
      compile --limit 100 --workers 4

    python3 capability/fasttrack4/fasttrack4_delta_cli.py \
      --db /persistent/fasttrack42/index.sqlite \
      --cache /persistent/fasttrack42/cas \
      verify --records current_authoritative_full_catalog.json

### Trust and performance boundaries

An event-only fast path cannot detect an omitted source update on its own.
Upstream must supply a complete trusted change feed, monotonically checked
source revisions and content-hash witnesses. Full reconciliation (verify)
detects missing edits, stale IDs, duplicates and unexpected deletions and
is intentionally O(N). Before any future product integration the source,
policy, rights and domain review gates must remain authoritative.

A policy/handler update must bump the corresponding global QA or compiler
revision; otherwise the cache cannot know external code behavior has changed.
SQLite/cache paths require a durable local filesystem and must stay outside
application assets and source control. The system never publishes outputs.

Test command:

    python3 -m unittest discover -s capability/fasttrack4 -p 'test_fasttrack4_*.py' -v

The benchmark ratios apply only to synthetic **trusted event-source change
detection**, not Qwen inferencing, translated-content quality, full application
builds or actual production throughput. No central Golden promotion implied.


### Fast Track 4.2 local Qwen cache hardening

The previously available source/prompt SHA cache was not sufficiently
specific to an inference environment. The local model adapter now checks a
SHA256 of the actual GGUF file bytes once per model session, and draft cache
keys also include the model hash, context length, maximum tokens, GPU layer
setting, prompt revision, temperature and top-p. Changing weights or those
settings invalidates old draft reuse. Mutating a GGUF file during a live model
session fails closed; no model is downloaded by the engine or its tests.

The explicit local SQLite worker now retains a committed model/config epoch.
When a *different verified local model epoch* is supplied on a subsequent
explicit invocation, prior DONE/LEASED jobs and model-error HOLD entries are
requeued transactionally. Attempt counters reject acknowledgements from a
previous model worker. Source- and prompt- as well as model-specific draft
receipts receive unique immutable filenames. The old draft files are retained
for review; no new model output is published automatically. Model file
hashing is not free: it is deliberately done once per session rather than
using an unverified filename/mtime to claim safe cached output.

No CPU/GPU speed gain, quality score, token reduction or source certification
is asserted without real model inference and separately audited evidence.
