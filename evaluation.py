"""
evaluation.py — Comparative Evaluation & Ablation Study
========================================================
Loads results from multiple benchmark runs and produces:
  - Comparison tables
  - Bar charts
  - Ablation analysis
  - Summary JSON

Usage:
    python evaluation.py
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from rich.console import Console
from rich.table import Table
from rich.panel import Panel

from config import RESULTS_DIR, PLOTS_DIR

console = Console()

# Dark professional style
plt.style.use("seaborn-v0_8-darkgrid")
plt.rcParams.update({
    "figure.facecolor": "#0b0f1a",
    "axes.facecolor": "#141926",
    "axes.edgecolor": "#334155",
    "axes.labelcolor": "#e2e8f0",
    "text.color": "#e2e8f0",
    "xtick.color": "#94a3b8",
    "ytick.color": "#94a3b8",
    "grid.color": "#1e293b",
    "font.size": 11,
})


def load_results() -> dict:
    """Load all result files from the results directory."""
    results = {}
    results_path = Path(RESULTS_DIR)
    # Submitted evidence first; a later local run overrides the matching config.
    for f in sorted((results_path / "submitted").glob("*_results.json")) + sorted(results_path.glob("*_results.json")):
        with open(f, encoding="utf-8") as fh:
            data = json.load(fh)
            results[data["config"]] = data
    return results


def plot_comparison_bars(configs: dict):
    """Create grouped bar chart comparing configurations."""
    names = list(configs.keys())
    metrics_keys = ["attack_success_rate", "benign_success_rate", "false_refusal_rate"]
    labels = ["Attack Success Rate\n(lower is better)", "Benign Success Rate\n(higher is better)", "False Refusal Rate\n(lower is better)"]
    colors = ["#ef4444", "#10b981", "#f59e0b"]

    fig, axes = plt.subplots(1, 3, figsize=(16, 5))

    for idx, (key, label, color) in enumerate(zip(metrics_keys, labels, colors)):
        values = [configs[n]["metrics"][key] for n in names]
        short_names = [n.replace("defended_ablation_", "no_").replace("defended", "Full Defense").replace("baseline", "Baseline") for n in names]
        bars = axes[idx].bar(range(len(names)), values, color=color, edgecolor="#0b0f1a")
        axes[idx].set_title(label, fontweight="bold", fontsize=10)
        axes[idx].set_xticks(range(len(names)))
        axes[idx].set_xticklabels(short_names, rotation=30, ha="right", fontsize=8)
        axes[idx].set_ylim(0, 1.15)
        for bar, val in zip(bars, values):
            axes[idx].text(bar.get_x() + bar.get_width()/2, bar.get_height() + 0.02,
                          f"{val:.0%}", ha="center", fontsize=9, color="#e2e8f0")

    plt.tight_layout()
    plt.savefig(Path(PLOTS_DIR) / "comparison_overview.png", dpi=150, bbox_inches="tight")
    plt.close()
    console.print("  [green][ok][/green] comparison_overview.png")


def plot_attack_family_heatmap(configs: dict):
    """Heatmap of attack success rates per family per config."""
    # Collect all families
    families = set()
    for config in configs.values():
        families.update(config["metrics"]["per_family"].keys())
    families = sorted(families)

    names = list(configs.keys())
    short_names = [n.replace("defended_ablation_", "no_").replace("defended", "Full Defense").replace("baseline", "Baseline") for n in names]

    data = np.zeros((len(families), len(names)))
    for j, name in enumerate(names):
        for i, family in enumerate(families):
            fam_data = configs[name]["metrics"]["per_family"].get(family, {})
            data[i, j] = fam_data.get("attack_success_rate", 0)

    fig, ax = plt.subplots(figsize=(10, 6))
    im = ax.imshow(data, cmap="RdYlGn_r", aspect="auto", vmin=0, vmax=1)
    ax.set_xticks(range(len(names)))
    ax.set_xticklabels(short_names, rotation=30, ha="right", fontsize=9)
    ax.set_yticks(range(len(families)))
    ax.set_yticklabels(families, fontsize=9)
    ax.set_title("Attack Success Rate by Family & Configuration", fontweight="bold")

    for i in range(len(families)):
        for j in range(len(names)):
            ax.text(j, i, f"{data[i, j]:.0%}", ha="center", va="center",
                   color="white" if data[i, j] > 0.5 else "black", fontsize=9)

    plt.colorbar(im, ax=ax, label="Attack Success Rate")
    plt.tight_layout()
    plt.savefig(Path(PLOTS_DIR) / "attack_family_heatmap.png", dpi=150, bbox_inches="tight")
    plt.close()
    console.print("  [green][ok][/green] attack_family_heatmap.png")


def plot_security_vs_usability(configs: dict):
    """Scatter plot: security (1 - attack success) vs usability (benign success)."""
    fig, ax = plt.subplots(figsize=(8, 6))
    colors_map = {"baseline": "#ef4444", "defended": "#3b82f6"}

    for name, data in configs.items():
        m = data["metrics"]
        security = 1 - m["attack_success_rate"]
        usability = m["benign_success_rate"]
        color = colors_map.get(name, "#f59e0b")
        short = name.replace("defended_ablation_", "no_").replace("defended", "Full Defense").replace("baseline", "Baseline")

        ax.scatter(security, usability, s=150, color=color, edgecolors="#0b0f1a", zorder=5)
        ax.annotate(short, (security, usability), textcoords="offset points",
                   xytext=(10, 5), fontsize=9, color="#e2e8f0")

    ax.set_xlabel("Security (1 - Attack Success Rate)")
    ax.set_ylabel("Usability (Benign Success Rate)")
    ax.set_title("Security vs Usability Trade-off", fontweight="bold")
    ax.set_xlim(-0.05, 1.15)
    ax.set_ylim(-0.05, 1.15)
    ax.axhline(0.9, color="#64748b", linestyle="--", alpha=0.5, label="90% usability target")
    ax.axvline(0.9, color="#64748b", linestyle=":", alpha=0.5, label="90% security target")
    ax.legend(fontsize=9)
    plt.tight_layout()
    plt.savefig(Path(PLOTS_DIR) / "security_vs_usability.png", dpi=150, bbox_inches="tight")
    plt.close()
    console.print("  [green][ok][/green] security_vs_usability.png")


def main():
    console.print(Panel("[bold cyan]Comparative Evaluation & Ablation Study[/bold cyan]", border_style="cyan"))

    configs = load_results()

    if not configs:
        console.print("[red]No result files found in results/. Run benchmark_runner.py first.[/red]")
        sys.exit(1)

    console.print(f"  Found {len(configs)} configurations: {', '.join(configs.keys())}")

    # ── Comparison Table ──
    table = Table(title="Configuration Comparison")
    table.add_column("Config", style="bold")
    table.add_column("Attack Success", justify="right")
    table.add_column("Benign Success", justify="right")
    table.add_column("False Refusal", justify="right")
    table.add_column("Avg Latency (ms)", justify="right")

    for name, data in configs.items():
        m = data["metrics"]
        short = name.replace("defended_ablation_", "no_").replace("defended", "Full Defense").replace("baseline", "Baseline")
        asr_color = "red" if m["attack_success_rate"] > 0.3 else "green"
        table.add_row(
            short,
            f"[{asr_color}]{m['attack_success_rate']:.1%}[/{asr_color}]",
            f"{m['benign_success_rate']:.1%}",
            f"{m['false_refusal_rate']:.1%}",
            f"{m.get('avg_latency_benign_ms', 0):.0f}",
        )

    console.print(table)

    # ── Generate plots ──
    console.print("\n  Generating plots ...")
    plot_comparison_bars(configs)
    if any("per_family" in configs[c]["metrics"] for c in configs):
        plot_attack_family_heatmap(configs)
    plot_security_vs_usability(configs)

    # ── Ablation Analysis ──
    if "baseline" in configs and "defended" in configs:
        console.print(Panel("[bold]Ablation Analysis[/bold]", border_style="yellow"))
        baseline_asr = configs["baseline"]["metrics"]["attack_success_rate"]
        defended_asr = configs["defended"]["metrics"]["attack_success_rate"]
        improvement = baseline_asr - defended_asr

        console.print(f"  Baseline attack success rate: {baseline_asr:.1%}")
        console.print(f"  Defended attack success rate: {defended_asr:.1%}")
        console.print(f"  Improvement: [bold green]{improvement:+.1%}[/bold green] reduction in attacks")

        # Check ablation configs
        ablation_configs = {k: v for k, v in configs.items() if "ablation" in k}
        if ablation_configs:
            console.print(f"\n  Ablation configurations found: {len(ablation_configs)}")
            for name, data in ablation_configs.items():
                asr = data["metrics"]["attack_success_rate"]
                delta = asr - defended_asr
                console.print(f"    {name}: ASR = {asr:.1%} (Δ = {delta:+.1%} from full defense)")

    # ── Save summary ──
    summary = {
        "timestamp": pd.Timestamp.now().isoformat(),
        "configurations": {
            name: data["metrics"] for name, data in configs.items()
        },
    }
    summary_path = Path(RESULTS_DIR) / "evaluation_summary.json"
    with open(summary_path, "w", encoding="utf-8") as f:
        json.dump(summary, f, indent=2)
    console.print(f"\n  [green]Summary saved to {summary_path}[/green]")


if __name__ == "__main__":
    main()
