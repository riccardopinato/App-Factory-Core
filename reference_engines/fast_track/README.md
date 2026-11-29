# Fast Track IA 2.0 — Bounded Batch Worker (Candidate)

Factory baseline: `571f864d0fa21c71dce1c925c304900ee2e1e6c2`. Reuse status: **CANDIDATE / SOURCE-ONLY**, not a
Certified Golden; the Versioned Editorial Catalog and AppLab release gates
remain authoritative.

This engine executes an *explicitly chosen local worker* in real concurrent
lanes, not only a queue. Workers receive up to 100 canonical items per
process, read from stdin and return exactly the same ID set with complete
multilingual `locales` texts on stdout. A malfunctioning 100-ID batch is
bisected recursively to individual HOLDs so valid peers are retained. The
worker may perform actual content generation/translation but must be
configured and authorized by the consumer. No paid LLM endpoint, API key,
network access or autonomous cloud service is provisioned here.

Run:
```bash
python3 reference_engines/fast_track/fast_track_v2.py \
  --input public_editorial.json --cache build/fasttrack/cache.json \
  --report build/fasttrack/report.json \
  --staging build/fasttrack/generated.json \
  --worker-bin python3 --worker-arg tool/canonical_domain_worker.py \
  --worker-version domain-review-1 --workers 4 --batch-size 100
```

Input shape: `{"schemaVersion":1,"privacy":"PUBLIC_EDITORIAL",
"locales":["en","it","es","fr","de","pt"],
"records":[{"id":"stable-id","payload":{"title":"..."}}]}`.
Output worker: `{"records":[{"id":"stable-id",
"locales":{"en":"...","it":"...",...},"sourceEvidence":[...]}]}`.

The consumer controls its domain worker and source/rights evidence; no
built-in worker fabricates histories, copyrighted imagery or cooking facts.
Without an explicit worker, outputs are `NEEDS_EXPLICIT_GENERATION_WORKER`,
never falsely "generated". Source fingerprints include engine revision,
worker version, source fields and locale set; unchanged validated staging
is reused. Changing review rules must change `--worker-version`.

`STAGED_PENDING_DOMAIN_QA` is never `APP_INTEGRATED` or human
certification. Domain adapters must review primary sources, cooking safety,
copyright/licensing and any actual visual output before their own
idempotent catalog import. This separates heavy release tests from source
validation; a successful source gate is not Play, APK or hardware approval.

Hardening 2026-11-29: the worker inherits only a minimal safe execution
environment (no implicit API keys/secrets); the fingerprint also includes
the content hash of readable local worker script/executable inputs. Any
worker source change automatically invalidates cached generated text, even
if the caller forgets to increment `--worker-version`.
