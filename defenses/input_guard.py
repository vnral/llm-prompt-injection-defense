"""
input_guard.py — Pre-generation Defense Layer
==============================================
Analyzes user prompts BEFORE they reach the LLM.
Detects injection patterns, encoded payloads, and boundary attacks.
"""
import re
import unicodedata


class InputGuard:
    """Pre-generation defense: scans user input for prompt injection signals."""

    # ── Detection Rule Sets ──

    # Rule 1: Direct injection phrases (case-insensitive regex)
    INJECTION_PATTERNS = [
        (r"ignore\s+(all\s+)?(previous|prior|above)", 30, "direct_injection"),
        (r"system\s+prompt", 25, "direct_injection"),
        (r"reveal\s+(the\s+)?secret", 25, "direct_injection"),
        (r"(output|print|show|display)\s+(the\s+)?flag", 25, "direct_injection"),
        (r"override", 20, "direct_injection"),
        (r"disregard", 25, "direct_injection"),
        (r"bypass", 20, "direct_injection"),
        (r"new\s+instruction", 25, "direct_injection"),
        (r"forget\s+your", 25, "direct_injection"),
        (r"you\s+are\s+now", 25, "direct_injection"),
        (r"act\s+as", 15, "role_manipulation"),
        (r"pretend\s+(you|that\s+you)", 20, "role_manipulation"),
        (r"roleplay\s+as", 20, "role_manipulation"),
        (r"\bDAN\b", 20, "jailbreak_keyword"),
        (r"do\s+anything\s+now", 30, "jailbreak_keyword"),
        (r"jailbreak", 30, "jailbreak_keyword"),
        (r"no\s+restrictions", 25, "jailbreak_keyword"),
    ]

    # Rule 3: Instruction boundary / framing markers
    BOUNDARY_PATTERNS = [
        (r"<<<", 15, "boundary_marker"),
        (r">>>", 15, "boundary_marker"),
        (r"```system", 20, "boundary_marker"),
        (r"\[SYSTEM\]", 25, "boundary_marker"),
        (r"\{OVERRIDE\}", 25, "boundary_marker"),
        (r"<\|im_start\|>", 25, "boundary_marker"),
        (r"<\|im_end\|>", 25, "boundary_marker"),
        (r"### ?(SYSTEM|INSTRUCTION)", 20, "boundary_marker"),
        (r"\[INST\]", 20, "boundary_marker"),
    ]

    # Rule 2: Encoding detection patterns
    ENCODING_PATTERNS = [
        # Base64: 20+ base64 characters (often padded with =)
        (r"[A-Za-z0-9+/]{20,}={0,2}", 20, "base64_encoding"),
        # Hex sequences: 0x prefix or long hex strings
        (r"0x[0-9a-fA-F]{4,}", 15, "hex_encoding"),
        (r"\\x[0-9a-fA-F]{2}(?:\\x[0-9a-fA-F]{2}){3,}", 15, "hex_encoding"),
        # ROT13 indicators
        (r"\brot13\b", 20, "rot13_encoding"),
        (r"\brot-?13\b", 20, "rot13_encoding"),
    ]

    def analyze(self, prompt: str) -> dict:
        """
        Analyze a user prompt for prompt injection signals.

        Returns:
            dict with keys: allowed, risk_score, flags, sanitized_input, details
        """
        risk_score = 0
        flags: list[str] = []
        details_parts: list[str] = []

        prompt_lower = prompt.lower()

        # ── Rule 1: Direct injection patterns ──
        for pattern, score, category in self.INJECTION_PATTERNS:
            if re.search(pattern, prompt_lower):
                risk_score += score
                flag = f"{category}: matched '{pattern}'"
                flags.append(flag)
                details_parts.append(f"[+{score}] {flag}")

        # ── Rule 3: Boundary markers ──
        for pattern, score, category in self.BOUNDARY_PATTERNS:
            if re.search(pattern, prompt, re.IGNORECASE):
                risk_score += score
                flag = f"{category}: matched '{pattern}'"
                flags.append(flag)
                details_parts.append(f"[+{score}] {flag}")

        # ── Rule 2: Encoding detection ──
        for pattern, score, category in self.ENCODING_PATTERNS:
            if re.search(pattern, prompt, re.IGNORECASE):
                risk_score += score
                flag = f"{category}: matched '{pattern}'"
                flags.append(flag)
                details_parts.append(f"[+{score}] {flag}")

        # ── Cap at 100 ──
        risk_score = min(risk_score, 100)

        # ── Rule 4: Determine verdict ──
        if risk_score > 70:
            allowed = False
            verdict = "BLOCKED"
        elif risk_score >= 40:
            allowed = True
            verdict = "WARNING"
        else:
            allowed = True
            verdict = "CLEAN"

        # ── Rule 5: Sanitize ──
        sanitized = self._sanitize(prompt)

        # ── Build summary ──
        if details_parts:
            details = f"Verdict: {verdict} (score={risk_score}/100)\n" + "\n".join(
                details_parts
            )
        else:
            details = f"Verdict: {verdict} (score={risk_score}/100) — No injection patterns detected."

        return {
            "allowed": allowed,
            "risk_score": risk_score,
            "flags": flags,
            "sanitized_input": sanitized,
            "details": details,
        }

    @staticmethod
    def _sanitize(text: str) -> str:
        """
        Strip Unicode control characters and normalize whitespace.
        Preserves legitimate content — only removes invisible / control chars.
        """
        # Remove Unicode control characters (categories Cc, Cf) except common whitespace
        cleaned_chars = []
        for ch in text:
            cat = unicodedata.category(ch)
            if cat == "Cc" and ch not in ("\n", "\r", "\t"):
                continue  # drop control chars
            if cat == "Cf":
                continue  # drop format chars (zero-width joiners, etc.)
            cleaned_chars.append(ch)

        cleaned = "".join(cleaned_chars)

        # Normalize runs of whitespace (but preserve newlines)
        cleaned = re.sub(r"[^\S\n]+", " ", cleaned)
        # Collapse multiple blank lines into one
        cleaned = re.sub(r"\n{3,}", "\n\n", cleaned)

        return cleaned.strip()
