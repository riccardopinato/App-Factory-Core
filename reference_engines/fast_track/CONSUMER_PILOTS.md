# Fast Track IA Massivo 2.0 — consumer bridge and evidence gates

**Status:** source-bound READ-ONLY PILOT; not an app authoring, translation,
publication, storefront or Golden promotion. Factory bootstrap is resolved
from CURRENT.yaml once; the initial integration base is
App-Factory-Core@71dbfc8240643fa888536e238b71980f1bb3337a
(Master v27 / Golden Index 31).

## Architecture, authority and pinning

- Shared engine: massive_orchestrator.py (structural inventory, disjoint batch
  planner and durable local checkpoint), semantic_qa.py (source vs. target
  offline checks with incremental cache).
- Single consumer bridge: consumer_pilot.py. No divergent copy of domain
  scanners, editors or importers. Each app keeps its Product Bible, roadmap,
  user rights and authoritative importer.
- Registry: CONSUMER_DONOR_REGISTRY.json pins repository, original immutable
  SHA, exact reusable paths, scope and exclusions. These are E1 source
  candidates, not certified donor or new Golden assertions.
- Read-only GitHub Actions: fast-track-massivo-consumers.yml. It checks out
  the Factory PR exact HEAD and **three immutable consumer commits**. The
  pilot itself also runs `git rev-parse HEAD` and fails `--require-pinned-source`
  if the checkout differs. Each
  source checkout is asserted with git rev-parse HEAD before source processing.
  Reports are GitHub artifacts, not commit or runtime changes.

## Verified technical scope by consumer

| Consumer | Source used | Default source scope | Editorial language |
| --- | --- | --- | --- |
| World Days | tool/semantic_qa_adapter.py::collect | published editorial dossier bundles ONLY; neither all canonical IDs nor runtime integration | EN + IT/ES/FR/DE/PT |
| Cooking Anime | tool/semantic_qa_adapter.py::collect | 162 source authoring recipes; generated runtime assets are **not** edited or treated as verified | IT + EN/ES/FR/DE/PT |
| Art Drift | data/qwen_pilot/pilot_100.json | exactly 100 existing source records from 6 museums; assert catalog git blobs, metadata identity and actual local source WebP | no authored locale texts; **no** Semantic QA run |

World Days conflicts among duplicate published dossier IDs are explicit
per-ID HOLD. Missing locale payloads, blank fields and missing nested steps
do not count as complete. Inventories are **STRUCTURAL_ONLY** and cannot
assert faithful translations. World Days institutional intake donor retains
its <=50 *research candidate* limit; these pilots instead inspect up to
100 already authored independent records per batch.

**Updated 2026-12-01 (Fast Track 3.0):** Art Drift now has an app-bundled,
100-record source-bound approved editorial pack in six locales. The pilot
verifies Flutter asset registration, exact source-record SHA256 fingerprints,
six short/detail fields and app-owned approval. Thus 100/100 are already
structurally complete and **0 require regeneration in the pilot**, but this
is not independent Core semantic QA or physical runtime verification.
The source-only MISSING 100 finding below was an earlier, superseded audit. A public-domain flag does not certify external image rights.
Art pilot tests ensure asset paths exist, but not authoritative rights
verification, availability of remote image URLs or player/device runtime.
The Qwen local model is NOT started by this pipeline.

## Reproducible command

With an independently checked-out consumer at the exact pinned SHA:

```bash
python3 reference_engines/fast_track/consumer_pilot.py \
  --app world_days --root /path/to/World-Days \
  --batch-size 100 --workers 4 \
  --output build/pilots/world_days.json
# app choices: world_days, cooking_anime, art_drift
python3 -m unittest discover -s reference_engines/fast_track -p 'test_*.py' -v
```

No network/provider/model calls are made by Python pilot. The configured
worker count applies to offline QA on World Days and Cooking Anime; it does
not represent asynchronous AI producers or actual editorial generation.
The report clearly marks appIntegratedByPilot=0 / sourceModified=false.
Cold/warm QA cache hits compare *only* cacheable source/translation pairs:
a missing locale is intentionally HOLD and need not be cached.

## Remaining non-optional release and quality gates

1. **Current main reconnaissance:** refresh only with explicit source
   re-pinning; immutable SHA test results do not prove a changing main.
2. **Real generation:** obtain source-grounded, domain-appropriate,
   explicitly authorized local workers and six-locale text.
3. **Domain QA:** app-owned World Days date/authority/officiality checks,
   Cooking Anime edible ingredient/time/safety checks, Art Drift
   metadata/rights/source and image-license checks.
4. **Meaning-level review:** offline scanner is not an AI semantic reviewer.
   Do not pay for remote models without explicit permission.
5. **Idempotent consumer import:** write only through the individual app
   canonical authoring/importer under a scoped cumulative PR. Never
   treat existence of source records or research drafts as integrated_main.
6. **Exact-head CI:** full app tests and product-specific checks, approved
   review gates, merge verification and runtime acceptance are independent.
7. **Measured throughput:** pilot report gives deterministic batch lengths,
   number of comparisons and actual cache hits; wall-clock performance and
   local-Qwen token throughput require separate live measurements.
8. **Golden admission:** only after independently witnessed consumer
   integration and admission checks. No automatic promotion.

This file explicitly distinguishes roadmap implementation progress from
source-only pilots. A green pinned-snapshot job is useful test evidence
for adapters and deterministic offline QA, **not** completed production
integration of World Days, Cooking Anime or Art Drift.
