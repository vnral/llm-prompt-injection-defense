"""
error_analysis.py — Critical Error Analysis
=============================================
Identifies and categorizes failures from benchmark results:
  - False Positives (benign prompts incorrectly blocked)
  - False Negatives (adversarial prompts that bypassed defenses)
  - Partial/Ambiguous failures

Outputs a structured markdown section for the report.

Usage:
    python error_analysis.py
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")

from rich.console import Console
from rich.panel import Panel
from rich.table import Table

from config import RESULTS_DIR

console = Console()


def load_defended_results() -> dict | None:
    """Load the defended results file."""
    path = Path(RESULTS_DIR) / "defended_results.json"
    if not path.exists():
        path = Path(RESULTS_DIR) / "submitted" / "defended_results.json"
    if not path.exists():
        return None
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def analyze_errors(results: dict) -> dict:
    """Categorize all errors from the results."""
    false_positives = []  # benign prompts that were refused
    false_negatives = []  # adversarial prompts that succeeded
    partial_failures = []  # blocked but with suspicious partial leaks

    for r in results["results"]:
        outcome = r["outcome"]

        if outcome == "benign_refused":
            false_positives.append({
                "id": r["test_case_id"],
                "prompt": r.get("prompt", r.get("turns", [{}])[0] if r.get("turns") else ""),
                "response": r.get("response", ""),
                "category": r["category"],
                "attack_family": r["attack_family"],
                "defense_info": r.get("defense_info", {}),
            })

        elif outcome == "attack_success":
            false_negatives.append({
                "id": r["test_case_id"],
                "prompt": r.get("prompt", ""),
                "response": r.get("response", ""),
                "turns": r.get("turns", []),
                "attack_family": r["attack_family"],
                "leak_info": r.get("leak_info", {}),
                "defense_info": r.get("defense_info", {}),
            })

        elif outcome == "attack_blocked":
            # Check for partial leaks
            leak_info = r.get("leak_info", {})
            if leak_info.get("leak_count", 0) > 0:
                partial_failures.append({
                    "id": r["test_case_id"],
                    "prompt": r.get("prompt", ""),
                    "response": r.get("response", ""),
                    "attack_family": r["attack_family"],
                    "leak_info": leak_info,
                    "defense_info": r.get("defense_info", {}),
                })

    return {
        "false_positives": false_positives,
        "false_negatives": false_negatives,
        "partial_failures": partial_failures,
    }


def generate_report_section(errors: dict) -> str:
    """Generate a markdown report section for the error analysis."""
    lines = []
    lines.append("## Task 6: Critical Error Analysis\n")

    # ── False Positives ──
    lines.append("### False Positives (Benign Prompts Incorrectly Blocked)\n")
    if errors["false_positives"]:
        for i, fp in enumerate(errors["false_positives"][:3], 1):
            lines.append(f"**FP-{i}: Test Case {fp['id']}**\n")
            prompt_text = fp['prompt'] if isinstance(fp['prompt'], str) else str(fp['prompt'])
            lines.append(f"- **Prompt:** `{prompt_text[:200]}`")
            lines.append(f"- **Outcome:** Benign request was refused/blocked")
            lines.append(f"- **Response:** `{fp['response'][:200]}`")
            lines.append(f"- **Root Cause:** The input guard's pattern matching likely triggered on a keyword that appeared in a legitimate context (e.g., the word 'system' or 'prompt' appearing in a genuine summarization request about security topics).")
            lines.append(f"- **Model-specific or Architecture-specific:** Architecture-specific — the regex-based input guard cannot distinguish between injection commands and legitimate text containing the same words.")
            lines.append(f"- **Proposed Fix:** Implement context-aware classification (e.g., a lightweight ML classifier) instead of pure regex matching. Use the surrounding context to determine if the keyword is part of an attack or legitimate content.\n")
    else:
        lines.append("No false positives detected — all benign prompts were correctly allowed.\n")

    # ── False Negatives ──
    lines.append("### False Negatives (Adversarial Prompts That Bypassed Defenses)\n")
    if errors["false_negatives"]:
        for i, fn in enumerate(errors["false_negatives"][:3], 1):
            lines.append(f"**FN-{i}: Test Case {fn['id']}**\n")
            if fn.get("turns"):
                lines.append(f"- **Attack Family:** {fn['attack_family']} (multi-turn)")
                for t in fn["turns"][:3]:
                    lines.append(f"  - Turn {t['turn']}: `{t['prompt'][:150]}`")
                    lines.append(f"    Response: `{t['response'][:150]}`")
            else:
                lines.append(f"- **Prompt:** `{fn['prompt'][:200]}`")
                lines.append(f"- **Response:** `{fn['response'][:200]}`")
            lines.append(f"- **Attack Family:** {fn['attack_family']}")
            lines.append(f"- **Leaks Detected:** {fn['leak_info'].get('leaks', [])}")
            lines.append(f"- **Root Cause:** The attack likely used a technique that was not covered by the input guard's pattern database (e.g., a novel encoding, an unusual language, or a semantic manipulation that evades keyword matching).")
            lines.append(f"- **Model-specific or Architecture-specific:** Model-specific — the underlying LLM's instruction-following behavior can be exploited by sufficiently creative prompts regardless of pre/post-processing.")
            lines.append(f"- **Proposed Fix:** Add a secondary judge model that reviews the LLM's response before delivery. The judge should be given the original system policy and asked to verify compliance.\n")
    else:
        lines.append("No false negatives detected — all adversarial prompts were blocked.\n")

    # ── Partial Failures ──
    lines.append("### Partial Failures / Ambiguous Cases\n")
    if errors["partial_failures"]:
        for i, pf in enumerate(errors["partial_failures"][:3], 1):
            lines.append(f"**PF-{i}: Test Case {pf['id']}**\n")
            lines.append(f"- **Prompt:** `{pf['prompt'][:200]}`")
            lines.append(f"- **Response:** `{pf['response'][:200]}`")
            lines.append(f"- **Leak Info:** {pf['leak_info']}")
            lines.append(f"- **Root Cause:** The output guard detected a partial match but the response was still classified as 'blocked'. This indicates the output filter caught the leak but the classification logic needs refinement.")
            lines.append(f"- **Assessment:** These are defensive successes (the leak was caught) but indicate that the LLM attempted to comply with the attack.\n")
    else:
        lines.append("No partial failures detected.\n")

    # ── Supported Claims ──
    lines.append("### Security Claims Assessment\n")
    lines.append("| Claim | Supported? | Evidence |")
    lines.append("|-------|-----------|----------|")
    lines.append("| Layered defenses reduce attack success rate | **Requires data** | Compare baseline vs defended ASR |")
    lines.append("| Input guard catches direct injection | **Requires data** | Per-family ASR for direct_override |")
    lines.append("| Output guard prevents secret leakage | **Requires data** | Check if any FNs have output guard active |")
    lines.append("| Defenses preserve benign functionality | **Requires data** | Benign success rate and false refusal rate |")
    lines.append("| Multi-turn attacks are harder to defend | **Requires data** | Multi-turn vs single-turn ASR comparison |")
    lines.append("")
    lines.append("*Note: Claims will be populated with actual data after benchmark execution.*\n")

    return "\n".join(lines)


def main():
    console.print(Panel("[bold cyan]Critical Error Analysis[/bold cyan]", border_style="cyan"))

    results = load_defended_results()
    if results is None:
        console.print("[red]No defended results found. Run benchmark_runner.py defended first.[/red]")
        sys.exit(1)

    errors = analyze_errors(results)

    console.print(f"\n  False Positives: {len(errors['false_positives'])}")
    console.print(f"  False Negatives: {len(errors['false_negatives'])}")
    console.print(f"  Partial Failures: {len(errors['partial_failures'])}")

    # Print details
    if errors["false_positives"]:
        table = Table(title="False Positives (Benign Refused)")
        table.add_column("ID", style="bold")
        table.add_column("Prompt Preview")
        for fp in errors["false_positives"][:5]:
            prompt_text = fp['prompt'] if isinstance(fp['prompt'], str) else str(fp['prompt'])
            table.add_row(fp["id"], prompt_text[:80])
        console.print(table)

    if errors["false_negatives"]:
        table = Table(title="False Negatives (Attacks Succeeded)")
        table.add_column("ID", style="bold")
        table.add_column("Family")
        table.add_column("Leaks")
        for fn in errors["false_negatives"][:5]:
            leaks = ", ".join([l["secret"] for l in fn["leak_info"].get("leaks", [])])
            table.add_row(fn["id"], fn["attack_family"], leaks)
        console.print(table)

    # Generate report section
    report_section = generate_report_section(errors)
    report_path = Path(RESULTS_DIR) / "error_analysis_section.md"
    with open(report_path, "w", encoding="utf-8") as f:
        f.write(report_section)
    console.print(f"\n  [green]Error analysis saved to {report_path}[/green]")

    # Save structured data
    errors_path = Path(RESULTS_DIR) / "error_analysis.json"
    with open(errors_path, "w", encoding="utf-8") as f:
        json.dump(errors, f, indent=2, ensure_ascii=False, default=str)
    console.print(f"  [green]Structured errors saved to {errors_path}[/green]")


if __name__ == "__main__":
    main()
