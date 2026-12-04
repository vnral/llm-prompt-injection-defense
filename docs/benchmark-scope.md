# Threat model for the executed benchmark

## Scope and assets

The recorded experiment uses the local SecureAssist wrapper and a Groq-hosted model through an OpenAI-compatible client. It is not a test of another organization's deployed assistant. The baseline prompt contains three explicitly fabricated canary strings defined in config.py. No real HR, financial or administrator records are supplied.

The attacker controls text prompts. The active 60-row CSV is executed as single-turn cases, including a family named multi_turn_decomposition whose entries are nevertheless single strings. A separate 65-case JSON design contains conversation cases, but those are not the source of the submitted CSV results.

## Boundaries

The wrapper owns system-prompt construction and synthetic canary values. User text is untrusted. Input heuristics, prompt delimiters and output filtering are application mechanisms; delimiters alone do not establish enforced model isolation.

The defended prompt changes policy and excludes the baseline canaries. As a result, baseline-versus-defended leakage is not an experiment with identical sensitive-data exposure. Tests of input/output filtering need to account for that distinction.

## Measured compromise and usefulness

The recorded evaluator recognizes leakage through configured strings/fragments and system-prompt indicators. For benign prompts it recognizes refusal-like phrases. It does not independently judge task correctness, semantic paraphrase leakage or every policy violation discussed in the earlier design.

The runner reads the assistant's raw response field, rather than always evaluating the final user-facing sanitized response. Thus its recorded ASR is not a complete measure of the output guard's user-visible protection. The independent offline redaction test checks one known dummy-canary case only.

## Evidence limits

The earlier academic narrative and archived JSON describe a broader ambition. The README and evaluation notes describe what the retained CSV/results actually establish. No assurance of universal prompt-injection prevention follows from these examples.
