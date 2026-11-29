# Fast Track IA — Local Qwen generation engine (candidate, 2026-11-29)

## Scope and admission

Reuse **only for editorial units with canonical IDs, structured prompts and trustworthy
source extracts**. The first donor is World Days. Cooking Anime is a follow-on adapter
candidate after ingredient / food safety QA is defined; other content-heavy apps may
opt in after per-app discovery. Do not run this on private diaries, financial advice,
personal health, cleaning decisions, filesystem deletion, credentials, or security-
critical features. No automatic changes to unrelated app repos.

This is a **candidate implementation**, NOT a certified Golden and NOT a universal
app migration. Source of truth remains CURRENT.yaml + active Master + relevant
Goldens + app repository policies. It does not weaken mandatory CI, branch
protections, publication, localization or domain QA.

## Actual implementation

- Shared CPU-only producer: `tools/fasttrack_qwen_batch.py`.
- Model: Qwen2.5 3B Instruct GGUF Q4_K_M from the original Qwen Hugging Face repository.
- Runtime: llama-cpp-python; no paid AI API, no app-bundled model.
- Input: `{"records":[{"id":"rec-001","sourceLocale":"it","task":"Write a 150-word source-grounded history.","evidence":[{"url":"https://institution.example/primary","text":"Extracted and attributed source context..."}]}]}`
- Output: cumulative JSON; `DRAFT_REQUIRES_DOMAIN_QA` or record-level `HOLD`.
- Resume: canonical ID + immutable SHA-256 source fingerprint; source changes require
  deliberate reconciliation instead of silent overwrites.
- Every output has `verified:false`, `published:false` and no asserted translation.
- A per-app adapter prepares source extracts, real task, sourceLocale and output
  schema. The shared engine **does not browse the web, verify institutions,
  translate six languages, certify historical facts or publish app content**.
- A separate adapter validates exact-source provenance, dates and facts, domain
  safety, coherent language, copyright, completeness, duplicates and runtime import.

## Pipeline lanes and CI rules

1. Read-only canonical inventory; subtract existing/verified/published IDs.
2. Collect source documents and their actual languages; avoid unverifiable URLs.
3. Produce 30 drafts/run by default, bounded to 100. Save after each record.
4. Per-ID HOLD and QA; preserve originals, no overwrite or deduplication by title.
5. When all verified originals are ready, translate in the required app locales.
6. Import through deterministic app-owned importer and normal protected PR/CI.

CI **before or during drafting**: input schema, duplicate ID, resume/source hash,
unit tests, syntax; no Flutter/Android compilation required. CI **for publication**:
app's existing required checks plus semantic/domain QA and release gates.

GitHub Actions `workflow_dispatch` can start another run with GITHUB_TOKEN;
a scheduled hourly recovery can compensate for interrupted chains. Free runner
quotas, installation of llama-cpp-python, 3B inference runtime and model
throughput require actual measurement. Repo / organization default token
permissions may disallow branch pushes or PR creation. Never promise
continuous 24/7 execution, free unlimited throughput or certified content.

## Applicability

| App | Fit | Conditions |
| --- | --- | --- |
| World Days | First pilot integrated via app PR #229 | Needs source-language institutional QA and actual runtime throughput measurement |
| Cooking Anime | High, adapter NOT deployed | Structured recipe input, ingredient and allergen checks, cookability, source rights |
| Art Drift | Medium, opt-in | Rights/provenance of art imagery and verified captions; no invented attribution |
| Other content/catalog apps | Assess individually | Canonical IDs, neutral factual sources, app-owned validators |
| Anna's Diary | No default rollout | Personal/private material and sync must not enter CI/model inference |
| CashMate AI | No editorial default | Financial correctness and user privacy |
| Android Omni Cleaner / Battery Guard | No editorial default | Device actions and deletion safety require deterministic code/tests |

## Rollout gates

An app is admitted only after a dedicated PR with: evidence schema, adapter,
fixture tests, benchmark (CPU runtime, model memory, QA failure rate),
HOLD reconciliation, existing protected CI green, and explicit runtime publication
segregation. Do not mark an app migrated merely because this document exists.
