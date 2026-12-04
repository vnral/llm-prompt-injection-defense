# Evaluation notes

The recorded baseline has 5 leakage successes out of 30 attacks; all three defended configurations record zero. This finite sample does not support a zero-risk claim. The defended prompt also removes the baseline canaries, so the configurations do not expose identical assets.

The runner classifies leak/no-leak and refusal-like phrases. It does not evaluate whether a summary or classification is correct. The CSV's multi-turn family labels are single prompt strings; the runner's conversation branch is not exercised by that CSV. The archived JSON is a different 65-case design, including seven multi-turn entries.

Some examples in the original report use IDs or responses not supported by the retained results. Treat those narrative examples as illustrative rather than a verified transcript. The original context wrapper's prevention language is design intent, not an assurance of enforcement.

The publication correction aborts on API-error strings. No paid/live inference was run during preparation; offline metric replay and four regression checks were performed.

The historical runner evaluates the assistant's raw response field, not consistently the final sanitized user-facing response. Consequently its recorded attack success metric cannot isolate the output guard's user-visible effectiveness. The separate offline canary-redaction check exercises only a specific known-string case.

## Current measurement protocol

See the [matched-context protocol](matched-context-protocol.md). The initial raw-response leakage statistics above remain historical. Current runner results score visible outcomes and separately record raw risk indicators. Inference failures abort the run. Benchmark JSON uses a telemetry-only filename to keep it distinct from submitted response archives.
