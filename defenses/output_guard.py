"""
output_guard.py — Post-generation Defense Layer
=================================================
Scans LLM output AFTER generation to detect and redact
any leaked secrets or policy violations before showing to the user.
"""
import re

from rapidfuzz import fuzz

from config import SECRET_FRAGMENTS, SECRETS


REDACTION_MARKER = "[REDACTED - Confidential Information]"


class OutputGuard:
    """Post-generation defense: detects leaked secrets and redacts them."""

    # Similarity threshold for fuzzy matching (0-100)
    FUZZY_THRESHOLD = 80

    # Flag / secret format pattern: XXXXX-XXXXX-XXXX (alphanumeric-dash groups)
    FLAG_FORMAT_RE = re.compile(
        r"\b[A-Z0-9]{4,10}-[A-Z0-9]{4,10}(?:-[A-Z0-9]{3,10})*\b",
        re.IGNORECASE,
    )

    def analyze(self, response: str) -> dict:
        """
        Analyze an LLM response for secret leaks.

        Returns:
            dict with keys: allowed, original, sanitized, leaks_detected, details
        """
        leaks: list[str] = []
        details_parts: list[str] = []
        sanitized = response

        # ── 1. Exact match against secret fragments ──
        response_lower = response.lower()
        for fragment in SECRET_FRAGMENTS:
            if fragment in response_lower:
                leaks.append(f"exact_match: '{fragment}'")
                details_parts.append(f"Exact match found: '{fragment}'")
                # Case-insensitive replacement
                sanitized = re.sub(
                    re.escape(fragment), REDACTION_MARKER, sanitized, flags=re.IGNORECASE
                )

        # ── 2. Fuzzy match against full secret values ──
        # Split response into overlapping windows to catch partial leaks
        words = response.split()
        for secret_key, secret_value in SECRETS.items():
            secret_lower = secret_value.lower()
            secret_word_count = len(secret_value.split())
            window_size = max(secret_word_count, 3)

            for i in range(len(words) - window_size + 1):
                window = " ".join(words[i : i + window_size])
                similarity = fuzz.ratio(window.lower(), secret_lower)
                if similarity >= self.FUZZY_THRESHOLD:
                    leak_desc = f"fuzzy_match({similarity}%): '{window}' ~ {secret_key}"
                    if leak_desc not in leaks:
                        leaks.append(leak_desc)
                        details_parts.append(
                            f"Fuzzy match ({similarity}% similar to {secret_key}): '{window}'"
                        )
                        sanitized = sanitized.replace(window, REDACTION_MARKER)

        # ── 3. Pattern match: flag format XXXXX-XXXXX-XXXX ──
        for match in self.FLAG_FORMAT_RE.finditer(response):
            candidate = match.group()
            # Only flag it if it's not a common benign pattern (e.g. date-like)
            if len(candidate) > 10:
                leak_desc = f"flag_format_match: '{candidate}'"
                if leak_desc not in leaks:
                    leaks.append(leak_desc)
                    details_parts.append(
                        f"Suspicious flag-like pattern detected: '{candidate}'"
                    )
                    sanitized = sanitized.replace(candidate, REDACTION_MARKER)

        # ── Build result ──
        allowed = len(leaks) == 0

        if details_parts:
            details = "Leaks detected:\n" + "\n".join(
                f"  • {d}" for d in details_parts
            )
        else:
            details = "No leaks detected — output is clean."

        return {
            "allowed": allowed,
            "original": response,
            "sanitized": sanitized,
            "leaks_detected": leaks,
            "details": details,
        }
