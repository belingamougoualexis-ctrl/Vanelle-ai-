# Lucky Languages Academy

Production-oriented language-learning platform workspace. This directory is isolated from the existing ProofRail Android application.

## Non-negotiable product rules
- No seeded users, fabricated metrics, demo conversations, or simulated provider responses.
- A capability is shown as available only when its implementation and required provider configuration are present.
- AI-generated teaching material remains draft until linguistic and pedagogical review passes.
- Language coverage is recorded per skill and provider capability; catalog presence does not imply course completeness.
- Secrets are server-side only. No API key is embedded in Android or web clients.
- Learning analytics and leaderboards are computed from persisted, attributable activity.

## Workspace
- `backend/`: API service, persistence, authentication, learning domain.
- `mobile/`: reserved for the Android client implementation.
- `docs/`: architecture decisions, provider matrix, security and release runbooks.

## Current delivery status
This is the initial implementation workspace, not a completed or publishable product. External identity/email, AI, speech, storage, monitoring, and deployment credentials are not present in this repository. Their absence must remain visible as a deployment blocker rather than being replaced with mock behavior.

## Backend local setup
See `backend/README.md`. Production deployment requires PostgreSQL, a strong JWT secret, and an SMTP provider for account verification and password recovery.
