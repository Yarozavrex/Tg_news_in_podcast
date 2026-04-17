from ai_podcast_bot.text import clean_post_text, normalize_channel


def test_normalize_channel() -> None:
    assert normalize_channel("news") == "@news"
    assert normalize_channel("@news") == "@news"
    assert normalize_channel("https://t.me/news") == "@news"
    assert normalize_channel("t.me/news/") == "@news"


def test_clean_post_text_removes_links_and_mentions() -> None:
    text = clean_post_text("Новость https://example.com @source 🔥  текст")

    assert text == "Новость текст"
