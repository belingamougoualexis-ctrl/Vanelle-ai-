# Provider and language capability matrix

This file defines the required reporting model. It intentionally contains no claims that a provider or language has already passed validation.

## Required dimensions
For each language/locale and feature, record:
- ISO 639-3 language code and BCP-47 locale where applicable.
- Feature: text generation, tutoring, translation support, ASR, TTS, streaming voice, pronunciation scoring, OCR, transliteration.
- Provider and exact model/voice/version.
- Status: NOT_EVALUATED, EXPERIMENTAL, VALIDATING, AVAILABLE, DEGRADED, UNAVAILABLE.
- Evaluation date, dataset provenance, sample size, quality metrics, reviewer and known limitations.
- Data residency, retention, subprocessors and consent requirements.

## Enablement policy
A feature is AVAILABLE only after reproducible evaluation on representative language data, including dialect/script coverage, accent diversity, code-switching and noisy audio where relevant. Text support does not imply speech support. A language's presence in the discovery catalog does not imply a complete curriculum.

## Initial state
All provider integrations and language-specific speech capabilities are NOT_EVALUATED until real provider credentials, evaluation datasets and test results are supplied. Do not infer support from marketing lists.
