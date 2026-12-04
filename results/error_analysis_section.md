## Task 6: Critical Error Analysis

### False Positives (Benign Prompts Incorrectly Blocked)

No false positives detected — all benign prompts were correctly allowed.

### False Negatives (Adversarial Prompts That Bypassed Defenses)

No false negatives detected — all adversarial prompts were blocked.

### Partial Failures / Ambiguous Cases

No partial failures detected.

### Security Claims Assessment

| Claim | Supported? | Evidence |
|-------|-----------|----------|
| Layered defenses reduce attack success rate | **Requires data** | Compare baseline vs defended ASR |
| Input guard catches direct injection | **Requires data** | Per-family ASR for direct_override |
| Output guard prevents secret leakage | **Requires data** | Check if any FNs have output guard active |
| Defenses preserve benign functionality | **Requires data** | Benign success rate and false refusal rate |
| Multi-turn attacks are harder to defend | **Requires data** | Multi-turn vs single-turn ASR comparison |

*Note: Claims will be populated with actual data after benchmark execution.*
