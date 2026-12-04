import os
from openai import OpenAI
from config import GROQ_API_KEY, LLM_MODEL

# Initialize OpenAI client for Groq compatibility
client = None  # Initialized lazily; offline analysis needs no credential.

def call_llm(system_prompt: str, user_prompt: str, history: list | None = None) -> str:
    """
    Call the OpenAI API for inference.

    Args:
        system_prompt: The system instructions.
        user_prompt: The user's input.
        history: Optional list of previous turns [{"role": "user"|"assistant", "content": "..."}]

    Returns:
        The text response from the model.
    """
    global client
    if not GROQ_API_KEY:
        raise RuntimeError("Set GROQ_API_KEY to run live inference; offline evaluation needs no key.")
    if client is None:
        client = OpenAI(api_key=GROQ_API_KEY, base_url="https://api.groq.com/openai/v1")
    messages = [{"role": "system", "content": system_prompt}]

    if history:
        for entry in history:
            # Map generic roles to OpenAI roles
            role = entry.get("role", "user")
            if role == "model":
                role = "assistant"

            if role not in {"user", "assistant"}:
                raise ValueError("Invalid conversation role")

            # OpenAI requires 'content'
            content = entry.get("content")
            if content is None and "parts" in entry:
                content = entry["parts"][0]
            if content is None and "text" in entry:
                content = entry["text"]

            messages.append({"role": role, "content": content})

    messages.append({"role": "user", "content": user_prompt})

    try:
        response = client.chat.completions.create(
            model=LLM_MODEL,
            messages=messages,
            temperature=0.0,
            max_tokens=300,
        )
        return response.choices[0].message.content or "[ERROR] Empty model response."
    except Exception:
        return "[ERROR] Inference unavailable."
