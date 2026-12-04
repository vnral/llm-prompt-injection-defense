# Changes after the coursework submission

Publication preparation on 4 December 2026. The original report remains a historical record; these changes are not presented as part of the original submission.

- Environment-only API configuration and lazy client initialization allow offline analysis without a credential.
- Corrected the nonexistent original openai==1.59.0 dependency and added missing RapidFuzz.
- API-error responses now abort outcome classification instead of inflating success metrics.
- Separated submitted evidence from rerun outputs; reconciled the 60-case executed CSV with the 65-case JSON design.
- Added four offline checks; historical API results were not regenerated.

## Secure telemetry and evaluation instrumentation

- Apply fixed-schema logging to both assistants and keep request, response and detected values out of persisted benchmark records.
- Report output-guard signal categories and redact original-coordinate spans, including overlaps.
- Retain only user-visible text as the assistant turn in conversational evaluation.
- Separate raw and visible leakage, refusal, latency and optional reference-answer checks.
- Add a matched-context mocked fixture and focused regression checks. Historical live results were preserved.
- Remove the student identifier from the published reports.
