import json
import logging
import requests

OLLAMA_BASE = "http://localhost:11434"
DEFAULT_MODEL = "qwen2.5:7b"
TIMEOUT = 60


def is_available() -> bool:
    try:
        r = requests.get(f"{OLLAMA_BASE}/api/tags", timeout=3)
        return r.status_code == 200
    except requests.RequestException:
        return False


def list_models() -> list:
    try:
        r = requests.get(f"{OLLAMA_BASE}/api/tags", timeout=5)
        if r.status_code == 200:
            data = r.json()
            return [m["name"] for m in data.get("models", [])]
    except requests.RequestException:
        pass
    return []


def ask(
    system_prompt: str,
    user_prompt: str,
    model: str = DEFAULT_MODEL,
    stream: bool = True,
):
    payload = {
        "model": model,
        "system": system_prompt,
        "prompt": user_prompt,
        "stream": stream,
        "options": {
            "temperature": 0.3,
            "num_predict": 512,
        },
    }
    headers = {"Content-Type": "application/json"}

    try:
        r = requests.post(
            f"{OLLAMA_BASE}/api/generate",
            json=payload,
            headers=headers,
            stream=stream,
            timeout=TIMEOUT,
        )
        r.raise_for_status()

        if stream:
            for line in r.iter_lines(decode_unicode=True):
                if line:
                    try:
                        chunk = json.loads(line)
                        text = chunk.get("response", "")
                        if text:
                            yield text
                        if chunk.get("done"):
                            break
                    except json.JSONDecodeError:
                        continue
        else:
            data = r.json()
            yield data.get("response", "")

    except requests.RequestException as e:
        yield f"[Ошибка подключения к Ollama: {e}]"
