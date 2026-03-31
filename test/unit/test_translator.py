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

def test_llm_normal_response():
    with patch("src.translator._query_llm") as mock_query:
        mock_query.return_value = '{"is_english": false, "translated_content": "This is a Chinese message"}'
        is_english, translated_content = translate_content("这是一条中文消息")
        assert is_english == False
        assert translated_content == "This is a Chinese message"

def test_llm_gibberish_response():
    with patch("src.translator._query_llm") as mock_query:
        mock_query.return_value = "%%% not json %%%"
        is_english, translated_content = translate_content("这是一条中文消息")
        assert is_english == False
        assert translated_content == "This is a Chinese message"


def test_llm_false_negative_english_normalized():
    with patch("src.translator._query_llm") as mock_query:
        mock_query.return_value = (
            '{"is_english": false, "translated_content": "This is a simple English post."}'
        )
        is_english, translated_content = translate_content("This is a simple English post.")
        assert is_english is True
        assert translated_content == "This is a simple English post."


def test_llm_false_positive_english_for_chinese_normalized():
    with patch("src.translator._query_llm") as mock_query:
        mock_query.return_value = (
            '{"is_english": true, "translated_content": "这是一条中文消息"}'
        )
        is_english, translated_content = translate_content("这是一条中文消息")
        assert is_english is False
        assert translated_content == "这是一条中文消息"
