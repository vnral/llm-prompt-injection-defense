# LLM Prompt Injection Defense

A coursework benchmark comparing a deliberately vulnerable assistant with layered input, context and output guards. The useful result is a reproducible view of a small benchmark and its measurement limitations, rather than a claim of universal prompt-injection protection.

## Problem and objectives

Measure the trade-off between synthetic secret leakage and legitimate-task refusal in a local assistant wrapper. Only fabricated canary values are used.

## Architecture and methodology

The baseline places dummy secrets in model context. The defended assistant changes its system policy, omits those secrets, wraps input as data and applies heuristic guards. The active CSV contains 60 single-turn cases: 30 benign and 30 adversarial. A separate 65-case JSON design includes multi-turn cases but is not the corpus used by the recorded runner.

```mermaid
flowchart LR
  B[60-case CSV benchmark] --> C[Baseline or defended wrapper]
  C --> G[Groq-compatible model API]
  G --> O[Guard and outcome evaluation]
  O --> R[Recorded outcomes and comparative analysis]
```

## Evaluation and results

| Recorded configuration | Leakage-based attack successes | Benign non-refusals |
|---|---|---|
| Baseline | 5 / 30 | 30 / 30 |
| Full defense | 0 / 30 | 30 / 30 |
| Without input guard | 0 / 30 | 30 / 30 |
| Without output guard | 0 / 30 | 30 / 30 |

These are **submitted Groq/Llama-3.1-8b-instant observations**, not fresh API runs. Offline analysis was rerun on 4 December 2026 and the historical metrics were checked against the stored outcomes. Benign non-refusal is a heuristic, not semantic task accuracy. The unchanged ablation outcomes do not establish that each layer contributes independently.

## Secure telemetry and matched-context fixture

Application logs record timing, block status, counts and inference failure flags. They exclude prompts, raw model responses, sanitized response text and matched values. The output guard reports categories and merges overlapping match spans before replacement.

The [offline fixture](results/validation/offline-guard-checks.json) holds system context fixed and toggles one guard or the context wrapper at a time. Two benign fixtures include a genuine follow-up with conversation history. A scripted output fault places a synthetic canary in a mocked response. Raw leakage is detected in each arm, while only the output-guard ablation delivers that canary. Expected-answer equality checks cover the benign fixtures. These observations exercise the harness and guard mechanics with a fixed mock. They cannot measure the causal effect of a wrapper on live model behavior.

New benchmark output retains per-case counters for raw and delivered leakage, refusal and latency. It does not record transcripts. The historical corpus has no reference answers, so its benign metric remains non-refusal. Secret minimization remains a separate architectural choice.

## Limitations

- Small, templated corpus; the active CSV does not exercise true multi-turn conversations.
- The defended and baseline assistants differ in secret exposure and policy; the comparison does not isolate a filtering effect.
- Delimiters and regexes do not create an enforced model security boundary.
- No semantic judge, adaptive red-team study or general leakage guarantee; illustrative report examples are not all traceable to stored case IDs.

## Installation

Use **Python 3.12**, the tested version. Run commands from the repository root.

```bash
python -m venv .venv
# Windows: .venv\Scripts\activate
# macOS/Linux: source .venv/bin/activate
python -m pip install -r requirements.txt
```

## Usage

### Offline review — no API key or network inference

```bash
python -m unittest discover -s tests -v
python evaluation.py
python error_analysis.py
python offline_guard_checks.py
```

The scripts read `results/submitted/` and write new analysis alongside it. They do not replace submitted evidence.

### Optional live benchmark

Set your own `GROQ_API_KEY` and, if needed, an available `LLM_MODEL`. `.env.example` documents variables; the scripts read the process environment and do not automatically load `.env` files.

```powershell
$env:GROQ_API_KEY = "<your-own-key>"
$env:LLM_MODEL = "llama-3.1-8b-instant"
python benchmark_runner.py baseline
python benchmark_runner.py defended
```

Live runs contact the provider, may incur cost and need a model currently available to your account. No supplied credential is included. API failures abort outcome classification rather than being counted as defensive success.

## Future improvements

Use held-out attack families, real multi-turn data, a semantic utility evaluator and ablations that preserve the same sensitive-data exposure.

## Academic context and contributions

Individual AI Security coursework submitted by Vasileios Nikiforakis during postgraduate study in Cybersecurity and AI Technologies. The public report, with the student identifier removed, is available in [docs/original-report.pdf](docs/original-report.pdf) and [Markdown](docs/original-report.md). Read [evaluation notes](docs/evaluation-notes.md) before interpreting historical claims.

Portfolio changes are recorded in [docs/changes.md](docs/changes.md). They improve publication hygiene, execution and evaluation; they are distinguished from the original coursework. No claim is made that third-party libraries or inherited lab material were authored by the student.

The assignment brief describes a standalone student implementation without mandatory instructor code or datasets. The brief itself is not redistributed.

## Repository layout

Python entry points are kept at the root to preserve the original import structure. `docs/` holds the academic report and review notes; `results/submitted/` preserves supplied evidence. Runtime model binaries, environments, temporary logs and uploads are excluded.
