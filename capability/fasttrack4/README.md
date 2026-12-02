# Fast Track IA 4.3 — shared source-only kernel (candidate)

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


## Fast Track IA 4.3 — actual Core-only activation, NOT passive library code

Fast Track 4.3 now has **one real operational CLI** in the central Core
repository. It invokes the existing SQLite source index, dependency invalidation,
versioned QA/compiler cache, bounded worker executor, checkpointing and
independently verified full-source reconciliation. App-specific consumers,
the master baseline, registries and runtime catalogs are NOT modified.

New capabilities:
- fasttrack4_activate.py: one **run** entrypoint for a complete normalized,
  trusted source snapshot; on the first run it bootstraps and compiles source-only
  outputs; later runs detect and materialize ONLY modified source-locales.
  Mixed new, modified, deleted and multi-locale records are handled using
  atomic source CAS events. Deletions are tombstone/HOLD only.
- An automatic CPU/cgroup-available-memory bound chooses 1–4 pure stage
  workers based on queue length. This is a safe upper bound; it is not a
  measured CPU/GPU speedup. The operator can override it explicitly.
- Default source-only QA and compiler version fingerprints include their
  actual implementation file SHA, invalidating stale stage cache on code
  changes. Custom QA/compiler callbacks MUST supply new explicit revision
  strings when their semantics change.
- Complete snapshot comparison is intentionally O(total records) on each
  run. This guarantees that missing source update events do not go unnoticed.
  The 4.2 261x synthetic event-path benchmark applies ONLY when a trusted
  gap-free event feed already exists; it is NOT the speedup of the complete
  4.3 runner. Real stage reuse is counted separately from unchanged source.
- fasttrack4_checkpoint.py: pack/restore a consistent SQLite online backup
  and all indexed CAS bytes, verifying every SHA256, SQLite integrity and
  engine/source/policy metadata. Restore requires a hash witness obtained
  independently from trusted execution. It never overwrites existing state.
  A hash protects against accidental or unauthorized mutation only if the
  hash itself comes from a trusted source; the format is not a digital signature.
- fasttrack4_cache_maintenance.py: explicitly planned physical cache size cap
  with dry-run by default; optional --apply removes stale cache entries and
  unreferenced objects, but NEVER active QA/compiler artifacts. It refuses to
  meet an impossible budget by silently discarding required live data.
- Real inspected report fields: actual QA and compiler calls; actual stage cache
  hits; unchanged source slots; HOLD; worker count; cold/warm elapsed time;
  full-source verification, revision, completed/pending batches; whether a
  non-publishing structural demo compiler was used.

### Run locally with a trusted normalized source snapshot

Only run from a trusted local machine or an approved Core workflow. The
example default callbacks operate on source-only structural draft artifacts;
they are NOT a semantic classifier, translation service, real Qwen inference
or production app asset compiler. Always keep state outside application
data/assets and version control.

    python3 capability/fasttrack4/fasttrack4_activate.py \
      --state-dir /persistent/fasttrack43/source-only-state \
      --records /trusted/full_normalized_source.json \
      --source-revision source-snapshot-sha-001 \
      --workers auto --batch-size 100 \
      --report /persistent/fasttrack43/report-001.json

The next invocation with source revision sha-002 and a complete new snapshot
automatically detects changes, invalidates the appropriate dependencies,
recomputes only those source-only stage slots and retains the other outputs.
An interrupted run can use --max-batches 2 and a subsequent invocation
with the same source revision to resume pending work.

### Safe cross-process / cross-runner checkpoint

    python3 capability/fasttrack4/fasttrack4_checkpoint.py \
      --state-dir /persistent/fasttrack43/source-only-state \
      --namespace core-source-only \
      pack --out /trusted/artifacts/ft43-source-only.zip

Record the output bundleSha256 through a trusted channel, independent from
the transferred archive. On the *new* machine or runner:

    python3 capability/fasttrack4/fasttrack4_checkpoint.py \
      --state-dir /persistent/fasttrack43/restored-source-only-state \
      --namespace core-source-only \
      restore --archive /trusted/artifacts/ft43-source-only.zip \
      --expected-sha256 TRUSTED_BUNDLE_SHA256

The restored directory MUST not already exist. The archive is limited to
512 MiB of compressed and uncompressed bytes and 100000 CAS objects. No
permanent remote storage service, cloud database or background execution is
started. A GitHub-hosted runner alone remains ephemeral; the operator or a
controlled workflow must carry the checkpoint to the next run.

### Cache budget

    python3 capability/fasttrack4/fasttrack4_cache_maintenance.py \
      --state-dir /persistent/fasttrack43/source-only-state --max-mb 256

    # Execute only AFTER reviewing the dry-run, on QUIESCENT local state:
    python3 capability/fasttrack4/fasttrack4_cache_maintenance.py \
      --state-dir /persistent/fasttrack43/source-only-state --max-mb 256 --apply

Pinned active QA and compiler artifacts cannot be evicted. If the protected
floor exceeds the requested budget, cleanup refuses to discard them.
Do not run compaction while workers, checkpoint export or restore are active.

### Evidence that the engine is invoked, not merely tested as a library

The dedicated central Core-only workflow
.github/workflows/fasttrack43-activation.yml **actually invokes**:
1. A 40-ID, six-locale (240-slot) synthetic baseline through the real CLI.
2. Intentionally pauses after 200 staged outputs, exports SHA-bound state.
3. Transfers that checkpoint as a GitHub Actions artifact to a different
   runner, restores and finishes exactly 40 outstanding outputs.
4. Submits one changed Italian locale: only that slot is reprocessed.
5. Reverts to the original language: QA and compilation both hit the verified
   content-addressed cache without rerunning the callbacks.

GitHub job receipts are uploaded as inspectable evidence. This verifies
an executed source-only Core pipeline, NOT that any app has adopted it or that
the ChatGPT product automatically runs it. No model loads, translations,
external claims certification, Play Store releases or app merges are implied.

Mandatory source-only tests run under both the dedicated Fast Track CI and
the broader Factory validator. The operator must still review exact-head
checks and keep the PR Draft until integration governance is satisfied.


## Fast Track 4.3 — read-only REAL SOURCE CI witness

The Core-only pilot workflow at
.github/workflows/fasttrack43-real-source-pilot.yml now uses two genuine
public editorial inputs without writing to either external repository:

- Art Drift: 100 Walters Museum editorial dossiers, original 6 locales,
  source commit 1c5d178992db99df59715461cae994cdd30b15df.
- World Days: 41 original-organizer observances, original 6 locales,
  source commit 0f343468d99d5f37f8741d9ee839d82189922769.

The new adapter fasttrack43_real_source_pilot.py converts these real upstream
schemas into the existing normalized Core contract, retaining originator/source
identities and source fingerprints. Its output is RESEARCH_ONLY, explicitly
approvedForRuntime=false, source-grounded but *not independently certified*.
No image-rights, accuracy, licensing or translation quality is certified
merely because the source file has an internal APP/APPROVED status.

This workflow checks out the two repositories using read-only GitHub checkout
with credentials not persisted, pinned source commits and sparse source-file
scope. It runs the actual Core source-only staging compiler on 141 genuine
records / 846 locale slots, then executes a zero-change run and one
explicitly synthetic Italian edit applied in a temporary copy of a real
record, then a revert. All stage reports must show single-locale invalidation
and two actual cache hits after revert. It publishes only source provenance
and result metrics as CI artifacts, not external editorial source copies.

The checked-out external application sources are *not modified* and no
application repository PR is merged. This proves actual source read and
source-only processing by the central engine. It does NOT mean World Days or
Art Drift production workflows call the new engine, does not certify their
contents, and does not run Qwen inference. Using the Core engine to produce
product catalogs still requires explicit consumer integration and their own
release and rights/QA gates.
