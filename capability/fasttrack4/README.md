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
