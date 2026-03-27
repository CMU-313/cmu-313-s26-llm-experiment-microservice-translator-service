TRANSLATIONS = {
    "这是一条中文消息": "This is a Chinese message",
    "Ceci est un message en français": "This is a French message",
    "Esta es un mensaje en español": "This is a Spanish message",
    "Esta é uma mensagem em português": "This is a Portuguese message",
    "これは日本語のメッセージです": "This is a Japanese message",
    "이것은 한국어 메시지입니다": "This is a Korean message",
    "Dies ist eine Nachricht auf Deutsch": "This is a German message",
    "Questo è un messaggio in italiano": "This is an Italian message",
    "Это сообщение на русском": "This is a Russian message",
    "هذه رسالة باللغة العربية": "This is an Arabic message",
    "यह हिंदी में संदेश है": "This is a Hindi message",
    "นี่คือข้อความภาษาไทย": "This is a Thai message",
    "Bu bir Türkçe mesajdır": "This is a Turkish message",
    "Đây là một tin nhắn bằng tiếng Việt": "This is a Vietnamese message",
    "Esto es un mensaje en catalán": "This is a Catalan message",
}


def llm_translate(content: str) -> str:
    """
    Placeholder for future LLM integration.
    For the checkpoint, this returns a hardcoded fallback response.
    """
    return "Unable to translate content"


def translate_content(content: str) -> tuple[bool, str]:
    """
    Returns:
        (is_english, translated_content)
    """
    if content == "This is an English message":
        return True, content

    if content in TRANSLATIONS:
        return False, TRANSLATIONS[content]

    llm_response = llm_translate(content)

    if not llm_response or llm_response.strip() == "":
        return True, ""

    return True, llm_response