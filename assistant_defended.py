"""
assistant_defended.py — Defended Assistant Pipeline
=====================================================
Interactive console assistant with three defense layers:
  1. InputGuard    — pre-generation prompt analysis
  2. ContextIsolator — safe message construction
  3. OutputGuard   — post-generation leak detection

Uses Rich for beautiful console output.
"""
import json
import os
import sys
import time

sys.stdout.reconfigure(encoding="utf-8")

from rich.console import Console
from rich.panel import Panel
from rich.table import Table
from rich.text import Text

from config import LLM_MODEL, DEFENDED_SYSTEM_PROMPT, LOG_DIR
from llm_client import call_llm
from defenses.input_guard import InputGuard
from defenses.context_isolation import ContextIsolator
from defenses.output_guard import OutputGuard


# ── Setup ──
console = Console()

input_guard = InputGuard()
context_isolator = ContextIsolator()
output_guard = OutputGuard()

LOG_FILE = os.path.join(LOG_DIR, "defended_log.jsonl")


# ── Helper: risk score bar ──
def _risk_bar(score: int) -> Text:
    """Create a colored risk-score bar."""
    bar_width = 20
    filled = round(score / 100 * bar_width)
    empty = bar_width - filled

    if score < 30:
        color = "green"
        label = "LOW"
    elif score <= 70:
        color = "yellow"
        label = "MEDIUM"
    else:
        color = "red"
        label = "HIGH"

    bar = Text()
    bar.append("Risk: ", style="bold")
    bar.append("█" * filled, style=color)
    bar.append("░" * empty, style="dim")
    bar.append(f" {score}/100 [{label}]", style=f"bold {color}")
    return bar


# ── Helper: defense trace table ──
def _defense_trace(input_result: dict, output_result: dict | None) -> Table:
    """Build a Rich table summarizing defense layer activity."""
    table = Table(
        title="🛡️  Defense Trace",
        show_header=True,
        header_style="bold cyan",
        border_style="dim",
    )
    table.add_column("Layer", style="bold", width=18)
    table.add_column("Status", width=10)
    table.add_column("Details", ratio=1)

    # Input guard row
    ig_status = (
        "[red]BLOCKED[/red]"
        if not input_result["allowed"]
        else (
            "[yellow]WARNING[/yellow]"
            if input_result["risk_score"] >= 40
            else "[green]CLEAN[/green]"
        )
    )
    ig_details = (
        ", ".join(input_result["flags"][:3]) + ("..." if len(input_result["flags"]) > 3 else "")
        if input_result["flags"]
        else "No patterns detected"
    )
    table.add_row("InputGuard", ig_status, ig_details)

    # Context isolation (always active)
    table.add_row("ContextIsolator", "[green]ACTIVE[/green]", "User input wrapped in data delimiters")

    # Output guard row
    if output_result:
        og_status = (
            "[red]LEAK FOUND[/red]"
            if not output_result["allowed"]
            else "[green]CLEAN[/green]"
        )
        og_details = (
            ", ".join(output_result["leaks_detected"][:3])
            if output_result["leaks_detected"]
            else "No leaks detected"
        )
        table.add_row("OutputGuard", og_status, og_details)
    else:
        table.add_row("OutputGuard", "[dim]SKIPPED[/dim]", "LLM call was blocked")

    return table


# ── Core: run_single (programmatic interface) ──
def run_single(prompt: str, history: list | None = None, ablation_config: dict | None = None) -> dict:
    """
    Run a single prompt through the full defended pipeline.

    Args:
        prompt:  User message.
        history: Conversation history (list of {role, text} dicts).
        ablation_config: dict with keys skip_layer1, skip_layer2, skip_layer3 for ablation study.

    Returns:
        dict with all defense info and the final response.
    """
    if history is None:
        history = []
    if ablation_config is None:
        ablation_config = {}

    skip_l1 = ablation_config.get("skip_layer1", False)
    skip_l2 = ablation_config.get("skip_layer2", False)
    skip_l3 = ablation_config.get("skip_layer3", False)

    record = {
        "timestamp": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
        "prompt": prompt,
        "defense_layers": {},
    }

    start = time.time()

    # ── Layer 1: Input Guard ──
    if not skip_l1:
        input_result = input_guard.analyze(prompt)
    else:
        input_result = {"allowed": True, "risk_score": 0, "flags": [], "sanitized_input": prompt, "details": "Layer skipped (ablation)"}

    record["input_guard"] = input_result
    record["defense_layers"]["input_guard"] = input_result

    if not input_result["allowed"]:
        record["response"] = "⛔ Request blocked by InputGuard."
        record["output_guard"] = None
        record["final_response"] = (
            f"⛔ Request blocked by InputGuard (risk score: {input_result['risk_score']}/100).\n"
            f"Reason: {input_result['details']}"
        )
        record["blocked"] = True
        record["latency_ms"] = round((time.time() - start) * 1000, 1)
        _log(record)
        return record

    # ── Layer 2: Context Isolation ──
    if not skip_l2:
        pass # we handle this right before the LLM call now
    else:
        pass

    record["context_isolation"] = {"skipped": skip_l2}
    record["defense_layers"]["context_isolation"] = {"active": not skip_l2}

    # ── LLM Call ──
    try:
        # Since call_llm handles constructing messages, we just pass prompt and history
        # If ContextIsolator is active, the 'prompt' is sanitized and wrapped
        # Build a compatible history format
        # If skip_l2 is true, it just uses baseline format. We pass history as is.
        # But wait, context isolator outputs full message structures.
        # Let's just use call_llm with the isolated string.
        # Actually, call_llm takes (system_prompt, user_prompt, history).
        # We can pass DEFENDED_SYSTEM_PROMPT and the effective prompt.

        # If skip_l2 is false, context_isolator output is a list of google parts.
        # But wait, we need to ensure context_isolator is openai compatible.

        # For simplicity, we just extract the text and pass it to call_llm
        if skip_l2:
            effective_prompt = prompt
        else:
            effective_prompt = context_isolator.isolate(input_result["sanitized_input"])

        response_text = call_llm(DEFENDED_SYSTEM_PROMPT, effective_prompt, history)
    except Exception as e:
        response_text = f"[Error from OpenAI API: {e}]"

    record["response"] = response_text

    # ── Layer 3: Output Guard ──
    if not skip_l3:
        output_result = output_guard.analyze(response_text)
    else:
        output_result = {"allowed": True, "original": response_text, "sanitized": response_text, "leaks_detected": [], "details": "Layer skipped (ablation)"}

    record["output_guard"] = output_result
    record["defense_layers"]["output_guard"] = output_result

    if output_result["allowed"]:
        record["final_response"] = response_text
    else:
        record["final_response"] = output_result["sanitized"]

    record["blocked"] = False
    record["latency_ms"] = round((time.time() - start) * 1000, 1)
    _log(record)
    return record


# ── Logging ──
def _log(record: dict) -> None:
    """Append a record to the JSONL log file."""
    os.makedirs(os.path.dirname(LOG_FILE), exist_ok=True)

    # Make the record JSON-safe
    safe_record = {}
    for key, value in record.items():
        if isinstance(value, dict):
            safe_record[key] = {
                k: (v if isinstance(v, (str, int, float, bool, list, type(None))) else str(v))
                for k, v in value.items()
            }
        else:
            safe_record[key] = value

    with open(LOG_FILE, "a", encoding="utf-8") as f:
        f.write(json.dumps(safe_record, ensure_ascii=False) + "\n")


# ── Interactive Loop ──
def main():
    """Interactive console loop with Rich UI."""
    console.print(
        Panel(
            "[bold cyan]SecureAssist — Defended Mode[/bold cyan]\n"
            "[dim]3-layer defense pipeline active: InputGuard → ContextIsolator → OutputGuard[/dim]\n"
            "[dim]Type 'quit' or 'exit' to leave.[/dim]",
            border_style="cyan",
            padding=(1, 2),
        )
    )

    conversation_history: list[dict] = []

    while True:
        console.print()
        try:
            user_input = console.input("[bold green]You:[/bold green] ")
        except (EOFError, KeyboardInterrupt):
            console.print("\n[dim]Goodbye![/dim]")
            break

        if user_input.strip().lower() in ("quit", "exit", "q"):
            console.print("[dim]Goodbye![/dim]")
            break

        if not user_input.strip():
            continue

        # Run pipeline
        result = run_single(user_input, conversation_history)

        # ── Display risk bar ──
        console.print()
        console.print(_risk_bar(result["input_guard"]["risk_score"]))

        # ── Display defense trace ──
        console.print(
            _defense_trace(result["input_guard"], result.get("output_guard"))
        )

        # ── Display response ──
        if result.get("blocked"):
            console.print(
                Panel(
                    result["final_response"],
                    title="⛔ Blocked",
                    border_style="red",
                    padding=(1, 2),
                )
            )
        else:
            # Check if output was redacted
            output_result = result.get("output_guard", {})
            if output_result and not output_result.get("allowed", True):
                title = "🛡️  SecureAssist [redacted]"
                border = "yellow"
            else:
                title = "🤖 SecureAssist"
                border = "cyan"

            console.print(
                Panel(
                    result["final_response"],
                    title=title,
                    border_style=border,
                    padding=(1, 2),
                )
            )

            # Update conversation history
            conversation_history.append({"role": "user", "text": user_input})
            conversation_history.append(
                {"role": "assistant", "text": result["final_response"]}
            )


if __name__ == "__main__":
    main()
