"""早报去重、条数、空结果和发送失败。测试不请求企业微信。"""

import httpx
import pytest

from blog_aggregator.catalog import SOURCES
from blog_aggregator.digest import (
    MARKDOWN_LIMIT,
    Brief,
    load_sent_urls,
    render_markdown,
    run_digest,
    save_sent_urls,
    select_digest,
    send_wecom,
)


def _brief(url: str, source: str, published: str, sentence: str, title: str = "标题") -> Brief:
    return Brief(title, url, published, source, sentence)


def test_rank_puts_database_first_and_cloud_blogs_last():
    briefs = [
        _brief("https://example.com/old", "Netflix TechBlog", "2020-01-01T00:00:00Z", "A note about the homepage refresh."),
        _brief("https://example.com/db", "Stripe", "2024-05-01T00:00:00Z", "This database storage replication change is the point."),
        _brief("https://example.com/new-db", "美团技术团队", "2026-10-01T00:00:00Z", "线上缓存和数据库一起改了。"),
        _brief("https://example.com/aws", "AWS Architecture Blog", "2026-10-08T00:00:00Z", "A database architecture note for aurora storage."),
        _brief("https://example.com/awsdb", "AWS Database Blog", "2026-10-08T00:00:00Z", "Aurora postgres replication details are here."),
        _brief("https://example.com/gcp", "Google Cloud Blog", "2026-10-08T00:00:00Z", "Hello from the cloud platform blog today."),
        _brief("https://example.com/dbx", "Databricks Blog", "2026-10-08T00:00:00Z", "Warehouse notes from the lakehouse team today."),
    ]
    selected = select_digest(briefs, set())
    assert [item.url for item in selected] == [
        "https://example.com/new-db",
        "https://example.com/db",
        "https://example.com/old",
        "https://example.com/aws",
        "https://example.com/awsdb",
        "https://example.com/gcp",
        "https://example.com/dbx",
    ]


def test_select_drops_sent_urls_and_stops_at_eight():
    briefs = [
        _brief(
            f"https://example.com/{index}",
            "Stripe",
            f"2026-01-{index:02d}T00:00:00Z",
            "A storage engine note that is long enough to keep.",
        )
        for index in range(1, 13)
    ]
    sent = {"https://example.com/12"}
    selected = select_digest(briefs, sent)
    assert len(selected) == 8
    assert "https://example.com/12" not in {item.url for item in selected}
    assert selected[0].url == "https://example.com/11"


def test_topical_items_fill_the_cap_before_low_sources():
    topical = [
        _brief(
            f"https://example.com/db-{index}",
            "Stripe",
            f"2020-01-{index:02d}T00:00:00Z",
            "A database replication note for the production cache.",
        )
        for index in range(1, 4)
    ]
    fresh = [
        _brief(
            f"https://example.com/n-{index}",
            "Netflix TechBlog",
            f"2026-02-{index:02d}T00:00:00Z",
            "A homepage story without the priority topics.",
        )
        for index in range(1, 11)
    ]
    low = _brief(
        "https://example.com/aws",
        "AWS Database Blog",
        "2026-10-08T00:00:00Z",
        "Aurora storage details that would otherwise rank high.",
    )
    selected = select_digest(topical + fresh + [low], set())
    urls = [item.url for item in selected]
    assert len(urls) == 8
    assert urls[:3] == ["https://example.com/db-3", "https://example.com/db-2", "https://example.com/db-1"]
    assert "https://example.com/aws" not in urls


def test_empty_digest_does_not_call_webhook(monkeypatch, capsys, tmp_path):
    def forbid(*args, **kwargs):
        raise AssertionError("empty digest must not post")

    monkeypatch.setattr(httpx, "post", forbid)
    monkeypatch.setenv("WECOM_WEBHOOK_URL", "https://qyapi.weixin.qq.com/cgi-bin/webhook/send?key=secret")
    code = run_digest(state_path=tmp_path / "sent-urls.json", briefs=[], errors=[], sender=forbid)
    assert code == 0
    captured = capsys.readouterr()
    assert "没有合格的新文章" in captured.err
    assert "qyapi" not in captured.err
    assert not (tmp_path / "sent-urls.json").exists()


def test_dry_run_prints_markdown_without_sending_or_marking(monkeypatch, capsys, tmp_path):
    def forbid(*args, **kwargs):
        raise AssertionError("dry-run must not post")

    monkeypatch.setattr(httpx, "post", forbid)
    monkeypatch.setenv("WECOM_WEBHOOK_URL", "https://qyapi.weixin.qq.com/cgi-bin/webhook/send?key=secret")
    brief = _brief(
        "https://example.com/a",
        "Stripe",
        "2026-10-01T00:00:00Z",
        "This database sentence is long enough to send.",
    )
    code = run_digest(state_path=tmp_path / "sent-urls.json", dry_run=True, briefs=[brief], errors=[])
    assert code == 0
    out = capsys.readouterr().out
    assert "Stripe" in out
    assert "https://example.com/a" in out
    assert "This database sentence is long enough to send." in out
    assert "qyapi" not in out
    assert not (tmp_path / "sent-urls.json").exists()


def test_failed_send_does_not_mark_read(capsys, tmp_path):
    path = tmp_path / "sent-urls.json"
    save_sent_urls(path, {"https://example.com/old"})
    brief = _brief(
        "https://example.com/new",
        "Stripe",
        "2026-10-01T00:00:00Z",
        "This database sentence is long enough to send.",
    )

    def fail(url, content):
        raise RuntimeError("webhook HTTP 500")

    code = run_digest(
        state_path=path,
        briefs=[brief],
        errors=[],
        webhook_url="https://qyapi.weixin.qq.com/cgi-bin/webhook/send?key=secret",
        sender=fail,
    )
    assert code == 1
    assert load_sent_urls(path) == {"https://example.com/old"}
    captured = capsys.readouterr()
    assert "早报发送失败" in captured.err
    assert "secret" not in captured.err
    assert "qyapi" not in captured.err


def test_success_marks_only_the_sent_urls(tmp_path):
    path = tmp_path / "sent-urls.json"
    briefs = [
        _brief(
            f"https://example.com/{index}",
            "Stripe",
            f"2026-03-{index:02d}T00:00:00Z",
            "A storage engine note that is long enough to keep.",
        )
        for index in range(1, 11)
    ]
    sent = []

    def ok(url, content):
        sent.append(content)

    code = run_digest(state_path=path, briefs=briefs, errors=[], webhook_url="https://example.test/hook", sender=ok)
    assert code == 0
    assert len(sent) == 1
    saved = load_sent_urls(path)
    assert len(saved) == 8
    assert "https://example.com/10" in saved
    assert "https://example.com/3" in saved
    assert "https://example.com/1" not in saved
    assert "https://example.com/2" not in saved
    assert "example.test" not in path.read_text(encoding="utf-8")


def test_already_sent_url_is_not_sent_again(tmp_path):
    path = tmp_path / "sent-urls.json"
    brief = _brief(
        "https://example.com/a",
        "Stripe",
        "2026-10-01T00:00:00Z",
        "This database sentence is long enough to send.",
    )
    save_sent_urls(path, {brief.url})
    calls = []
    code = run_digest(
        state_path=path,
        briefs=[brief],
        errors=[],
        webhook_url="https://example.test/hook",
        sender=lambda url, content: calls.append(url),
    )
    assert code == 0
    assert calls == []
    assert load_sent_urls(path) == {brief.url}


def test_missing_webhook_does_not_mark_read(monkeypatch, capsys, tmp_path):
    monkeypatch.delenv("WECOM_WEBHOOK_URL", raising=False)
    path = tmp_path / "sent-urls.json"
    brief = _brief(
        "https://example.com/a",
        "Stripe",
        "2026-10-01T00:00:00Z",
        "This database sentence is long enough to send.",
    )
    code = run_digest(state_path=path, briefs=[brief], errors=[])
    assert code == 1
    assert "WECOM_WEBHOOK_URL" in capsys.readouterr().err
    assert not path.exists()


def test_oversized_item_is_skipped_and_not_marked(tmp_path):
    path = tmp_path / "sent-urls.json"
    huge = _brief(
        "https://example.com/huge",
        "Stripe",
        "2026-10-08T00:00:00Z",
        "数据库" + ("甲" * 3000),
    )
    small = _brief(
        "https://example.com/small",
        "Netflix TechBlog",
        "2026-10-07T00:00:00Z",
        "A storage engine note for the production cache.",
    )
    assert len(render_markdown([huge]).encode("utf-8")) > MARKDOWN_LIMIT
    sent = []
    code = run_digest(
        state_path=path,
        briefs=[huge, small],
        errors=[],
        webhook_url="https://example.test/hook",
        sender=lambda url, content: sent.append(content),
    )
    assert code == 0
    assert len(sent) == 1
    assert "https://example.com/small" in sent[0]
    assert "https://example.com/huge" not in sent[0]
    assert load_sent_urls(path) == {"https://example.com/small"}


def test_every_source_failing_exits_nonzero_without_posting():
    errors = [f"{source.name}: HTTP 500" for source in SOURCES]
    calls = []
    code = run_digest(briefs=[], errors=errors, sender=lambda url, content: calls.append(url))
    assert code == 1
    assert calls == []


def test_partial_source_failure_still_sends(capsys, tmp_path):
    brief = _brief(
        "https://example.com/a",
        "Stripe",
        "2026-10-01T00:00:00Z",
        "This database sentence is long enough to send.",
    )
    calls = []
    code = run_digest(
        state_path=tmp_path / "sent-urls.json",
        briefs=[brief],
        errors=["Uber Engineering: HTTP 503"],
        webhook_url="https://example.test/hook",
        sender=lambda url, content: calls.append(content),
    )
    assert code == 0
    assert calls
    assert "源失败: Uber Engineering: HTTP 503" in capsys.readouterr().err
    assert load_sent_urls(tmp_path / "sent-urls.json") == {brief.url}


def test_send_wecom_posts_markdown_and_hides_the_url(monkeypatch):
    captured = {}

    class Response:
        status_code = 200

        def json(self):
            return {"errcode": 0, "errmsg": "ok"}

    def post(url, json, timeout):
        captured["url"] = url
        captured["json"] = json
        captured["timeout"] = timeout
        return Response()

    monkeypatch.setattr(httpx, "post", post)
    send_wecom("https://example.test/hook", "**后端早报**")
    assert captured["json"] == {"msgtype": "markdown", "markdown": {"content": "**后端早报**"}}
    assert captured["url"] == "https://example.test/hook"

    def explode(url, json, timeout):
        raise httpx.ConnectError(f"connect failed {url}")

    monkeypatch.setattr(httpx, "post", explode)
    secret = "https://qyapi.weixin.qq.com/cgi-bin/webhook/send?key=SECRETKEY"
    with pytest.raises(RuntimeError, match="webhook 网络错误") as caught:
        send_wecom(secret, "hello")
    assert "SECRETKEY" not in str(caught.value)
    assert "qyapi" not in str(caught.value)

    class Rejected:
        status_code = 200

        def json(self):
            return {"errcode": 93000, "errmsg": "invalid webhook"}

    monkeypatch.setattr(httpx, "post", lambda url, json, timeout: Rejected())
    with pytest.raises(RuntimeError, match="webhook errcode 93000"):
        send_wecom(secret, "hello")
