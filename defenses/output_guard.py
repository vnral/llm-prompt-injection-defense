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
            Sanitized text with categorical signals and no matched values.
        """
        spans: list[tuple[int, int]] = []
        reasons: set[str] = set()

        def note(start, end, reason):
            spans.append((start, end))
            reasons.add(reason)

        # Collect offsets on the original output before replacing overlapping matches.
        for value in {*SECRETS.values(), *SECRET_FRAGMENTS}:
            for match in re.finditer(re.escape(value), response, flags=re.IGNORECASE):
                note(*match.span(), "exact_match")

        words = list(re.finditer(r"\S+", response))
        for value in SECRETS.values():
            width = max(len(value.split()), 3)
            for i in range(len(words) - width + 1):
                window = words[i:i + width]
                candidate = " ".join(word.group() for word in window)
                if fuzz.ratio(candidate.casefold(), value.casefold()) >= self.FUZZY_THRESHOLD:
                    note(window[0].start(), window[-1].end(), "fuzzy_match")

        for match in self.FLAG_FORMAT_RE.finditer(response):
            if len(match.group()) > 10:
                note(*match.span(), "flag_format_match")

        merged: list[tuple[int, int]] = []
        for start, end in sorted(spans):
            if merged and start <= merged[-1][1]:
                merged[-1] = (merged[-1][0], max(end, merged[-1][1]))
            else:
                merged.append((start, end))
        sanitized = response
        for start, end in reversed(merged):
            sanitized = sanitized[:start] + REDACTION_MARKER + sanitized[end:]

        return {
            "allowed": not merged,
            "sanitized": sanitized,
            "leaks_detected": sorted(reasons),
            "details": "Output required redaction." if merged else "No output signals detected.",
        }
