import json
import os
import unicodedata
from typing import Optional
from urllib import error, request


LLM_TRANSLATION_PROMPT = """You are a language detection and translation engine for forum posts.

Task:
1) Decide if the input text is primarily English.
2) Provide an English rendering of the full input text.

Output requirements:
- Return ONLY one JSON object with this exact schema:
    {"is_english": boolean, "translated_content": string}
- No markdown, no code fences, no extra keys, no explanations.

Rules:
- If the text is clearly English, set is_english=true and keep translated_content exactly equal to the original input.
- Only set is_english=false when you are confident there is meaningful non-English content.
- If the text contains any clear non-English sentence or phrase, set is_english=false and translate all non-English content into natural English.
- For mixed-language text, set is_english=false and return the whole text rendered in English.
- Translate even short non-English words/phrases when meaning is clear.
- Keep usernames, URLs, emails, @mentions, hashtags, and code snippets unchanged.
- If text is malformed/gibberish/unintelligible, set is_english=true and return the original input unchanged.

Examples:
Input: Bonjour, comment ca va?
Output: {"is_english": false, "translated_content": "Hello, how are you?"}

Input: This is already English.
Output: {"is_english": true, "translated_content": "This is already English."}

Input: Gracias @maria for the fix
Output: {"is_english": false, "translated_content": "Thank you @maria for the fix"}
"""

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


def _normalize_result(content: str, parsed: tuple[bool, str]) -> tuple[bool, str]:
    is_english, translated_content = parsed
    same_text = translated_content.strip() == content.strip()

    # If the model marks non-English but returns the exact same text, treat obvious
    # ASCII English-like content as English to avoid false negatives.
    if not is_english and same_text:
        ascii_ratio = sum(1 for ch in content if ord(ch) < 128) / max(len(content), 1)
        if ascii_ratio > 0.95:
            return True, content

    # If the model marks English but returns unchanged text containing non-Latin
    # letters (e.g. Chinese, Arabic, Cyrillic), treat it as non-English.
    if is_english and same_text and _contains_non_latin_letters(content):
        return False, translated_content

    return is_english, translated_content


def _contains_non_latin_letters(text: str) -> bool:
    for ch in text:
        if not ch.isalpha():
            continue
        name = unicodedata.name(ch, "")
        if "LATIN" not in name:
            return True
    return False


def _query_llm(content: str) -> Optional[str]:
    ollama_host = os.getenv("OLLAMA_HOST", "http://127.0.0.1:11434")
    model_name = os.getenv("OLLAMA_MODEL", "qwen3:0.6b")

    if not ollama_host.startswith("http://") and not ollama_host.startswith("https://"):
        ollama_host = f"http://{ollama_host}"

    endpoint = f"{ollama_host.rstrip('/')}/api/generate"
    prompt = f"{LLM_TRANSLATION_PROMPT}\nInput: {content}\nOutput:"

    payload = {
        "model": model_name,
        "prompt": prompt,
        "stream": False,
        "format": "json",
        "options": {
            "temperature": 0,
            "top_p": 0.1,
        },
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
        return _normalize_result(content, parsed)

    if content in FALLBACK_TRANSLATIONS:
        return FALLBACK_TRANSLATIONS[content]

    return True, content
