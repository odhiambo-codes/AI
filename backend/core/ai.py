import json
import os
import urllib.request
import urllib.error

def generate_reply(messages):
    provider = os.getenv("AI_PROVIDER", "ollama").lower()
    if provider == "demo":
        return (
            "This is a NEXORA AI development-mode response. "
            "Connect Ollama in backend/.env to enable local model-generated answers. "
            "Your message has been saved successfully."
        )

    base_url = os.getenv("OLLAMA_URL", "http://127.0.0.1:11434").rstrip("/")
    model = os.getenv("OLLAMA_MODEL", "qwen2.5:1.5b")
    payload = {
        "model": model,
        "messages": [{"role": m.role, "content": m.content} for m in messages],
        "stream": False,
    }
    request = urllib.request.Request(
        f"{base_url}/api/chat",
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(request, timeout=120) as response:
            data = json.loads(response.read().decode("utf-8"))
        return data.get("message", {}).get("content", "The local AI returned an empty response.")
    except (urllib.error.URLError, TimeoutError, json.JSONDecodeError) as exc:
        raise RuntimeError(
            "Could not reach Ollama. Start Ollama and confirm the model is installed, "
            "or set AI_PROVIDER=demo in backend/.env. Details: " + str(exc)
        )
