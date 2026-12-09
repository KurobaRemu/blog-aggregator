"""Thinking Machines、Prime Intellect、Langfuse 的列表页，以及 METR feed 过滤。"""

from blog_aggregator.pages import (
    parse_langfuse,
    parse_metr,
    parse_prime_intellect,
    parse_thinking_machines,
)

THINKING_MACHINES = b"""
<a class="post-item-link" href="/blog/end-to-end-4-bit-training/">
  <h2 class="post-title">End-to-end 4-bit training</h2>
  <time datetime="2026-11-13">Nov 13, 2026</time>
</a>
<a class="post-item-link" href="/blog/not-yet/">
  <h2 class="post-title">Not yet</h2>
  <time datetime="2099-01-01">Jan 1, 2099</time>
</a>
<a href="/blog/">Connectionism</a>
"""

PRIME = b"""
<a href="/blog/introducing-model-factory">Introducing Model Factory. Read the announcement</a>
<a class="rf-strip-tile" href="/blog/prime-edge">
  <span class="rf-strip-date">DEC 7, 2026<i>/</i>Engineering</span>
  <span class="rf-strip-title">Wiring Global GPU Compute Into One Fabric</span>
</a>
<a class="rf-strip-tile" href="/blog/future-card">
  <span class="rf-strip-date">JAN 2, 2099<i>/</i>Engineering</span>
  <span class="rf-strip-title">Still a draft</span>
</a>
"""

LANGFUSE = b"""
<a href="/blog/introducing-gateway">Langfuse launches AI Gateway</a>
<a class="group relative flex flex-col" href="/blog/introducing-topics">
  <h3 class="font-medium"><span class="relative">Introducing Topics</span></h3>
  <div>Nov 24, 2026</div>
</a>
<a class="group relative flex flex-col" href="/blog/2099-01-02-later">
  <h3><span class="relative">Later</span></h3>
  <div>Jan 2, 2099</div>
</a>
"""

METR = b"""<?xml version="1.0"?>
<rss version="2.0"><channel>
<item><title>Real</title><link>https://metr.org/blog/real-post</link>
<pubDate>Fri, 05 Dec 2026 12:00:00 GMT</pubDate></item>
<item><title>Note</title><link>https://metr.org/notes/a-note</link>
<pubDate>Thu, 04 Dec 2026 00:00:00 GMT</pubDate></item>
<item><title>Eval</title><link>https://metr.org/evaluations/an-eval</link>
<pubDate>Wed, 03 Dec 2026 00:00:00 GMT</pubDate></item>
<item><title>PDF</title><link>https://metr.org/METR_comment.pdf</link>
<pubDate>Tue, 02 Dec 2026 00:00:00 GMT</pubDate></item>
<item><title>Paper</title><link>https://arxiv.org/abs/1234.5678</link>
<pubDate>Mon, 01 Dec 2026 00:00:00 GMT</pubDate></item>
<item><title>Product</title><link>https://metr.org/fsp</link>
<pubDate>Sun, 01 Nov 2026 00:00:00 GMT</pubDate></item>
<item><title>Future</title><link>https://metr.org/blog/future</link>
<pubDate>Fri, 01 Jan 2099 00:00:00 GMT</pubDate></item>
</channel></rss>
"""


def test_thinking_machines_uses_datetime_and_drops_future_days():
    entries = parse_thinking_machines(THINKING_MACHINES)
    assert [(entry.url, entry.published_at, entry.title) for entry in entries] == [
        (
            "https://thinkingmachines.ai/blog/end-to-end-4-bit-training/",
            "2026-11-13T00:00:00Z",
            "End-to-end 4-bit training",
        )
    ]
    assert entries[0].source == "Thinking Machines Lab"


def test_prime_intellect_reads_abbreviated_dates_and_skips_banners():
    entries = parse_prime_intellect(PRIME)
    assert len(entries) == 1
    assert entries[0].url == "https://www.primeintellect.ai/blog/prime-edge"
    assert entries[0].published_at == "2026-12-07T00:00:00Z"
    assert entries[0].title == "Wiring Global GPU Compute Into One Fabric"
    assert entries[0].source == "Prime Intellect"


def test_langfuse_keeps_dated_cards_only():
    entries = parse_langfuse(LANGFUSE)
    assert len(entries) == 1
    assert entries[0].url == "https://langfuse.com/blog/introducing-topics"
    assert entries[0].published_at == "2026-11-24T00:00:00Z"
    assert entries[0].title == "Introducing Topics"
    assert entries[0].source == "Langfuse"


def test_metr_keeps_articles_and_drops_files_and_future_dates():
    entries = parse_metr(METR)
    assert [(entry.url, entry.published_at[:10]) for entry in entries] == [
        ("https://metr.org/blog/real-post", "2026-12-05"),
        ("https://metr.org/notes/a-note", "2026-12-04"),
        ("https://metr.org/evaluations/an-eval", "2026-12-03"),
    ]
    assert all(entry.source == "METR" for entry in entries)
    assert all(entry.published_at.endswith("Z") for entry in entries)
