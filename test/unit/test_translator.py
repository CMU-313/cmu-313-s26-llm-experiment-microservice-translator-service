from unittest.mock import patch

from src.translator import translate_content


def test_chinese():
    is_english, translated_content = translate_content("这是一条中文消息")
    assert is_english is False
    assert translated_content == "This is a Chinese message"


def test_english_message():
    is_english, translated_content = translate_content("This is an English message")
    assert is_english is True
    assert translated_content == "This is an English message"


@patch("src.translator.llm_translate")
def test_llm_normal_response(mock_llm_translate):
    mock_llm_translate.return_value = "This is a translated message"

    is_english, translated_content = translate_content("some unknown message")

    assert is_english is True
    assert translated_content == "This is a translated message"
    mock_llm_translate.assert_called_once_with("some unknown message")


@patch("src.translator.llm_translate")
def test_llm_gibberish_response(mock_llm_translate):
    mock_llm_translate.return_value = ""

    is_english, translated_content = translate_content("some unknown message")

    assert is_english is True
    assert translated_content == ""
    mock_llm_translate.assert_called_once_with("some unknown message")