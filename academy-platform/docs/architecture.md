# Architecture and delivery gates

## Product boundaries
Lucky Languages Academy is a new product. It must not inherit ProofRail branding, data, package identity, or business behavior.

## Target architecture
- Android client: Kotlin + Jetpack Compose; offline lesson cache and explicit sync state.
- API: FastAPI, typed request/response contracts, PostgreSQL, Alembic migrations.
- Identity: password hashing with Argon2id, short-lived access tokens, rotating refresh sessions, verified email, single-use recovery tokens.
- Media: object storage with private buckets and signed URLs.
- AI orchestration: server-side provider adapters, per-feature/per-language capability registry, quotas, audit events, cost limits, timeout and retry policy.
- Speech: separate ASR, TTS and pronunciation-evaluation adapters; capabilities are enabled only for validated language/locale combinations.
- Learning domain: versioned curriculum, CEFR mapping, lesson attempts, assessment rubrics, spaced-repetition schedule and skill-level mastery estimates.
- 3D: downloadable, versioned scene bundles with device-tier quality profiles; no requirement to render 4K assets on low-end devices.
- Observability: structured logs, traces, error reporting, uptime checks and privacy-aware analytics.

## Core domain hierarchy
Language -> Level -> Pathway -> Module -> Chapter -> Lesson -> Exercise -> Assessment.
Every published content item has a stable ID, version, author/reviewer provenance, language variant, learning objectives, prerequisites and publication status.

## Data integrity rules
- No production demo rows or fabricated accounts.
- Public catalog entries must expose coverage status and supported skills.
- Generated lessons are drafts until review and validation.
- Leaderboards include only eligible, verified, persisted learning events and are opt-in.
- AI provider keys are stored only in server secret storage.
- Account deletion must cascade or anonymize data according to the retention policy and legal basis.

## Release gates
1. Database migrations and restore drills pass.
2. Authentication, verification, recovery, session revocation and deletion tests pass.
3. Authorization and abuse/rate-limit tests pass.
4. Course publishing and content-version integrity tests pass.
5. Provider contract tests run against real configured providers; absent credentials mean BLOCKED, never mocked as PASS.
6. Speech quality is validated per language and locale before enabling that capability.
7. Android instrumentation, accessibility, offline/weak-network and performance tests pass on physical devices.
8. Privacy notice, terms, child-safety controls and store declarations are reviewed for each target market.

## Known external prerequisites
- PostgreSQL hosting and backup/restore.
- SMTP or transactional email provider and verified sending domain.
- AI provider account, API key, model/region selection, budget limits and data-processing terms.
- Speech provider(s) and language-specific quality evaluation.
- Object storage/CDN.
- Monitoring/error reporting.
- Android signing key and store developer account.
- Legal review for GDPR and relevant local/international privacy and child-safety requirements.

No provider is considered integrated until a real credential is configured and an end-to-end contract test passes.
