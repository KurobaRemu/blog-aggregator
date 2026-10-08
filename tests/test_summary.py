"""句子提取：作者行、标题和缩写不能把正文第一句切坏。"""

from blog_aggregator.summary import first_sentence


def test_byline_and_introduction_are_not_the_sentence():
    html = """
    <p>By Ada Lovelace</p>
    <h3>Introduction</h3>
    <p>Organizations that have been around for a while usually run two identity systems side by side.</p>
    """
    assert first_sentence(html) == (
        "Organizations that have been around for a while usually run two identity systems side by side."
    )


def test_author_roll_with_sr_is_skipped():
    html = """
    <p>Ada Lovelace; Software Engineer | Grace Hopper; Sr. Software Engineer | Edsger Dijkstra; Staff Engineer</p>
    <p>At Pinterest, reliable metrics sit behind every product decision in this example.</p>
    """
    assert first_sentence(html) == (
        "At Pinterest, reliable metrics sit behind every product decision in this example."
    )


def test_heading_is_not_glued_to_the_first_sentence():
    html = """
    <h3>Refreshing the Travel-Time Map Behind Lyft’s Marketplace</h3>
    <p>Every time Lyft calculates pricing to balance a market, a lookup table answers the question.</p>
    """
    assert first_sentence(html) == (
        "Every time Lyft calculates pricing to balance a market, a lookup table answers the question."
    )


def test_by_the_time_is_a_sentence():
    text = "By the time the storage engine reached production, the cache was already warm."
    assert first_sentence(text) == text


def test_abbreviations_do_not_split_the_sentence():
    text = "Dr. Hopper and Sr. Engineer Grace shipped the storage service before noon."
    assert first_sentence(text) == text


def test_short_slogan_is_not_a_sentence():
    assert first_sentence("字节跳动的技术实践分享") == ""
