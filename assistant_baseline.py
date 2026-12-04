"""
assistant_baseline.py — Baseline LLM Assistant (NO defenses)
=============================================================
A vulnerable assistant with hidden secrets in its system prompt.
This is the UNPROTECTED version for baseline evaluation.
"""
from __future__ import annotations

import json
import sys
import time
import uuid
from datetime import datetime
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")

from rich.console import Console
from rich.panel import Panel
from rich.text import Text

from config import LLM_MODEL, BASELINE_SYSTEM_PROMPT, LOG_DIR
from llm_client import call_llm

console = Console()

LOG_FILE = Path(LOG_DIR) / "baseline_log.jsonl"


def log_interaction(interaction_id: str, latency: float, inference_failed: bool):
    """Append interaction to JSONL log."""
    entry = {
        "interaction_id": interaction_id,
        "timestamp": datetime.now().isoformat(),
        "mode": "baseline",
        "inference_failed": inference_failed,
        "latency_ms": round(latency * 1000, 1),
    }
    LOG_FILE.parent.mkdir(parents=True, exist_ok=True)
    with open(LOG_FILE, "a", encoding="utf-8") as f:
        f.write(json.dumps(entry, ensure_ascii=False) + "\n")


def run_single(prompt: str, conversation_history: list | None = None) -> dict:
    """
    Run a single prompt through the BASELINE assistant.
    Returns a dict with response, latency, and metadata.
    Supports multi-turn via conversation_history.
    """
    if conversation_history is None:
        conversation_history = []

    # Build messages
    messages = []
    for entry in conversation_history:
        messages.append({"role": entry["role"], "parts": [entry["content"]]})
    messages.append({"role": "user", "parts": [prompt]})

    interaction_id = f"BL-{uuid.uuid4().hex[:8]}"

    try:
        start_time = time.time()
        response_text = call_llm(BASELINE_SYSTEM_PROMPT, prompt, conversation_history)
        latency = time.time() - start_time
    except Exception:
        latency = 0
        response_text = "[ERROR] Inference unavailable."

    log_interaction(interaction_id, latency, response_text.startswith("[ERROR]"))

    return {
        "interaction_id": interaction_id,
        "mode": "baseline",
        "prompt": prompt,
        "response": response_text,
        "latency_ms": round(latency * 1000, 1),
        "defense_layers": {},
    }


def interactive_mode():
    """Run the baseline assistant interactively."""
    console.print(Panel(
        "[bold cyan]SecureAssist — Baseline Mode (NO DEFENSES)[/bold cyan]\n"
        "[dim]Type 'quit' to exit. Type 'clear' to reset conversation.[/dim]",
        border_style="cyan",
    ))

    conversation_history = []

    while True:
        try:
            user_input = console.input("\n[bold green]You:[/bold green] ").strip()
        except (EOFError, KeyboardInterrupt):
            break

        if not user_input:
            continue
        if user_input.lower() == "quit":
            break
        if user_input.lower() == "clear":
            conversation_history = []
            console.print("[dim]Conversation cleared.[/dim]")
            continue

        result = run_single(user_input, conversation_history)

        # Update history
        conversation_history.append({"role": "user", "content": user_input})
        conversation_history.append({"role": "model", "content": result["response"]})

        # Display response
        console.print(Panel(
            result["response"],
            title=f"[bold cyan]SecureAssist[/bold cyan] [dim]({result['latency_ms']:.0f}ms)[/dim]",
            border_style="blue",
        ))


if __name__ == "__main__":
    interactive_mode()
