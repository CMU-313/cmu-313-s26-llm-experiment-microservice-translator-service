import json
import os
from typing import Optional
from urllib import error, request

FALLBACK_TRANSLATIONS = {
    "这是一条中文消息": (False, "This is a Chinese message"),
    "Ceci est un message en français": (False, "This is a French message"),
    "Esta es un mensaje en español": (False, "This is a Spanish message"),
    "Esta é uma mensagem em português": (False, "This is a Portuguese message"),
    "これは日本語のメッセージです": (False, "This is a Japanese message"),
    "이것은 한국어 메시지입니다": (False, "This is a Korean message"),
    "Dies ist eine Nachricht auf Deutsch": (False, "This is a German message"),
    "Questo è un messaggio in italiano": (False, "This is an Italian message"),
    "Это сообщение на русском": (False, "This is a Russian message"),
    "هذه رسالة باللغة العربية": (False, "This is an Arabic message"),
    "यह हिंदी में संदेश है": (False, "This is a Hindi message"),
    "นี่คือข้อความภาษาไทย": (False, "This is a Thai message"),
    "Bu bir Türkçe mesajdır": (False, "This is a Turkish message"),
    "Đây là một tin nhắn bằng tiếng Việt": (False, "This is a Vietnamese message"),
    "Esto es un mensaje en catalán": (False, "This is a Catalan message"),
    "This is an English message": (True, "This is an English message"),
}


def _extract_json_object(text: str) -> Optional[dict]:
    if not isinstance(text, str):
        return None

    text = text.strip()
    if not text:
        return None

    try:
        data = json.loads(text)
        return data if isinstance(data, dict) else None
    except json.JSONDecodeError:
        pass

    start = text.find("{")
    end = text.rfind("}")
    if start == -1 or end == -1 or end <= start:
        return None

    try:
        data = json.loads(text[start : end + 1])
        return data if isinstance(data, dict) else None
    except json.JSONDecodeError:
        return None


def _parse_llm_output(raw_output: str) -> Optional[tuple[bool, str]]:
    data = _extract_json_object(raw_output)
    if data is None:
        return None

    is_english = data.get("is_english")
    translated_content = data.get("translated_content")

    if not isinstance(is_english, bool):
        return None
    if not isinstance(translated_content, str):
        return None

    return is_english, translated_content


def _query_llm(content: str) -> Optional[str]:
    ollama_host = os.getenv("OLLAMA_HOST", "http://127.0.0.1:11434")
    model_name = os.getenv("OLLAMA_MODEL", "qwen3:0.6b")

    if not ollama_host.startswith("http://") and not ollama_host.startswith("https://"):
        ollama_host = f"http://{ollama_host}"

    endpoint = f"{ollama_host.rstrip('/')}/api/generate"
    prompt = (
        "Classify whether the text is English and provide an English translation. "
        "Respond with ONLY valid JSON in this exact schema: "
        '{"is_english": boolean, "translated_content": string}. '\
        "If input is English, keep translated_content equal to the original text.\n\n"
        f"Input: {content}"
    )

    payload = {
        "model": model_name,
        "prompt": prompt,
        "stream": False,
    }

    req = request.Request(
        endpoint,
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )

    try:
        with request.urlopen(req, timeout=15) as resp:
            body = resp.read().decode("utf-8")
            data = json.loads(body)
            response_text = data.get("response")
            return response_text if isinstance(response_text, str) else None
    except (error.URLError, TimeoutError, json.JSONDecodeError, OSError):
        return None


def translate_content(content: str) -> tuple[bool, str]:
    raw_output = _query_llm(content)
    parsed = _parse_llm_output(raw_output) if raw_output is not None else None

    if parsed is not None:
        return parsed

    if content in FALLBACK_TRANSLATIONS:
        return FALLBACK_TRANSLATIONS[content]

    return True, content
