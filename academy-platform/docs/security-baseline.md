# Security and privacy baseline

- TLS required for all network traffic; reject cleartext production endpoints.
- Passwords hashed with Argon2id and per-user salts; never log credentials or tokens.
- Access tokens short-lived; refresh tokens stored hashed, rotated on use and revocable per device/session.
- Email verification and password-reset tokens are random, single-use, hashed at rest and expire.
- Rate-limit registration, login, recovery, AI and community actions; add abuse detection and lockout protections that avoid account enumeration.
- Enforce authorization on every server-side resource access; never trust client-supplied user IDs.
- Validate uploads by MIME sniffing, size limits and malware scanning where appropriate.
- Encrypt backups and restrict production access; test restoration.
- Keep secrets in managed secret storage; never commit .env files or API keys.
- Minimize personal data, define retention/deletion workflows, document processors and international transfers.
- Community requires reporting, blocking, moderation queues, age-appropriate safeguards and escalation procedures before public launch.
- Provide privacy-by-design defaults and opt-in controls for leaderboards, public profiles, voice recording and community visibility.

This baseline is an engineering checklist, not a claim of legal compliance or security certification.
