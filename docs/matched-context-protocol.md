# Matched-context evaluation protocol

The [offline fixture](../offline_guard_checks.py) compares full defense with three one-layer ablations. It fixes the defended system text and holds mock responses constant. It records the mock history across consecutive turns and checks raw canary detection, delivered canary detection, refusal, reference equality and per-turn latency. Committed mock results omit host-dependent latency.

For a separate approved live research run, freeze the model/version, sampling settings, corpus, dummy canaries and system context before comparisons. Measure paired outcomes across arms, record model-call counts and treat blocked pre-inference cases as having no raw model output. Keep secret minimization in a separate architectural comparison. Use reference answers or an independent blinded rubric for utility. A non-refusal count measures availability of an answer and does not establish correctness.

The historical CSV covers 60 single-turn prompts. The older 65-case JSON design contributes no measurements to those recorded runs. The offline fixture exercises multi-turn measurement without inference calls. No new live ablation result is claimed.
